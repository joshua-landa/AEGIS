import { useEffect, useRef, useState } from 'react'
import * as maplibregl from 'maplibre-gl'
import 'maplibre-gl/dist/maplibre-gl.css'
import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url'

maplibregl.setWorkerUrl(workerUrl)

const API_URL = 'http://127.0.0.1:8001'


const layers = [
  {
    name: 'Earthquakes',
    id: 'earthquakes',
    color: '#22c55e'
  },
  {
    name: 'Weather Alerts',
    id: 'weather',
    color: '#3b82f6'
  },
  {
    name: 'Wildfires',
    id: 'wildfires',
    color: '#f97316'
  }
]

interface MapProps {
  fixedType?: 'Earthquake' | 'Weather' | 'Wildfire'
}

function IncidentMap({ fixedType }: MapProps) {

  const container = useRef<HTMLDivElement>(null)
  const mapRef = useRef<maplibregl.Map | null>(null)

  const [ready, setReady] = useState(false)
  const [error, setError] = useState('')

  const [visible, setVisible] = useState<
    Record<string, boolean>
  >({
    earthquakes: true,
    weather: true,
    wildfires: true
  })

  useEffect(() => {

    if (!container.current) return

    const map = new maplibregl.Map({
      container: container.current,

      style: 'https://tiles.openfreemap.org/styles/dark',

      center: [-60, 25],
      zoom: 1.5,
      minZoom: 1,
      renderWorldCopies: false
    })

    mapRef.current = map

    map.on('error', (event) => {
  console.error('MapLibre error:', event.error)
})

    map.addControl(
      new maplibregl.NavigationControl(),
      'top-right'
    )

    const controller = new AbortController()

    map.once('style.load', async () => {

      try {
   
          const mapUrl = new URL(
            `${API_URL}/incidents/map`
          )

          if (fixedType) {
            mapUrl.searchParams.set(
              'incident_type',
              fixedType
            )
          }

          const response = await fetch(
            mapUrl.toString(),
            { signal: controller.signal }
          )


        if (!response.ok) {
          throw new Error('Unable to load map data')
        }

        const data = await response.json()

        

        if (controller.signal.aborted) return

       
map.addSource('incidents', {
  type: 'geojson',
  data: {
    ...data,
    features: data.features.filter(
      (feature: maplibregl.MapGeoJSONFeature) =>
        feature.properties.type === 'Weather'
    )
  }
})

const pointGroups = [
  { id: 'earthquakes', type: 'Earthquake' },
  { id: 'wildfires', type: 'Wildfire' }
]

for (const group of pointGroups) {

  map.addSource(`${group.id}-source`, {
    type: 'geojson',
    data: {
      ...data,
      features: data.features.filter(
        (feature: maplibregl.MapGeoJSONFeature) =>
          feature.properties.type === group.type &&
          feature.geometry.type === 'Point'
      )
    },
    cluster: true,
    clusterMaxZoom: 12,
    clusterRadius: 50
  })

}


 // Weather alert polygons
        map.addLayer({
          id: 'weather',
          type: 'fill',
          source: 'incidents',
          filter: [
            'all',
            ['==', ['get', 'type'], 'Weather'],
            ['==', ['geometry-type'], 'Polygon']
          ],
          paint: {
            'fill-color': '#3b82f6',
            'fill-opacity': 0.25,
            'fill-outline-color': '#60a5fa'
          }
        })

// Wildfire markers
        
map.addLayer({
  id: 'wildfires',
  type: 'circle',
  source: 'wildfires-source',
  filter: ['!', ['has', 'point_count']],
  paint: {
    'circle-color': '#f97316',
    'circle-radius': [
      'interpolate',
      ['linear'],
      ['zoom'],
      1, 5,
      8, 6,
      14, 8
    ],
    'circle-opacity': 0.9,
    'circle-stroke-width': 1.5,
    'circle-stroke-color': '#fdba74'
  }
})

 // Earthquake markers
        
map.addLayer({
  id: 'earthquakes',
  type: 'circle',
  source: 'earthquakes-source',
  filter: ['!', ['has', 'point_count']],
  paint: {
    'circle-color': '#22c55e',
    'circle-radius': [
      'interpolate',
      ['linear'],
      ['zoom'],
      1, 5,
      8, 6,
      14, 8
    ],
    'circle-opacity': 0.9,
    'circle-stroke-width': 1.5,
    'circle-stroke-color': '#86efac'
  }
})


for (const id of ['earthquakes', 'wildfires']) {

  map.addLayer({
    id: `${id}-hitbox`,
    type: 'circle',
    source: `${id}-source`,
    filter: ['!', ['has', 'point_count']],
    paint: {
      'circle-radius': 20,
      'circle-color': '#ffffff',
      'circle-opacity': 0
    }
  })

}


const clusterGroups = [
  { id: 'earthquakes', color: '#22c55e' },
  { id: 'wildfires', color: '#f97316' }
]

for (const group of clusterGroups) {

  map.addLayer({
    id: `${group.id}-clusters`,
    type: 'circle',
    source: `${group.id}-source`,
    filter: ['has', 'point_count'],
    paint: {
      'circle-color': group.color,
      'circle-radius': [
        'step',
        ['get', 'point_count'],
        14,
        100, 20,
        500, 27,
        1000, 34
      ],
      'circle-opacity': 0.85,
      'circle-stroke-width': 1,
      'circle-stroke-color': group.color
    }
  })

  map.addLayer({
    id: `${group.id}-cluster-count`,
    type: 'symbol',
    source: `${group.id}-source`,
    filter: ['has', 'point_count'],
    layout: {
      'text-field': [
        'get',
        'point_count_abbreviated'
      ],
      'text-size': 12,
      'text-allow-overlap': true
    },
    paint: {
      'text-color': '#ffffff'
    }
  })

  map.on(
    'click',
    `${group.id}-clusters`,
    async event => {

      const feature = event.features?.[0]

      if (!feature) return

      if (feature.geometry.type !== 'Point') {
        return
      }

      const source = map.getSource(
        `${group.id}-source`
      ) as maplibregl.GeoJSONSource

      try {

        const zoom =
          await source.getClusterExpansionZoom(
            Number(feature.properties.cluster_id)
          )

        map.easeTo({
          center: [
            feature.geometry.coordinates[0],
            feature.geometry.coordinates[1]
          ],
          zoom
        })

      } catch (error) {
        console.error('Cluster expansion failed', error)
      }

    }
  )

  map.on(
    'mouseenter',
    `${group.id}-clusters`,
    () => {
      map.getCanvas().style.cursor = 'pointer'
    }
  )

  map.on(
    'mouseleave',
    `${group.id}-clusters`,
    () => {
      map.getCanvas().style.cursor = ''
    }
  )

}


for (const layer of [
  'earthquakes-hitbox',
  'wildfires-hitbox',
  'weather'
]) {

  map.on('mouseenter', layer, () => {
    map.getCanvas().style.cursor = 'pointer'
  })

  map.on('mouseleave', layer, () => {
    map.getCanvas().style.cursor = ''
  })

}

        // Clickable incident details
        map.on('click', (event) => {

          
            const clusters = map.queryRenderedFeatures(
              event.point,
              {
                layers: [
                  'earthquakes-clusters',
                  'wildfires-clusters'
                ]
              }
            )

            if (clusters.length) return

            const pointFeatures = map.queryRenderedFeatures(
              event.point,
              {
                layers: [
                  'earthquakes-hitbox',
                  'wildfires-hitbox'
                ]
              }
            )

            const nearest = pointFeatures.sort((a, b) => {

              if (
                a.geometry.type !== 'Point' ||
                b.geometry.type !== 'Point'
              ) return 0

              const pointA = map.project([
                a.geometry.coordinates[0],
                a.geometry.coordinates[1]
              ])

              const pointB = map.project([
                b.geometry.coordinates[0],
                b.geometry.coordinates[1]
              ])

              return pointA.dist(event.point) -
                    pointB.dist(event.point)
            })

            const features = nearest.length
              ? nearest
              : map.queryRenderedFeatures(
                  event.point,
                  { layers: ['weather'] }
                )


          if (!features.length) return

          const properties = features[0].properties

          if (!properties) return

          const content = document.createElement('div')

          const title = document.createElement('strong')
          title.textContent = properties.title
          content.appendChild(title)

          const details = [
            `Type: ${properties.type}`,
            `Location: ${properties.location}`,
            `Source: ${properties.source}`,
            `Severity: ${properties.severity ?? 'N/A'}`,
            `Magnitude: ${properties.magnitude ?? 'N/A'}`
          ]

          details.forEach((detail) => {

            const line = document.createElement('p')
            line.textContent = detail
            content.appendChild(line)

          })

          new maplibregl.Popup()
            .setLngLat(event.lngLat)
            .setDOMContent(content)
            .addTo(map)

        })

        setReady(true)

      } catch (error) {
  console.error('Incident map error:', error)

        if (!controller.signal.aborted) {
          setError('Unable to retrieve incident map data.')
        }

      }

    })

    const observer = new ResizeObserver(() => {
      map.resize()
    })

    observer.observe(container.current)

    return () => {
      controller.abort()
      observer.disconnect()
      map.remove()
      mapRef.current = null
    }

  }, [fixedType])

  
function toggleLayer(id: string) {

  const map = mapRef.current

  if (!map?.getLayer(id)) return

  const next = !visible[id]

  const layers = [
  id,
  `${id}-hitbox`,
  `${id}-clusters`,
  `${id}-cluster-count`
]

  for (const layer of layers) {

    if (map.getLayer(layer)) {

      map.setLayoutProperty(
        layer,
        'visibility',
        next ? 'visible' : 'none'
      )

    }

  }

  setVisible(previous => ({
    ...previous,
    [id]: next
  }))

}


  return (

    <div className="incident-map-wrapper">

      <div className="map-controls">

        {layers.filter(layer => {
  if (!fixedType) return true

  const typeMap = {
    Earthquake: 'earthquakes',
    Weather: 'weather',
    Wildfire: 'wildfires'
  }

  return layer.id === typeMap[fixedType]

}).map(layer => (

          <button
            key={layer.id}
            disabled={!ready}
            aria-pressed={visible[layer.id]}
            className={
              visible[layer.id]
                ? 'layer-button enabled'
                : 'layer-button'
            }
            onClick={() => toggleLayer(layer.id)}
          >

            <span
              className="layer-dot"
              style={{
                background: layer.color
              }}
            />

            {layer.name}

          </button>

        ))}

      </div>

      {error && (
        <div className="error-message">{error}</div>
      )}

      {!ready && !error && (
        <p className="map-status">
          Loading geographic data...
        </p>
      )}

      <div
        ref={container}
        className="incident-map"
      />

      <p className="map-status">
        Stored incident records — not necessarily
        currently active disasters.
      </p>

    </div>
  )
}

export default IncidentMap

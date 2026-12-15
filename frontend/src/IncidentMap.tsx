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
      zoom: 1.5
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

        const response = await fetch(
          `${API_URL}/incidents/map`,
          { signal: controller.signal }
        )

        if (!response.ok) {
          throw new Error('Unable to load map data')
        }

        const data = await response.json()

        if (fixedType) {
  data.features = data.features.filter(
    (feature: {
      properties: { type: string }
    }) => feature.properties.type === fixedType
  )
}

        if (controller.signal.aborted) return

        map.addSource('incidents', {
          type: 'geojson',
          data
        })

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
          source: 'incidents',
          filter: [
            'all',
            ['==', ['get', 'type'], 'Wildfire'],
            ['==', ['geometry-type'], 'Point']
          ],
          paint: {
            'circle-color': '#f97316',
            'circle-radius': 3,
            'circle-opacity': 0.8
          }
        })

        // Earthquake markers
        map.addLayer({
          id: 'earthquakes',
          type: 'circle',
          source: 'incidents',
          filter: [
            'all',
            ['==', ['get', 'type'], 'Earthquake'],
            ['==', ['geometry-type'], 'Point']
          ],
          paint: {
            'circle-color': '#22c55e',
            'circle-radius': 4,
            'circle-opacity': 0.9,
            'circle-stroke-width': 1,
            'circle-stroke-color': '#14532d'
          }
        })

        // Clickable incident details
        map.on('click', (event) => {

          const features = map.queryRenderedFeatures(
            event.point,
            {
              layers: [
                'earthquakes',
                'wildfires',
                'weather'
              ]
            }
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

    map.setLayoutProperty(
      id,
      'visibility',
      next ? 'visible' : 'none'
    )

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

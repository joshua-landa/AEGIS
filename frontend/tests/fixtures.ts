// Small hand-written snapshot for exact query assertions.

import type { DemoDataset, DemoIncident } from '../src/data/demo/dataset'

function incident(overrides: Partial<DemoIncident> & Pick<DemoIncident, 'incident_key' | 'type'>): DemoIncident {
  return {
    title: overrides.type,
    location: '',
    latitude: null,
    longitude: null,
    severity: 'Unclassified',
    magnitude: null,
    magnitude_unit: null,
    timestamp: null,
    first_seen: '2026-12-15T10:00:00Z',
    source: 'TEST',
    priority_score: null,
    priority_level: null,
    ...overrides
  }
}

export const SNAPSHOT_AT = '2026-12-17T12:00:00Z'

export function fixtureDataset(): DemoDataset {
  return {
    schema_version: 1,
    snapshot: {
      generated_at: SNAPSHOT_AT,
      recorded_from: '2026-12-14T00:00:00Z',
      recorded_through: SNAPSHOT_AT,
      seed: 1,
      database_counts: { Earthquake: 4, Weather: 10, Wildfire: 20 },
      sample_counts: { Earthquake: 4, Weather: 3, Wildfire: 2 },
      sampling: 'fixture'
    },
    sources: [],
    zones: {
      z0: { type: 'Polygon', coordinates: [[[0, 0], [1, 0], [1, 1], [0, 0]]] },
      z1: { type: 'Polygon', coordinates: [[[2, 2], [3, 2], [3, 3], [2, 2]]] }
    },
    incidents: [
      incident({
        incident_key: 'USGS:a', type: 'Earthquake', location: '5 km W of Cobb, CA',
        latitude: 38.8, longitude: -122.7, magnitude: 3.2, timestamp: '2026-12-17T08:00:00Z',
        source: 'USGS', priority_score: 25, priority_level: 'Low'
      }),
      incident({
        incident_key: 'USGS:b', type: 'Earthquake', location: 'Rat Islands, Aleutian Islands, Alaska',
        latitude: 51.5, longitude: 178.5, magnitude: 5.7, timestamp: '2026-12-16T21:00:00Z',
        source: 'USGS', priority_score: 65, priority_level: 'High'
      }),
      incident({
        incident_key: 'USGS:c', type: 'Earthquake', location: '10 km N of Cascade, Idaho',
        latitude: 44.6, longitude: -116.0, magnitude: 4.1, timestamp: '2026-12-01T00:00:00Z',
        source: 'USGS', priority_score: 45, priority_level: 'Moderate', first_seen: '2026-12-16T09:00:00Z'
      }),
      incident({
        incident_key: 'USGS:d', type: 'Earthquake', location: 'Bonin Islands, Japan region',
        latitude: 27, longitude: 140, magnitude: 5.7, timestamp: '2026-12-15T01:00:00Z',
        source: 'USGS', priority_score: 65, priority_level: 'High'
      }),
      incident({
        incident_key: 'NWS:1', type: 'Weather', title: 'Tornado Warning', location: 'Miami-Dade, FL',
        severity: 'Extreme', timestamp: '2026-12-17T11:00:00Z', source: 'NWS',
        priority_score: 100, priority_level: 'Critical', zones: ['z0', 'z1']
      }),
      incident({
        incident_key: 'NWS:2', type: 'Weather', title: 'Gale Warning', location: 'Coastal waters off California',
        severity: 'Minor', timestamp: '2026-12-19T00:00:00Z', source: 'NWS',
        priority_score: 20, priority_level: 'Low',
        geometry: { type: 'Polygon', coordinates: [[[4, 4], [5, 4], [5, 5], [4, 4]]] }
      }),
      incident({
        incident_key: 'NWS:3', type: 'Weather', title: 'Flood Warning', location: 'Pierce, WA',
        severity: 'Severe', timestamp: null, source: 'NWS',
        priority_score: 75, priority_level: 'High', first_seen: '2026-12-16T09:00:00Z'
      }),
      incident({
        incident_key: 'NASA:1', type: 'Wildfire', title: 'Wildfire Ferris, Montezuma, Colorado',
        location: 'Wildfire Ferris, Montezuma, Colorado', latitude: 37.3, longitude: -108.5,
        magnitude: 51622, magnitude_unit: 'acres', timestamp: '2025-08-01T00:00:00Z', source: 'NASA EONET'
      }),
      incident({
        incident_key: 'NASA:2', type: 'Wildfire', title: 'Wildfire in Brazil 1021277',
        location: 'Wildfire in Brazil 1021277', latitude: -10, longitude: -50,
        timestamp: '2024-09-01T00:00:00Z', source: 'NASA EONET'
      })
    ]
  }
}

// Format of snapshot/aegis-demo-dataset.json, written by
// scripts/export_demo_dataset.py.

import type { MultiPolygon, Polygon } from 'geojson'

// Imported as a URL, so the snapshot is emitted as a hashed asset only in
// builds that include the demo data source, and fetched instead of parsed
// as part of the JavaScript bundle.
import datasetUrl from './snapshot/aegis-demo-dataset.json?url'

export interface DemoIncident {
  incident_key: string
  type: 'Earthquake' | 'Weather' | 'Wildfire'
  title: string
  location: string
  latitude: number | null
  longitude: number | null
  severity: string | null
  magnitude: number | null
  magnitude_unit: string | null
  timestamp: string | null
  first_seen: string | null
  source: string
  priority_score: number | null
  priority_level: string | null
  geometry?: Polygon | MultiPolygon
  zones?: string[]
}

export interface DemoDataset {
  schema_version: number
  snapshot: {
    generated_at: string
    recorded_from: string | null
    recorded_through: string | null
    seed: number
    database_counts: Record<string, number>
    sample_counts: Record<string, number>
    sampling: string
  }
  sources: { name: string, dataset: string, url: string, terms: string }[]
  zones: Record<string, Polygon | MultiPolygon>
  incidents: DemoIncident[]
}

export const DATASET_URL: string = datasetUrl

let pending: Promise<DemoDataset> | null = null

// Loads the bundled snapshot once. This is the only network request the
// demo data source makes, and it goes to the demo's own origin.
export function loadDataset(): Promise<DemoDataset> {

  if (!pending) {

    pending = fetch(DATASET_URL)
      .then(response => {

        if (!response.ok) {
          throw new Error('Demo dataset unavailable')
        }

        return response.json() as Promise<DemoDataset>
      })
      .catch(error => {
        pending = null
        throw error
      })
  }

  return pending
}

// Test helper.
export function resetDatasetCache() {
  pending = null
}

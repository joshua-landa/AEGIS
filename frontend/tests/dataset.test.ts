// Checks the committed snapshot itself: approved fields only, internal
// consistency, and reports that agree with the data.

import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'

import type { DemoDataset } from '../src/data/demo/dataset'
import { history, priorityIncidents, statistics } from '../src/data/demo/queries'
import { exampleReports, strongestEarthquakeReport } from '../src/data/demo/reports'

const dataset: DemoDataset = JSON.parse(readFileSync(
  new URL('../src/data/demo/snapshot/aegis-demo-dataset.json', import.meta.url),
  'utf8'
))

const ALLOWED_FIELDS = new Set([
  'incident_key', 'type', 'title', 'location', 'latitude', 'longitude',
  'severity', 'magnitude', 'magnitude_unit', 'timestamp', 'first_seen',
  'source', 'priority_score', 'priority_level', 'geometry', 'zones'
])

describe('snapshot contents', () => {

  it('contains only approved public fields', () => {
    expect(Object.keys(dataset).sort()).toEqual(
      ['incidents', 'schema_version', 'snapshot', 'sources', 'zones']
    )
    for (const record of dataset.incidents) {
      for (const key of Object.keys(record)) {
        expect(ALLOWED_FIELDS.has(key), key).toBe(true)
      }
    }
  })

  it('contains no credentials or private infrastructure', () => {
    const text = JSON.stringify(dataset)
    for (const pattern of [
      /password/i, /postgres(ql)?:\/\//i, /DB_(USER|HOST|NAME|PASSWORD)/,
      /127\.0\.0\.1|localhost/i, /aegis\.joshlanda\.com/i, /cloudflare/i,
      /BEGIN [A-Z ]*PRIVATE KEY/, /api[_-]?key/i, /token/i
    ]) {
      expect(text).not.toMatch(pattern)
    }
  })

  it('covers all three public sources with a dated snapshot', () => {
    expect(Number.isNaN(Date.parse(dataset.snapshot.generated_at))).toBe(false)
    expect(dataset.sources.map(source => source.name)).toEqual(['USGS', 'NWS', 'NASA EONET'])
    const stats = statistics(dataset)
    expect(stats.earthquakes).toBeGreaterThan(0)
    expect(stats.weather).toBeGreaterThan(0)
    expect(stats.wildfires).toBeGreaterThan(0)
  })

  it('excludes NWS test transmissions', () => {
    expect(dataset.incidents.some(record => record.title === 'Test Message')).toBe(false)
  })

  it('resolves every weather zone reference', () => {
    for (const record of dataset.incidents) {
      for (const id of record.zones ?? []) {
        expect(dataset.zones[id], id).toBeDefined()
      }
    }
  })
})

describe('statistics consistency', () => {

  it('matches the recorded sample counts', () => {
    const stats = statistics(dataset)
    expect({
      Earthquake: stats.earthquakes,
      Weather: stats.weather,
      Wildfire: stats.wildfires
    }).toEqual(dataset.snapshot.sample_counts)
  })

  it('never exceeds the stored database counts', () => {
    for (const [type, count] of Object.entries(dataset.snapshot.sample_counts)) {
      expect(count).toBeLessThanOrEqual(dataset.snapshot.database_counts[type])
    }
  })

  it('history totals match the snapshot total', () => {
    const total = history(dataset).reduce((sum, record) => sum + record.count, 0)
    expect(total).toBe(dataset.incidents.length)
  })
})

describe('example reports', () => {

  it('report the strongest earthquake in the data', () => {
    const strongest = Math.max(
      ...dataset.incidents
        .filter(record => record.type === 'Earthquake' && record.magnitude !== null)
        .map(record => record.magnitude!)
    )
    expect(strongestEarthquakeReport(dataset).answer).toContain(`**M${strongest}**`)
  })

  it('use snapshot totals and label themselves as examples', () => {
    const reports = exampleReports(dataset)
    expect(reports).toHaveLength(5)

    const briefing = reports.find(report => report.id === 'global-briefing')!
    expect(briefing.answer).toContain(
      `Total snapshot incidents: ${dataset.incidents.length.toLocaleString('en-US')}`
    )

    const priority = reports.find(report => report.id === 'priority')!
    const critical = priorityIncidents(dataset, 100_000, 80).length
    expect(priority.answer).toContain(`**${critical} Critical**`)

    for (const report of reports) {
      expect(report.answer).toContain('Example report calculated from the historical snapshot')
    }
  })
})

import { describe, expect, it } from 'vitest'

import {
  filterIncidents,
  history,
  mapData,
  priorityIncidents,
  queryIncidents,
  regionalStatistics,
  statePattern,
  statistics
} from '../src/data/demo/queries'
import { fixtureDataset } from './fixtures'

const keys = (records: { incident_key: string }[]) =>
  records.map(record => record.incident_key)

describe('search', () => {

  it('matches U.S. states by name or abbreviation as whole words', () => {
    const dataset = fixtureDataset()
    // Like the backend, the abbreviation also matches the full state name.
    expect(keys(filterIncidents(dataset, { search: 'CA' }))).toEqual(['NWS:2', 'USGS:a'])
    expect(keys(filterIncidents(dataset, { search: 'california' }))).toEqual(['NWS:2', 'USGS:a'])
    // "Cascade" contains "ca" but is not the CA abbreviation.
    expect(statePattern('CA')!.test('10 km N of Cascade, Idaho')).toBe(false)
  })

  it('falls back to a case-insensitive substring of location or title', () => {
    const dataset = fixtureDataset()
    expect(keys(filterIncidents(dataset, { search: 'tornado' }))).toEqual(['NWS:1'])
    expect(keys(filterIncidents(dataset, { search: 'rat islands' }))).toEqual(['USGS:b'])
    expect(filterIncidents(dataset, { search: 'nowhere at all' })).toEqual([])
  })
})

describe('filters', () => {

  it('filters by incident type', () => {
    const page = queryIncidents(fixtureDataset(), { incidentType: 'Wildfire', limit: 25, offset: 0 })
    expect(page.total).toBe(2)
    expect(page.incidents.every(record => record.type === 'Wildfire')).toBe(true)
  })

  it('anchors relative date ranges to the snapshot, keeping later onsets', () => {
    const dataset = fixtureDataset()
    // Snapshot 2026-12-17T12:00Z: 24 h starts 2026-12-16T12:00Z.
    expect(keys(filterIncidents(dataset, { dateRange: '24h' })).sort())
      .toEqual(['NWS:1', 'NWS:2', 'USGS:a', 'USGS:b'])
    expect(filterIncidents(dataset, { dateRange: '7d' })).toHaveLength(5)
    // The 2025-08 fire falls outside the 12 months before the snapshot.
    expect(filterIncidents(dataset, { dateRange: '365d' })).toHaveLength(6)
    // Records without an event time only appear under "All dates".
    expect(keys(filterIncidents(dataset, { dateRange: 'all' }))).toContain('NWS:3')
  })

  it('filters by priority level and combines filters', () => {
    const dataset = fixtureDataset()
    expect(keys(filterIncidents(dataset, { priorityLevel: 'High' })).sort())
      .toEqual(['NWS:3', 'USGS:b', 'USGS:d'])
    expect(keys(filterIncidents(dataset, {
      priorityLevel: 'High', incidentType: 'Earthquake', dateRange: '24h'
    }))).toEqual(['USGS:b'])
  })

  it('orders newest first, undated last, and paginates', () => {
    const dataset = fixtureDataset()
    const all = keys(filterIncidents(dataset, {}))
    expect(all[0]).toBe('NWS:2')
    expect(all[all.length - 1]).toBe('NWS:3')

    const page = queryIncidents(dataset, { limit: 4, offset: 4 })
    expect(page.total).toBe(9)
    expect(page.returned).toBe(4)
    expect(keys(page.incidents)).toEqual(all.slice(4, 8))
  })
})

describe('priority feed', () => {

  it('ranks earthquakes and weather by score, newest first on ties', () => {
    const ranked = priorityIncidents(fixtureDataset(), 20, 60)
    expect(keys(ranked)).toEqual(['NWS:1', 'NWS:3', 'USGS:b', 'USGS:d'])
    expect(ranked.every(record => record.type !== 'Wildfire')).toBe(true)
  })

  it('applies the minimum score and limit', () => {
    expect(priorityIncidents(fixtureDataset(), 20, 80)).toHaveLength(1)
    expect(priorityIncidents(fixtureDataset(), 2, 0)).toHaveLength(2)
  })
})

describe('analytics', () => {

  it('counts statistics from the snapshot', () => {
    expect(statistics(fixtureDataset())).toEqual({
      total: 9, earthquakes: 4, weather: 3, wildfires: 2
    })
  })

  it('groups history by first-recorded date and type', () => {
    const records = history(fixtureDataset())
    expect(records.reduce((sum, record) => sum + record.count, 0)).toBe(9)
    expect(records).toContainEqual({ date: '2026-12-16', type: 'Earthquake', count: 1 })
    expect(records).toContainEqual({ date: '2026-12-15', type: 'Weather', count: 2 })
  })

  it('compares regions by location only', () => {
    const alaska = regionalStatistics(fixtureDataset(), 'Alaska')
    expect(alaska.total).toBe(1)
    expect(alaska.earthquakes).toBe(1)
  })
})

describe('map data', () => {

  it('expands weather zones, keeps polygons and falls back to points', () => {
    const collection = mapData(fixtureDataset(), undefined)
    const byKey = (key: string) =>
      collection.features.filter(feature => feature.properties?.incident_key === key)

    expect(byKey('NWS:1')).toHaveLength(2)
    expect(byKey('NWS:2')[0].geometry.type).toBe('Polygon')
    expect(byKey('NWS:3')).toHaveLength(0)
    expect(byKey('USGS:a')[0].geometry).toEqual({ type: 'Point', coordinates: [-122.7, 38.8] })
  })

  it('filters by type', () => {
    const collection = mapData(fixtureDataset(), 'Wildfire')
    expect(collection.features).toHaveLength(2)
  })
})

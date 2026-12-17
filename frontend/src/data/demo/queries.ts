// Pure query functions over the demo snapshot. They mirror the SQL in
// api.py so the demo answers the same questions the live API does.

import type {
  DateRange,
  HistoryRecord,
  Incident,
  IncidentPage,
  IncidentQuery,
  IncidentType,
  MapFeatureCollection,
  PriorityIncident,
  Statistics
} from '../types'
import type { Feature, Geometry } from 'geojson'
import type { DemoDataset, DemoIncident } from './dataset'

// Same aliases as location_search.py.
const STATE_ALIASES: Record<string, string> = {
  AL: 'Alabama', AK: 'Alaska', AZ: 'Arizona', AR: 'Arkansas',
  CA: 'California', CO: 'Colorado', CT: 'Connecticut', DE: 'Delaware',
  FL: 'Florida', GA: 'Georgia', HI: 'Hawaii', ID: 'Idaho',
  IL: 'Illinois', IN: 'Indiana', IA: 'Iowa', KS: 'Kansas',
  KY: 'Kentucky', LA: 'Louisiana', ME: 'Maine', MD: 'Maryland',
  MA: 'Massachusetts', MI: 'Michigan', MN: 'Minnesota', MS: 'Mississippi',
  MO: 'Missouri', MT: 'Montana', NE: 'Nebraska', NV: 'Nevada',
  NH: 'New Hampshire', NJ: 'New Jersey', NM: 'New Mexico', NY: 'New York',
  NC: 'North Carolina', ND: 'North Dakota', OH: 'Ohio', OK: 'Oklahoma',
  OR: 'Oregon', PA: 'Pennsylvania', RI: 'Rhode Island', SC: 'South Carolina',
  SD: 'South Dakota', TN: 'Tennessee', TX: 'Texas', UT: 'Utah',
  VT: 'Vermont', VA: 'Virginia', WA: 'Washington', WV: 'West Virginia',
  WI: 'Wisconsin', WY: 'Wyoming', DC: 'District of Columbia'
}

const RANGE_HOURS: Record<Exclude<DateRange, 'all'>, number> = {
  '24h': 24,
  '7d': 24 * 7,
  '30d': 24 * 30,
  '365d': 24 * 365
}

function escapeRegExp(value: string) {
  return value.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
}

// Returns a whole-word matcher when the search is a U.S. state name or
// abbreviation, like get_state_pattern() in location_search.py.
export function statePattern(search: string): RegExp | null {

  const value = search.trim().toLowerCase()

  for (const [abbreviation, name] of Object.entries(STATE_ALIASES)) {

    if (value === abbreviation.toLowerCase() || value === name.toLowerCase()) {

      const word = (text: string) =>
        `(?<![\\p{L}\\p{N}_])${escapeRegExp(text)}(?![\\p{L}\\p{N}_])`

      return new RegExp(`${word(abbreviation)}|${word(name)}`, 'iu')
    }
  }

  return null
}

export function matchesSearch(
  incident: DemoIncident,
  search: string,
  locationOnly = false
) {

  const value = search.trim()

  if (!value) return true

  const pattern = statePattern(value)

  if (pattern) {
    return pattern.test(incident.location ?? '')
  }

  const needle = value.toLowerCase()

  return (incident.location ?? '').toLowerCase().includes(needle) ||
    (!locationOnly && incident.title.toLowerCase().includes(needle))
}

// Relative ranges are anchored to the snapshot date, not to today, so the
// filters stay meaningful long after the snapshot was taken. Alerts whose
// onset falls after the snapshot (already issued, scheduled to start
// later) are kept in every range.
export function withinRange(
  incident: DemoIncident,
  range: DateRange | undefined,
  anchor: Date
) {

  if (!range || range === 'all') return true

  if (!incident.timestamp) return false

  const start = anchor.getTime() - RANGE_HOURS[range] * 3_600_000

  return Date.parse(incident.timestamp) >= start
}

function compareByTimeDesc(a: DemoIncident, b: DemoIncident) {

  if (a.timestamp && b.timestamp && a.timestamp !== b.timestamp) {
    return Date.parse(b.timestamp) - Date.parse(a.timestamp)
  }

  if (a.timestamp && !b.timestamp) return -1
  if (!a.timestamp && b.timestamp) return 1

  return a.incident_key < b.incident_key ? -1 : a.incident_key > b.incident_key ? 1 : 0
}

function toIncident(record: DemoIncident): Incident {
  return {
    incident_key: record.incident_key,
    type: record.type,
    title: record.title,
    location: record.location,
    severity: record.severity,
    magnitude: record.magnitude,
    timestamp: record.timestamp,
    source: record.source
  }
}

export function snapshotAnchor(dataset: DemoDataset) {
  return new Date(dataset.snapshot.generated_at)
}

export function statistics(dataset: DemoDataset): Statistics {

  const count = (type: string) =>
    dataset.incidents.filter(record => record.type === type).length

  return {
    total: dataset.incidents.length,
    earthquakes: count('Earthquake'),
    weather: count('Weather'),
    wildfires: count('Wildfire')
  }
}

export function filterIncidents(
  dataset: DemoDataset,
  query: Omit<IncidentQuery, 'limit' | 'offset'>
) {

  const anchor = snapshotAnchor(dataset)

  return dataset.incidents
    .filter(record =>
      (!query.incidentType || record.type === query.incidentType) &&
      matchesSearch(record, query.search ?? '') &&
      withinRange(record, query.dateRange, anchor) &&
      (!query.priorityLevel || record.priority_level === query.priorityLevel)
    )
    .sort(compareByTimeDesc)
}

export function queryIncidents(
  dataset: DemoDataset,
  query: IncidentQuery
): IncidentPage {

  const matches = filterIncidents(dataset, query)
  const page = matches.slice(query.offset, query.offset + query.limit)

  return {
    total: matches.length,
    returned: page.length,
    incidents: page.map(toIncident)
  }
}

export function priorityIncidents(
  dataset: DemoDataset,
  limit: number,
  minimumScore: number
): PriorityIncident[] {

  return dataset.incidents
    .filter(record =>
      (record.type === 'Earthquake' || record.type === 'Weather') &&
      record.priority_score !== null &&
      record.priority_score >= minimumScore
    )
    .sort(compareByTimeDesc)
    // Array.prototype.sort is stable, so ties keep newest first, as in api.py.
    .sort((a, b) => (b.priority_score ?? 0) - (a.priority_score ?? 0))
    .slice(0, limit)
    .map(record => ({
      ...toIncident(record),
      severity: record.severity ?? '',
      priority_score: record.priority_score ?? 0,
      priority_level: record.priority_level ?? 'Unclassified'
    }))
}

export function history(dataset: DemoDataset): HistoryRecord[] {

  const counts = new Map<string, HistoryRecord>()

  for (const record of dataset.incidents) {

    if (!record.first_seen) continue

    const date = record.first_seen.slice(0, 10)
    const key = `${date}|${record.type}`
    const entry = counts.get(key) ?? { date, type: record.type, count: 0 }

    entry.count += 1
    counts.set(key, entry)
  }

  return [...counts.values()].sort((a, b) =>
    a.date.localeCompare(b.date) || a.type.localeCompare(b.type)
  )
}

export function mapData(
  dataset: DemoDataset,
  type: IncidentType | undefined
): MapFeatureCollection {

  const features: Feature[] = []

  for (const record of dataset.incidents) {

    if (type && record.type !== type) continue

    const properties = {
      incident_key: record.incident_key,
      type: record.type,
      title: record.title,
      location: record.location,
      severity: record.severity,
      magnitude: record.magnitude,
      source: record.source
    }

    const geometries: Geometry[] = []

    if (record.geometry) {
      geometries.push(record.geometry)
    } else if (record.zones) {
      for (const id of record.zones) {
        const zone = dataset.zones[id]
        if (zone) geometries.push(zone)
      }
    }

    if (
      !geometries.length &&
      record.latitude !== null &&
      record.longitude !== null
    ) {
      geometries.push({
        type: 'Point',
        coordinates: [record.longitude, record.latitude]
      })
    }

    for (const geometry of geometries) {
      features.push({ type: 'Feature', geometry, properties })
    }
  }

  return { type: 'FeatureCollection', features }
}

export function regionalStatistics(dataset: DemoDataset, location: string) {

  const matches = dataset.incidents.filter(record =>
    matchesSearch(record, location, true)
  )

  const count = (type: string) =>
    matches.filter(record => record.type === type).length

  return {
    location,
    total: matches.length,
    earthquakes: count('Earthquake'),
    weather: count('Weather'),
    wildfires: count('Wildfire'),
    records: matches
  }
}

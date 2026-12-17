// Shapes shared by the live API and the static demo data source.

import type { Feature } from 'geojson'

export type IncidentType = 'Earthquake' | 'Weather' | 'Wildfire'

export interface Statistics {
  total: number
  earthquakes: number
  weather: number
  wildfires: number
}

export interface Incident {
  incident_key: string
  type: string
  title: string
  location: string
  severity: string | null
  magnitude: number | null
  timestamp: string | null
  source: string
}

export interface IncidentPage {
  total: number
  returned: number
  incidents: Incident[]
}

export type DateRange = 'all' | '24h' | '7d' | '30d' | '365d'

export type PriorityLevel = 'Critical' | 'High' | 'Moderate' | 'Low'

export interface IncidentQuery {
  incidentType?: string
  search?: string
  limit: number
  offset: number
  // Only offered when the data source supports them.
  dateRange?: DateRange
  priorityLevel?: PriorityLevel | ''
}

export interface PriorityIncident extends Incident {
  priority_score: number
  priority_level: string
}

export interface HistoryRecord {
  date: string
  type: string
  count: number
}

export interface AssistantReply {
  answer: string
  tools_used: string[]
  model: string
}

export interface ExampleReport {
  id: string
  question: string
  answer: string
  basis: string[]
}

export interface MapFeatureCollection {
  type: 'FeatureCollection'
  features: Feature[]
}

export interface SnapshotInfo {
  generatedAt: string
  sampleTotal: number
  databaseTotal: number
  sources: { name: string, dataset: string, url: string, terms: string }[]
}

export interface DataSource {
  mode: 'live' | 'demo'
  capabilities: {
    dateFilter: boolean
    priorityFilter: boolean
    exampleReports: boolean
  }
  getStatistics(signal?: AbortSignal): Promise<Statistics>
  getDatabaseConnected(signal?: AbortSignal): Promise<boolean>
  getIncidents(query: IncidentQuery, signal?: AbortSignal): Promise<IncidentPage>
  getMapData(type: IncidentType | undefined, signal?: AbortSignal): Promise<MapFeatureCollection>
  getPriorityIncidents(
    limit: number, minimumScore: number, signal?: AbortSignal
  ): Promise<PriorityIncident[]>
  getHistory(signal?: AbortSignal): Promise<HistoryRecord[]>
  // Live mode only: sends a question to the local model.
  askAssistant(
    question: string,
    history: { role: string, content: string }[],
    signal?: AbortSignal
  ): Promise<AssistantReply>
  // Demo mode only.
  getExampleReports(): Promise<ExampleReport[]>
  getSnapshotInfo(): Promise<SnapshotInfo | null>
}

export class HttpError extends Error {
  readonly status: number

  constructor(status: number) {
    super(`Request failed with status ${status}`)
    this.status = status
  }
}

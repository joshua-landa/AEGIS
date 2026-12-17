// Live data source: the existing FastAPI backend behind the nginx /api proxy.

import { API_URL } from '../config'
import { HttpError } from './types'
import type { DataSource, IncidentQuery } from './types'

async function getJson(path: string, signal?: AbortSignal) {

  const response = await fetch(`${API_URL}${path}`, { signal })

  if (!response.ok) {
    throw new HttpError(response.status)
  }

  return response.json()
}

export const apiSource: DataSource = {

  mode: 'live',

  capabilities: {
    dateFilter: false,
    priorityFilter: false,
    exampleReports: false
  },

  getStatistics(signal) {
    return getJson('/statistics', signal)
  },

  async getDatabaseConnected(signal) {
    const health = await getJson('/health', signal)
    return health.database === 'connected'
  },

  getIncidents(query: IncidentQuery, signal) {

    const params = new URLSearchParams({
      limit: String(query.limit),
      offset: String(query.offset),
      search: query.search ?? ''
    })

    if (query.incidentType) {
      params.set('incident_type', query.incidentType)
    }

    return getJson(`/incidents?${params}`, signal)
  },

  getMapData(type, signal) {

    const mapUrl = new URL(`${API_URL}/incidents/map`)

    if (type) {
      mapUrl.searchParams.set('incident_type', type)
    }

    return getJson(`/incidents/map${mapUrl.search}`, signal)
  },

  async getPriorityIncidents(limit, minimumScore, signal) {
    const data = await getJson(
      `/incidents/priority?limit=${limit}&minimum_score=${minimumScore}`,
      signal
    )
    return data.incidents
  },

  async getHistory(signal) {
    const data = await getJson('/analytics/history', signal)
    return data.history
  },

  async askAssistant(question, history, signal) {

    const response = await fetch(`${API_URL}/assistant`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question, history }),
      signal
    })

    if (!response.ok) {
      throw new HttpError(response.status)
    }

    return response.json()
  },

  async getExampleReports() {
    return []
  },

  async getSnapshotInfo() {
    return null
  }
}

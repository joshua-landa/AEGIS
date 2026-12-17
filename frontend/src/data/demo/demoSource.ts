// Static demo data source: answers every request from the bundled
// historical snapshot. It never contacts the AEGIS backend.

import type { DataSource } from '../types'
import { loadDataset } from './dataset'
import {
  history,
  mapData,
  priorityIncidents,
  queryIncidents,
  statistics
} from './queries'
import { exampleReports } from './reports'

export const demoSource: DataSource = {

  mode: 'demo',

  capabilities: {
    dateFilter: true,
    priorityFilter: true,
    exampleReports: true
  },

  async getStatistics() {
    return statistics(await loadDataset())
  },

  // The demo has no database; the UI shows the snapshot instead.
  async getDatabaseConnected() {
    return false
  },

  async getIncidents(query) {
    return queryIncidents(await loadDataset(), query)
  },

  async getMapData(type) {
    return mapData(await loadDataset(), type)
  },

  async getPriorityIncidents(limit, minimumScore) {
    return priorityIncidents(await loadDataset(), limit, minimumScore)
  },

  async getHistory() {
    return history(await loadDataset())
  },

  async askAssistant() {
    throw new Error('The public demo shows example reports only.')
  },

  async getExampleReports() {
    return exampleReports(await loadDataset())
  },

  async getSnapshotInfo() {

    const dataset = await loadDataset()
    const counts = dataset.snapshot.database_counts

    return {
      generatedAt: dataset.snapshot.generated_at,
      sampleTotal: dataset.incidents.length,
      databaseTotal: Object.values(counts).reduce((sum, value) => sum + value, 0),
      sources: dataset.sources
    }
  }
}

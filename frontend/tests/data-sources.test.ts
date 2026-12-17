import { readFileSync } from 'node:fs'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const DATASET = readFileSync(
  new URL('../src/data/demo/snapshot/aegis-demo-dataset.json', import.meta.url),
  'utf8'
)

afterEach(() => {
  vi.unstubAllGlobals()
  vi.unstubAllEnvs()
  vi.resetModules()
  vi.useRealTimers()
})

describe('demo data source', () => {

  let requested: string[]

  beforeEach(() => {
    requested = []
    // Only the demo's own dataset file exists. Every other request fails,
    // as it would with the backend offline.
    vi.stubGlobal('fetch', vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input)
      requested.push(url)
      if (url.endsWith('aegis-demo-dataset.json')) {
        return new Response(DATASET, { status: 200 })
      }
      throw new TypeError('Network unavailable')
    }))
  })

  it('answers every query without contacting the backend', async () => {
    const { demoSource } = await import('../src/data/demo/demoSource')

    await demoSource.getStatistics()
    await demoSource.getDatabaseConnected()
    await demoSource.getIncidents({ limit: 25, offset: 0, search: 'Alaska' })
    await demoSource.getMapData(undefined)
    await demoSource.getMapData('Weather')
    await demoSource.getPriorityIncidents(20, 60)
    await demoSource.getHistory()
    await demoSource.getExampleReports()
    await demoSource.getSnapshotInfo()

    const { DATASET_URL } = await import('../src/data/demo/dataset')
    expect(new Set(requested)).toEqual(new Set([DATASET_URL]))
    expect(DATASET_URL.startsWith('/')).toBe(true)
    expect(requested.some(url => url.includes('/api'))).toBe(false)
  })

  it('loads the dataset once', async () => {
    const { demoSource } = await import('../src/data/demo/demoSource')
    await Promise.all([demoSource.getStatistics(), demoSource.getHistory()])
    await demoSource.getStatistics()
    expect(requested).toHaveLength(1)
  })

  it('never sends assistant questions anywhere', async () => {
    const { demoSource } = await import('../src/data/demo/demoSource')
    await expect(demoSource.askAssistant('hello', [])).rejects.toThrow()
    expect(requested).toHaveLength(0)
  })

  it('keeps relative date filters useful long after the snapshot', async () => {
    vi.useFakeTimers({ toFake: ['Date'] })
    vi.setSystemTime(new Date('2028-06-01T00:00:00Z'))
    const { demoSource } = await import('../src/data/demo/demoSource')

    const week = await demoSource.getIncidents({ limit: 10, offset: 0, dateRange: '7d' })
    expect(week.total).toBeGreaterThan(0)
  })
})

describe('live API data source', () => {

  let calls: { url: string, init?: RequestInit }[]

  beforeEach(() => {
    calls = []
    vi.stubGlobal('window', { location: { origin: 'https://aegis.example' } })
    vi.stubGlobal('fetch', vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      calls.push({ url: String(input), init })
      if (String(input).endsWith('/statistics')) {
        return Response.json({ total: 1, earthquakes: 1, weather: 0, wildfires: 0 })
      }
      if (String(input).endsWith('/health')) {
        return Response.json({ api: 'online', database: 'connected' })
      }
      if (String(input).includes('/incidents/priority')) {
        return Response.json({ incidents: [] })
      }
      if (String(input).endsWith('/analytics/history')) {
        return Response.json({ history: [] })
      }
      if (String(input).endsWith('/assistant')) {
        return new Response('busy', { status: 429 })
      }
      return Response.json({ type: 'FeatureCollection', features: [], total: 0, returned: 0, incidents: [] })
    }))
  })

  it('calls the existing FastAPI endpoints through /api', async () => {
    const { apiSource } = await import('../src/data/apiSource')

    expect(await apiSource.getDatabaseConnected()).toBe(true)
    await apiSource.getStatistics()
    await apiSource.getIncidents({ limit: 25, offset: 50, search: 'CA', incidentType: 'Earthquake' })
    await apiSource.getMapData('Weather')
    await apiSource.getPriorityIncidents(20, 60)
    await apiSource.getHistory()

    expect(calls.map(call => call.url)).toEqual([
      'https://aegis.example/api/health',
      'https://aegis.example/api/statistics',
      'https://aegis.example/api/incidents?limit=25&offset=50&search=CA&incident_type=Earthquake',
      'https://aegis.example/api/incidents/map?incident_type=Weather',
      'https://aegis.example/api/incidents/priority?limit=20&minimum_score=60',
      'https://aegis.example/api/analytics/history'
    ])
  })

  it('posts assistant questions and reports HTTP status codes', async () => {
    const { apiSource } = await import('../src/data/apiSource')
    const { HttpError } = await import('../src/data/types')

    const request = apiSource.askAssistant('How many incidents?', [])
    await expect(request).rejects.toBeInstanceOf(HttpError)
    await expect(request).rejects.toMatchObject({ status: 429 })
    expect(calls[0].init?.method).toBe('POST')
    expect(JSON.parse(String(calls[0].init?.body))).toEqual({
      question: 'How many incidents?', history: []
    })
  })
})

describe('build-time selection', () => {

  it('uses the live API by default', async () => {
    vi.stubGlobal('window', { location: { origin: 'https://aegis.example' } })
    vi.stubEnv('VITE_DEMO_MODE', '')
    const { dataSource, isDemo } = await import('../src/data')
    expect(isDemo).toBe(false)
    expect(dataSource.mode).toBe('live')
  })

  it('uses the snapshot when VITE_DEMO_MODE is true', async () => {
    vi.stubGlobal('window', { location: { origin: 'https://aegis.example' } })
    vi.stubEnv('VITE_DEMO_MODE', 'true')
    const { dataSource, isDemo } = await import('../src/data')
    expect(isDemo).toBe(true)
    expect(dataSource.mode).toBe('demo')
  })
})

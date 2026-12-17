import { dataSource, isDemo, PROJECT_LINKS } from './data'
import type { SnapshotInfo, Statistics } from './data/types'
import Assistant from './Assistant'
import HistoricalAnalytics from './HistoricalAnalytics'
import IncidentTable from './IncidentTable'
import PriorityFeed from './PriorityFeed'
import IncidentMap from './IncidentMap'
import { REGIONS } from './mapRegions'
import type { MapFocus } from './mapRegions'
import { useEffect, useState } from 'react'
import {
  Shield,
  LayoutDashboard,
  Activity,
  CloudLightning,
  Flame,
  History,
  AlertTriangle,
  BrainCircuit,
  Database,
  RefreshCw,
  RotateCcw,
  History as HistoryIcon,
  ExternalLink,
  Compass
} from 'lucide-react'

import './App.css'



interface Scenario {
  search: string
  focus?: MapFocus
}

function formatSnapshotDate(value: string) {
  return new Date(value).toLocaleDateString('en-US', {
    year: 'numeric',
    month: 'long',
    day: 'numeric',
    timeZone: 'UTC'
  })
}

const navigation = [
  { name: 'Overview', icon: LayoutDashboard },
  { name: 'Earthquakes', icon: Activity },
  { name: 'Weather Alerts', icon: CloudLightning },
  { name: 'Wildfires', icon: Flame },
  { name: 'Historical Intelligence', icon: History },
  { name: 'Priority Feed', icon: AlertTriangle },
  { name: 'AI Assistant', icon: BrainCircuit }
]

function App() {

  const [statistics, setStatistics] =
    useState<Statistics | null>(null)

  const [connected, setConnected] = useState(false)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [activePage, setActivePage] = useState('Overview')
  const [lastUpdated, setLastUpdated] = useState('')
  const [refreshKey, setRefreshKey] = useState(0)
  const [snapshot, setSnapshot] =
    useState<SnapshotInfo | null>(null)
  const [scenario, setScenario] =
    useState<Scenario | null>(null)

  // Remounting the data panels resets their filters (demo "Reset view").
  const viewKey = isDemo ? refreshKey : 0

  function openPage(name: string, nextScenario: Scenario | null = null) {
    setScenario(nextScenario)
    setActivePage(name)
  }

  async function loadData() {

    setLoading(true)
    setError('')

    try {

      const [stats, databaseConnected, snapshotInfo] =
        await Promise.all([
          dataSource.getStatistics(),
          dataSource.getDatabaseConnected(),
          dataSource.getSnapshotInfo()
        ])

      setStatistics(stats)
      setConnected(databaseConnected)
      setSnapshot(snapshotInfo)

      setLastUpdated(
        new Date().toLocaleTimeString()
      )

    } catch {

      setConnected(false)
      setError(
        isDemo
          ? 'Unable to load the demo dataset. Please reload the page.'
          : 'Unable to connect to the AEGIS backend.'
      )

    } finally {

      setLoading(false)

    }
  }

  useEffect(() => {
    void loadData()
  }, [])

  const metrics = [
    {
      label: 'Total Stored Incidents',
      value: statistics?.total,
      icon: Database,
      color: 'white'
    },
    {
      label: 'Earthquakes',
      value: statistics?.earthquakes,
      icon: Activity,
      color: 'green'
    },
    {
      label: 'Weather Alerts',
      value: statistics?.weather,
      icon: CloudLightning,
      color: 'blue'
    },
    {
      label: 'Wildfires',
      value: statistics?.wildfires,
      icon: Flame,
      color: 'orange'
    }
  ]

  return (

    <div className="app-layout">

      <aside className="sidebar">

        <div className="brand">
          <Shield size={30} />
          <div>
            <h1>AEGIS</h1>
            <span>INTELLIGENCE SYSTEM</span>
          </div>
        </div>

        <div className="nav-label">OPERATIONS</div>

        <nav>
          {navigation.map(({ name, icon: Icon }) => (

            <button
              key={name}
              className={
                activePage === name
                  ? 'nav-item active'
                  : 'nav-item'
              }
              onClick={() => openPage(name)}
            >
              <Icon size={18} />
              {name}
            </button>

          ))}
        </nav>

        <div className="sidebar-footer">

          {isDemo ? (

            <div className="connection-status">
              <span className="status-dot demo" />
              DEMO • HISTORICAL DATA
            </div>

          ) : (

          <div className="connection-status">
            <span
              className={
                connected
                  ? 'status-dot online'
                  : 'status-dot offline'
              }
            />

            {connected
              ? 'SYSTEM ONLINE'
              : 'SYSTEM OFFLINE'}
          </div>

          )}

          <span className="version">
            AEGIS v1.0.0
          </span>

        </div>

      </aside>

      <main className="main-content">

        <header className="topbar">

          <div>
            <h2>
              {activePage === 'Overview'
                ? 'Global Operations'
                : activePage}
            </h2>

            <p>
              Emergency Response Intelligence System
            </p>
          </div>

          {isDemo ? (

            <button
              className="refresh-button"
              onClick={() => {
                setScenario(null)
                setRefreshKey(previous => previous + 1)
              }}
            >
              <RotateCcw size={16} />
              Reset view
            </button>

          ) : (

          <button
            className="refresh-button"
            onClick={() => {
  void loadData()
  setRefreshKey(previous => previous + 1)
}}
            disabled={loading}
          >
            <RefreshCw size={16} />
            {loading ? 'Loading...' : 'Refresh Data'}
          </button>

          )}

        </header>

        {isDemo && (

          <div className="demo-banner" role="note">

            <span className="demo-badge">
              <HistoryIcon size={14} />
              Interactive Demo • Historical Data
            </span>

            <span>
              {snapshot
                ? `Snapshot of ${formatSnapshotDate(snapshot.generatedAt)}. `
                : 'Historical snapshot. '}
              Educational use only — not live or official
              emergency information.
            </span>

            <span className="demo-links">
              <a href={PROJECT_LINKS.caseStudy} target="_blank" rel="noreferrer">
                Case study <ExternalLink size={12} />
              </a>
              <a href={PROJECT_LINKS.repository} target="_blank" rel="noreferrer">
                Source code <ExternalLink size={12} />
              </a>
            </span>

          </div>

        )}

        {error && (
          <div className="error-message">{error}</div>
        )}

        {activePage === 'Overview' ? (

          <>

            <section className="metrics-grid">

              {metrics.map(
                ({ label, value, icon: Icon, color }) => (

                  <div className="metric-card" key={label}>

                    <div className="metric-heading">
                      <span>{label}</span>
                      <Icon
                        size={20}
                        className={color}
                      />
                    </div>

                    <div className={`metric-value ${color}`}>
                      {loading
                        ? '...'
                        : value?.toLocaleString() ?? '—'}
                    </div>

                    <div className="metric-description">
                      {isDemo
                        ? 'Snapshot records'
                        : 'PostgreSQL records'}
                    </div>

                  </div>

                )
              )}

            </section>

            {isDemo && (

              <section className="panel walkthrough-panel">

                <div className="walkthrough-heading">
                  <Compass size={16} />
                  <strong>Suggested investigation</strong>
                  <span>Optional, about a minute</span>
                </div>

                <div className="walkthrough-steps">

                  <button onClick={() => openPage('Priority Feed')}>
                    <span>1</span>
                    Review the highest-priority incidents
                  </button>

                  <button
                    onClick={() => openPage('Earthquakes', {
                      search: 'Alaska',
                      focus: REGIONS.find(
                        region => region.name === 'Alaska & Aleutians'
                      )?.focus
                    })}
                  >
                    <span>2</span>
                    Investigate earthquakes in Alaska
                  </button>

                  <button onClick={() => openPage('AI Assistant')}>
                    <span>3</span>
                    Compare regions in an example report
                  </button>

                </div>

              </section>

            )}

            <section className="operations-grid">

              <div className="panel">

                <div className="panel-heading">
                  <h3>Global Incident Map</h3>
                  <span>GEOSPATIAL INTELLIGENCE</span>
                </div>

                <IncidentMap key={`overview-${refreshKey}`} />

              </div>

              <div className="panel">

                <div className="panel-heading">
                  <h3>Priority Incident Feed</h3>
                </div>

                <PriorityFeed key={`overview-priority-${viewKey}`} />

              </div>

            </section>

<section className="panel incident-panel">

  <div className="panel-heading">
    <h3>Incident Intelligence</h3>
    <span>{isDemo ? 'SNAPSHOT RECORDS' : 'DATABASE RECORDS'}</span>
  </div>

  <IncidentTable key={`overview-table-${viewKey}`} />

</section>

            {isDemo ? (

            <section className="panel system-panel">

              <h3>Demo Data Source</h3>

              <div className="system-row">
                <span>Data</span>
                <span>Static historical snapshot</span>
              </div>

              <div className="system-row">
                <span>Snapshot date</span>
                <span>
                  {snapshot ? formatSnapshotDate(snapshot.generatedAt) : '—'}
                </span>
              </div>

              <div className="system-row">
                <span>Records in demo</span>
                <span>
                  {snapshot
                    ? `${snapshot.sampleTotal.toLocaleString()} of ${snapshot.databaseTotal.toLocaleString()} stored`
                    : '—'}
                </span>
              </div>

              <div className="system-row">
                <span>Sources</span>
                <span>USGS · NOAA/NWS · NASA EONET</span>
              </div>

              <div className="system-row">
                <span>Full deployment</span>
                <span>FastAPI, PostgreSQL and local AI — restricted access</span>
              </div>

            </section>

            ) : (

            <section className="panel system-panel">

              <h3>System Infrastructure</h3>

              <div className="system-row">
                <span>FastAPI Backend</span>
                <span className={connected ? 'green' : 'red'}>
                  {connected ? 'Connected' : 'Unavailable'}
                </span>
              </div>

              <div className="system-row">
                <span>PostgreSQL Database</span>
                <span className={connected ? 'green' : 'red'}>
                  {connected ? 'Connected' : 'Unavailable'}
                </span>
              </div>

              <div className="system-row">
                <span>Last Retrieved</span>
                <span>{lastUpdated || '—'}</span>
              </div>

            </section>

            )}

          </>

        

) : activePage === 'Earthquakes' ? (

  <section className="panel">
    <div className="panel-heading">
      <h3>Earthquake Intelligence</h3>
      <span>USGS DATA</span>
    </div>

    <IncidentMap
  key={`earthquake-map-${refreshKey}-${scenario?.search ?? ''}`}
  fixedType="Earthquake"
  focus={scenario?.focus}
/>

    <IncidentTable
      key={`earthquakes-${viewKey}-${scenario?.search ?? ''}`}
      fixedType="Earthquake"
      initialSearch={scenario?.search}
    />
  </section>

) : activePage === 'Weather Alerts' ? (

  <section className="panel">
    <div className="panel-heading">
      <h3>Weather Intelligence</h3>
      <span>NATIONAL WEATHER SERVICE</span>
    </div>

    <IncidentMap
  key={`weather-map-${refreshKey}`}
  fixedType="Weather"
/>

    <IncidentTable
      key={`weather-${viewKey}`}
      fixedType="Weather"
    />
  </section>

) : activePage === 'Wildfires' ? (

  <section className="panel">
    <div className="panel-heading">
      <h3>Wildfire Intelligence</h3>
      <span>NASA DATA</span>
    </div>

    <IncidentMap
  key={`wildfire-map-${refreshKey}`}
  fixedType="Wildfire"
/>

    <IncidentTable
      key={`wildfires-${viewKey}`}
      fixedType="Wildfire"
    />
  </section>


) : activePage === 'Historical Intelligence' ? (

  <>

    <HistoricalAnalytics key={`analytics-${viewKey}`} />

    <section className="panel">

      <div className="panel-heading">
        <h3>Historical Incident Records</h3>
        <span>{isDemo ? 'HISTORICAL SNAPSHOT' : 'POSTGRESQL ARCHIVE'}</span>
      </div>

      <IncidentTable key={`historical-${viewKey}`} />

    </section>

  </>


) : activePage === 'Priority Feed' ? (

  <section className="panel">
    <div className="panel-heading">
      <h3>Investigation Priority Feed</h3>
      <span>INCIDENT ANALYSIS</span>
    </div>

    <PriorityFeed key={`priority-${viewKey}`} />
  </section>

) : (

  <Assistant key={`assistant-${viewKey}`} />

)}


        <footer className="main-footer">
          AEGIS — Educational intelligence prototype
          {isDemo && (
            <span className="footer-sources">
              Incident data: USGS, NOAA/NWS and NASA EONET (U.S. Government
              public data). Basemap: OpenFreeMap, © OpenMapTiles,
              © OpenStreetMap contributors.
            </span>
          )}
        </footer>

      </main>

    </div>
  )
}

export default App

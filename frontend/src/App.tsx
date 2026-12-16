import Assistant from './Assistant'
import HistoricalAnalytics from './HistoricalAnalytics'
import IncidentTable from './IncidentTable'
import PriorityFeed from './PriorityFeed'
import IncidentMap from './IncidentMap'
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
  RefreshCw
} from 'lucide-react'

import './App.css'

const API_URL = 'http://127.0.0.1:8001'

interface Statistics {
  total: number
  earthquakes: number
  weather: number
  wildfires: number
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

  async function loadData() {

    setLoading(true)
    setError('')

    try {

      const [statsResponse, healthResponse] =
        await Promise.all([
          fetch(`${API_URL}/statistics`),
          fetch(`${API_URL}/health`)
        ])

      if (!statsResponse.ok || !healthResponse.ok) {
        throw new Error('Backend unavailable')
      }

      const stats = await statsResponse.json()
      const health = await healthResponse.json()

      setStatistics(stats)
      setConnected(health.database === 'connected')

      setLastUpdated(
        new Date().toLocaleTimeString()
      )

    } catch {

      setConnected(false)
      setError('Unable to connect to the AEGIS backend.')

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
              onClick={() => setActivePage(name)}
            >
              <Icon size={18} />
              {name}
            </button>

          ))}
        </nav>

        <div className="sidebar-footer">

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

        </header>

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
                      PostgreSQL records
                    </div>

                  </div>

                )
              )}

            </section>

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

                <PriorityFeed />

              </div>

            </section>

<section className="panel incident-panel">

  <div className="panel-heading">
    <h3>Incident Intelligence</h3>
    <span>DATABASE RECORDS</span>
  </div>

  <IncidentTable />

</section>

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

          </>

        

) : activePage === 'Earthquakes' ? (

  <section className="panel">
    <div className="panel-heading">
      <h3>Earthquake Intelligence</h3>
      <span>USGS DATA</span>
    </div>

    <IncidentMap
  key={`earthquake-map-${refreshKey}`}
  fixedType="Earthquake"
/>

    <IncidentTable
      key="earthquakes"
      fixedType="Earthquake"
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
      key="weather"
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
      key="wildfires"
      fixedType="Wildfire"
    />
  </section>


) : activePage === 'Historical Intelligence' ? (

  <>

    <HistoricalAnalytics />

    <section className="panel">

      <div className="panel-heading">
        <h3>Historical Incident Records</h3>
        <span>POSTGRESQL ARCHIVE</span>
      </div>

      <IncidentTable key="historical" />

    </section>

  </>


) : activePage === 'Priority Feed' ? (

  <section className="panel">
    <div className="panel-heading">
      <h3>Investigation Priority Feed</h3>
      <span>INCIDENT ANALYSIS</span>
    </div>

    <PriorityFeed />
  </section>

) : (

  <Assistant />

)}


        <footer className="main-footer">
          AEGIS — Educational intelligence prototype
        </footer>

      </main>

    </div>
  )
}

export default App

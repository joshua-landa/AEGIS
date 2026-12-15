import { useEffect, useState } from 'react'
import {
  Search,
  ChevronLeft,
  ChevronRight,
  RefreshCw
} from 'lucide-react'

const API_URL = 'http://127.0.0.1:8001'

interface Incident {
  incident_key: string
  type: string
  title: string
  location: string
  severity: string | null
  magnitude: number | null
  timestamp: string | null
  source: string
}

interface IncidentResponse {
  total: number
  returned: number
  incidents: Incident[]
}

interface Props {
  fixedType?: string
}

function IncidentTable({ fixedType }: Props) {

  const [data, setData] =
    useState<IncidentResponse | null>(null)

  const [incidentType, setIncidentType] = useState('')
  const [search, setSearch] = useState('')
  const [query, setQuery] = useState('')
  const [page, setPage] = useState(0)
  const [limit, setLimit] = useState(25)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [refresh, setRefresh] = useState(0)

  useEffect(() => {

    const controller = new AbortController()

    async function loadIncidents() {

      setLoading(true)
      setError('')

      const params = new URLSearchParams({
        limit: String(limit),
        offset: String(page * limit),
        search: query
      })

      const type = fixedType || incidentType

      if (type) {
        params.set('incident_type', type)
      }

      try {

        const response = await fetch(
          `${API_URL}/incidents?${params}`,
          { signal: controller.signal }
        )

        if (!response.ok) {
          throw new Error('Request failed')
        }

        const result = await response.json()

        if (!controller.signal.aborted) {
          setData(result)
        }

      } catch {

        if (!controller.signal.aborted) {
          setError('Unable to retrieve incident records.')
        }

      } finally {

        if (!controller.signal.aborted) {
          setLoading(false)
        }

      }
    }

    void loadIncidents()

    return () => controller.abort()

  }, [fixedType, incidentType, query, page, limit, refresh])

  const total = data?.total ?? 0
  const totalPages = Math.max(1, Math.ceil(total / limit))

  function getColor(type: string) {

    if (type === 'Earthquake') return '#22c55e'
    if (type === 'Weather') return '#60a5fa'
    return '#f97316'

  }

  return (

    <div className="incident-table-wrapper">

      <div className="table-toolbar">

        <form
          className="table-search"
          onSubmit={event => {
            event.preventDefault()
            setPage(0)
            setQuery(search.trim())
          }}
        >

          <Search size={16} />

          <input
            placeholder="Search location or incident..."
            value={search}
            onChange={event => setSearch(event.target.value)}
          />

          <button className="refresh-button" type="submit">
            Search
          </button>

        </form>

        {!fixedType && (

          <select
            value={incidentType}
            onChange={event => {
              setIncidentType(event.target.value)
              setPage(0)
            }}
          >
            <option value="">All incidents</option>
            <option value="Earthquake">Earthquakes</option>
            <option value="Weather">Weather alerts</option>
            <option value="Wildfire">Wildfires</option>
          </select>

        )}

        <select
          value={limit}
          aria-label="Records per page"
          onChange={event => {
            setLimit(Number(event.target.value))
            setPage(0)
          }}
        >
          <option value={10}>10 records</option>
          <option value={25}>25 records</option>
          <option value={50}>50 records</option>
          <option value={100}>100 records</option>
        </select>

        <button
          className="refresh-button"
          disabled={loading}
          aria-label="Refresh incidents"
          onClick={() => setRefresh(value => value + 1)}
        >
          <RefreshCw size={15} />
        </button>

      </div>

      {error && (
        <div className="error-message">{error}</div>
      )}

      {loading && (
        <p className="feed-status">Loading incidents...</p>
      )}

      {!loading && !error && (

        <div className="table-scroll">

          <table className="incident-table">

            <thead>
              <tr>
                <th>Type</th>
                <th>Incident</th>
                <th>Location</th>
                <th>Severity</th>
                <th>Magnitude</th>
                <th>Source</th>
                <th>Event time</th>
              </tr>
            </thead>

            <tbody>

              {data?.incidents.map(incident => (

                <tr key={incident.incident_key}>

                  <td>
                    <span
                      className="incident-type"
                      style={{
                        color: getColor(incident.type)
                      }}
                    >
                      {incident.type}
                    </span>
                  </td>

                  <td>{incident.title}</td>

                  <td>{incident.location}</td>

                  <td>{incident.severity || '—'}</td>

                  <td>{incident.magnitude ?? '—'}</td>

                  <td>{incident.source}</td>

                  <td>
                    {incident.timestamp
                      ? new Date(
                          incident.timestamp
                        ).toLocaleString()
                      : '—'}
                  </td>

                </tr>

              ))}

            </tbody>

          </table>

          {total === 0 && (
            <p className="feed-status">
              No matching incidents found.
            </p>
          )}

        </div>

      )}

      <div className="table-pagination">

        <span>
          {total.toLocaleString()} matching records
        </span>

        <div className="pagination-buttons">

          <button
            className="refresh-button"
            disabled={page === 0 || loading}
            aria-label="Previous page"
            onClick={() => setPage(value => value - 1)}
          >
            <ChevronLeft size={16} />
          </button>

          <span>
            Page {page + 1} of {totalPages}
          </span>

          <button
            className="refresh-button"
            disabled={page + 1 >= totalPages || loading}
            aria-label="Next page"
            onClick={() => setPage(value => value + 1)}
          >
            <ChevronRight size={16} />
          </button>

        </div>

      </div>

    </div>
  )
}

export default IncidentTable

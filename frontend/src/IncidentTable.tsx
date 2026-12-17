import { dataSource, isDemo } from './data'
import type { DateRange, IncidentPage, PriorityLevel } from './data/types'
import { useEffect, useState } from 'react'
import {
  Search,
  ChevronLeft,
  ChevronRight,
  RefreshCw,
  RotateCcw
} from 'lucide-react'



interface Props {
  fixedType?: string
  initialSearch?: string
}

const { dateFilter, priorityFilter } = dataSource.capabilities

function IncidentTable({ fixedType, initialSearch = '' }: Props) {

  const [data, setData] =
    useState<IncidentPage | null>(null)

  const [incidentType, setIncidentType] = useState('')
  const [search, setSearch] = useState(initialSearch)
  const [query, setQuery] = useState(initialSearch)
  const [dateRange, setDateRange] = useState<DateRange>('all')
  const [priorityLevel, setPriorityLevel] =
    useState<PriorityLevel | ''>('')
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

      try {

        const result = await dataSource.getIncidents(
          {
            incidentType: fixedType || incidentType,
            search: query,
            limit,
            offset: page * limit,
            dateRange,
            priorityLevel
          },
          controller.signal
        )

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

  }, [
    fixedType, incidentType, query, page, limit, refresh,
    dateRange, priorityLevel
  ])

  const filtered = Boolean(
    query || incidentType || dateRange !== 'all' || priorityLevel
  )

  function resetFilters() {
    setSearch('')
    setQuery('')
    setIncidentType('')
    setDateRange('all')
    setPriorityLevel('')
    setPage(0)
  }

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
            aria-label="Search incidents"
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
            aria-label="Incident type"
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

        {dateFilter && (

          <select
            value={dateRange}
            aria-label="Event date"
            title="Relative to the snapshot date"
            onChange={event => {
              setDateRange(event.target.value as DateRange)
              setPage(0)
            }}
          >
            <option value="all">All dates</option>
            <option value="24h">Past 24 hours of snapshot</option>
            <option value="7d">Past 7 days of snapshot</option>
            <option value="30d">Past 30 days of snapshot</option>
            <option value="365d">Past 12 months of snapshot</option>
          </select>

        )}

        {priorityFilter && (

          <select
            value={priorityLevel}
            aria-label="Severity (priority level)"
            onChange={event => {
              setPriorityLevel(event.target.value as PriorityLevel | '')
              setPage(0)
            }}
          >
            <option value="">All severity levels</option>
            <option value="Critical">Critical</option>
            <option value="High">High</option>
            <option value="Moderate">Moderate</option>
            <option value="Low">Low</option>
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

        {isDemo ? (

          <button
            className="refresh-button"
            disabled={!filtered}
            onClick={resetFilters}
          >
            <RotateCcw size={15} />
            Reset
          </button>

        ) : (

          <button
            className="refresh-button"
            disabled={loading}
            aria-label="Refresh incidents"
            onClick={() => setRefresh(value => value + 1)}
          >
            <RefreshCw size={15} />
          </button>

        )}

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
              {dateFilter && priorityLevel && fixedType === 'Wildfire'
                ? ' Fire events have no severity rating.'
                : ''}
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

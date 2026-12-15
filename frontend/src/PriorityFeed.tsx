
import { useEffect, useState } from 'react'
import {
  AlertTriangle,
  Activity,
  CloudLightning,
  RefreshCw
} from 'lucide-react'

const API_URL = 'http://127.0.0.1:8001'

interface Incident {
  incident_key: string
  type: string
  title: string
  location: string
  severity: string
  magnitude: number | null
  timestamp: string | null
  source: string
  priority_score: number
  priority_level: string
}

function PriorityFeed() {

  const [incidents, setIncidents] =
    useState<Incident[]>([])

  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [minimumScore, setMinimumScore] = useState(60)
  const [refresh, setRefresh] = useState(0)

  useEffect(() => {

    const controller = new AbortController()

    async function loadIncidents() {

      setLoading(true)
      setError('')

      try {

        const response = await fetch(
          `${API_URL}/incidents/priority?limit=20&minimum_score=${minimumScore}`,
          { signal: controller.signal }
        )

        if (!response.ok) {
          throw new Error('Request failed')
        }

        const data = await response.json()

        setIncidents(data.incidents)

      } catch {

        if (!controller.signal.aborted) {
          setError('Unable to retrieve priority incidents.')
        }

      } finally {

        if (!controller.signal.aborted) {
          setLoading(false)
        }

      }
    }

    void loadIncidents()

    return () => controller.abort()

  }, [minimumScore, refresh])

  function getColor(score: number) {

    if (score >= 80) return '#ef4444'
    if (score >= 60) return '#f97316'
    if (score >= 40) return '#eab308'

    return '#22c55e'
  }

  return (

    <div className="priority-feed">

      <div className="priority-toolbar">

        <select
          value={minimumScore}
          onChange={event =>
            setMinimumScore(Number(event.target.value))
          }
        >
          <option value={80}>Critical only</option>
          <option value={60}>High and critical</option>
          <option value={40}>Moderate and above</option>
          <option value={0}>All classified incidents</option>
        </select>

        <button
          className="refresh-button"
          disabled={loading}
          onClick={() => setRefresh(value => value + 1)}
          aria-label="Refresh priority incidents"
        >
          <RefreshCw size={14} />
        </button>

      </div>

      {loading && (
        <p className="feed-status">
          Loading priority incidents...
        </p>
      )}

      {error && (
        <div className="error-message">{error}</div>
      )}

      {!loading && !error && incidents.length === 0 && (
        <p className="feed-status">
          No matching priority incidents.
        </p>
      )}

      <div className="priority-list">

        {!loading && !error && incidents.map(incident => {

          const color = getColor(
            incident.priority_score
          )

          const Icon = incident.type === 'Earthquake'
            ? Activity
            : CloudLightning

          return (

            <details
              key={incident.incident_key}
              className="priority-card"
              style={{ borderLeftColor: color }}
            >

              <summary className="priority-summary">

                <Icon size={18} style={{ color }} />

                <div className="priority-info">

                  <strong>{incident.title}</strong>

                  <p>{incident.location}</p>

                  <span style={{ color }}>
                    {incident.priority_level}
                  </span>

                </div>

                <div
                  className="priority-score"
                  style={{ color }}
                >
                  {incident.priority_score}
                  <small>/100</small>
                </div>

              </summary>

              <div className="priority-details">

                <p>Source: {incident.source}</p>

                <p>Type: {incident.type}</p>

                <p>
                  Severity: {incident.severity || 'N/A'}
                </p>

                <p>
                  Magnitude: {incident.magnitude ?? 'N/A'}
                </p>

                <p>
                  Recorded event time: {
                    incident.timestamp
                      ? new Date(
                          incident.timestamp
                        ).toLocaleString()
                      : 'Unknown'
                  }
                </p>

                <div className="priority-track">
                  <div style={{
                    width: `${incident.priority_score}%`,
                    background: color
                  }} />
                </div>

                <p>
                  Scoring basis: {
                    incident.type === 'Earthquake'
                      ? 'Earthquake magnitude'
                      : 'Reported weather severity'
                  }
                </p>

              </div>

            </details>

          )

        })}

      </div>

      <div className="priority-disclaimer">
        <AlertTriangle size={14} />
        Experimental investigation scores.
        Not official emergency assessments.
        Includes historical records.
      </div>

    </div>

  )
}

export default PriorityFeed


import { useEffect, useState } from 'react'

import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  PieChart,
  Pie,
  Cell
} from 'recharts'

const API_URL = 'http://127.0.0.1:8001'

interface HistoryRecord {
  date: string
  type: string
  count: number
}

interface DailyRecord {
  date: string
  Earthquake: number
  Weather: number
  Wildfire: number
}

function HistoricalAnalytics() {

  const [history, setHistory] =
    useState<HistoryRecord[]>([])

  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {

    const controller = new AbortController()

    fetch(`${API_URL}/analytics/history`, {
      signal: controller.signal
    })
      .then(response => {

        if (!response.ok) {
          throw new Error('Request failed')
        }

        return response.json()

      })
      .then(data => {
        setHistory(data.history)
      })
      .catch(() => {

        if (!controller.signal.aborted) {
          setError('Unable to retrieve historical analytics.')
        }

      })
      .finally(() => {

        if (!controller.signal.aborted) {
          setLoading(false)
        }

      })

    return () => controller.abort()

  }, [])

  const daily: Record<string, DailyRecord> = {}

  history.forEach(record => {

    if (!daily[record.date]) {

      daily[record.date] = {
        date: record.date,
        Earthquake: 0,
        Weather: 0,
        Wildfire: 0
      }

    }

    if (
      record.type === 'Earthquake' ||
      record.type === 'Weather' ||
      record.type === 'Wildfire'
    ) {
      daily[record.date][record.type] += record.count
    }

  })

  const chartData = Object.values(daily).sort(
    (a, b) => a.date.localeCompare(b.date)
  )

  const distribution = [
    {
      name: 'Earthquakes',
      value: history
        .filter(r => r.type === 'Earthquake')
        .reduce((sum, r) => sum + r.count, 0),
      color: '#22c55e'
    },
    {
      name: 'Weather',
      value: history
        .filter(r => r.type === 'Weather')
        .reduce((sum, r) => sum + r.count, 0),
      color: '#60a5fa'
    },
    {
      name: 'Wildfires',
      value: history
        .filter(r => r.type === 'Wildfire')
        .reduce((sum, r) => sum + r.count, 0),
      color: '#f97316'
    }
  ]

  if (loading) {
    return <p className="feed-status">
      Loading historical analytics...
    </p>
  }

  if (error) {
    return <div className="error-message">
      {error}
    </div>
  }

  if (history.length === 0) {
    return <p className="feed-status">
      No historical records available.
    </p>
  }

  return (

    <div className="analytics-grid">

      <section className="panel">

        <div className="panel-heading">
          <h3>Historical Incident Trends</h3>
          <span>DAILY RECORD COLLECTION</span>
        </div>

        <ResponsiveContainer width="100%" height={320}>

          <AreaChart data={chartData}>

            <CartesianGrid
              stroke="#25303f"
              strokeDasharray="3 3"
            />

            <XAxis
              dataKey="date"
              stroke="#94a3b8"
              fontSize={11}
            />

            <YAxis
              stroke="#94a3b8"
              fontSize={11}
            />

            <Tooltip
              contentStyle={{
                background: '#192330',
                border: '1px solid #334155',
                color: '#e2e8f0'
              }}
            />

            <Legend />

            <Area
              type="monotone"
              dataKey="Earthquake"
              stroke="#22c55e"
              fill="#22c55e"
              fillOpacity={0.15}
            />

            <Area
              type="monotone"
              dataKey="Weather"
              stroke="#60a5fa"
              fill="#60a5fa"
              fillOpacity={0.15}
            />

            <Area
              type="monotone"
              dataKey="Wildfire"
              stroke="#f97316"
              fill="#f97316"
              fillOpacity={0.15}
            />

          </AreaChart>

        </ResponsiveContainer>

        <p className="map-status">
          Incidents grouped by the date AEGIS
          first recorded them, in UTC.
        </p>

      </section>

      <section className="panel">

        <div className="panel-heading">
          <h3>Incident Distribution</h3>
        </div>

        <ResponsiveContainer width="100%" height={260}>

          <PieChart>

            <Pie
              data={distribution}
              dataKey="value"
              nameKey="name"
              innerRadius={65}
              outerRadius={100}
              paddingAngle={3}
              stroke="none"
            >

              {distribution.map(item => (

                <Cell
                  key={item.name}
                  fill={item.color}
                />

              ))}

            </Pie>

            <Tooltip
              contentStyle={{
                background: '#192330',
                border: '1px solid #334155'
              }}
              itemStyle={{ color: '#e2e8f0' }}
            />

          </PieChart>

        </ResponsiveContainer>

        {distribution.map(item => (

          <div
            className="distribution-row"
            key={item.name}
          >

            <span style={{ color: item.color }}>
              {item.name}
            </span>

            <strong>
              {item.value.toLocaleString()}
            </strong>

          </div>

        ))}

      </section>

    </div>
  )
}

export default HistoricalAnalytics

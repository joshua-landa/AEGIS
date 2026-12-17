// Example reports for the public demo. Each one is calculated directly from
// the snapshot in the browser, with the same table layouts as the
// deterministic reports in assistant_reports.py. No language model runs.

import type { ExampleReport } from '../types'
import type { DemoDataset, DemoIncident } from './dataset'
import { priorityIncidents, regionalStatistics, statistics } from './queries'

function cell(value: unknown) {
  return String(value ?? 'N/A')
    .replace(/\|/g, '\\|')
    .replace(/[\r\n]+/g, ' ')
}

function day(timestamp: string | null) {
  return timestamp ? timestamp.slice(0, 10) : 'Unknown'
}

function snapshotDate(dataset: DemoDataset) {
  return dataset.snapshot.generated_at.slice(0, 10)
}

const FOOTER = (dataset: DemoDataset) => [
  '',
  `*Example report calculated from the historical snapshot of ${snapshotDate(dataset)}. ` +
  'Not live data and not an official emergency assessment.*'
]

function earthquakesByMagnitude(dataset: DemoDataset) {
  return dataset.incidents
    .filter(record => record.type === 'Earthquake' && record.magnitude !== null)
    .sort((a, b) =>
      (b.magnitude ?? 0) - (a.magnitude ?? 0) ||
      (b.timestamp ?? '').localeCompare(a.timestamp ?? '')
    )
}

export function strongestEarthquakeReport(dataset: DemoDataset): ExampleReport {

  const ranked = earthquakesByMagnitude(dataset)
  const top = ranked[0]?.magnitude ?? null
  const leaders = ranked.filter(record => record.magnitude === top)
  const regions = [...new Set(leaders.map(record => record.location))]

  const lines = [
    '## Strongest Recorded Earthquake',
    ''
  ]

  if (top === null) {
    lines.push('No earthquake magnitudes are available in this snapshot.')
  } else {

    lines.push(
      regions.length === 1
        ? `The strongest earthquake in the snapshot was **M${top}** near **${regions[0]}**.`
        : `The strongest magnitude in the snapshot, **M${top}**, was recorded in ` +
          `${regions.length} locations: ${regions.map(region => `**${region}**`).join('; ')}.`,
      '',
      '### Five Strongest Earthquakes',
      '',
      '| Location | Magnitude | Event date (UTC) |',
      '|---|---:|---|'
    )

    for (const record of ranked.slice(0, 5)) {
      lines.push(`| ${cell(record.location)} | ${cell(record.magnitude)} | ${day(record.timestamp)} |`)
    }

    lines.push(
      '',
      `**Scope:** ${ranked.length.toLocaleString('en-US')} USGS earthquake records ` +
      'in the snapshot. USGS can publish one event from more than one network, ' +
      'so near-identical rows may appear.'
    )
  }

  return {
    id: 'strongest-earthquake',
    question: 'Which region recorded the strongest earthquake?',
    answer: [...lines, ...FOOTER(dataset)].join('\n'),
    basis: ['Earthquake records sorted by magnitude']
  }
}

export function regionalComparisonReport(
  dataset: DemoDataset,
  regionA = 'Alaska',
  regionB = 'California'
): ExampleReport {

  const regions = [regionA, regionB].map(region => {

    const stats = regionalStatistics(dataset, region)
    const quakes = stats.records.filter(record =>
      record.type === 'Earthquake' && record.magnitude !== null
    )

    const magnitudes = quakes.map(record => record.magnitude ?? 0)

    return {
      ...stats,
      strongest: magnitudes.length ? Math.max(...magnitudes) : null,
      average: magnitudes.length
        ? magnitudes.reduce((sum, value) => sum + value, 0) / magnitudes.length
        : null,
      m4: magnitudes.filter(value => value >= 4).length
    }
  })

  const lines = [
    '## Regional Intelligence Comparison',
    '',
    '| Region | Earthquakes | Weather | Fires | Total |',
    '|---|---:|---:|---:|---:|'
  ]

  for (const region of regions) {
    lines.push(
      `| ${cell(region.location)} | ${region.earthquakes.toLocaleString('en-US')} ` +
      `| ${region.weather.toLocaleString('en-US')} | ${region.wildfires.toLocaleString('en-US')} ` +
      `| ${region.total.toLocaleString('en-US')} |`
    )
  }

  lines.push(
    '',
    '### Earthquake Activity',
    '',
    '| Region | Strongest | Average magnitude | M4.0 and above |',
    '|---|---:|---:|---:|'
  )

  for (const region of regions) {
    lines.push(
      `| ${cell(region.location)} | ${region.strongest ?? 'N/A'} ` +
      `| ${region.average === null ? 'N/A' : region.average.toFixed(2)} | ${region.m4} |`
    )
  }

  const [first, second] = regions
  const busier = first.earthquakes === second.earthquakes
    ? null
    : first.earthquakes > second.earthquakes ? first : second

  lines.push(
    '',
    busier
      ? `${busier.location} recorded more earthquakes in this snapshot ` +
        `(${busier.earthquakes.toLocaleString('en-US')}).`
      : 'Both regions recorded the same number of earthquakes in this snapshot.',
    '',
    '**Scope:** All matching snapshot records. Regions match the state name ' +
    'or its postal abbreviation, as in the full application. Weather alerts ' +
    'match only when their NWS area description names the state, so some ' +
    'alerts (for example, Alaska borough zones) are not counted.'
  )

  return {
    id: 'regional-comparison',
    question: `Compare earthquake activity in ${regionA} and ${regionB}.`,
    answer: [...lines, ...FOOTER(dataset)].join('\n'),
    basis: [`Regional statistics: ${regionA}`, `Regional statistics: ${regionB}`]
  }
}

function fireRegion(record: DemoIncident) {

  const title = record.title
  const country = /^Wildfires? in ([A-Za-z .'-]+?)(?: \d+)?$/.exec(title)

  if (country) return country[1]

  const parts = title.split(', ')
  return parts.length > 1 ? parts[parts.length - 1] : 'Unspecified'
}

export function wildfireSummaryReport(dataset: DemoDataset): ExampleReport {

  const fires = dataset.incidents.filter(record => record.type === 'Wildfire')
  const prescribed = fires.filter(record => /prescribed/i.test(record.title)).length

  const byYear = new Map<string, number>()
  const byRegion = new Map<string, number>()

  for (const record of fires) {
    const year = record.timestamp?.slice(0, 4) ?? 'Unknown'
    byYear.set(year, (byYear.get(year) ?? 0) + 1)
    const region = fireRegion(record)
    byRegion.set(region, (byRegion.get(region) ?? 0) + 1)
  }

  const largest = fires
    .filter(record => record.magnitude !== null && record.magnitude_unit === 'acres')
    .sort((a, b) => (b.magnitude ?? 0) - (a.magnitude ?? 0))
    .slice(0, 5)

  const lines = [
    '## Fire Event Summary',
    '',
    `**${fires.length.toLocaleString('en-US')} NASA EONET fire events** in the snapshot, ` +
    `including ${prescribed.toLocaleString('en-US')} prescribed burns.`,
    '',
    '### Events by Year of Last Observation',
    '',
    '| Year | Events |',
    '|---|---:|'
  ]

  for (const [year, count] of [...byYear].sort((a, b) => a[0].localeCompare(b[0]))) {
    lines.push(`| ${year} | ${count.toLocaleString('en-US')} |`)
  }

  lines.push('', '### Most Frequent Regions', '', '| Region | Events |', '|---|---:|')

  for (const [region, count] of [...byRegion].sort((a, b) => b[1] - a[1]).slice(0, 5)) {
    lines.push(`| ${cell(region)} | ${count.toLocaleString('en-US')} |`)
  }

  if (largest.length) {

    lines.push('', '### Largest Reported Areas', '', '| Event | Area (acres) |', '|---|---:|')

    for (const record of largest) {
      lines.push(`| ${cell(record.title)} | ${(record.magnitude ?? 0).toLocaleString('en-US')} |`)
    }
  }

  lines.push(
    '',
    '**Note:** EONET lists events that were open when AEGIS collected them. ' +
    'Fire events have no severity rating, so the priority model does not score them.'
  )

  return {
    id: 'wildfire-summary',
    question: 'Summarize available wildfire events.',
    answer: [...lines, ...FOOTER(dataset)].join('\n'),
    basis: ['Fire events grouped by year and region']
  }
}

export function priorityReport(dataset: DemoDataset): ExampleReport {

  const top = priorityIncidents(dataset, 8, 0)
  const critical = priorityIncidents(dataset, 10_000, 80).length
  const high = priorityIncidents(dataset, 10_000, 60).length - critical

  const lines = [
    '## Highest-Priority Incidents',
    '',
    `The snapshot contains **${critical} Critical** and **${high} High** priority records.`,
    '',
    '| Incident | Location | Basis | Score |',
    '|---|---|---|---:|'
  ]

  for (const record of top) {
    const basis = record.type === 'Earthquake'
      ? `Magnitude ${record.magnitude}`
      : `NWS severity: ${record.severity}`
    lines.push(
      `| ${cell(record.title)} | ${cell(record.location)} | ${basis} | ${record.priority_score} |`
    )
  }

  lines.push(
    '',
    '### How Scores Are Calculated',
    '',
    '- **Earthquakes** are scored by magnitude: M7+ = 100, M6+ = 85, M5+ = 65, M4+ = 45, M3+ = 25, otherwise 10.',
    '- **Weather alerts** are scored by NWS severity: Extreme = 100, Severe = 75, Moderate = 50, Minor = 20.',
    '- **Levels:** 80+ Critical, 60+ High, 40+ Moderate, otherwise Low. Ties are ordered by most recent event.',
    '',
    'These are experimental investigation scores, not official emergency assessments.'
  )

  return {
    id: 'priority',
    question: 'Explain the highest-priority incidents.',
    answer: [...lines, ...FOOTER(dataset)].join('\n'),
    basis: ['Priority scores from priority.py, stored at export']
  }
}

export function globalBriefingReport(dataset: DemoDataset): ExampleReport {

  const stats = statistics(dataset)
  const strongest = earthquakesByMagnitude(dataset).slice(0, 5)
  const severe = dataset.incidents
    .filter(record =>
      record.type === 'Weather' &&
      ['extreme', 'severe'].includes((record.severity ?? '').toLowerCase())
    )
    .sort((a, b) =>
      Number(a.severity?.toLowerCase() !== 'extreme') - Number(b.severity?.toLowerCase() !== 'extreme') ||
      (b.timestamp ?? '').localeCompare(a.timestamp ?? '')
    )
    .slice(0, 5)

  const lines = [
    '## Global Intelligence Briefing',
    '',
    `**Total snapshot incidents: ${stats.total.toLocaleString('en-US')}**`,
    '',
    `- Earthquakes: ${stats.earthquakes.toLocaleString('en-US')}`,
    `- Weather alerts: ${stats.weather.toLocaleString('en-US')}`,
    `- Fire records: ${stats.wildfires.toLocaleString('en-US')}`,
    '',
    '### Strongest Stored Earthquakes',
    '',
    '| Location | Magnitude |',
    '|---|---:|'
  ]

  for (const record of strongest) {
    lines.push(`| ${cell(record.location)} | ${cell(record.magnitude)} |`)
  }

  lines.push(
    '',
    '### Selected Severe Weather Records',
    '',
    '| Incident | Location | Severity |',
    '|---|---|---|'
  )

  for (const record of severe) {
    lines.push(`| ${cell(record.title)} | ${cell(record.location)} | ${cell(record.severity)} |`)
  }

  lines.push('', '**Sources:** USGS, NWS and NASA EONET.')

  return {
    id: 'global-briefing',
    question: 'Give me a global intelligence briefing.',
    answer: [...lines, ...FOOTER(dataset)].join('\n'),
    basis: ['Incident statistics', 'Strongest earthquakes', 'Severe weather alerts']
  }
}

export function exampleReports(dataset: DemoDataset): ExampleReport[] {
  return [
    strongestEarthquakeReport(dataset),
    regionalComparisonReport(dataset),
    wildfireSummaryReport(dataset),
    priorityReport(dataset),
    globalBriefingReport(dataset)
  ]
}

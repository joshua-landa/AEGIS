// Chooses the data source at build time.
//
//   npm run build        -> live API (FastAPI + PostgreSQL behind /api)
//   npm run build:demo   -> static historical snapshot, no backend
//
// VITE_DEMO_MODE is replaced with a literal during the build, so the
// unused source is removed from the bundle.

import { apiSource } from './apiSource'
import { demoSource } from './demo/demoSource'
import type { DataSource } from './types'

export const isDemo = import.meta.env.VITE_DEMO_MODE === 'true'

export const dataSource: DataSource = isDemo ? demoSource : apiSource

export const PROJECT_LINKS = {
  caseStudy: 'https://joshlanda.com/projects/aegis',
  repository: 'https://github.com/joshua-landa/AEGIS'
}

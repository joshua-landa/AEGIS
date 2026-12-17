# AEGIS — Emergency Response Intelligence System

[![Continuous Integration](https://github.com/joshua-landa/AEGIS/actions/workflows/ci.yml/badge.svg)](https://github.com/joshua-landa/AEGIS/actions/workflows/ci.yml)

AEGIS is a full-stack emergency intelligence platform that integrates public earthquake, weather alert, and fire-event data into a unified operational dashboard. It combines automated data ingestion, geospatial visualization, historical analytics, experimental incident prioritization, and a locally hosted, database-grounded AI assistant.

The project explores how fragmented public data can be transformed into actionable situational awareness through an integrated software system. It is an educational portfolio project, not an official emergency response or warning service.

**[Launch Interactive Demo](https://demo.joshlanda.com)** · [Case Study](https://joshlanda.com/projects/aegis) · [Full deployment (restricted access)](#full-deployment-restricted-access)

## Interactive demo

[demo.joshlanda.com](https://demo.joshlanda.com) runs the same React dashboard in the browser against a fixed historical snapshot. It needs no account, installation, backend or database, and stays available when the self-hosted deployment is offline.

![AEGIS interactive demo overview](docs/screenshots/demo-overview.png)

| Earthquake search, filters and region shortcuts | Example report calculated from the snapshot |
| --- | --- |
| ![Alaska earthquakes in the demo](docs/screenshots/demo-earthquakes.png) | ![Example report in the demo](docs/screenshots/demo-assistant.png) |

What you can do in the demo:

- Explore the map with clustering, zoom, weather zones, incident details and "Jump to region" shortcuts.
- Search by location or title, and filter by type, event date and priority level. Date ranges count back from the snapshot date, not today's date.
- Review the priority feed and the historical analytics charts.
- Open five example reports (strongest earthquakes, Alaska vs. California, wildfire summary, priority explanation, global briefing). They are calculated in your browser from the snapshot and labeled as examples; the demo does not run a language model or accept free-form questions.
- Follow an optional three-step walkthrough, or reset the view at any time.

### Demo vs. full deployment

| | Interactive demo | Full deployment |
| --- | --- | --- |
| Access | Public, no sign-in | Restricted (Cloudflare Access email authentication) |
| Data | Historical snapshot, December 17, 2026 | Stored records, updated every five minutes |
| Backend | None; static files on Vercel | FastAPI, PostgreSQL, ingestion worker (Docker Compose) |
| AI assistant | Five labeled example reports, computed in the browser | Qwen 2.5 7B through Ollama with five database tools |
| Availability | Independent of the host computer | Depends on the host workstation being online |

### Snapshot

| | |
| --- | --- |
| Snapshot taken | December 17, 2026 (21:39 UTC) |
| Records first seen between | December 14 and December 17, 2026 |
| Records in the demo | 2,868 of 12,822 stored at export time |
| Earthquakes | all 1,068 stored records |
| Weather alerts | 800 of 4,548, stratified by severity; NWS test messages excluded |
| Fire events | 1,000 of 7,206, stratified by event year |
| Dataset file | 2.4 MB (about 320 KB compressed in transfer) |

Only explicitly allowlisted public fields are exported: incident type, title, location, severity, magnitude, timestamps, source, geometry and simplified weather-zone outlines. Priority scores are precomputed with the same rules as the API. Sources: [USGS](https://earthquake.usgs.gov/earthquakes/feed/) and the [National Weather Service](https://www.weather.gov/documentation/services-web-api) (U.S. Government public domain) and [NASA EONET](https://eonet.gsfc.nasa.gov/) (NASA open data). Basemap: [OpenFreeMap](https://openfreemap.org/), © OpenMapTiles, data © OpenStreetMap contributors; if the tiles are unavailable, the map falls back to a plain background.

The demo shows historical records only. It is not live, current or official emergency information.

## Full deployment (restricted access)

**Self-hosted deployment:** [aegis.joshlanda.com](https://aegis.joshlanda.com) (restricted access)

The full system is deployed through Cloudflare Tunnel using a
self-hosted Docker infrastructure.

### Deployment and Security

- Custom domain with HTTPS encryption.
- Cloudflare Zero Trust email authentication.
- Nginx reverse proxy with an explicit API endpoint allowlist.
- Trusted internal proxy configuration.
- Global and backend API rate limiting.
- Single-request AI concurrency protection.
- Restricted read-only AI database access.
- User-friendly HTTP error handling.
- External mobile connectivity verified.

### Access and Availability

The self-hosted deployment requires authorized email
authentication. Access can be arranged upon request; the
[interactive demo](https://demo.joshlanda.com) is open to everyone.

Availability depends on the host workstation being online.
Visitors currently share a backend rate-limit allowance.

AEGIS is an educational intelligence prototype, not an
official emergency response or warning service.


## Engineering highlights

| Metric | Verified development snapshot |
| --- | ---: |
| Stored incident records | 12,822 |
| Backend tests passed | 356 |
| Backend Python statement coverage | 83.01% |
| Frontend tests passed (data layer, demo dataset) | 31 |
| Containerized services | 4 |
| Public data providers | 3 |
| Approved AI database tools | 5 |
| Successful baseline sequential benchmark requests | 80/80 |
| Geographic transfer size reduction (baseline to warm GZIP) | 95.9% |
| Mean warm compressed map response | 239.19 ms |
| Known package vulnerabilities reported by `pip-audit` and `npm audit` | 0 at time of scan |

Snapshot: December 17, 2026 (Pacific time). Tests, coverage and dependency scans were run against a disposable PostgreSQL 17 database seeded the same way as CI, and the GitHub Actions workflow passed on the same commit. The benchmark figures are from the December 15, 2026 runs described under [Performance benchmark](#performance-benchmark). Counts and scan results change over time.

## Dashboard preview (full deployment)

![Global operations dashboard](docs/screenshots/overview.png)

| Interactive map | Regional intelligence comparison |
| --- | --- |
| ![Map with incident details](docs/screenshots/map.png) | ![Database-backed regional comparison](docs/screenshots/assistant.png) |
| Historical intelligence | Investigation priority feed |
| ![Historical record discovery and distribution](docs/screenshots/stats.png) | ![Experimental priority scores](docs/screenshots/priority.png) |

### Incident search and pagination

![Regional incident search](docs/screenshots/search.png)

Screenshots were captured at different points during ongoing ingestion; their record totals can differ.

## Capabilities

- **Operational dashboard:** browse stored incidents by type and location using paginated API queries.
- **Geospatial visualization:** display earthquake and fire points, weather boundaries, cached NWS zone geometries and clustered map markers, enlarged individual markers and invisible selection hitboxes.
- **Automated ETL:** retrieve public feeds, normalize records, and upsert them into PostgreSQL on a five-minute collection schedule; synchronize weather zones on a separate 15-minute schedule.
- **Historical analytics:** visualize incident discovery history using stored `first_seen` timestamps.
- **Experimental prioritization:** rank earthquake and weather records using explicit magnitude and severity rules. Fire records remain unclassified.
- **AI intelligence assistant:** ask natural-language questions about stored data using Qwen 2.5 7B through Ollama and five approved database tools; recognized global briefings and regional comparisons use deterministic Python reports.
- **Operational monitoring:** report database connectivity, reader-account connectivity, model availability and recent incident synchronization.

## System architecture

```mermaid
flowchart TD
    USGS[USGS earthquake feed] --> ETL
    NWS[NWS weather alerts and zones] --> ETL
    NASA[NASA EONET fire events] --> ETL
    ETL[Python ingestion service] -->|Normalize and upsert| DB[(PostgreSQL 17)]
    ETL -->|Cache weather boundaries| DB
    UI[React / TypeScript dashboard] <-->|REST / JSON| API[FastAPI]
    API -->|Incident queries| DB
    API --> MAP[GeoJSON filtering and simplification]
    MAP --> DB
    MAP --> CACHE[Serialized TTL cache and GZIP]
    CACHE --> UI
    API --> AI[Assistant orchestration]
    AI --> REPORT[Deterministic reports]
    REPORT --> TOOLS
    AI <-->|Tool calling| LLM[Ollama / Qwen 2.5 7B]
    AI --> TOOLS[Five approved database tools]
    TOOLS -->|Restricted SELECT role| DB
    UI --- NGINX[Nginx static frontend]
```

Docker Compose runs PostgreSQL, FastAPI, the ingestion worker and the Nginx-hosted frontend. Ollama runs separately on the host in the current local deployment.

### Public demo build

The frontend reads all data through one data-source interface (`frontend/src/data`). The standard build uses the API source, which calls the FastAPI endpoints through `/api` exactly as before. The demo build (`npm run build:demo`, which sets `VITE_DEMO_MODE=true`) uses a snapshot source that answers the same queries in the browser from a bundled JSON file. The choice is made at build time, so each bundle contains only the code it uses: the production bundle has no snapshot or demo-only interface, and the demo bundle contains no API client.

```mermaid
flowchart LR
    DB[(PostgreSQL)] -->|read-only export, allowlisted fields| EXPORT[scripts/export_demo_dataset.py]
    EXPORT --> JSON[Snapshot JSON]
    subgraph Demo build on Vercel
      JSON --> SNAP[Snapshot data source]
      SNAP --> UI[Same React components]
    end
    subgraph Full deployment
      UI2[Same React components] --> APISRC[API data source] -->|/api| API[FastAPI] --> DB
    end
```

The demo's queries are written to mirror the backend's behavior: the same state-name search rules, priority thresholds, history grouping and map geometry precedence. Frontend unit tests cover these rules; the two implementations are maintained separately. Vercel serves the demo as static files with a restrictive Content Security Policy that allows only the site itself and the map tile server.

## Data sources

| Provider | Data | Collection approach |
| --- | --- | --- |
| [USGS](https://earthquake.usgs.gov/earthquakes/feed/) | Earthquake location, magnitude and timestamp | Daily-window GeoJSON feed |
| [National Weather Service](https://api.weather.gov/) | Weather alerts, severity and affected zones | Active alerts and cached zone boundaries |
| [NASA EONET](https://eonet.gsfc.nasa.gov/) | Fire events and geographic observations | Open wildfire-category events, latest observation per event |

Source identifiers are namespaced into incident keys to prevent duplicate records across repeated collection cycles. PostgreSQL preserves the original `first_seen` timestamp and updates `last_seen` on synchronization. Stored records accumulate over time; they are not a definitive list of currently active incidents. EONET fire-category records can include prescribed fires.

## Technology stack

| Layer | Technologies |
| --- | --- |
| Frontend | React, TypeScript, Vite, MapLibre GL, Nginx |
| Backend | Python, FastAPI, SQLAlchemy, pandas, Requests, Shapely |
| Storage | PostgreSQL 17, JSONB, database indexes |
| AI | Ollama, Qwen 2.5 7B, controlled Python tool calling |
| Infrastructure | Docker, Docker Compose, GitHub Actions |
| Testing | Pytest, pytest-cov, pip-audit, npm audit |

## Getting started (local deployment)

Prerequisites: Git, Docker Desktop or Docker Engine with Compose, and Ollama running on the host. The default Compose setup targets Docker Desktop's `host.docker.internal` host address; native Linux installations may need an explicit host-gateway mapping or an adjusted Ollama URL.

```bash
git clone https://github.com/joshua-landa/AEGIS.git
cd AEGIS
ollama pull qwen2.5:7b
```

Create a `.env` file in the repository root with the following variables. Replace both password placeholders with distinct, strong local passwords. Never commit this file.

```dotenv
DB_USER=aegis
DB_PASSWORD=replace_with_local_password
DB_HOST=127.0.0.1
DB_PORT=5433
DB_NAME=aegis_db
DB_READER_USER=aegis_reader
DB_READER_PASSWORD=replace_with_different_password
```

Ensure Ollama is running and reachable from the API container, then start the services:

```bash
docker compose up -d --build
docker compose ps
```

The API startup command initializes tables and provisions the restricted AI reader role. The ingestion worker populates the database automatically. Initial collection and geographic boundary caching may take time.

| Interface | Local URL |
| --- | --- |
| Dashboard | http://127.0.0.1:5173 |
| API documentation | http://127.0.0.1:8001/docs |
| Database connectivity | http://127.0.0.1:8001/health |
| System monitoring | http://127.0.0.1:8001/health/system |

Stop services with `docker compose down`. Do not add `-v` unless you intend to delete the stored database volume.

### Run the interactive demo locally

The demo needs only Node.js; no Docker, database or model.

```bash
cd frontend
npm ci
npm run dev:demo          # development server
npm run build:demo        # static build in frontend/dist
npm run check:bundle      # scan the build for credentials and backend addresses
```

### Refresh the demo snapshot

With the full deployment's database running and `.env` configured:

```bash
python scripts/export_demo_dataset.py
cd frontend && npm test && npm run build:demo && npm run check:bundle
```

The script reads inside a read-only transaction, exports only allowlisted public fields, and writes `frontend/src/data/demo/snapshot/aegis-demo-dataset.json`. Sampling is deterministic for a given database state (`--seed`, `--weather` and `--wildfires` adjust it). Review the diff, commit the new file and push; Vercel rebuilds the demo from `main`. The snapshot date shown in the demo comes from the file.

## REST API

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/health` | Database connectivity |
| GET | `/health/system` | System health and data freshness |
| GET | `/statistics` | Stored counts by incident type |
| GET | `/incidents` | Search, filter and paginate incident records |
| GET | `/incidents/map` | GeoJSON incident features; optional `incident_type` filter |
| GET | `/incidents/priority` | Experimental priority feed |
| GET | `/analytics/history` | Historical record discovery counts |
| POST | `/assistant` | Database-grounded natural-language analysis |

## Hybrid AI reporting

The initial LLM-only reporting approach sometimes mixed global and regional results, inferred unsupported time periods or generalized from small samples. AEGIS now routes recognized global briefing and regional comparison requests to Python-generated Markdown using fresh results from the restricted database tools. Recognized unsupported date-range requests return an explicit limitation rather than a fabricated count. Other questions retain the Ollama tool-calling workflow.

The five approved tools provide global counts, incident search, strongest stored earthquakes, regional counts and severe weather examples. Internal incident identifiers are excluded from the model-facing incident lists, and search results distinguish total matches from returned examples. Deterministic reporting reduces opportunities for model-generated numerical errors on supported routes; it does not validate the underlying geographic matching or eliminate errors in open-ended answers.

## Security and reliability

- Parameterized SQL, bounded request inputs and restricted browser CORS origins.
- Per-client in-memory sliding-window rate limiting and HTTP security headers.
- A separate PostgreSQL reader role for AI database tools, with tested denial of incident writes.
- An approved tool whitelist, bounded tool execution rounds and a fallback when no successful tool execution occurs.
- Bounded HTTP retries with exponential backoff, independent source failure handling and structured JSON application logs.
- Automated package vulnerability scanning and CI regression checks.

These controls provide defense in depth for a local portfolio application; they are not a complete security audit. The API process retains its regular database connection, rate limits are per process, and CORS is not authentication.

## Tests and continuous integration

The suite covers normalization, data loaders, storage and deduplication, priority scoring, REST endpoints, AI orchestration, reader-role permissions, rate limiting, input validation, retries, logging, health monitoring, geometry simplification, cache behavior, compression and deterministic report construction. AI inference and external requests are mocked in the relevant tests; selected integration tests use PostgreSQL.

With a populated local database and reader role configured, install the development dependencies in a Python virtual environment:

```bash
python -m pip install -r requirements.txt -r requirements-dev.txt
python -m pytest tests/ --cov=. --cov-report=term-missing --cov-fail-under=80
```

GitHub Actions provisions a disposable PostgreSQL instance with synthetic records, runs tests and enforces at least 80% coverage, audits dependencies and compiles the React frontend.

Frontend checks (`cd frontend`):

```bash
npm run lint
npm run typecheck
npm test                  # Vitest: demo queries, data sources, snapshot contents
npm run build && npm run build:demo && npm run check:bundle
```

The frontend tests check that the demo answers every view from the snapshot without contacting the backend, that the standard build still calls the API, that relative date filters stay anchored to the snapshot date, that the snapshot contains only allowlisted fields, and that the example reports match the data. CI runs them on every push, along with both builds and the bundle scan.

## Performance benchmark

The original local benchmark (`python benchmark.py`, December 15, 2026) used 10 sequential requests per endpoint; all 80 succeeded. Seven non-map endpoints averaged below 25 ms in that baseline run. The geographic endpoint was the major bottleneck.

| Endpoint | Baseline mean latency | Baseline median latency |
| --- | ---: | ---: |
| Health | 7.90 ms | 3.15 ms |
| Global statistics | 15.28 ms | 14.98 ms |
| Incident records | 16.98 ms | 12.02 ms |
| California search | 23.77 ms | 24.59 ms |
| Earthquake filter | 15.68 ms | 15.43 ms |
| Historical analytics | 13.61 ms | 10.48 ms |
| Priority feed | 23.35 ms | 21.93 ms |
| Geographic data | 9,745.01 ms | 9,719.30 ms |

### Geographic optimization

| Stage | Response body size | Mean latency or single measurement |
| --- | ---: | ---: |
| Original baseline (uncompressed) | 98.44 MiB | 9,745.01 ms (10 requests) |
| Geometry simplification | 14.92 MiB | 3,716.63 ms (10 requests) |
| Final uncompressed cache miss | 15.641 MiB | 2,965.41 ms (1 request) |
| Final uncompressed cache hits | 15.641 MiB | 59.44 ms (4 requests) |
| Final GZIP cache hits | 4.017 MiB | 239.19 ms (5 requests) |

The original-to-final transfer size decreased by approximately **95.9%**. In the final benchmark, GZIP reduced the uncompressed body size by approximately **74.3%**. All 10 final map requests succeeded. The warm compressed path met the development targets of under 5 MiB and under one second; the cold path did not meet the latency target.

Implementation: topology-preserving Shapely simplification (0.005 degrees), server-side incident-type filtering, a process-local serialized response cache with a 120-second TTL, and GZIP middleware at compression level 5. Original geometries remain in PostgreSQL. Cached responses can lag database updates until expiration, and concurrent misses can duplicate work.

Reproduce the measurements with the API running:

```bash
python benchmark.py
python benchmark_map.py
```

The latter measures raw response body bytes with identity and GZIP encodings. Measurements were taken on a local development machine with sequential requests against a growing dataset. The baseline and final runs are not controlled same-dataset comparisons, and the timings do not include browser rendering or public network latency. No concurrent throughput or production performance guarantee is implied.

## Repository layout

```text
AEGIS/
├── api.py                     # FastAPI routes
├── assistant.py               # LLM orchestration
├── assistant_reports.py       # Deterministic reports
├── assistant_tools.py         # Approved database tools
├── database.py                # Database connections and schema
├── database_permissions.py    # Reader-role provisioning
├── database_indexes.py        # Index creation
├── ingestion_service.py       # Scheduled collection
├── incidents.py               # Source normalization
├── incident_storage.py        # PostgreSQL upserts
├── zone_cache.py              # Weather zone caching
├── geometry_utils.py          # Display geometry simplification
├── map_cache.py               # Serialized response cache
├── benchmark_map.py           # Map transfer benchmark
├── http_client.py             # Retry logic
├── priority.py                # Experimental scoring
├── system_health.py           # Monitoring
├── frontend/                  # React application and Nginx
│   ├── src/data/              # API and snapshot data sources
│   ├── tests/                 # Vitest frontend tests
│   └── vercel.json            # Public demo hosting
├── scripts/export_demo_dataset.py  # Demo snapshot export
├── docs/screenshots/           # Dashboard captures
├── tests/                     # Unit and integration tests
├── .github/workflows/ci.yml    # Continuous integration
└── docker-compose.yml         # Local service orchestration
```

Legacy Streamlit dashboards are retained in the repository from earlier development.

## Limitations and future work

- Improve cold map response latency with spatial filtering, vector tiles or precomputed display geometries; consider ingestion-driven cache invalidation.
- Improve active-versus-historical incident lifecycle tracking; data freshness is not proof that every upstream record is current.
- Evaluate factual accuracy of open-ended AI answers independently of tool-execution tests. Pattern-based routing does not support every phrasing or date range; regional counts use textual location matching rather than spatial containment. The UI currently labels deterministic reports with the configured Qwen model name.
- Add production authentication, HTTPS, shared rate limiting, deployment-specific configuration and stronger process isolation before exposing the system publicly.
- Add browser-level tests and concurrent load testing.
- The interactive demo is a fixed snapshot: it does not update, and its example reports cover five predefined questions. Its history chart covers only the days the snapshot's records were first stored, and some weather alert onsets fall after the snapshot date. Demo query logic duplicates backend rules in TypeScript and must be kept in step with them.

AEGIS is intended for educational analysis and demonstration only. For safety-critical decisions, consult official emergency authorities and original data providers.

## Development note

AI-assisted development tools were used while building this project.

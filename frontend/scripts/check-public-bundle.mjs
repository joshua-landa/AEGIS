// Scans a built public demo (default: dist/) for credentials and for
// references to private AEGIS infrastructure. Exits 1 on any finding.
//
//   npm run build:demo && npm run check:bundle

import { readdirSync, readFileSync, statSync } from 'node:fs'
import { join, relative } from 'node:path'

const root = process.argv[2] ?? 'dist'

const FORBIDDEN = [
  ['database password variable', /DB_(?:READER_)?PASSWORD/],
  ['database connection string', /postgres(?:ql)?(?:\+psycopg2)?:\/\/[^\s"'`]*@/i],
  ['private key', /-----BEGIN [A-Z ]*PRIVATE KEY-----/],
  ['GitHub token', /\bgh[pousr]_[A-Za-z0-9]{30,}\b/],
  ['Cloudflare tunnel token', /\bTUNNEL_TOKEN\b|cloudflared/i],
  ['AWS access key', /\bAKIA[0-9A-Z]{16}\b/],
  ['generic secret assignment', /\b(?:api[_-]?key|secret|password)\s*[:=]\s*["'`][^"'`]{8,}["'`]/i],
  ['restricted deployment URL', /aegis\.joshlanda\.com/i],
  ['private backend endpoint', /\/api\/(?:health|statistics|incidents|analytics|assistant)\b/],
  ['live API client', /location\.origin\}\/api/],
  ['local backend or model port', /(?:localhost|127\.0\.0\.1):(?:5173|5433|8001|11434)\b/],
  ['Ollama endpoint', /\/api\/(?:chat|generate)\b|OLLAMA_URL/]
]

function files(directory) {
  return readdirSync(directory).flatMap(name => {
    const path = join(directory, name)
    return statSync(path).isDirectory() ? files(path) : [path]
  })
}

let findings = 0
let scanned = 0

for (const path of files(root)) {

  if (!/\.(?:js|mjs|css|html|json|txt|map|svg)$/.test(path)) continue

  const text = readFileSync(path, 'utf8')
  scanned += 1

  for (const [label, pattern] of FORBIDDEN) {
    const match = pattern.exec(text)
    if (match) {
      findings += 1
      const start = Math.max(0, match.index - 40)
      console.error(
        `${relative(root, path)}: ${label}: …${text.slice(start, match.index + match[0].length + 40)}…`
      )
    }
  }
}

if (findings) {
  console.error(`\n${findings} finding(s) in ${scanned} files.`)
  process.exit(1)
}

console.log(`No credentials or private endpoints found in ${scanned} files under ${root}/.`)

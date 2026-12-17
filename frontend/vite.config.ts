import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'
import type { Plugin } from 'vite'

// The demo snapshot is imported with ?url by the demo data source. Vite
// emits such assets even when the importing module is tree-shaken, so
// non-demo builds drop the file explicitly. Their JavaScript never
// references it.
function excludeDemoSnapshot(): Plugin {
  return {
    name: 'aegis-exclude-demo-snapshot',
    apply: 'build',
    generateBundle(_options, bundle) {
      for (const fileName of Object.keys(bundle)) {
        if (fileName.includes('aegis-demo-dataset')) {
          delete bundle[fileName]
        }
      }
    }
  }
}

// https://vite.dev/config/
export default defineConfig(({ mode }) => ({
  plugins: [
    react(),
    mode !== 'demo' && excludeDemoSnapshot()
  ]
}))

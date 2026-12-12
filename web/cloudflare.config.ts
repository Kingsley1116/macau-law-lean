import { bindings, defineConfig } from 'cf/config'
import * as entrypoint from './worker.ts' with { type: 'cf-worker' }

export default defineConfig(() => ({
  worker: {
    name: 'macau-law-lean',
    compatibilityDate: '2026-12-12',
    entrypoint,
    env: { ASSETS: bindings.assets() },
    assets: {
      htmlHandling: 'auto-trailing-slash',
      notFoundHandling: '404-page',
      runWorkerFirst: [
        '/',
        '/pt/*',
        '/findings/*',
        '/methodology/*',
        '/basic-law/*',
        '/sources/*',
        '/robots.txt',
        '/sitemap.xml',
      ],
    },
    observability: {
      enabled: true,
      logs: { enabled: true, headSamplingRate: 0.05, invocationLogs: false },
      traces: { enabled: true, headSamplingRate: 0.01 },
    },
  },
}))

import { cloudflare } from '@cloudflare/vite-plugin'
import { defineConfig } from 'vite'

export default defineConfig({
  appType: 'mpa',
  publicDir: '.generated/public',
  plugins: [
    {
      name: 'serve-reader-source',
      apply: 'serve',
      configureServer(server) {
        // The generated HTML uses the same URLs in dev and in the published Worker.
        server.middlewares.use((req, _res, next) => {
          const path = req.url?.split('?')[0]
          if (path === '/assets/reader.js') req.url = '/src/client.ts'
          if (path === '/assets/site.css') req.url = '/src/site.css?direct'
          next()
        })
      },
    },
    cloudflare(),
  ],
  build: {
    rollupOptions: {
      input: 'src/client.ts',
      output: { entryFileNames: 'assets/reader.js' },
    },
  },
})

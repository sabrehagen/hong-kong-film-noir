import { defineConfig } from '@playwright/test'

const pages = process.env.ARCHIVE_PAGES === '1'
const port = Number(process.env.ARCHIVE_PORT || 4188)
if (!Number.isInteger(port) || port < 1 || port > 65535)
  throw new Error(`Invalid ARCHIVE_PORT: ${process.env.ARCHIVE_PORT}`)
const baseURL = `http://127.0.0.1:${port}`

export default defineConfig({
  testDir: './web/tests',
  use: { baseURL },
  webServer: {
    command: `npm run ${pages ? 'build:pages' : 'build'} && npm run preview -- --host 127.0.0.1 --port ${port} --strictPort`,
    url: baseURL,
    timeout: pages ? 900000 : 360000,
  },
})

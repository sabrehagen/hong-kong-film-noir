import { defineConfig } from '@playwright/test'

const pages = process.env.ARCHIVE_PAGES === '1'

export default defineConfig({
  testDir: './web/tests',
  use: { baseURL: 'http://127.0.0.1:4188' },
  webServer: {
    command: `npm run ${pages ? 'build:pages' : 'build'} && npm run preview -- --host 127.0.0.1 --port 4188 --strictPort`,
    url: 'http://127.0.0.1:4188',
    timeout: pages ? 900000 : 360000,
  },
})

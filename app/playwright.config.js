import { defineConfig } from '@playwright/test'

export default defineConfig({
  testDir: './tests',
  timeout: 30_000,
  fullyParallel: false,
  workers: 1,
  use: {
    baseURL: 'http://127.0.0.1:5179',
    headless: true,
    permissions: ['clipboard-read', 'clipboard-write'],
  },
  webServer: [
    {
      command:
        'rm -f /tmp/vauban-e2e.db && rm -rf /tmp/vauban-e2e-uploads && uv run alembic upgrade head && uv run uvicorn main:app --host 127.0.0.1 --port 8009',
      cwd: '../api',
      url: 'http://127.0.0.1:8009/config',
      reuseExistingServer: false,
      env: {
        ...process.env,
        SECRET_KEY: 'e2e-test-secret-key-for-playwright-runs',
        DATABASE_URL: 'sqlite:////tmp/vauban-e2e.db',
        UPLOAD_DIR: '/tmp/vauban-e2e-uploads',
        DEMO_MODE: 'true',
        DEMO_STEP_DELAY: '0.05',
        ACCOUNT_VALIDATION: 'false',
      },
    },
    {
      command: 'pnpm dev --host 127.0.0.1 --port 5179 --strictPort',
      url: 'http://127.0.0.1:5179',
      reuseExistingServer: false,
      env: {
        ...process.env,
        VITE_API_TARGET: 'http://127.0.0.1:8009',
      },
    },
  ],
})

import { defineConfig, devices } from '@playwright/test';

/**
 * Pruebas E2E contra el sistema levantado con Docker Compose.
 *
 *   docker compose up -d
 *   cd e2e && npm install && npm run install:browser && npm test
 *
 * Se ejecutan en serie (workers: 1) porque comparten la misma base de datos.
 * Las pruebas que modifican datos trabajan sobre un escenario duplicado que
 * crean y eliminan ellas mismas: el caso base nunca queda alterado.
 */
export default defineConfig({
  testDir: './tests',
  globalSetup: './global-setup.ts',
  timeout: 60_000,
  expect: { timeout: 12_000 },
  fullyParallel: false,
  workers: 1,
  forbidOnly: Boolean(process.env.CI),
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI
    ? [['list'], ['html', { open: 'never' }]]
    : [['list'], ['html', { open: 'never' }]],
  use: {
    baseURL: process.env.WEB_URL ?? 'http://localhost:8080',
    locale: 'es-PA',
    timezoneId: 'America/Panama',
    colorScheme: 'dark',
    actionTimeout: 15_000,
    navigationTimeout: 30_000,
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
    video: 'off',
  },
  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'], viewport: { width: 1600, height: 1000 } },
    },
  ],
});

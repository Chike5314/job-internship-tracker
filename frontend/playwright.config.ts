import { defineConfig, devices } from '@playwright/test'

// Browser tests for the built app. They run against `vite preview` on port 3000
// with every API call answered by fixtures in e2e/fixtures.ts, so they need no
// AWS account, no network and no signed in user.
//
// Tests tagged @smoke run in the smoke and sanity pipeline on every pull request
// into dev. The whole suite, on desktop and phone, runs in the regression
// pipeline on testing and main.
export default defineConfig({
  testDir: './e2e',
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI
    ? [['list'], ['html', { open: 'never', outputFolder: 'playwright-report' }], ['junit', { outputFile: 'playwright-report/junit.xml' }]]
    : 'list',
  use: {
    baseURL: 'http://localhost:3000',
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
    // A developer without Playwright's own browser can point this at a local
    // Chrome. CI installs Playwright's Chromium and leaves it unset.
    launchOptions: process.env.E2E_CHROME_PATH ? { executablePath: process.env.E2E_CHROME_PATH } : {},
  },
  projects: [
    { name: 'desktop', use: { ...devices['Desktop Chrome'] } },
    // Below 900px the side rail folds behind a menu button, so phone width is a
    // layout of its own and is tested as one.
    { name: 'phone', use: { ...devices['Pixel 7'] } },
  ],
  webServer: {
    command: 'npm run build && npm run preview',
    url: 'http://localhost:3000',
    reuseExistingServer: !process.env.CI,
    timeout: 180_000,
    // The build bakes these in. The API host is a name that never resolves:
    // every request to it is answered by the fixtures, and anything they miss
    // fails loudly instead of reaching a real backend.
    env: {
      VITE_API_BASE_URL: 'https://api.e2e.test',
      VITE_AWS_REGION: 'us-east-1',
      VITE_COGNITO_USER_POOL_ID: 'us-east-1_e2etest00',
      VITE_COGNITO_USER_POOL_CLIENT_ID: 'e2etestclientid000000000000',
      VITE_COGNITO_DOMAIN: 'auth.e2e.test',
    },
  },
})

import { defineConfig, type PlaywrightTestConfig } from '@playwright/test';
import { settings } from './src/qa/config.js';

/**
 * Projects map 1:1 to CI jobs (docs/02-architecture.md §5):
 *  - gate           — everything that may run on a shared container (no @poison / @destructive / @nightly)
 *  - isolated       — @poison / @destructive cases on a throw-away container
 *  - nightly        — @nightly cases on a throw-away container (long-running, state-mutating)
 *  - nightly-poison — @nightly @poison cases: every spec here needs a container of its own
 * The custom reporter writes API coverage and enforces PETSTORE_REQUIRE_API_COVERAGE.
 */
/** `PLAYWRIGHT_JSON_OUTPUT_NAME=reports/gate.json` adds the JSON report (release gate / CI summary read it). */
const jsonReporter: NonNullable<PlaywrightTestConfig['reporter']> = process.env.PLAYWRIGHT_JSON_OUTPUT_NAME
  ? [['json']]
  : [];

export default defineConfig({
  testDir: './tests',
  fullyParallel: false,
  workers: 1,
  retries: 0,
  timeout: 30_000,
  expect: { timeout: 5_000 },
  outputDir: 'reports/test-results',
  reporter: [
    ['list'],
    ['allure-playwright', { resultsDir: 'allure-results', detail: true }],
    ...jsonReporter,
    ['./src/qa/reporter.ts'],
  ],
  metadata: {},
  use: { baseURL: settings.baseUrl, trace: 'off', video: 'off', screenshot: 'off' },
  projects: [
    { name: 'gate', grepInvert: /@poison|@destructive|@nightly/ },
    { name: 'isolated', grep: /@poison|@destructive/, grepInvert: /@nightly/ },
    { name: 'nightly', testMatch: /tests\/nightly\/.*\.spec\.ts/, grep: /@nightly/, grepInvert: /@poison/ },
    { name: 'nightly-poison', testMatch: /tests\/nightly\/poison\/.*\.spec\.ts/ },
  ],
});

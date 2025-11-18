import {PlaywrightTestConfig} from '@playwright/test';

/**
 *
 * @type PlaywrightTestConfig
 */
const config = {
  use: {
    headless: false,
    screenshot: 'on',
    video: 'on',
  },
  testDir: "tests"
};
export default config;

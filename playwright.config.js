import {PlaywrightTestConfig} from '@playwright/test';

/**
 *
 * @type PlaywrightTestConfig
 */
const config = {
  use: {
    headless: true,
    screenshot: 'on',
    video: 'on',
  },
};
export default config;

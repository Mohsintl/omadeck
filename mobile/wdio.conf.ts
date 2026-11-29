import { execFileSync } from 'node:child_process';
import path from 'node:path';

// The bridge runs on the computer (../e2e/start-deck.sh), and the emulator
// reaches the computer at 10.0.2.2, so the phone uses a real network address
// instead of localhost, as it does at home.
const DECK_URL = process.env.DECK_URL ?? 'http://10.0.2.2:8799';

/** adb from the SDK the emulator came from, or the one on PATH. */
function adb(...args: string[]): void {
  const sdk = process.env.ANDROID_HOME ?? process.env.ANDROID_SDK_ROOT;
  const bin = sdk ? path.join(sdk, 'platform-tools', 'adb') : 'adb';
  execFileSync(bin, args, { stdio: 'ignore' });
}

export const config: WebdriverIO.Config = {
  runner: 'local',
  specs: ['./tests/**/*.mobile.ts'],
  // One emulator, one Chrome: the tests share them one after another.
  maxInstances: 1,
  baseUrl: DECK_URL,

  port: 4723,
  services: [
    [
      'appium',
      {
        logPath: './.appium-logs',
        args: {
          // Chrome on the emulator updates on its own schedule; let Appium
          // fetch the matching chromedriver instead of pinning one here.
          allowInsecure: 'uiautomator2:chromedriver_autodownload',
        },
      },
    ],
  ],

  capabilities: [
    {
      platformName: 'Android',
      browserName: 'Chrome',
      'appium:automationName': 'UiAutomator2',
      'appium:deviceName': 'Android Emulator',
      ...(process.env.ANDROID_SERIAL ? { 'appium:udid': process.env.ANDROID_SERIAL } : {}),
      'appium:newCommandTimeout': 120,
      'goog:chromeOptions': { args: ['--disable-fre', '--no-first-run', '--no-default-browser-check'] },
    },
  ],

  // A fresh Chrome opens its welcome screens first. Chrome reads its flags from
  // this file once it is the debug app, which needs no root.
  onPrepare() {
    adb('shell', 'am', 'set-debug-app', '--persistent', 'com.android.chrome');
    adb('shell', 'echo "_ --disable-fre --no-first-run --no-default-browser-check" > /data/local/tmp/chrome-command-line');
  },

  framework: 'mocha',
  mochaOpts: { ui: 'bdd', timeout: 120_000 },
  waitforTimeout: 15_000,
  connectionRetryTimeout: 180_000,

  reporters: [
    'spec',
    ['junit', { outputDir: './reports', outputFileFormat: () => 'junit.xml' }],
  ],

  async afterTest(_test, _context, { passed }) {
    if (!passed) await browser.saveScreenshot(`./reports/failed-${Date.now()}.png`);
  },
};

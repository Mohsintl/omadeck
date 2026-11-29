import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

// The same log the browser e2e tests read: ../e2e/start-deck.sh puts fake
// hyprctl and wtype on the bridge's PATH, and each call they get is a line here.
const CALLS = fileURLToPath(new URL('../../e2e/.deck/calls.log', import.meta.url));

/** Every command the desktop has received since the bridge started. */
export function desktopCalls(): string[] {
  try {
    return readFileSync(CALLS, 'utf8').split('\n').filter(Boolean);
  } catch {
    return [];
  }
}

/** Waits until the desktop has received `call`. */
export async function expectDesktopCall(call: string): Promise<void> {
  await browser.waitUntil(() => desktopCalls().includes(call), {
    timeout: 10_000,
    timeoutMsg: `the desktop never got: ${call}\nit got:\n${desktopCalls().slice(-10).join('\n')}`,
  });
}

/** The pairing link the terminal prints, with the token start-deck.sh wrote. */
export const PAIRING_LINK = `/?token=${process.env.OMADECK_TOKEN ?? 'e2e-pairing-token'}`;

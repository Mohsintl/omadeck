import { desktopCalls, expectDesktopCall, PAIRING_LINK } from './desktop';
import { hold, tap } from './touch';

// The deck in Chrome on an Android emulator, against the real bridge with a
// fake desktop. ../e2e covers the same deck in a phone-sized desktop browser;
// these cover what only a phone does: touch, long press, the on-screen
// keyboard, rotation, and reaching the computer over the network.

// The digits also appear elsewhere on the deck, so find a key by what it does.
const workspaceKey = (n: number) => $(`.ws-key[data-cmd="go to workspace ${n}"]`);
const labelled = (label: string) => $(`button[aria-label="${label}"]`);
const rightArrowCalls = () => desktopCalls().filter((c) => /\bRight\b/.test(c)).length;

describe('the deck on an Android phone', () => {
  beforeEach(async () => {
    await driver.setOrientation('PORTRAIT');
    await browser.url(PAIRING_LINK);
    await $('//*[normalize-space()="Window & Layout"]').waitForDisplayed();
  });

  it('opens from the pairing link over the network', async () => {
    await expect($('//*[normalize-space()="Window & Layout"]')).toBeDisplayed();
  });

  it('a tap on a workspace key switches the desktop to that workspace', async () => {
    await tap(workspaceKey(2));

    await expectDesktopCall('hyprctl dispatch hl.dsp.focus({ workspace = "2" })');
  });

  it('a long press on a workspace key moves the window there instead', async () => {
    await hold(workspaceKey(3), 900);

    await expectDesktopCall('hyprctl dispatch hl.dsp.window.move({ workspace = "3" })');
    // Lifting the finger must not also switch to workspace 3.
    await browser.pause(800);
    expect(desktopCalls()).not.toContain('hyprctl dispatch hl.dsp.focus({ workspace = "3" })');
  });

  it('holding an arrow key repeats it until the finger lifts', async () => {
    const before = rightArrowCalls();

    // One press, then a repeat every 110 ms after 400 ms.
    await hold(labelled('Right arrow'), 1200);

    // The presses reach the desktop a little after the finger lifts, so wait
    // for them to stop: if the repeat never stopped, this times out.
    let last = -1;
    await browser.waitUntil(() => {
      const now = rightArrowCalls();
      const settled = now === last;
      last = now;
      return settled;
    }, { interval: 1000, timeoutMsg: 'the arrow key kept repeating after the finger lifted' });

    expect(rightArrowCalls() - before).toBeGreaterThanOrEqual(3);
  });

  it('Direct Type opens the phone keyboard and the text reaches the PC', async () => {
    // Direct Type focuses its text box itself, which opens the keyboard.
    await tap(labelled('Direct Type'));
    await browser.waitUntil(() => driver.isKeyboardShown(), { timeoutMsg: 'the on-screen keyboard never opened' });

    await $('input[placeholder="Type text into active PC app…"]').addValue('hello from android');
    await driver.pressKeyCode(66); // the keyboard's own Enter key

    await expectDesktopCall('wtype -- hello from android');
    await expectDesktopCall('wtype -k Return');
  });

  it('keeps the text box and Send above the phone keyboard', async () => {
    await tap(labelled('Direct Type'));
    await browser.waitUntil(() => driver.isKeyboardShown(), { timeoutMsg: 'the on-screen keyboard never opened' });
    // Chrome scrolls the focused text box into view above the keyboard, which
    // takes a moment on an emulator.
    const aboveKeyboard = () => browser.execute(() => {
      const vv = window.visualViewport!;
      const shrunk = vv.height < innerHeight - 100; // the keyboard is taking space
      return shrunk && ['#cmd-input', '#cmd-send'].every((sel) => {
        const r = document.querySelector(sel)!.getBoundingClientRect();
        return r.top >= vv.offsetTop && r.bottom <= vv.offsetTop + vv.height;
      });
    });
    await browser.waitUntil(aboveKeyboard, { timeoutMsg: 'the phone keyboard covers the text box or Send' });
  });

  for (const orientation of ['PORTRAIT', 'LANDSCAPE'] as const) {
    it(`fits the screen without scrolling in ${orientation.toLowerCase()}`, async () => {
      await driver.setOrientation(orientation);
      await browser.waitUntil(async () => {
        const { w, h } = await browser.execute(() => ({ w: innerWidth, h: innerHeight }));
        return orientation === 'LANDSCAPE' ? w > h : h > w;
      });
      await browser.pause(500); // let the layout settle after the turn

      const overflow = await browser.execute(() => {
        const doc = document.scrollingElement ?? document.documentElement;
        return { x: doc.scrollWidth - innerWidth, y: doc.scrollHeight - innerHeight };
      });
      expect(overflow).toEqual({ x: 0, y: 0 });
    });
  }
});

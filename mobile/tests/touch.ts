// A finger, not a mouse: Android itself touches the screen where the element
// is, so Chrome gets the same touch events a person's finger makes. The deck
// acts on pointerdown and pointerup for hold-to-repeat and long press.
//
// Not WebDriver touch actions: each step of those goes back and forth to the
// emulator, so a 60 ms tap arrived as a 740 ms press, which the deck rightly
// treats as a long press.

/** Where the element's centre is on the phone screen, in screen pixels. */
async function onScreen(el: ChainablePromiseElement): Promise<{ x: number; y: number }> {
  await el.waitForDisplayed();
  const page = await browser.execute((e) => {
    const r = (e as unknown as HTMLElement).getBoundingClientRect();
    return { x: r.left + r.width / 2, y: r.top + r.height / 2, dpr: devicePixelRatio, height: innerHeight };
  }, await el.getElement());

  // The page fills the bottom of Chrome's view, under the address bar.
  const web = await driver.getContext();
  await driver.switchContext('NATIVE_APP');
  try {
    const view = $('//*[@resource-id="com.android.chrome:id/compositor_view_holder"]');
    const { x, y } = await view.getLocation();
    const { height } = await view.getSize();
    const top = y + height - page.height * page.dpr;
    return { x: Math.round(x + page.x * page.dpr), y: Math.round(top + page.y * page.dpr) };
  } finally {
    await driver.switchContext(web as string);
  }
}

/** A quick tap with one finger. */
export async function tap(el: ChainablePromiseElement): Promise<void> {
  const at = await onScreen(el);
  await driver.execute('mobile: clickGesture', at);
}

/** Presses and keeps the finger down for `ms` before lifting it. */
export async function hold(el: ChainablePromiseElement, ms: number): Promise<void> {
  const at = await onScreen(el);
  await driver.execute('mobile: longClickGesture', { ...at, duration: ms });
}

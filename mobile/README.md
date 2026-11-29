# Mobile tests for OmaDeck

The [e2e tests](../e2e/README.md) open the deck in a phone-sized desktop
browser. These open it where people actually use it: **Chrome on an Android
phone**, here an emulator, driven by [WebdriverIO](https://webdriver.io) and
[Appium](https://appium.io) (UiAutomator2). They check what only a real phone
does:

- **Network:** the phone opens the pairing link at the computer's address
  (`10.0.2.2` from the emulator), not `localhost`
- **Touch:** a tap on a workspace key switches the desktop to that workspace
- **Long press:** holding a workspace key moves the window there instead, and
  lifting the finger does not also switch
- **Hold to repeat:** holding an arrow key keeps pressing it, and stops when the
  finger lifts
- **On-screen keyboard:** Direct Type opens the phone keyboard, Send stays
  above it, and the text reaches the PC
- **Rotation:** the deck fits the screen without scrolling in portrait and
  landscape

The bridge is the real one, started by [`../e2e/start-deck.sh`](../e2e/start-deck.sh)
with fake `hyprctl` and `wtype`, so the tests check the calls that reached the
desktop in `../e2e/.deck/calls.log`. No Hyprland session is needed.

## Run

You need Node 24.22+ (or 22.23+), Python 3.11+, Java 17+ and the Android SDK
with an emulator (API 34, x86_64). With `ANDROID_HOME` set and an emulator
running:

```bash
# Terminal 1: the bridge, on Linux or macOS (on Windows, in WSL)
cd e2e && ./start-deck.sh

# Terminal 2: the tests
cd mobile
npm install
npm run test:mobile
```

The Appium server and its Android driver come with `npm install`, and the
matching chromedriver for the emulator's Chrome is downloaded on the first run.
Results are in `reports/junit.xml`, with a screenshot of each failing test, and
the Appium log is in `.appium-logs/`.

To point the tests at another bridge or a real phone on your network, set
`DECK_URL` (for example `http://192.168.1.20:8799`) and `ANDROID_SERIAL`.

## CI

The `mobile` job in [`.github/workflows/ci.yml`](../.github/workflows/ci.yml)
starts the bridge and an API 34 emulator with
[android-emulator-runner](https://github.com/ReactiveCircus/android-emulator-runner),
then runs these tests. On a failure it keeps the reports, the Appium log and the
bridge log as an artifact.

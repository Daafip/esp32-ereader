# T5-2.13 pocket e-reader

ESP32 e-reader on a LilyGo T5-2.13 (SSD1680-class 122×250 SPI e-paper, landscape
250×122). The host pre-renders books to 1-bpp page bitmaps (`.t5b`); the device only
blits pages. Full plan and phase status: `PLAN.md`. Hardware facts: `docs/hardware.md`.
More build targets (Phases 7-8): LilyGo T5-4.7" S3 (ESP32-S3, 960×540 parallel panel
via FastEPD, one button; `docs/hardware-t5-47.md`), M5Stack M5PaperS3 (same panel via
FastEPD's preset, touch only) and M5Paper (ESP32 + IT8951 controller with our own driver,
touch + 3-way switch; `docs/hardware-m5paper.md`). The 4.7" boards use portrait 540×960.
Phase 10: a home-built FireBeetle 2 ESP32-C6 + Waveshare 7.5" 800×480 SPI panel
(`boards/firebeetle_75.h`, `docs/hardware-firebeetle-75.md`; three active-high buttons,
SD card on the panel's SPI bus). It turns: portrait 480×800 or landscape 800×480
(Settings → Orientation), two screens `7.5in` / `7.5in-landscape`, a book is made for one.
Without a card (David's build for now): env `reader_firebeetle75_flash`
(`BOARD_BOOKS_IN_FLASH`), books in a 2 MB LittleFS partition (~170 compressed pages), no Wi-Fi
updates. Its button and card pins: "Your wiring" at the top of the board header.
Phase 11: an Android app (`android/`, Kotlin) that switches that board between the reader
and ESPHome over a USB-OTG cable (ROM loader protocol as esptool `--no-stub`;
`docs/firmware-switcher.md`).
Phase 12: a book server, a Home Assistant add-on (`homeassistant/t5books/`, running
`bookprep/bookserver.py`): the reader downloads books typeset per profile itself
(Menu → Book server; `docs/book-server.md`).
Phase 15: reading position sync over MQTT (Mosquitto): one retained record per book,
the place as contents entry + fraction, a question before a jump (`docs/progress-sync.md`;
`lib/core/src/position_sync.*`, `mqtt_packet.*`, `src/syncer.*`). Not tried on a board yet.
Phase 16: a charging indicator (a bolt beside the battery). M5PaperS3 from its charger
pin (`kChargePin`), the other boards from the voltage's course (`trackCharging()` in
`lib/core/src/policy.*`, thresholds unverified); while charging, the reader wakes every
3 min to redraw the battery on a page or sleep screen. Not tried on a board yet.
Phase 17: PDFs with text, reflowed like an EPUB (no scans, no columns): on the page
(PDF.js, loaded from GitHub Pages: needs internet), with `pixi run prep book.pdf` and in
the book server (pdfminer.six). `bookprep/pdf.py` and `reflowPdf()` in `bookprep.js`.

## Current phase

Phases 0-5 and 7-9 are written and build (7: T5-4.7" S3, 8: M5PaperS3/M5Paper,
9: ideas from the Pala One firmware). **The T5-2.13 runs (David's V2.3.1 board,
2026-10-13, release 1.0.0; 1.1.0 on 2026-10-14; 1.2.0, 1.3.0 and 1.3.1 on 2026-10-20; 2.0.0 on 2026-11-08: FireBeetle 7.5", compressed books; 2.0.3 the same day: the Android app, signed, in an F-Droid repository; 2.0.1 and 2.0.2 withdrawn; 2.1.0 on 2026-11-11: the book server, a Home Assistant add-on; 2.1.1 on 2026-11-13: download links in the Android app; 2.2.1 the same day: faster page turns on the 7.5", settings backup on the page; 2.2.0 was not released; 2.3.0 on 2026-11-20: position sync over MQTT, not tried on a board; 2.4.0 on 2026-12-13: charging indicator (not tried on a board), PDFs with text)**: panel, one button, SD, Wi-Fi transfer, partial refresh
with a custom LUT; results in `docs/hardware.md`. The three 4.7" boards have never
run. The FireBeetle 7.5" passed its hardware test (`fb75_test`, 2026-10-26); the reader
runs on it with partial page turns (flash build, no card, 2026-10-27). Its USB port
is gone in deep sleep (flash in download mode: BOOT + RST). Open checks: `docs/checkpoints.md` (ghosting, power, the other
boards, Phase 9).
T5-2.13: take the SD card out before flashing (uploads fail with it in). Checkpoint 2 is done: Ubuntu Regular 13 px
(bookprep default). Phase 6 is optional; Wi-Fi transfer and in-browser conversion
are done. UI look: check `pixi run ui-preview` after
any change to `ui.cpp` (both boards; T5-2.13 screens should stay pixel-identical unless
intended); the web page opens in demo mode straight from disk (`?screen=4.7in`).

## Commands (everything through pixi)

| Task | Command |
|---|---|
| Build all firmware envs | `pixi run fw-build` |
| Firmware unit tests (PC) | `pixi run fw-test` (`firmware/lib/core`, Unity, native env) |
| Render all screens (PC) | `pixi run ui-preview` -> `out/ui-preview/<board>/` (`t5-213`, `t5-47`, `m5paper` = touch UI, `firebeetle-75`, `firebeetle-75-landscape`) |
| Flash one env | `pixi run fw-flash reader` (`calibration`, `panel_tester`, `button_test`, `sd_test`; `reader_t547`, `reader_m5papers3`, `reader_m5paper`; `reader_firebeetle75`, `reader_firebeetle75_flash`, `fb75_test`) |
| Images for browser/OTA flashing | `pixi run fw-dist` -> `out/firmware/` |
| Browser installer (keeps NVS) | `pixi run installer` -> `out/installer/` (after `fw-build`) |
| Release on GitHub | bump `FW_VERSION` and `version` in `homeassistant/t5books/config.yaml` (release.yml checks both), then `git tag vX.Y.Z && git push origin vX.Y.Z` (`.github/workflows/release.yml` builds and attaches the images and `fw-switch-<v>.apk`) |
| Serial monitor | `pixi run fw-monitor` |
| Convert a book | `pixi run prep book.epub --font X.ttf --out out/ --preview` (`.txt`, `.pdf` too; `--screen 4.7in`, `7.5in`, `7.5in-landscape`) |
| Font comparison | `pixi run font-sheet book.epub --font a.ttf --sizes 11 12 13` |
| Regenerate generated headers | `pixi run devpages` (test_pages.h), `pixi run ui-fonts` (fonts/), `pixi run web` (web_assets.h from `firmware/web/`) |
| Host tests / lint | `pixi run test`, `pixi run lint`, `pixi run fmt` |
| Browser converter tests | `pixi run web-test` (Node parity + headless Chromium) |
| Book server (PC) | `pixi run book-server --library ~/Books [--options profiles.json]` (the add-on's options; port 8484) |
| Home Assistant add-on | `pixi run ha-addon [addons-dir]` -> `out/ha-addon/t5books/` with this bookprep (local add-on); `docker build out/ha-addon/t5books` to try it |
| Web page without the reader | `pixi run web-dev` (`--lan` for a phone, `--screen 4.7in`, `--card-mb 5` for a full card) |
| Android firmware switcher | `pixi run android-build` -> `out/android/fw-switch.apk`; `pixi run android-test` (pixi env `android`; SDK in `~/Android/Sdk`); release build: `pixi run -e android bash tools/android.sh assembleRelease -PappVersion=X.Y.Z` (signing: `docs/firmware-switcher.md`); F-Droid repo: `tools/make_fdroid_repo.sh <apk> <dir>` (CI, on Pages at `fdroid/repo`; metadata in `android/fdroid/`) |

## Conventions

- All pins, the panel and the screen geometry live in `firmware/include/boards/<board>.h`
  (selected by `board.h`), nowhere else. A screen's size and converter defaults also
  appear in `SCREENS` (`bookprep/layout.py`) and `screens` (`firmware/web/bookprep.js`):
  change all three together. A board that turns (`BOARD_TURNS`) has a second screen a
  quarter turn away (`kScreens` in `board.h`): the page size is then `display::screen()`,
  not `kPageW`/`kPageH` (those are the first screen); `kPageBytes` fits either.
- Display backends: `display_bbep.cpp` (SPI panels with their own RAM: T5-2.13, 7.5";
  the shown-image copy in RTC memory, or RAM with `BOARD_SHOWN_IN_RAM`) and
  `display_canvas.cpp` (portrait RAM canvas, rotated onto a `panel.h` driver:
  `fastepd_panel.cpp` for T5-4.7"/PaperS3, `it8951_panel.cpp` for M5Paper). FastEPD.h and
  bb_epaper.h never go in one translation unit; `firmware/tools/fastepd_symbols.py`
  renames their duplicate symbols at link. FastEPD is pinned to 2.2.0: read
  `firmware/.pio/libdeps/reader_t547/FastEPD/src`. M5 facts: M5Unified/M5GFX sources.
- Touch boards (`BOARD_HAS_TOUCH`): `touch_gt911.cpp` reports fingers, `TouchTracker`
  (lib/core) makes gestures, `app.cpp touchKey()` maps them per screen via `ui::hit()`
  (rows, footer buttons, the Go to bar). Light-sleep boards (`kLightSleep`) nap between
  pages and switch off instead of deep sleep (`power.h`); the 7.5" board naps between
  pages too (`BOARD_NAPS_BETWEEN_PAGES`, `kNapBetweenPages`) and deep-sleeps when idle.
- While `display::show()` waits for an SPI panel it calls the app's hook
  (`display::setIdleHook`): a key pressed then is kept in `pendingKey` and handled
  next, so nothing that runs after a refresh may sleep or swallow presses first.
- Every firmware carries `T5READER-BOARD:<BOARD_NAME>`; Wi-Fi updates with another
  board's tag are refused. Release files are `<BOARD_NAME>-reader-<version>.bin`
  (T5-2.13: `t5-reader-…`).
- UI sizes are multiples of `S = kUiScale`; one-button boards (`kSingleButton`) map
  gestures onto the same NEXT/MENU keys (`input.h`), so app logic stays board-agnostic.
- `bb_epaper` is pinned to **2.1.11 + commit 1d92424** (font fix). When checking its API,
  read `firmware/.pio/libdeps/reader/bb_epaper/src`, not upstream `main`. Don't trust
  API names from memory or from the plan. Its built-in 6x8 font is broken in buffered
  mode: use `display::drawText6x8()`.
- Hardware-independent logic goes in `firmware/lib/core` (no Arduino includes) with a
  Unity test. UI drawing stays free of Arduino APIs so `ui-preview` can build it.
- Firmware must build without hardware (`pixi run fw-build`). Hardware-dependent
  steps end at a 🧑 checkpoint in `PLAN.md`: stop there and ask David.
- Diagnostic sketches live in `firmware/diag/<name>/main.cpp`, one PlatformIO env each.
- Host tool: Python 3.12, ruff (line length 100), pytest. Package in
  `tools/bookprep/src/bookprep`. `.t5b` spec: `docs/t5b-format.md`. Version 2 (the
  default) stores each page as a zlib stream behind a page index; the firmware reads
  versions 1 and 2 through `t5b::readPage()` with its own inflater (`lib/core`, tested
  against the system zlib, so `fw-test` needs zlib1g-dev).
- In Python sources, write non-ASCII characters as escapes (`\N{EM DASH}` or a
  backslash-u escape), never as literal invisible characters (`normalize.py` handles
  soft hyphens, zero-width and odd spaces).
- The book server's text protocol (`bookprep/bookserver.py`) is parsed by
  `lib/core/src/catalog.*` and `src/bookserver.cpp`: change them together.
- The position sync's record and state file (`docs/progress-sync.md`) are written and
  parsed by `lib/core/src/position_sync.*` only; the topic and record are a protocol
  between readers of different firmware versions: add records, don't change them. The add-on
  (`homeassistant/t5books/`) gets bookprep from the release tag of its version, or
  bundled by `pixi run ha-addon`. No other file in the repo may be called
  `config.yaml`/`.yml`/`.json`: the Supervisor takes each one for an add-on.
- `firmware/web/bookprep.js` is a port of the Python `bookprep`: change both together
  and run `pixi run web-test`. `bookprep/devserver.py` mirrors the firmware's web API in
  `firmware/src/transfer.cpp`: change both together. Re-embed with `pixi run web`.
- PDFs: reading them differs by library (PDF.js in the page, pdfminer.six in Python;
  alike, not identical), reflowing them doesn't: `reflow()` in `bookprep/pdf.py` and
  `reflowPdf()` in `bookprep.js` must give the same book of the same lines
  (`test_pdf_port_matches_python`). Keep them free of what differs between the
  languages: `js_round()` for `Math.round`, code-point lengths, Unicode categories, no
  `\s`/`\d`. PDF.js isn't in the firmware: `firmware/web/pdfjs.json` pins it (legacy
  build, for older phone browsers; tarball SHA-256, each file's integrity, checked again
  by the page), `tools/make_installer.py` puts it on Pages (`pdfjs/<version>/`), the dev
  server serves it itself. A new pin: readers keep asking for their own version, and
  Pages only has the current one. In headless Chromium PDF.js's worker doesn't run under
  `--virtual-time-budget`: the PDF page test runs in real time (`run_page_until`).
- Golden image (`tests/golden/`): regenerate with `BOOKPREP_UPDATE_GOLDEN=1 pixi run test`
  only after an intended rendering change, and look at it before committing.
- UI texts: add an id with English and Dutch text to the `T5_STRINGS` table in
  `lib/core/src/i18n.h` and use `tr(S::Id)`; the web page has its own `T` table
  (en/nl) in `index.html`. Check that Dutch fits with `ui-preview` (23/24-*-nl).
- Settings: a new one goes in `lib/core/src/settings.*` (options, stable key; NVS
  stores the option index as `s_<key>`) and in devserver's `SETTINGS` table. The
  page builds its form from `/api/settings`, so it needs no change.
- Files on the card go through `storage::files()` (SD, or LittleFS in the flash
  build), never `SD` directly.
- Card layout: books in `/books` and one folder level, originals in `/books/.src`,
  bookmarks in `/books/.marks/<stem>.txt`, position sync state in
  `/books/.sync/<stem>.txt`, sleep pictures in `/sleep/*.bin` (one
  full-screen page each, or a square of the short side for "picture + book": told
  apart by size), fonts in `/fonts` (`storage.h`).
- The AP password never goes back to the page, and the home Wi-Fi password only in
  `GET /api/wifi`, which the page calls for a settings backup the user saves
  (⚙ Settings → Backup; David, 2026-11-13: "wifi password and ssid also included").
  `/api/info` and everything else have the network's name only. The MQTT broker's
  password likewise: only `GET /api/mqtt`, for the backup.
- The page's "Install vX" takes releases from GitHub Pages (`kUpdateSite` in
  `index.html`: `manifest-<board>.json` + the app image at 0x10000, kept on the latest
  release by `release.yml`); github.com release downloads have no CORS headers. The
  dev server's `--update-site` (tests: a folder under `<root>/www`) stands in for it.
- No secrets in the repo (`firmware/include/secrets.h` is gitignored).
- Commit per phase; tick `PLAN.md` checkboxes as work lands.

## Hardware gotchas

- V2.4 boards gate panel power with GPIO12: drive it HIGH before using the panel.
- `initIO()` sends the init sequence immediately. After `sleep(DEEP_SLEEP)` the panel
  needs a hardware reset before it accepts commands.
- Remove the SD card before flashing (GPIO2 strapping).
- GPIO39 (user button) has no internal pull-up and is input-only.

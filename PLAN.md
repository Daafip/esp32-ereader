# PLAN — T5-2.13 Pocket E-Reader

Executor: Claude Code. Owner: David. Work phase by phase; tick checkboxes, commit per phase, stop at every **🧑 HUMAN CHECKPOINT** (requires the physical board).

---

## 0. Key research findings (read first)

1. **FastEPD does not fit this board.** FastEPD drives *parallel* e-ink panels (M5Paper S3, LilyGo T5 S3 4.7", Inkplate, EPDiy V7). The T5-2.13 has an **SPI panel with a built-in controller** (SSD1680 / UC81xx).
2. **Use `bb_epaper` instead** — same author (Larry Bank), same design philosophy, written for 24-pin SPI panels. Relevant features: runtime panel selection, panel tester example, partial/fast/full refresh, compressed fonts + font converter, buffered *and* bufferless drawing.
3. **"T5-2.13" is several boards.** Known variants:

   | Variant | Panel | Resolution | Controller | bb_epaper candidate |
   |---|---|---|---|---|
   | T5 V2.3.1 / V2.4 (Q299) | DEPG0213BN | 122×250 B/W | SSD1680 | `EP213_122x250` |
   | T5 2.13 "4-gray" | GDEM0213B74 | 122×250 4-gray | SSD1680 | `EP213_122x250`, try `EP213Z_122x250_4GRAY` |
   | Older T5 2.13 | GDEW0213T5D-like | 104×212 B/W | UC8151 | `EP213_104x212` |

   → Phase 0 identifies the exact panel before anything else.
4. **Hardware constraints:** classic ESP32 (no PSRAM), 4 MB flash, ~320 KB SRAM. A 1-bpp framebuffer is only ~3.9 KB, so RAM is not the problem — **text layout and EPUB parsing are**. Hence: do the heavy lifting on the host.
5. **Expected pins (V2.3.1/V2.4 — verify in Phase 0):**
   - EPD: MOSI 23, SCK 18, CS 5, DC 17, RST 16, BUSY 4
   - TF card: SCK 14, MISO 2, MOSI 15, CS 13 (separate SPI bus; GPIO2/15 are strapping pins). LilyGo's wiki elsewhere says the bus is shared — verify.
   - Buttons: GPIO39 (user, input-only, RTC-capable), GPIO0 (BOOT, RTC-capable). Some variants have 4 buttons.
   - Battery ADC pin: **GPIO35**, divider 100k/100k (×2). Panel power enable: **GPIO12** (V2.4 only). See `docs/hardware.md`.

## 1. Architecture decision

**Host pre-renders, device only blits.**

```
EPUB/TXT/PDF ──► bookprep (Python, host) ──► book.t5b ──► SD card / LittleFS ──► firmware (ESP32)
             parse, hyphenate,          1-bpp page        read 1 page,
             justify, paginate,         bitmaps + TOC     write plane, refresh
             render with Pillow                           sleep
```

Rationale: proper typography (any TTF, kerning, NL/EN hyphenation, justification) without fighting the ESP32; trivial firmware; one page ≈ 3.9 KB raw, a 400-page book ≈ 1.6 MB — fine on SD. Trade-off: font size is fixed per generated file (mitigated in Phase 6).

`bb_epaper` is used for panel init, refresh modes, sleep, and UI text (status bar, menus) with its built-in/converted fonts.

## 2. Repo layout

```
t5-reader/
├─ CLAUDE.md                 # conventions + current phase (create in Phase 0)
├─ PLAN.md                   # this file; keep status updated
├─ pixi.toml                 # tasks: fw-build, fw-flash, fw-monitor, prep, test, lint
├─ docs/hardware.md          # verified pins, panel ID, measurements
├─ firmware/
│  ├─ platformio.ini         # esp32dev, Arduino, bb_epaper pinned
│  ├─ partitions.csv         # only if LittleFS fallback is needed
│  ├─ include/board.h        # board selector; pins + panel per board in include/boards/
│  └─ src/{main,display,input,book,storage,power,ui}.cpp/.h
└─ tools/bookprep/
   ├─ src/bookprep/{cli,extract,layout,render,t5b}.py
   ├─ fonts/                 # user-supplied TTF (license-compatible)
   └─ tests/
```

## 3. Conventions

- Pixi for everything (Python env **and** PlatformIO: `platformio` from conda-forge, PyPI fallback). ruff + pytest for the host tool.
- Pin `bb_epaper` to the latest release tag at bootstrap; record version in `platformio.ini` and `docs/hardware.md`.
- **Never trust API names in this plan blindly** — the bb_epaper method names below (`initIO`, `allocBuffer`, `writePlane`, `refresh(REFRESH_PARTIAL)`, `sleep`) are expected, not verified. Read `src/bb_epaper.h` and the examples (`epd_panel_tester`, partial-update example) before writing code.
- Firmware must compile in CI-like fashion (`pixi run fw-build`) without hardware. Hardware-dependent steps end at a checkpoint.
- No secrets in the repo (Wi-Fi creds via `secrets.h`, gitignored).

---

## Phase 0 — Bootstrap & hardware identification

- [x] Create repo skeleton, `pixi.toml` with tasks, `CLAUDE.md`, `.gitignore`
- [x] PlatformIO project: `board = esp32dev`, Arduino framework, PSRAM off, `bb_epaper` pinned, monitor 115200 *(pioarduino 55.03.39 = Arduino core 3.3.9; bb_epaper 2.1.11)*
- [x] Port bb_epaper's `epd_panel_tester` into `firmware/` with T5 pins from `board.h`; it should cycle the 3 candidate panel types and print the controller-ID check to serial *(`firmware/diag/panel_tester`: serial + button UI, 6 candidates, controller probed before any init sequence)*
- [x] Button test sketch: log GPIO39 and GPIO0 press/release with timestamps *(`firmware/diag/button_test`; also watches GPIO25/26/27/32/33 for a 4-button variant)*
- [x] SD test sketch: mount on HSPI (SCK 14, MISO 2, MOSI 15, CS 13), list root, write/read a 4 KB file, time a 3.9 KB random-offset read; also check whether the board boots normally with the card inserted (GPIO2/15 strapping pins), and whether SD and EPD actually share a bus *(`firmware/diag/sd_test`; bus check toggles SD pins and reads EPD pins)*
- [x] Look up battery ADC pin + divider in the LilyGo T5 repo; write findings to `docs/hardware.md` *(GPIO35, 100k/100k → ×2; also GPIO12 = panel power on V2.4)*

**🧑 HUMAN CHECKPOINT 0:** David reads the FPC ribbon label, flashes the tester + button sketch, and reports: panel label, which panel constant renders correctly, button GPIOs, board version, SD test output (FAT32-formatted card inserted). Claude Code records results in `docs/hardware.md` and fixes `board.h`.

*2026-10-13 (done except the FPC label): V2.3.1 board. Panel = `EP213Z_122x250` + RAM x offset 1 byte (the image sat 8 px low without it); full refresh 5.2 s (the reader waits for BUSY itself); fast refresh only with its preparation sent before the image; OTP partial does nothing, a custom LUT partial works (632 ms, `diag/refresh_test`). One button (GPIO39) + RST, no BOOT: one-button scheme. SD mounts, but must be out for flashing. Released as 1.0.0. Details in `docs/hardware.md`.*

**Done when:** one panel constant confirmed; buttons confirmed.

## Phase 1 — Display bring-up & layout calibration

- [x] `display.cpp`: init, clear, full / partial refresh wrappers, sleep *(keeps a copy of the shown image in RTC memory for partial refresh after deep sleep)*
- [x] Orientation: **landscape 250×122 (decided)**. No portrait support needed; hardcode rotation in `board.h` *(`kEpdRotation`; the calibration sketch can flip 90↔270 to find "up")*
- [x] **Calibration pattern**: firmware draws a known bitmap (corner markers, 1-px border, arrow pointing "up") from a raw 1-bpp buffer, to fix byte order, bit order, row stride and rotation of the on-disk page format *(generated by `pixi run devpages` through the real bookprep pipeline → `firmware/include/test_pages.h` + `out/devpages.t5b`; includes a bit-order staircase; `pixi run fw-flash calibration`)*
- [x] Measure and log: full refresh time, partial refresh time *(`docs/hardware.md`: full 5.2 s, partial 632 ms with the custom LUT)*
- [x] Ghosting test: 30 partial updates of alternating text, then 1 full refresh *(20 pages are fine on David's T5-2.13: default "Full refresh: every 20")*

**🧑 HUMAN CHECKPOINT 1:** David confirms pattern orientation and judges ghosting after N partial updates → pick `FULL_REFRESH_EVERY` (start at 10).

**Done when:** raw page format spec (width, height, stride, bit order) is written in `docs/hardware.md`.

## Phase 2 — Host tool `bookprep` (no hardware needed)

- [x] `extract.py`: DRM-free EPUB → ordered chapters of paragraphs (`ebooklib` + `beautifulsoup4`); also plain `.txt`. Keep chapter titles for the TOC. Drop images in v1 (placeholder `[image]`) *(chapters split at TOC targets incl. `#fragment` anchors, so Gutenberg's size-split files work; `.txt`: Gutenberg header/footer stripped, `HOOFDSTUK`/`Chapter`/roman-numeral headings)*
- [x] Text normalisation: NFC, smart quotes, ellipsis, soft hyphens, nbsp; map characters missing from the font to fallbacks and report them *(`normalize.py`; Dutch elisions ’s/’t/’n; font coverage from the cmap via fontTools)*
- [x] `layout.py`: greedy line breaking with font metrics from Pillow (`ImageFont.getlength`), hyphenation via `pyphen` (language from EPUB metadata, `nl`/`en` default), optional justification, widow/orphan control light *(also: break after em/en dash, headings kept with the next line, chapters start a new page)*
- [x] Page model: text area = 250×122 minus margins (≈4 px) minus status bar (≈10 px, rendered **on device**, not baked in) *(now 14 px: a reading-progress line + text; at 13 px the page still holds 6 lines)*
- [x] `render.py`: Pillow 1-bit render (no dithering; threshold anti-aliasing at a tuned level) *(`--threshold N`, or `--mono` for FreeType hinted mono rendering; measured with the same hinting)*
- [x] `t5b.py`: binary format, little-endian *(byte-level spec: `docs/t5b-format.md`)*:
  ```
  header:  magic "T5B1", version u16, page_w u16, page_h u16, stride u16,
           page_count u32, toc_count u16, title[64] utf-8, author[64] utf-8
  toc:     toc_count × {start_page u32, title[48] utf-8}
  pages:   page_count × raw 1-bpp bitmap in the Phase-1 format (fixed size → page n at offset = header+toc+n*page_bytes)
  ```
  Fixed-size pages = O(1) seek, no index needed.
- [x] CLI: `pixi run prep book.epub --font fonts/X.ttf --size 13 --lang nl --out out/ --preview` → writes `.t5b` + preview PNGs of first 10 pages + a contact sheet
- [x] Tests: round-trip header, page offset math, hyphenation on NL/EN samples, character fallback report, golden-image test for one page *(57 tests, `pixi run test`)*

**🧑 HUMAN CHECKPOINT 2 (no board):** David reviews preview PNGs, picks font + size + margins. *(Comparison sheets: `out/checkpoint2/font-comparison.png` (threshold) and `font-comparison-mono.png`; 5 fonts × 11–14 px on Max Havelaar.)* **Done 2026-10-12: Ubuntu Regular 13 px, threshold rendering, default margins** (= bookprep defaults: 6 lines × ~38 chars).

## Phase 3 — Reader firmware v1

- [x] `storage.cpp`: mount SD (HSPI with Phase-0 pins) as the only storage; clear error screen if no card / no `/books`. LittleFS fallback (custom `partitions.csv`) only if Phase 0 SD test failed *(LittleFS fallback not built: only if Checkpoint 0 shows SD trouble)*
- [x] `book.cpp`: open `.t5b`, validate header vs. compiled page format, read page n into the framebuffer, read TOC
- [x] `input.cpp`: debounced buttons. Default mapping for 1 user button + BOOT: *(pure state machine in `lib/core/button.cpp`, unit-tested; in lists NEXT long = previous item with auto-repeat)*
  - GPIO39 short = next page · GPIO39 long (>600 ms) = previous page
  - GPIO0 short = menu · GPIO0 long = sleep now
  - (remap in `board.h` if the 4-button variant)
- [x] `ui.cpp`: status bar — page x/y, %, chapter short title, battery icon *(Ubuntu UI fonts; restyled 2026-10-12: progress line, rounded selection, key-chip hints, icon empty states. Every screen renders on the PC: `pixi run ui-preview`)*
- [x] Bookmark per book (hash of title+page_count) in NVS (`Preferences`); restore on boot
- [x] Refresh policy: partial for page turns, full every `FULL_REFRESH_EVERY` turns and on chapter change

**🧑 HUMAN CHECKPOINT 3:** read a real chapter on the device. Report latency, ghosting, legibility.

## Phase 4 — Power: sleep between page turns

Goal: e-paper keeps the image, so the MCU should deep-sleep after every turn.

- [x] After render: panel to deep sleep, ESP32 deep sleep; wake via `ext0` on GPIO39 and `ext1` (ALL_LOW, single pin) on GPIO0
- [x] Keep current book/page in RTC memory (fast path) + NVS (persistent)
- [x] On wake, detect short vs. long press (sample pin after wake) to decide next/prev
- [x] **Spike — partial refresh after deep sleep.** SSD16xx partial updates need the *previous* image in the controller's second RAM, which may be lost. Try in order, keep the first that gives clean results: *(all three implemented, switchable at runtime: Settings > Wake refresh = rewrite (2, default) / retain (1) / full (3); the shown image lives in RTC RAM. 2026-10-13: on David's panel every partial update is a hardware reset + custom LUT + old image from RTC RAM written again, i.e. "rewrite"; it works after deep sleep. Clean results / ghosting: Checkpoint 4)*
  1. Panel sleep mode that retains RAM, partial refresh as-is
  2. Re-write previous page into the "old" plane and new page into the "new" plane, then partial refresh (we can always re-read page n−1 from storage)
  3. Fallback: fast/full refresh on every wake
- [ ] Measure wake-to-image latency (target < 1.5 s) and sleep current; log to `docs/hardware.md` *(the reader logs `page ... at N ms` on serial; needs the board)*
- [x] Idle timeout (e.g. 10 min) → sleep screen (book title + "sleeping") with full refresh *(timer wake while a page is shown -> sleep screen; awake in menus -> same)*
- [x] Battery read + low-battery screen *(< 3.4 V; ignored below 2.5 V (USB without battery))*

**🧑 HUMAN CHECKPOINT 4:** David measures sleep current (USB meter / multimeter) and confirms page-turn feel.

## Phase 5 — Library & navigation

- [x] Book list from `/books/*.t5b` (title/author from headers), select with buttons
- [x] Menu: Resume · Chapters (TOC jump) · Go to % · Library · Settings (full-refresh interval, long-press time, idle timeout) · About (battery, version) *(plus Sleep; user guide: `docs/usage.md`)*
- [x] Menu text via bb_epaper fonts; convert one UI font with the bb_epaper font converter incl. Latin-1 (é, ë, ï, ü …) *(`pixi run ui-fonts`: bb_epaper's fontconvert built from the pinned library, Ubuntu 12/16 px, codepage 1252)*

## Phase 6 — Optional extensions (pick later)

- [x] Wi-Fi upload mode: menu item starts AP or STA + tiny web server to upload `.t5b` to SD; Wi-Fi off otherwise *(done 2026-10-12: own WPA2 network or home Wi-Fi via `secrets.h`; QR codes on the e-ink to join and to open the page; 4-digit session code; upload with validation, list with progress, delete; plus firmware update over Wi-Fi (OTA, min_spiffs partitions). See `docs/usage.md`)*
- [x] In-browser conversion (David, 2026-10-12): EPUB/TXT dropped on the reader's page are typeset on the phone (`firmware/web/bookprep.js`, a port of bookprep checked against it by `pixi run web-test`); fonts/size/spacing/weight/hyphenation chosen with a live device preview; the reader stores the original + settings so books can be restyled later from any phone, bookmark moved proportionally. Bundled: Ubuntu, Literata, Atkinson Hyperlegible, Merriweather; nl/en/fr hyphenation. Makes the next item mostly unnecessary.
- [ ] Two font sizes in one `.t5b` (page sets + position mapping by character offset)
- [ ] 4-gray anti-aliased rendering (only if the panel is the 4-gray variant; expect full refresh per page)
- [ ] On-device `.txt` layout with a bb_epaper compressed font (no host step)
- [ ] 3D-printed case → separate plan: `CASE_PLAN.md` (SolidPython2, `case/`). If external page-turn buttons are chosen there, add their GPIOs to `board.h` and the input mapping in Phase 3

## Phase 7 — Second board: LilyGo T5-4.7" S3 (example port, 2026-10-12)

David: "as an example, also add the LilyGO T5-4.7 inch S3". Untested on hardware;
notes in `docs/hardware-t5-47.md`, checks in `docs/checkpoints.md`.

- [x] Board selection: `include/board.h` picks `boards/t5_213.h` (default) or `boards/t5_47_s3.h` (`-DBOARD_T5_47_S3`); env `reader_t547` (ESP32-S3, 16 MB, OPI PSRAM, `default_16MB.csv`)
- [x] Display backend for parallel panels: FastEPD 2.2.0 custom panel (LilyGo shift-register scheme) in `fastepd_panel.cpp`; bb_epaper keeps drawing into a portrait 540×960 canvas, rotated on `show()` (`rotate1bpp`, lib/core, tested). Duplicate symbols between the two libraries renamed inside FastEPD (`firmware/tools/fastepd_symbols.py`)
- [x] One-button input: tap / double tap / hold / long hold mapped onto the NEXT/MENU keys (`ClickDecoder`, lib/core, tested); footer chips name the gestures
- [x] UI scale (`kUiScale`): same design at 2×, second UI font set, lists fill the screen, full-screen layouts centred. T5-2.13 screens checked pixel-identical to before
- [x] Partial refresh after deep sleep without RTC copy: the shown page is read back from the card (`display::assumeShown()`)
- [x] Converters: screen presets (`SCREENS` in `layout.py`, `screens` in `bookprep.js`, `--screen` for prep/devpages/web-dev); the reader reports its screen in `/api/info`, the page typesets for it; book upload limit scales with page size; OTA refuses the other chip's image
- [x] `pixi run ui-preview` renders both boards; `fw-dist` adds `t5-47-reader-*.bin`
- [ ] 🧑 Hardware check (if David gets the board): rotation/mirroring, refresh quality and timing, gestures, wake latency, sleep current

## Phase 8 — M5Stack M5PaperS3 and M5Paper (2026-10-13)

David: "add support for the m5 stack" → PaperS3, then "do both the s3 and the original".
Untested on hardware; notes in `docs/hardware-m5paper.md`, checks in `docs/checkpoints.md`.

- [x] Board headers `m5paper_s3.h` / `m5paper.h` from M5Unified/M5GFX pin tables; envs `reader_m5papers3`, `reader_m5paper` (`m5stack_paper` board, PSRAM)
- [x] Canvas backend split from its panel (`panel.h`): FastEPD preset for the PaperS3 (GPIO47 handed back to the SD card after init), own IT8951 driver for the M5Paper (M5GFX protocol, 4-bpp loads, DU/GL16/GC16), SD sharing the IT8951's SPI bus
- [x] Touch: GT911 driver, `TouchTracker` gestures (lib/core, tested), per-screen mapping (`touchKey()`): tap zones and swipes when reading, tappable rows / footer buttons / Go to bar elsewhere; touch UI metrics (bigger rows and buttons), T5 screens pixel-identical
- [x] M5Paper 3-way switch: a PREV button role next to NEXT/MENU
- [x] Power: light sleep between pages (touch INT on the PaperS3 can't wake deep sleep), switch-off when idle/Sleep (PaperS3 PWROFF pulses, M5Paper GPIO2), battery re-read after naps
- [x] Screen id `t5-47` → `4.7in` (shared by three boards); board tag in every image, Wi-Fi updates for another board refused; `fw-dist`/release notes list all four boards
- [ ] 🧑 Hardware check (if David gets one): rotation + touch alignment, IT8951 bring-up, refresh quality, SD on the PaperS3, light-sleep current, power-off

## Phase 9 — Ideas from the Pala One firmware (2026-10-13)

David compared with [pala-one-firmware](https://github.com/PaulLagier/pala-one-firmware)
(the project that inspired this one): "only copy the ideas, not any code". Skipped:
firmware updates from GitHub, apps, to-do list, Heltec hardware. Untested on hardware;
checks in `docs/checkpoints.md` → "Phase 9 features", user guide `docs/usage.md`.

- [x] Browser installer: `pixi run installer` → `out/installer/`, one manifest per board with bootloader/partitions/boot_app0/app at their own offsets, so NVS (settings, positions, statistics) survives; deployed to GitHub Pages by the release workflow, page-only changes by `installer.yml` (firmware of the latest release). First on ESP Web Tools 10.4.0; since 2026-10-14 its own page on esptool-js 0.7.0, whose reset sets DTR and RTS together (0.6, inside ESP Web Tools, couldn't reset David's T5-2.13 into its bootloader on Linux)
- [x] Home Wi-Fi from the page (NVS; password write-only), comes before `secrets.h`
- [x] Bookmarks: up to 100 per book in `/books/.marks/<stem>.txt` (`PageList`, lib/core, tested), Bookmarks screen, ribbon in the status bar, remapped with the position on restyle
- [x] Search on the page: re-typesets the stored original with its stored options, page snippets, page view from `/api/page`, "Read from here" sets the position
- [x] Sleep screen setting: book / cover (optional `T5CV` block after the pages, `docs/t5b-format.md`; from the EPUB in both converters) / pictures (`/sleep/*.bin`, full-screen 1-bpp, made in the page's picture editor: fit/fill, zoom, rotate, brightness/contrast, sharpen, Atkinson / Floyd-Steinberg / ordered / threshold; covers: sharpen + Atkinson, parity-tested JS vs Python) / keep page
- [x] Reading statistics (`ReadingStats`, lib/core, tested): pages, time (≤ 3 min per page), days read, streak; RTC RAM + NVS; clock set from the phone (`/api/time`), kept through power-off by the M5 boards' BM8563 (`rtc_clock.cpp`, `rtc_time` in lib/core, tested)
- [x] Lock: menu item, hold action, lock when asleep; locked presses go back to sleep without a refresh; unlock = the board's hold gesture
- [x] Status bar: full / minimal / hidden
- [x] Reading aids: OpenDyslexic bundled (unmodified WOFF2, OFL with Reserved Font Name), bionic reading (`--bionic`, page checkbox)
- [x] Library folders (one level, `/books/<folder>/`), move/upload into a folder from the page; factory reset from the page (typed confirmation)
- [x] UI language English / Dutch (`i18n.h` table; the page follows the reader)
- [x] Hold gesture remappable (sleep / bookmark / lock / menu); device name shown above the library
- [ ] 🧑 Hardware check: see `docs/checkpoints.md` → "Phase 9 features"

## After 1.0 (releases 1.1.0 on 2026-10-14, 1.2.0, 1.3.0 and 1.3.1 on 2026-10-20)

- [x] Pictures: Atkinson dithering by default (also Floyd-Steinberg, ordered, threshold), sharpening, brightness/contrast in the picture editor; covers sharpened + Atkinson in both converters (parity-tested); contrast measured on the photo only in "Fit"
- [x] Settings → Flip screen: image 180 degrees (rotation 90 <-> 270), the next refresh full; touch and the M5Paper's switch turn along
- [x] Installer on esptool-js 0.7.0 (DTR/RTS set together; ESP Web Tools' 0.6 couldn't reset the T5-2.13 into its bootloader on Linux), "Erase everything" box, Linux section (Snap Chromium `raw-usb`, `dialout`); page-only updates from main (`installer.yml`)
- [ ] 🧑 Flip screen on the T5-2.13 (expected fine: the 1-byte RAM offset is symmetric)
- [x] Sleep screen "picture + book": a square picture (the screen's short side, `kSquareBytes` in `/sleep`, told apart from full-screen ones by size) left / on top, title, author and progress beside it; the editor's *Shape* (full screen / square, starts on Fill); falls back to "book" without square pictures
- [x] Firmware from GitHub on the page: "Install vX" reads `manifest-<board>.json` on GitHub Pages (CORS-open, unlike release downloads), downloads the app image and sends it to `/api/firmware`; checked on load (10 s timeout: no internet in the reader's own network), prominent when newer, hidden when current; e2e test against a fake update site on the dev server, tried against the real Pages (byte-identical to the release's -ota.bin)
- [x] Fix: reading statistics stayed at 0. `ReadingStats`' default member values gave `RtcState` (RTC_DATA_ATTR) a constructor, which ran on every wake and zeroed the statistics before each page turn (and then saved them). Now a trivial struct (all zero = nothing read, `lastDay` <= 0 = none), `static_assert`s on both
- [x] Default "Full refresh: every 20" (was 10): no ghosting to speak of after 20 on the T5-2.13
- [ ] 🧑 Statistics on the T5-2.13: read a few pages over a few wakes, Menu → Statistics and the page's line count them
- [ ] 🧑 "Install vX" from the page with the T5-2.13 on the home Wi-Fi (needs a release after the one that brings it)
- [ ] 🧑 "Picture + book" on the T5-2.13: make a square picture on the page, check the layout and that "pictures" keeps showing only the full-screen ones

## Phase 10 — FireBeetle 2 ESP32-C6 + Waveshare 7.5" (2026-10-26)

David: "add support for the 7.5 inch e-paper display powered by a firebeetle 2
esp32-c6", then "start with just a test script i run here". Hardware and wiring:
`epaper-display-wiring-case-specs.md` (written for ESPHome; three buttons, no SD card).

- [x] Board header `boards/firebeetle_75.h` (`-DBOARD_FIREBEETLE_75`): the spec's pins, bb_epaper `EP75_800x480_GEN2`, portrait 480×800, active-high buttons (`kBtnActiveHigh` in `board.h`), plus a microSD breakout on the panel's SPI bus (GPIO6 MISO, GPIO1 CS: the C6 has one SPI bus, the flash holds no books)
- [x] Hardware test `diag/fb75_test` (env `fb75_test`, `dfrobot_firebeetle2_esp32c6`): battery, button idle levels, bb_epaper buffer = `.t5b` layout, SD page reads, UC81xx probe, full / fast / partial refresh, button log; BUSY trace (`b`: line driven or floating, raw bring-up with bb_epaper's and Waveshare's init) and blind refresh (`w`: fixed waits). Its deep-sleep step hung on David's board and was removed on his request (2026-10-26)
- [x] 🧑 Run `fb75_test` (`docs/checkpoints.md` → "FireBeetle 2 ESP32-C6 + 7.5""), 2026-10-26: `EP75_800x480_GEN2` at 10 MHz, rotation 90 upright, "all looked good"; full refresh 2568 ms, fast 1495 ms, partial 986 ms (+ 228 ms data, both planes); battery 4230 mV; buttons idle low; bb_epaper buffer = `.t5b` layout. BUSY floated at first (a blind refresh changed nothing): a loose connection. Not yet: SD card (none fitted), button log (no presses recorded)
- [x] Reader port (`reader_firebeetle75`, `docs/hardware-firebeetle-75.md`): `display_bbep.cpp` for a page too big for RTC memory (`BOARD_SHOWN_IN_RAM`: the shown image in RAM, the app redraws it after deep sleep as on the 4.7"), no panel power pin (RST/CS held high in deep sleep; the C6 holds single pins), the card on the panel's SPI bus (MISO attached first, the panel's clock set before each write), C6 deep-sleep wake on ext1 "any high" for the three buttons with a PREV wake (`Wake::PrevButton`), active-high buttons in `input.cpp`; screens in `SCREENS` / `screens` / devserver; `fw-dist`, installer (a board missing from the latest release is left off the page-only update), release notes, README, docs. T5-2.13 and 4.7" UI pixel-identical (ui-preview compared)
- [x] Four orientations (David: "allow for rotating any one direction", then "All four, incl. landscape", 2026-10-26): boards that turn (`BOARD_TURNS`) have a second screen a quarter turn away (`kScreens`, `rotationFor()` in `board.h`; `7.5in` 480×800 and `7.5in-landscape` 800×480, both 48,000 bytes a page). Settings "flip" has four options there (*Orientation*; `setOrientationCount()`, tested), the display, UI (`W()`/`H()` in `ui.cpp`), `/api/info` and the converters follow the current screen; books for either are accepted and listed with their screen (device library and page mark the other one, opening it explains; Restyle typesets for the current one, dropping the other shape's size/margin); full-screen sleep pictures per orientation (`/sleep`, `/sleep/7.5in-landscape`). ui-preview renders both (`firebeetle-75`, `firebeetle-75-landscape`); devserver tests and a browser test for a landscape book on a portrait reader
- [x] No card yet (David, 2026-10-27: "no sd card for now ... for now just use flash, later add sd card support. button and sd card should be configurable"): env `reader_firebeetle75_flash` (`BOARD_BOOKS_IN_FLASH`, board tag `firebeetle-75-flash`) with `partitions-fb75-flash.csv`: one 1.9 MB app slot and a 2 MB LittleFS `books` partition (~43 pages of 48 KB; a measured novel is 797 pages, 38 MB, 7.8 MB even deflated, so no compression). All file access through `storage::files()`; `/api/info` `"ota"` (false: no update slot, the page says to flash over USB, `/api/firmware` refuses); no-card texts on the device (no books: room in pages; About: flash free). The page offers the first pages that fit a too-big book (without the original), `prep --max-pages N`; devserver `--no-ota`; tests for both. `fw-dist` adds `firebeetle-75-flash-reader-<v>.bin`
- [x] "Your wiring" at the top of `boards/firebeetle_75.h`: button pins (MENU and PREV may be -1), button type (`BOARD_BUTTONS_ACTIVE_HIGH`, or plain buttons to GND with pull-ups: ext1 "any low", as the C6 has no ext0), card MISO/CS; compile-time checks for a GPIO used twice and buttons outside GPIO0-7 (deep-sleep wake). Deep sleep leaves out pins that can't wake instead of losing the whole ext1 mask
- [x] 🧑 The reader runs on the 7.5" (`reader_firebeetle75_flash`, no card), 2026-10-27: partial page turns work ("partial refreshes are working"). An earlier try that day had every turn full, not explained yet
- [ ] 🧑 The rest of the reader on the 7.5" (`docs/checkpoints.md` → "FireBeetle 2 ESP32-C6 + 7.5"" → "The reader"): partial turns right after a wake, ghosting, deep sleep and the ext1 button wake (the test's first sleep step hung while BUSY was broken), wake-to-image, which landscape way is upright, sleep current; later the SD card

## Phase 11 — Android firmware switcher (2026-11-08)

David: "can you build an android app i can use to switch between the two" (the reader
and ESPHome), choosing USB from the phone, a native app and a full write on every
switch. The FireBeetle's flash build has one app slot, so switching over Wi-Fi can't
work there. `docs/firmware-switcher.md`.

- [x] App `android/` (Kotlin, no libraries beyond the platform): flashes a full ESP32-C6 image over the USB-Serial-JTAG (303A:1001) with the ROM loader protocol, as esptool `--no-stub`: auto-reset into download mode or wait for BOOT + RST, chip check, watchdogs off, partition table compared by MD5 (same layout: data partitions stay; other layout: asks, whole image, blanks `nvs` beyond it), compressed writes, MD5 read-back, skips what's already there, restarts. Two kept files (e-reader, ESPHome), English and Dutch
- [x] Tests (`pixi run android-test`) against a fake ROM loader (NOR flash semantics, reset lines), including the real `reader_firebeetle75_flash` image; `pixi run android-build` -> `out/android/fw-switch.apk` (pixi env `android`: JDK 21, Gradle 9.3; Android SDK from `~/Android/Sdk`)
- [x] A layout change erases every data partition of the new layout beyond the image (was: only `nvs`). Found 2026-11-08: after reader -> ESPHome (own layout) -> reader, the reader mounted its half-overwritten `books` (ESPHome's `nvs` and second app slot lie inside it) and a book read "file too short". Test: the round trip leaves `books` and `coredump` erased
- [x] In the release (from 2.0.3): `release.yml` builds `fw-switch-<version>.apk` (`assembleRelease -PappVersion`, versionCode from the version), signed with the release key from the `FWSWITCH_*` secrets or else the runner's debug key (warning; the notes say so). README and usage.md describe the app
- [x] F-Droid repository (David: "go the fdroid route"): `tools/make_fdroid_repo.sh` (fdroidserver 2.4.5; metadata and a 512 px icon in `android/fdroid/`) makes `fdroid/repo` on GitHub Pages from the release APK, index signed with the `fdroid` key of the release keystore; release.yml (only with the release key; the notes give the link with the fingerprint) and installer.yml (from the latest release). Refuses a debug-signed APK. Tested locally with a throwaway keystore (repo, icons, fingerprint)
- [x] 🧑 Release key: the keystore (`fwswitch` + `fdroid`) and the four `FWSWITCH_*` secrets (David, 2026-11-08; replaced the same day by one with a neutral name, as the certificate is public: releases 2.0.1 and 2.0.2 withdrawn); release 2.0.3 is the first with a signed APK and the F-Droid repository
- [ ] 🧑 On the board: see the checks at the end of `docs/firmware-switcher.md`

## Compressed pages: `.t5b` version 2 (2026-11-08, release 2.0.0)

David, on the flash build's 43 pages: "ill add a card later, for now add compression".
Measured on a 797-page novel (7.5", all pages): PackBits 2.5×, Group5 4.2×, zlib 4.9×
(column order: worse). zlib it is: the browser has `CompressionStream`, Python has
`zlib`, and the firmware needs only a small inflater. The flash build now holds about
170 pages instead of 43; card books shrink as much and send 5× faster.

- [x] Format v2 (`docs/t5b-format.md`): page index after the TOC, each page one zlib stream, cover unchanged; the firmware reads v1 and v2. `lib/core`: `inflater.*` (puff-style, flat output, no window, ~1.8 KB state), `t5b::readIndex/readPage/pageSpan` through a `Reader`; Book, library check, upload check (now the whole `checkBook`), `/api/page` (sends the stored stream, `Content-Encoding: deflate`), ui_preview. No-card "room for ~N pages" counts 10-12 KB a page
- [x] Writers: `t5b.py` (v2 default, level 9; `prep --uncompressed` for firmware up to 1.3.1), `bookprep.js` (`compressPage`/`assembleT5b`, pages compressed as rendered; the page sizes a book after typesetting and sends exactly the pages that fit; the size line is an estimate from four compressed pages), devserver
- [x] Tests: inflater against the system zlib (all levels and strategies, stored/fixed/dynamic blocks, input in 1-byte pieces, every truncation, bit flips), a v2 book from the Python writer read by the C++ code, index and page errors; Python v1/v2 and corrupt files; JS parity by content (zlib levels differ); browser tests with card sizes for compressed books. A 797-page novel: 38.3 MB -> 7.9 MB, every page the same through the C++ reader as through Python, 0.3 ms a page on the PC
- [x] 🧑 Compressed books on the board: David, 2026-11-08: "working"
- [x] Read error screen (David: "stuck in this menu"): says why (the file's contents, or "may be damaged" / "card removed?" when it can't be read), any button goes back to the library, and the book is no longer the last one (a restart reopened it and failed again)
- [x] Short menu without an open book (David: "i cant access the menu to activate wifi if a book is corrupt"): hold MENU in the library opens Library, Statistics, Wi-Fi transfer, Settings, About, Sleep (`kHomeItems`); the library's hold hint says "menu"; About shows "-" for the book
- [x] A part from anywhere (David: "it only asks to store part of the book, but always at the start, make it adjustable"): the page's "Send a part" dialog (chapter list + slider, the preview follows, live "Pages X–Y of N"), `partOf()` gives the part its own contents (`tocEntries` on its pages) and a title with the range (`partTitle`, Python `part_title`); `prep --first-page S`. Tests: CLI, parity, a browser test sending pages 2–3

## Phase 12 — Book server: a Home Assistant add-on (2026-11-11, release 2.1.0)

David: "make a similar ha addon [to COPS], which reads epubs from
/mnt/ha_share/calibre-dedrm/books and serves these to a user from the ereader ...
The choices for font, size, etc. should be device based in the config in ha, the user
from the ereader can just choose which profile and download an ebook."
`docs/book-server.md`.

- [x] Server `bookprep/bookserver.py` (`pixi run book-server`): profiles from the options (screen + bookprep's options; a screen without one gets a default), conversion with bookprep in a subprocess (one at a time, `nice`, progress from `prep --progress`), cache per profile key (options, font contents, a hash of bookprep's code), LRU within `cache_mb`, newest books typeset ahead (`prepare_newest`). Plain-text API for the reader (`T5BOOKS<TAB>1`, tab-separated records): profiles, books (newest / title / author, paged), authors, prepare (busy % / ready / error, parts that fit `room`), download (whole or a part). A page for browsers with download links
- [x] Library `bookprep/library.py`: EPUB/TXT in the folder and below, metadata from Calibre's `<stem>.opf` / `metadata.opf` / the EPUB, "added" from `calibre:timestamp`; a Calibre library nested inside is skipped (David's folder has the DeDRM exports plus `library/` with copies); file names as the page makes them
- [x] Parts without typesetting again: `t5b.part_toc/part_size/write_part/plan_parts` (stored page streams, own contents, `part_title`, cover)
- [x] Add-on `homeassistant/t5books/` (+ `repository.yaml`): `python:3.12-slim`, pinned packages, bundled fonts as static TTF at build (`--fetch-fonts`; Ubuntu from google/fonts, renders the same as conda's), `/share` and `/media` read-only, port 8484, the reader's address in the log (Supervisor API), watchdog, webui, en/nl translations, DOCS.md. bookprep from the release tag, or bundled by `pixi run ha-addon` (local add-on). Built and run with Docker here against David's library: identical `.t5b` to the CLI's. release.yml checks the add-on's version against the tag
- [x] Reader: Menu → Book server (also the short menu; MENU on "No books yet"): home Wi-Fi, profile, Newest / Authors / Titles A–Z (windowed lists), typesetting progress, download with progress, parts list (dot on the part on the reader, starts on the next), "Downloaded: read / more". `src/bookserver.cpp` (HTTP/1.0 client, mDNS for .local), `lib/core/src/catalog.*` (address, replies, HTTP lines, part titles, room; tested), `transfer::installBook` shared with uploads (position moves along only for the same title on a download), `storage::bookDirFor`. Address on the page (⚙ Settings → Book server, `/api/bookserver`, devserver mirror, tests) or `BOOK_SERVER` in secrets.h. Strings en/nl; ui-preview screens 28–37
- [ ] 🧑 Install the add-on on David's Home Assistant (local: `pixi run ha-addon`), set the profiles, enter the address on the reader's page
- [ ] 🧑 On the boards: see "Checks on the board" in `docs/book-server.md` (FireBeetle 7.5" flash build: parts)

## Phase 13 — Faster page turns on the 7.5" (2026-11-13, release 2.2.1)

David: "the firmware feels quite sluggish compared to esphome for example, which is much
snappier". Both run on the same board. Where a page turn went (from the code and the
`fb75_test` timings; the reader itself was not measured, About → "Wake to page" has it):

| Part of a turn, "Sleep after page" on | About |
|---|---|
| Start from deep sleep, settings, panel reset + bb_epaper's init (powers the panel on) | 0.3 s |
| File system, the book, the page on the glass and the new page inflated (30 ms each) | 0.1–0.3 s |
| Old and new image to the panel (bb_epaper turns each a quarter, pixel by pixel) | 0.23 s |
| bb_epaper's partial refresh: reset, power on, its LUT of 31 frames | 0.99 s |
| After the image: the new image sent once more as "old", panel sleep, 50 ms for the buttons | 0.25 s |

So about 1.7–2 s from the press to the page, and a press during the last 1.2 s was lost.
ESPHome stays awake for a minute after a press, acts on the press (not the release),
sends one image and refreshes with the panel's own partial waveform (Waveshare: 0.4 s).

- [x] Partial refresh with the panel's own waveform (`kEpdOtpPartial`, `display_bbep.cpp otpPartialInit()`: ESPHome's sequence); the panel powered off after it; a reset before the next full or fast refresh (the waveform stays forced otherwise)
- [x] No second copy of the image after a partial refresh on this panel (the controller copies new to old itself: bit 3 of register 0x50)
- [x] Buttons read while the panel refreshes (`display::setIdleHook`, `pendingKey`): a press during a refresh turns the next page, also on the T5-2.13. BUSY read every 2 ms instead of every 16
- [x] Light sleep between pages (`BOARD_NAPS_BETWEEN_PAGES`, the M5 boards' `nap()`): no restart, no file system, no old image; deep sleep after the idle time. `power::deepSleep()` clears the nap's timer and GPIO wake-up first
- [x] The flash build no longer counts its free space at every wake (LittleFS walks every block for it)
- [x] About → "Wake to page" counts from the wake (deep sleep or nap) or the key to the image
- [ ] 🧑 On the board: `docs/checkpoints.md` → "Faster page turns" (timing, ghosting, a full refresh after partial ones, light sleep: wake and current) *(2026-11-13, David: "this feels much snappier"; the numbers and the other checks are open)*
- [ ] Still open, by what it would save per turn: act on the press instead of the release for NEXT and PREV (about 0.1 s; NEXT held would no longer mean "back", which PREV does on this board); turn the page a quarter ourselves, eight pixels at a time (0.05 s per image); a table-driven inflater (0.02 s); no bb_epaper init at a wake from deep sleep (0.15 s, the first turn only)

## Phase 14 — Settings backup on the page (2026-11-13, release 2.2.1)

David: "any way to save settings from the web server and upload them later to restore
settings. Particularly handy when reflashing".

- [x] ⚙ Settings → Backup: "Save to file" (`reader-settings-<board>-<date>.json`: the reader's settings by key and option number, name, home network name, book server address, the browser's typesetting choices) and "Restore from file" (only what the file has and this reader knows; a changed language shows at once). In `index.html`, with the existing API
- [x] The home network comes with its password (David: "wifi password and ssid also included"): `GET /api/wifi`, called only for a backup; `/api/info` still has the name only. A file without the password (made by hand): the name is filled in and the page asks for it
- [x] Browser test: save, erase, restore with an unknown setting and a value out of range, a file that isn't a backup (`#backup`, `#restore=<url>` hooks)
- [x] 🧑 On the reader: save, flash with the settings erased, restore *(2026-11-13, David: "tested")*

## Phase 15 — Reading position sync over MQTT (planned 2026-11-15, built 2026-11-20, release 2.3.0)

David: "add mqtt support to sync progress across books ... it should be an option to sync
when connected to a home wifi"; then: "i have mosquitto. drop koreader"; then "implement".
So: our own format on David's Mosquitto (Home Assistant), no KOReader compatibility (its
sync is HTTP/JSON, keyed by the EPUB's MD5, with a place inside the EPUB: the reader has
neither). Only its model is kept: one record per book, synced when a reading session
starts and ends, and a question before the page jumps. `docs/progress-sync.md`.

Measured first (2026-11-15, on the PC, three of David's books typeset for `t5-213` and
`7.5in`, every page of one mapped onto the other and compared with the page that really
holds its first line): by contents entry and fraction within it, T5-2.13 → 7.5"
74-81% the same page, all within one, 0.2 pages off on average; 7.5" → T5-2.13
23-32% the same page, 53-61% within one, 1.4-1.8 off on average (up to 7 early, 3 late).
By the fraction of the whole book: 0.8-2 and 5.7-14 pages off (up to 22). So the record
carries both; the chapter is used when both copies have as many contents entries.

- [x] Measurement above (script in the session's scratchpad, not kept: the numbers are here and in the doc)
- [x] `lib/core/src/position_sync.*`: book key (FNV-1a over the stem, lower-cased), broker address, part titles, place → position and back (whole book and part; rounded so a copy maps onto itself exactly), the record (`T5SYNC<TAB>1`, `position` line), the state file, the decision (publish / ask / seen / nothing, by a rev per book, not the clock), answers (go, stay, in another part), back-off (skip 1, 2, 4, 8, 16 automatic syncs after a failed join). 10 Unity tests
- [x] `lib/core/src/mqtt_packet.*`: MQTT 3.1.1 CONNECT, SUBSCRIBE, PUBLISH, PUBACK, DISCONNECT out, a byte-at-a-time parser in. 3 Unity tests (the spec's length table, byte sequences). Tried against Mosquitto 2.0.20 in Docker (not an automated test): 300 and 1,000 retained records all before the marker, our QoS 1 records acked, a wrong password = CONNACK 5. It found a bug fixed in `syncer.cpp`: a SUBACK and the first records in one TCP read lost the rest of the read
- [x] `src/syncer.*`: one session for every book on the reader (join the home Wi-Fi or use it, mDNS for `.local`, CONNECT, SUBSCRIBE `t5reader/progress/+` and a marker topic, records until the marker comes back, decide, PUBLISH retained QoS 1, PUBACKs, DISCONNECT), `idle` called while waiting (keys into `pendingKey`); state per book in `/books/.sync/<stem>.txt`, removed with the book. `transfer::beginHomeWifi`/`waitHomeWifi` (the join split in two)
- [x] Parts: the book server sends the whole book's contents with the parts (`toc` records; `bookserver.py`, `bookserver.cpp`, test), the reader keeps first page, whole page count and contents at a download; the page sends them after "Send a part" (`POST /api/part`, name with or without its folder; `transfer.cpp`, `devserver.py`, tests, e2e). A part whose place is unknown (made before, or `bookprep --first-page`) isn't synced: its title says it is a part
- [x] Broker on the page: ⚙ Settings → Reading position sync (broker, user, password); `POST`/`DELETE`/`GET /api/mqtt` (`GET` with the password, for the backup only; `/api/info` has broker and user); in the settings backup with the password, as the home Wi-Fi's (my assumption: ask David); `MQTT_BROKER`/`MQTT_USER`/`MQTT_PASSWORD` in `secrets.h`. `devserver.py`, tests
- [x] Setting *Sync position* (off / with Wi-Fi / automatic, key `sync`; devserver's `SETTINGS`); Menu → Sync now (with the setting on and a broker); hooks in `app.cpp`: `enterSleep(true)` (join while the sleep screen refreshes, then the exchange; a press during it wakes the reader up again), the first press after the sleep screen or switching on (`setup()`: join while the page refreshes, `pageShown()`: the exchange, then the question), the book server and Wi-Fi transfer at home (with Wi-Fi). The question (`askSynced()` in `resume()`: "Read on elsewhere / 43% on Keuken / Go to page 212?", NEXT go, MENU stay; in another part: says which page). Strings en/nl; ui-preview 38-44. `kRtcMagic` changed (new RTC fields)
- [ ] Optional: the reader in Home Assistant (MQTT discovery, a state topic with book, percentage, battery). Not done
- [x] `docs/progress-sync.md`, `docs/usage.md`, README, CLAUDE.md, `docs/book-server.md` (`toc`), `docs/checkpoints.md` → "Position sync"
- [ ] Release 2.3.0: `FW_VERSION` and the add-on's `config.yaml` (the add-on needs it for the `toc` records; not bumped yet: the add-on store would offer a version whose tag doesn't exist)
- [ ] 🧑 A user for the readers in Mosquitto; broker entered on both readers' pages; "Sync now" on each
- [ ] 🧑 Two readers, automatic: read on one, let it sleep, wake the other: asked, and the page it goes to is the right one (both ways; the 7.5" flash build with a part, also a place in another part)
- [ ] 🧑 Time and power: how long the join and the exchange take, "Wake to page" with and without sync, Wi-Fi during a panel refresh on the battery (no reset), away from home (no wait after the first failed join). All in `docs/checkpoints.md` → "Position sync"

Open for David: always ask before the page jumps (built so), or go forward without asking
as KOReader can; the broker password in the settings backup (built so, as the Wi-Fi's).

## Phase 16 — Charging indicator (2026-12-13)

David: "add a charging indicator. when charging update the charging state every 3min."

Only the M5PaperS3 has its charger's status on a GPIO (GPIO4, from M5Unified). The
T5-2.13's pin table (schematic) has none, nor do the FireBeetle's and T5-4.7"'s known
pins, nor M5Unified's M5Paper: those tell charging from the battery voltage. A sleeping
reader can't see the cable go in (nothing wakes it), so the bolt comes at the next wake.

- [x] `trackCharging()` in `lib/core/src/policy.*`: charging = a rise of 50 mV over the lowest reading since, below 4150 mV (a charge that ended while asleep isn't one); ends with a 40 mV drop (unplugged) or 20 min without a 10 mV rise (full, or not a charge). State in RTC memory. 6 Unity tests (plug in, slow charger, unplug, charged while asleep, noise and recovery, no battery, clock set back)
- [x] `kChargePin` in every board header (M5PaperS3: 4, the rest -1); `power::chargeStatus()`
- [x] UI: `ui::Battery` (level + charging) instead of a bare percentage; a 5 x 8 bolt beside the battery icon in the status bar, headers, sleep screens and Wi-Fi screen; About: "charging" / "laadt op". The existing ui-preview screens stay pixel-identical on all five boards; new 45-51
- [x] Every 3 minutes while charging, asleep on a page (status bar *full*) or a sleep screen with the battery: deep sleep with a timer (`rtc.chargeCheck`; what is left of the idle timer in `rtc.idleLeftS`), or the nap's light-sleep timer (7.5", M5). A partial refresh only when the bolt, the icon's bars (page) or the percentage (sleep screen) changed; the 7.5" and T5-4.7" redraw the old image first. A press during that refresh is handled as a wake's. `kRtcMagic` changed
- [x] `docs/usage.md`, `docs/checkpoints.md` → "Charging indicator", `docs/hardware-m5paper.md`
- [ ] 🧑 On the boards: does the bolt come and go as it should, and are the thresholds right (`docs/checkpoints.md` → "Charging indicator")

## Phase 17 — PDFs with text (2026-12-13)

David: "explore what the possibilities are for pdf support from the browser", then: "pdf
with text, no scans, internet is acceptable, commandline yes", then "implement". So:
reflow (the text typeset like an EPUB's), not page pictures; two columns left for later.

Tried first, outside the repo (2026-12-13): five PDFs made from two Gutenberg books
(Chromium with running headers, footers and hyphenation; LibreOffice), two full
real-world novels (Planet eBook) and a two-column paper. Reflowed: 0.04-0.06 % of words
wrong, 96-99.5 % of paragraph starts, every heading; the real novels came out right
apart from edition differences (chapters, drop caps, headers gone); two columns don't
work yet. PDF.js read a 438-page book in 2.4 s on the PC; pdfminer.six in 13 s.
pypdfium2 (3x faster) read a broken hyphen glyph as a control character and made twice
the word errors of pdfminer.six, so not that. PDF.js 6.5.438 is ~500 KB gzipped: more
than the T5-2.13's or FireBeetle's free flash, so the page loads it from GitHub Pages.

- [x] `bookprep/pdf.py`: `pdf_lines()` (pdfminer.six: lines with edges, baseline, size; bookmarks; title, author, language) and `reflow()` (furniture out: repeated edge lines, page numbers, symbols, small print; body size, text edges, line pitch; paragraphs by gap, indent or a line that ends early; verse line breaks; words joined across line-end hyphens by the document's own words, else as it mostly does; soft hyphens; 1914-1918; em dashes; drop caps and raised initials; headings by size, over more lines; chapters at three or more bookmarks, else at the headings). `extract()` and the CLI take `.pdf` (a PDF without text or with a password: an error, no traceback)
- [x] `bookprep.js`: `pdfLines()` (PDF.js), `linesFromRuns()`, `reflowPdf()`, `extract(..., { pdfjs })`. Same book of the same lines as Python: checked on the trial's 21 line sets; in `test_pdf_port_matches_python` (Node) on made line sets and the test PDF's, where PDF.js and pdfminer also give the same book
- [x] PDF.js: `firmware/web/pdfjs.json` (legacy build: Promise.try etc. for older phones and Node; tarball SHA-256, each file's integrity), `bookprep/pdfjs.py` (standard library), published on Pages by `tools/make_installer.py` (release.yml and installer.yml; installer.yml also runs on a pin change), embedded pin `/pdfjs.json`, licence note in `licenses.txt`
- [x] The page: `.pdf` in the picker, "Loading the PDF reader…" and page progress, PDF.js fetched with integrity and started from blob URLs (worker from the page's origin), a clear message offline; search and Restyle read a PDF original too; a reader before 2.4.0 refuses a `.pdf` original: the book goes without it. Strings en/nl. Tried over plain HTTP from a LAN address and with PDF.js from another origin (as on the reader)
- [x] Firmware: `.pdf` originals in `/books/.src` (`transfer.cpp`: kinds, MIME, delete); `devserver.py` likewise, and serves PDF.js itself (`pdfjsSite`)
- [x] Book server: `.pdf` in the library (title and authors from the PDF), `pdf` in `code_id()`, pdfminer.six in the add-on's requirements and `pyproject.toml`; pixi env: `pdfminer.six`
- [x] Tests: `test_pdf.py` (reflow cases with their expected book, reading a PDF drawn by `tests/pdfwriter.py`, CLI, library, the pin against npm's package), parity in `test_webport.py`, dev server, the page in headless Chromium (`test_page_reads_a_pdf_with_pdfjs_and_uploads_it`). Firmware +5.5 KB (T5-2.13 86.7 %)
- [x] Docs: `usage.md` ("PDFs"), `book-server.md`, the add-on's `DOCS.md` and option texts, README, CLAUDE.md
- [ ] Release 2.4.0 (`FW_VERSION`, the add-on's version and CHANGELOG): the reader's page has PDF support only from then on; PDF.js reaches Pages with the next installer.yml or release run
- [ ] 🧑 Your own PDFs on the phone, from the reader's page on the home Wi-Fi (`docs/checkpoints.md` → "PDFs")
- [ ] Later, if wanted: two columns (papers), footnotes, PDF page pictures for the 7.5"/4.7" (comics, maths)

---

## Decisions

- Orientation: **landscape 250×122** (≈35–40 chars × ~8 lines). Page format, layout and UI target landscape only.
- Storage: **SD card** (David has one). Books in `/books/*.t5b`. LittleFS only as emergency fallback if SD proves unreliable.

## Open questions for David

1. Exact board version / panel label (Phase 0 answers this)
2. Dutch, English or both as default hyphenation language?
3. Font preference (needs a license that allows embedding/rendering; e.g. a SIL OFL font)

## Risks

| Risk | Mitigation |
|---|---|
| Wrong panel constant can misdrive the panel | Phase 0 panel tester with controller-ID check before any app code |
| Partial refresh broken after deep sleep | Phase 4 spike with 3 fallbacks |
| SD on strapping pins (GPIO2/15) causes boot issues | Test boot with card inserted; LittleFS fallback |
| Only one user button → clumsy UX | Short/long/BOOT mapping; external buttons on free GPIOs in Phase 6. One-button boards: tap/double tap/hold/long hold (Phase 7) |
| Tiny screen readability | Preview PNGs before flashing; tune size/margins in Checkpoint 2 |

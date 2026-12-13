# Hardware checkpoints: what to run when the board arrives

Everything is written and builds. The T5-2.13 (V2.3.1) runs since 2026-10-13
(Checkpoint 0 and the refresh part of Checkpoint 1 done, see `docs/hardware.md`); the
other boards have never run.
Work top to bottom. Each step says what to send back; results go into
`docs/hardware.md` → "Checkpoint results".

General:

- **Remove the SD card before flashing** (GPIO2 strapping pin). If an upload
  won't start: hold BOOT, tap RST, release BOOT.
- Serial output: `pixi run fw-monitor` (115200 baud). Copy-paste the relevant lines.

## Checkpoint 0: identify the hardware

1. Read the label on the display's ribbon cable (e.g. `DEPG0213BN`, `GDEM0213B74`) and
   the board version printed on the PCB (V2.3.1 / V2.4).
2. `pixi run fw-flash panel_tester`, then `pixi run fw-monitor`.
   - It prints `CONTROLLER-ID: SSD16xx` (or UC81xx) and a candidate list.
   - Each candidate draws a test screen: full refresh, 5 partial updates (counter
     bottom right), a fast refresh. Press USER (GPIO39) for the next candidate,
     BOOT to repeat, or type `n`, `r`, `0`-`9`, `c` (clear) in the monitor.
   - **Send:** the CONTROLLER-ID line, all `RESULT ...` lines, and which candidate
     looks right (sharp text, complete border, no stripes or noise).
3. `pixi run fw-flash button_test`: press each button short, long and rapidly.
   **Send:** the log (idle levels, press/release lines). Any "extra(..)" lines mean a
   4-button variant.
4. `pixi run fw-flash sd_test` with the card out, then insert a FAT32 card and press
   RST. **Send:** the `BUS:`, `MOUNT:`, `CARD:`, `4K:`, `RANDOM READ` and `RESULT` lines,
   and whether the board boots normally with the card in.

I then set the panel constant and pins in `firmware/include/boards/t5_213.h`.

## Checkpoint 1: calibration and ghosting

`pixi run fw-flash calibration`, monitor open.

1. Check the calibration page: border complete on all four sides with ticks, corners
   TL filled square / TR hollow square / BL triangle / BR cross, arrow pointing at
   the edge you want as "top", staircase `\\\\\\\\` (not `////`).
   - Arrow points down? Hold NEXT (long press) to flip rotation 90 ↔ 270.
   - **Send:** photo of the screen, the rotation that is upright, timing lines.
2. Short press NEXT: ghosting test, 30 partial updates alternating two text pages,
   step counter bottom right, then a 10 s pause and one full refresh.
   **Send:** after how many partial updates the ghosting bothers you (that becomes the
   default "Full refresh: every N"), and the "partial refresh average" line.
3. Short press MENU: fast refresh timing. **Send:** the timing line.

## Checkpoint 2: font (no board needed) — done

Decided 2026-10-12: **Ubuntu Regular 13 px**, threshold rendering, default margins.
These are bookprep's defaults, so `pixi run prep book.epub` needs no font options.
The rest of this section is for revisiting the choice later.

Look at `out/checkpoint2/font-comparison.png` and `font-comparison-mono.png`, or make
your own with any fonts and book:

```bash
pixi run font-sheet book.epub --font a.ttf --font b.ttf --sizes 11 12 13 --mono --out out/sheet.png
```

**Send:** font, size, threshold vs mono, and margin wishes. Then convert a book:

```bash
pixi run prep path/to/book.epub --font path/to/font.ttf --size 12 --mono --preview
```

Copy `out/<book>.t5b` to `/books/` on the SD card. `out/devpages.t5b` (calibration
page + 2 text pages) is a quick test book.

## Checkpoint 3: reading

`pixi run fw-flash reader`, card with `/books/*.t5b` inserted after flashing.
For this first test set Menu → Settings → "Sleep after page: off" so the serial
monitor keeps working; it logs every page with refresh type and timing.

**Send:** latency feel, ghosting, legibility of text and status bar, anything odd in
the menus (Chapters, Go to %, Library, Settings, About).

## Wi-Fi transfer (after Checkpoint 3)

1. Menu → Wi-Fi transfer. Scan the first QR code with a phone: it should join
   `T5-Reader-XXXX`. The screen should switch to the second QR code by itself.
2. Scan it (or open `http://192.168.4.1` and type the code). Upload a `.t5b`, try a
   non-book file (must be refused), delete a book. Watch the e-ink event line.
3. From the phone: drop an EPUB, try a few fonts and sizes in the preview, "Upload to
   reader". Open it on the reader. Then "Restyle" it with another size: the reading
   position should land in about the same place. Add a font of your own.
3. Optional: "Update firmware" with `t5-reader-<version>-ota.bin` from
   `pixi run fw-dist`; also try the merged `t5-reader-<version>.bin` (must be refused
   with "Magic byte is wrong").
4. MENU on the reader: back to the library, new books listed.
5. Full card (a small or nearly full card): "On the reader" shows the free space and
   the bar; a book that doesn't fit is refused straight away with "Not enough space on
   the reader" (nothing is sent). Settings → About shows the free card space too.

**Send:** anything that didn't work, upload speed for a big book (serial log shows
sizes), and whether the phone complained about "no internet".

## Checkpoint 4: power

Set "Sleep after page: on" (default). Each page turn is now a wake from deep sleep.

1. For each Settings → "Wake refresh" value (`rewrite`, `retain`, `full`): turn ~15
   pages forward and back. **Send:** which give clean partial updates, the
   `page ... at N ms` lines (time from wake to image, excluding ~0.2-0.3 s boot), and
   whether `retain` shows garbage (the controller lost its RAM).
2. Sleep current: measure in series with the battery (USB unplugged) while a page is
   shown, for `rewrite` and `retain`. LilyGo measured ~30 µA on V2.4.
3. Long-press feel: is 600 ms right? (Settings → Long press.)
4. Wake via BOOT while a page is shown must open the menu, not download mode.
5. Idle: leave it 10 min after a page turn; the sleep screen should appear.

## T5-4.7" S3 (second board, if you get one)

No diagnostic sketches for this board: the reader itself is the test. Results go in
`docs/hardware-t5-47.md` → "Checkpoint results".

1. `pixi run fw-flash reader_t547` (no port? hold BOOT, press RST, release BOOT),
   then `pixi run fw-monitor`. Card with `/books/*.t5b` made for this screen:
   `pixi run prep book.epub --screen 4.7in`, or Wi-Fi transfer (the page typesets
   for the screen the reader reports).
2. First screen: is it upright with the USB port where you want "down", and not
   mirrored? If not, change `kEpdRotation` (90/270) in `boards/t5_47_s3.h`, or tell
   me about the mirroring. **Send:** a photo.
3. Settings → "Sleep after page: off". Turn pages by tapping: the serial log shows
   `page ... full/partial refresh, data N ms, refresh N ms`. **Send:** the lines,
   ghosting after how many partial turns, and how tap / double tap / hold / long hold feel.
4. "Sleep after page: on": each tap wakes the chip. **Send:** the `page ... at N ms`
   lines (wake to image) and whether the first turn after waking is partial and clean
   (the reader rebuilds the old page from the card for that).
5. Leave it asleep with a page shown and measure the current in series with the
   battery (LilyGo: ~380 µA). About → Battery should read about the cell voltage.

## M5PaperS3 / M5Paper (if you get one)

The reader itself is the test here too. Results go in `docs/hardware-m5paper.md` →
"Checkpoint results". Books: the same as for the T5-4.7" (`--screen 4.7in`, or Wi-Fi).

1. `pixi run fw-flash reader_m5papers3` (or `reader_m5paper`), `pixi run fw-monitor`.
   M5Paper: the log should show `IT8951: panel 960x540, image buffer at 0x...`.
2. First screen upright, not mirrored? Tap the top-left corner of a menu: does the
   top row react? If the image is upside down, flip `kEpdRotation` and `kTouchFlip`
   together in the board header. **Send:** a photo and what reacted where.
3. M5Paper: which end of the switch is "down" (should turn to the next page)?
4. Settings → "Sleep after page: off". Turn pages (tap, swipe), open menus, tap rows,
   use the footer buttons. **Send:** the `page ...` log lines, ghosting, and anything
   that is hard to hit with a finger.
5. "Sleep after page: on" (light sleep between pages): page turns should still be
   quick and partial. **Send:** the feel, and whether a stray touch keeps it awake.
6. Menu → Sleep on battery: the device should switch off; the power button
   (M5Paper: the switch) brings it back at the same page. PaperS3: also check the SD
   card works (its CS pin is shared with the display driver at start-up).
7. Open the Wi-Fi page once (sets the clock), read a few pages, switch off, switch on:
   Menu → Statistics should still show "Today" (the clock chip kept the time; the log
   shows `clock: ... from the RTC`). **Send:** what it shows.

## FireBeetle 2 ESP32-C6 + 7.5"

Home-built board (`docs/hardware-firebeetle-75.md`): FireBeetle 2 ESP32-C6, Waveshare
7.5" HAT V2, three Gravity buttons, optionally a microSD breakout. Results go in that
file → "Checkpoint results". Pins of the buttons and the card, and the button type:
"Your wiring" at the top of `firmware/include/boards/firebeetle_75.h`.

**SD card (not in the spec, optional).** A 7.5" page is 48 KB, a book 10-40 MB. Without
a card, `reader_firebeetle75_flash` keeps the books in the flash: room for about 43
pages, and no Wi-Fi updates (one app slot). With a card, `reader_firebeetle75`: a 3.3 V
microSD breakout (no 5 V regulator or level shifter) on the panel's SPI bus, as the C6
has only one: CLK → GPIO23, DI/MOSI → GPIO22, DO/MISO → **GPIO6** (D12), CS →
**GPIO1** (D6), VCC → 3V3 bus, GND. The rest of the spec's wiring stays.

### Hardware test (done 2026-10-26, except the card and the button log)

1. `pixi run fw-flash fb75_test` (no port? hold BOOT, press RST, release BOOT), then
   `pixi run fw-monitor`. If the start-up lines are missing, type `s`.
2. Start-up lines: `BATTERY` (compare with a multimeter on the cell), `BUTTON ...
   idle LOW  ok` for all three, `LAYOUT ... matches`, `SD: ...`, `CONTROLLER-ID:
   UC81xx`. Step 1 starts by itself. If BUSY stays low (`not a UC81xx?`, or `TIMEOUT`):
   type `b` for the BUSY trace and `w` for a blind refresh, and check the connections
   (on David's build: a loose one).
3. Steps, one per NEXT press: 1 full refresh, 2 fast, 3 five partial refreshes, 4 a
   log of every press with its duration (short, long, rapid).
4. With the card fitted: the `SD:` line shows its size and the average 48 KB page read.

### The reader

1. Without a card: `pixi run fw-flash reader_firebeetle75_flash`; with one:
   `pixi run fw-flash reader_firebeetle75`. Then `pixi run fw-monitor`. Books: Wi-Fi
   transfer (the page typesets for the orientation the reader is in; without a card
   it asks which part to send), or `pixi run prep book.epub --screen 7.5in`
   (`--max-pages 180` without a card) and upload the `.t5b` on the page (with a card:
   or copy it to `/books`). **Send:** the start-up lines (`flash: ... KB` or
   `card: ... MB`), or what the screen says. The first start of the flash build formats
   the books partition (a few seconds).
2. Turn pages with NEXT (short: next, long: previous) and PREV; HOME opens the menu.
   **Send:** the `page ... refresh` lines, and ghosting after how many partial turns
   (Settings → Full refresh, default every 20). *Partial turns work (2026-10-27).* The
   USB port is gone while the chip sleeps: for the serial log, Sleep after page off.
3. "Sleep after page: on" (default): each press wakes the chip. **Send:** whether every
   button wakes it, the `page ... at N ms` lines (wake to image), and whether the first
   turn after waking is partial and clean (the old page comes from the card or flash).
4. Settings → Orientation → landscape: the menus turn. The open book (portrait) can't
   follow: the library opens, the book is marked "portrait". Make a landscape book
   (the page's Restyle, or `--screen 7.5in-landscape`) and read it. **Send:** which
   landscape way is upright (landscape or landscape 180°), and how it reads.
5. Leave it asleep with a page shown and measure the current in series with the cell
   (FireBeetle alone: 36 µA; the HAT and the card add to it). About → Battery should
   read about the cell voltage.

### Faster page turns (2026-11-13)

*David, the same day, on the board: "this feels much snappier". So the new partial
refresh and the wake from light sleep work; the numbers and the checks below are open.*

Before flashing, with the firmware that is on it: Menu → About, and note "Wake to
page". Then flash `reader_firebeetle75_flash` and:

1. Turn a few pages. **Send:** About → "Wake to page" after a turn (now counted from
   the wake to the image), and whether a partial turn looks as clean as before. With
   Sleep after page off and the serial monitor: the `page ... refresh N ms` lines
   (bb_epaper's partial was 986 ms).
2. Press NEXT twice quickly, the second time while the page still changes: two pages
   should turn.
3. Twenty turns, then a chapter change or the 20th turn (a full refresh): it should
   flash and come out clean. If a "full" refresh doesn't flash, or a partial one
   flashes: **send** which.
4. Open the menu and move through it: each step should show in about half the time.
5. Leave a page for the idle time (Settings → Idle sleep, shortest): the sleep screen
   comes; a press brings the book back (slower, once).
6. Current in series with the cell while a page is shown, right after a turn (light
   sleep), and after the sleep screen (deep sleep).

If turns don't work at all: `kEpdOtpPartial = false` and `BOARD_NAPS_BETWEEN_PAGES`
removed in `boards/firebeetle_75.h` bring back the old partial refresh and the deep
sleep after every page, one at a time.

## Compressed pages (`.t5b` version 2, firmware 2.0.0) — works (2026-11-08)

Books made now are compressed (about 5× smaller); older books still open.

1. Flash the new firmware, send a book from the page (it typesets a compressed one) and
   read it. **Send:** whether page turns feel as fast as before, and any `book: page N:`
   line on the serial monitor (a page that didn't inflate).
2. Open a book from before (version 1) and turn a few pages: it should read as before.
3. FireBeetle without a card: the no-books screen says about 170 pages. **Send:** how
   many pages of a real book the page offers to send ("Only the first N of M").

## Phase 9 features (any board, after Checkpoint 3)

Untested features from the Pala One ideas (`PLAN.md` Phase 9). Each is quick to try;
**send** whatever doesn't behave as `docs/usage.md` describes.

1. **Installer:** install from <https://daafip.github.io/esp32-ereader/> (or
   `pixi run installer`, then serve `out/installer/` over https or `localhost`) with
   "Erase device" unticked: settings, positions and bookmarks must survive.
   T5-2.13: is the bootloader at `0x1000` accepted, does it boot?
2. **Bookmarks:** Menu → Bookmarks → "Bookmark this page", the ribbon in the status
   bar, jump back from the list. Set the hold gesture to "bookmark" and try it.
3. **Lock:** Menu → Lock. Every press except the unlock gesture is ignored; on the
   T5-2.13 a NEXT press while locked must not change the screen (it goes back to
   sleep straight away). Settings → Lock when asleep: on, then Menu → Sleep.
4. **Sleep screens:** each of book / cover (a book added from the page with "Cover")
   / pictures (add two on the page; they alternate) / keep page / picture + book
   (add two square pictures, Shape: square; they alternate beside the title, and
   "pictures" still shows only the full-screen ones).
5. **Status bar:** full / minimal / hidden; legibility of the padlock and ribbon.
6. **Language:** Nederlands. Any text cut off or missing accents?
7. **Statistics:** open the Wi-Fi page (sets the clock), read, check Menu →
   Statistics and the page's line. T5: does the clock survive deep sleep overnight?
8. **Page features:** home Wi-Fi from ⚙ Settings (the reader joins it next time),
   name, folders (upload into one, move a book), Open + search + "Read from here",
   restyle keeps bookmarks, factory reset (wipes the card's books and the settings).

## Position sync (Phase 15: MQTT)

Needs Mosquitto in Home Assistant with a user for the readers, and two readers with the
same book from the same EPUB (`docs/progress-sync.md`). Tried on the PC against
Mosquitto 2.0.20 (packets, 1,000 retained records before the marker, login refused = 5);
not on a board yet.

1. **Set up:** on both readers' pages: broker, user, password, a name; *Sync position*
   automatic. Menu → Sync now on each: "Position synced", "n sent". In
   Home Assistant (MQTT → Configure → Listen to
   `t5reader/#`) a retained record per book read.
2. **Wrong password:** "MQTT login refused"; wrong address: "MQTT broker unreachable";
   any key back to the book.
3. **Two readers:** read 20 pages on the T5-2.13, let it sleep (the sleep screen comes,
   then a few seconds of Wi-Fi). Wake the 7.5": the page first, then "Read on elsewhere
   ... Go to page n?". NEXT: is it the right text (a page or so early is expected the
   other way round, from the 7.5" to the T5-2.13)? Then the other way, and MENU (stay):
   the other reader asks next.
4. **Parts (7.5" without a card):** a book in parts from the book server; read further
   on the T5-2.13 than the part goes: "in another part: page n"; download that part: the
   question comes when it opens, and it lands on the right page.
5. **Away from home** (home Wi-Fi off, or the router unplugged): wake and sleep a few
   times: the first time about 8 s of Wi-Fi, the next ones skipped (serial log:
   `sync:`); back home, it syncs again.
6. **Time and power:** serial log `sync: Wi-Fi after n ms`, `sync: done after n ms` at
   both ends of a session; About → Wake to page with and without sync
   (should be the same); on the battery, Wi-Fi joining while the panel refreshes: no
   reset (brown-out) on the T5-2.13.
7. **A press during the sync:** right after the sleep screen appears: the reader wakes
   up again; right after the page appears: the page turns once the sync is done.
8. Dutch: the question with a long reader name on the T5-2.13 (ui-preview 41-44 say it
   fits).

## Charging indicator (Phase 16)

Not tried on a board yet. Only the M5PaperS3 reads a charger pin (GPIO4); the other
boards guess from the voltage (`trackCharging()` in `lib/core/src/policy.*`: a rise of
50 mV over the lowest reading means charging; it ends with a 40 mV drop, or 20 min
without a 10 mV rise). Those numbers are guesses. The serial log has
`battery n mV` at every wake and `charge check: ...` every 3 minutes while charging.

1. **Plug in while reading** (status bar *full*), at about 50-80 %: turn a page. Does
   the bolt come at once, or how many pages / minutes later? **Send:** the `battery`
   lines from before and after plugging in (how far the charge current lifts the
   reading: with a slow charger it may stay under 50 mV).
2. **Asleep on the page and on the sleep screen:** every 3 minutes a `charge check`
   line; the sleep screen's percentage goes up with a partial refresh, no flashing. The
   7.5" redraws the old image first (serial: a partial, not a full refresh).
3. **Full:** leave it charging until the charger's LED says full: the bolt should go
   within about 20 minutes of that, and the 3-minute wakes stop (no more
   `charge check` lines).
4. **Unplug mid-charge:** the bolt goes at the next check. **Send:** the `battery`
   lines around it (the drop when the current stops).
5. **No false bolt:** a normal day of reading, Wi-Fi transfer and sync on battery,
   and a reader charged overnight, unplugged and woken in the morning: no bolt.
6. **Cost:** a check that changes nothing is a wake of about a quarter of a second
   (T5-2.13). Fine while on the charger; it must not go on after unplugging.

## PDFs (Phase 17)

Needs firmware 2.4.0 (the page with PDF support) and PDF.js on GitHub Pages
(`pdfjs/6.5.438/`, put there by installer.yml or release.yml). Until then:
`pixi run web-dev --lan` on the PC (it serves PDF.js itself) shows the same page.

1. **Your own PDFs**, on the phone, the reader on the home Wi-Fi: novels, a report, a
   manual. Is the text right, are paragraphs and chapters where they should be, are
   running headers and page numbers gone? **Send:** a PDF that comes out wrong (or what
   went wrong: a header left in, paragraphs run together, a hyphen kept or lost).
2. **Speed:** a long PDF (300+ pages) on the phone: how long "Reading the PDF" takes.
3. **Offline:** the phone in the reader's own network: the page says PDF.js needs the
   internet, nothing hangs.
4. **Restyle and search** a PDF book from the list (the original is on the card).
5. **Book server:** a PDF in the library folder: listed with its title and author,
   typeset and downloaded like an EPUB.
6. **A scan or a password:** the page says so ("no text in this PDF", "needs a
   password").

## Book server (Phase 12: Home Assistant add-on)

Needs the add-on running (`docs/book-server.md` → "Installing the add-on") and home
Wi-Fi on the reader.

1. **Address:** the add-on's log shows `Address for the reader ...`; enter it on the
   reader's page (⚙ Settings → Book server). A wrong one: "Book server unreachable",
   any key back.
2. **Lists:** Menu → Book server: profiles (if several for the screen), Newest /
   Authors / Titles A–Z; scroll past the first 40 books (the reader fetches more);
   books already on the reader have a dot.
3. **A book:** "Typesetting" counts up (hold MENU: back to the list, the add-on goes
   on), "Downloading", "Downloaded": NEXT opens it at page 1, MENU back to the list.
   Download it again with another profile: replaced, position moved along.
4. **FireBeetle 7.5" without a card:** a novel offers "Too big: choose a part"; part 1,
   read a little, then part 2: it replaces part 1 (removed first for the room), the
   list then starts on part 3 with a dot on part 2, each part has its own position.
5. **Sleep:** idle in the lists until the sleep screen; Wi-Fi off (current back to
   normal), the book reopens on the next press.
6. Dutch: any text cut off on the T5-2.13 (ui-preview 33-37 say it fits)?

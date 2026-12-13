// Screens drawn into the display framebuffer (call display::show() afterwards).
//
// Designed for the 250x122 T5-2.13, Ubuntu throughout; other boards draw the same
// design at kUiScale (board header) with their own font set, lists get as many
// rows as fit, and full-screen layouts are centred vertically.
//   reading  book page, status bar in the bottom 14 rows: a thin reading-progress
//            line, chapter left, page/percentage and battery right
//   lists    title + hairline, rows of 17 px with a rounded selection pill,
//            right-aligned values, chevrons, slim scrollbar, key-chip footer
//   messages icon, headline, body: no chrome
#pragma once

#include <stddef.h>
#include <stdint.h>

#include "i18n.h"
#include "menu.h"
#include "settings.h"

namespace ui {

// List rows that fit on the screen (5 on the T5-2.13).
int menuRows();

// One list row: label left, optional detail right, optional chevron.
struct Item {
  char label[96] = "";
  char detail[32] = "";
  bool chevron = false;  // opens another screen
  bool current = false;  // dot before the label (current chapter / book)
};
using ItemFn = void (*)(int index, Item &item, void *ctx);

// Footer hint: [KEY] action (hold) holdAction, for the NEXT or MENU role.
// The chips name the board's gestures: NEXT / MENU and "hold" with two buttons,
// TAP / HOLD and "2x" / "long" with one (see input.h). Touch boards draw the
// actions as buttons instead ([open] (back)), tappable via hit().
// kArrowDown / kArrowUp as an action draw an arrow instead of text.
constexpr const char *kArrowDown = "\xE2\x96\xBC";  // U+25BC
constexpr const char *kArrowUp = "\xE2\x96\xB2";    // U+25B2
enum class Button : uint8_t { None, Next, Menu };
struct Hint {
  Button button;
  const char *action;
  const char *holdAction;  // long press (one button: double tap / long hold); nullptr if none
};

enum class Icon : uint8_t { Card, Book, Battery, Warning };

// The battery in headers, the status bar and the sleep screen: the level (pct < 0:
// unknown, e.g. USB power without a cell: nothing drawn) and, while charging, a bolt
// beside the icon. A percentage alone converts: not charging.
struct Battery {
  int pct;
  bool charging;
  Battery(int percent = -1, bool isCharging = false) : pct(percent), charging(isCharging) {}
};
// What the small battery icon shows of a level: its bars (0-10), -1 for none. Two
// levels with the same bars look the same on a page's status bar.
int batteryBars(int pct);

// Touch boards: what is under (x, y) on the screen drawn last (rows, footer
// buttons, the Go to position bar). Kind None: nothing.
struct Hit {
  enum Kind : uint8_t { None, Chip, Row, Bar };
  Kind kind = None;
  Button button = Button::None;  // Chip: the role it stands for
  bool second = false;           // Chip: the second (long-press) action
  int row = -1;                  // Row: list index
  int percent = 0;               // Bar: position along the bar
};
Hit hit(int x, int y);

// Status bar over the bottom rows of a book page. Full: progress line, chapter,
// page/percentage, battery (with the bolt while charging). Minimal: progress line and
// percentage. Hidden: blank.
// A ribbon marks a bookmarked page; a padlock and the unlock hint a locked reader.
struct StatusView {
  const char *chapter = "";
  uint32_t page = 0;
  uint32_t pageCount = 0;
  Battery battery;
  StatusBarMode mode = StatusBarMode::Full;
  bool bookmarked = false;
  bool locked = false;
};
void statusBar(const StatusView &v);

// "hold MENU to unlock" in the board's words.
const char *unlockHint();
// The board's name for the hold gesture while reading (Settings label):
// "Hold MENU", "Long hold" (one button) or "Long press" (touch).
S holdSettingLabel();

void menu(const char *title, const ListModel &model, ItemFn item, void *ctx, Hint left,
          Hint right, Battery battery);

// Label/value rows (About).
void details(const char *title, const char *const *labels, const char *const *values, int count,
             Hint left, Hint right, Battery battery);

// Large value with a progress bar and a caption (Go to position).
void valueEditor(const char *title, const char *value, const char *caption, int percent, Hint left,
                 Hint right, Battery battery);

// Full-screen state: icon, headline, up to two lines, small hint at the bottom.
void message(Icon icon, const char *headline, const char *line1, const char *line2,
             const char *hint);
// Same, with key chips at the bottom instead of a hint.
void message(Icon icon, const char *headline, const char *line1, const char *line2, Hint left,
             Hint right);

// 1-bpp image (MSB first, 1 = white), e.g. a book cover.
struct Bitmap {
  const uint8_t *bits = nullptr;
  int w = 0, h = 0, stride = 0;
};

// Sleep screen "book": title, author, progress, with the cover if there is one
// (left of the text on landscape screens, above it on portrait ones). "Picture +
// book": a square picture instead, edge to edge at the left / top.
struct SleepView {
  const char *title = nullptr;
  const char *author = nullptr;
  int percentRead = -1;  // < 0: no book
  Battery battery;
  Bitmap cover;          // bits == nullptr: none
  Bitmap picture;        // square sleep picture at the left/top edge, info beside it
  bool locked = false;   // padlock top left
};
void sleepScreen(const SleepView &v);
// Padlock in the top left corner (over a sleep picture).
void lockBadge();

// "Press any button to try again", in the board's words.
const char *retryHint();

// Wi-Fi transfer: QR code left, step + instructions right.
struct WifiView {
  const char *qr;  // QR payload (Wi-Fi join string or page URL)
  int step;        // 1 = join the network, 2 = open the page
  const char *headline;
  const char *label1;
  const char *value1;
  const char *label2;
  const char *value2;
  const char *event;  // last upload/delete, or ""
};
void wifiScreen(const WifiView &v, Hint left, Hint right, Battery battery);

}  // namespace ui

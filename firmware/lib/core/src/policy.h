// Small decision functions: refresh mode, battery level, charging.
#pragma once

#include <stdint.h>

enum class Refresh : uint8_t { Full, Fast, Partial };

// Partial refresh for page turns; a full refresh to clear ghosting every
// `fullEvery` partials (0 = never forced), on a chapter change, or when the
// "old" image needed for a partial update is unknown.
Refresh decideRefresh(bool wantPartial, bool chapterChanged, bool shownValid,
                      uint16_t partialsSinceFull, uint8_t fullEvery);

constexpr uint32_t kBatteryLowMv = 3400;    // show the low-battery screen and stop
constexpr uint32_t kBatteryEmptyMv = 3300;  // 0 %

// LiPo voltage under light load -> 0..100 %.
int batteryPercent(uint32_t mv);

// Charging, told from the battery voltage (boards without a charger status pin; read
// at each wake, before any load). Charging lifts the voltage at once (the current
// through the cell's resistance) and then keeps raising it; without a charger it only
// falls. So: a rise of kChargeRiseMv over the lowest reading since means charging,
// unless the cell is about full by then (a charge that ended while the reader slept).
// It ends with a drop of kChargeDropMv (unplugged), or when the voltage has not risen
// by kChargeStepMv for kChargeQuietS (full: the charger holds 4.2 V, then stops; or a
// rise that wasn't a charge).
constexpr uint32_t kChargeRiseMv = 50;
constexpr uint32_t kChargeStepMv = 10;
constexpr uint32_t kChargeDropMv = 40;
constexpr uint32_t kChargeQuietS = 20 * 60;
constexpr uint32_t kChargeFullMv = 4150;  // about 95 %: a rise to here isn't a charge

// Kept in RTC memory: no constructor (all zero = nothing known yet, as after power-on).
struct ChargeTracker {
  uint16_t baseMv;  // not charging: the lowest reading since (0 = none yet)
  uint16_t stepMv;  // charging: the reading of the last rise by kChargeStepMv
  uint32_t stepAt;  // ... and when (seconds)
  bool charging;
};

// One reading: mv (0 = no battery) at `now` (seconds, on a clock that runs through
// sleep). Returns whether the battery is charging.
bool trackCharging(ChargeTracker &t, uint32_t mv, uint32_t now);

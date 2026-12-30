// User settings: what they are, how they are stored (key=value text), and how they turn
// into the signal-processing configuration. Portable C++ (host-tested).
#pragma once
#include <stddef.h>
#include <stdint.h>

#include "dsp.h"
#include "power.h"

enum class Projectile : uint8_t { Paintball = 0, Dart = 1 };
enum class Sensitivity : uint8_t { Low = 0, Normal = 1, High = 2 };
enum class Units : uint8_t { Fps = 0, Mps = 1 };
enum class Reading : uint8_t { Muzzle = 0, Chrono = 1 };
enum class Mount : uint8_t { Downrange = 0, Barrel = 1 };

// The ink packs in art.h, in the same order, then "surprise": a new pack for every string.
constexpr uint8_t INK_PACKS = 5, INK_SURPRISE = INK_PACKS, INK_CHOICES = INK_PACKS + 1;

struct Settings {
  Projectile proj = Projectile::Paintball;
  Sensitivity sens = Sensitivity::Normal;
  Units units = Units::Fps;
  Reading reading = Reading::Muzzle;
  Mount mount = Mount::Downrange;
  float dist_ft = 3.0f;        // downrange: muzzle to radar
  float offset_mm = 40.0f;     // beside the barrel: bore line to the middle of the antenna
  float ahead_mm = 20.0f;      // beside the barrel: muzzle in front of the antenna
  bool auto_read = false;      // always measuring, no need to hold READ
  bool wifi = true;
  float cal = 1.0f;            // multiplies every speed (radar frequency tolerance)
  float batt_cal = 1.0f;       // multiplies the battery voltage
  float k_paintball = 0.022f;  // drag constants, 1/m (dv/dx = -k v)
  float k_dart = 0.098f;
  uint16_t backlight_s = 120;  // screen timeout, 0 = always on
  uint16_t auto_off_min = 15;  // switch off after this long without use, 0 = never
  uint16_t radar_hold_s = 60;  // keep the radar powered this long after measuring, 0 = always
  char wifi_pass[24] = "";     // empty = open network; otherwise 8+ characters (WPA2)
  uint8_t ink = 0;             // colours of the screen and the phone page
  char pet_name[13] = "Chrony";
  uint32_t fed = 0;            // shots the squid has heard in its life: it grows on them
};

// Names used in the settings file, the web API and on screen.
const char* projectileName(Projectile p);   // "paintball" / "dart"
const char* projectileLabel(Projectile p);  // "Paintball" / "Half dart"
const char* sensitivityName(Sensitivity s);
const char* unitsName(Units u);
const char* readingName(Reading r);
const char* mountName(Mount m);
const char* inkName(uint8_t ink);
// The pack a string is drawn in: the chosen one, or with "surprise" one that depends on the string.
uint8_t inkPack(const Settings& s, uint16_t string_id);

// Set one setting from text. Returns false (and changes nothing) for an unknown key or a
// value out of range.
bool settingsSet(Settings& s, const char* key, const char* value);

// Room for the longest settings file and settings JSON there can be, with some to spare.
constexpr size_t SETTINGS_TEXT_MAX = 768, SETTINGS_JSON_MAX = 768;

// Whole settings as key=value lines. Returns the length written (truncated to n - 1).
size_t settingsToText(const Settings& s, char* out, size_t n);
// Apply key=value lines; unknown or bad lines are skipped. Returns the number applied.
int settingsFromText(Settings& s, const char* text);

// Settings as a JSON object (no surrounding whitespace). Returns the length written.
size_t settingsToJson(const Settings& s, char* out, size_t n);

float dragConstant(const Settings& s, Projectile p);
dsp::Config toDspConfig(const Settings& s);
PowerConfig toPowerConfig(const Settings& s);

// Speed in the user's units.
inline float toUserUnits(const Settings& s, float mps) {
  return s.units == Units::Fps ? mps * dsp::FT_PER_M : mps;
}

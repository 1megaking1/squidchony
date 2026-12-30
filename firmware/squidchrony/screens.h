// What the 320x240 screen shows, and how to paint it.
//
//   +--------------------------------------------------+
//   | MUZZLE (paint) (auto)          (wifi)  58% [ink] |  runs neon while measuring
//   |        ______                       .            |
//   |    2 8 5 .4  fps                 <squid>         |  last shot on a splat; Chrony
//   |                                                  |
//   | Shot 12  +1.2 vs avg  28 dB          hearts      |  or a speech bubble
//   | [Average]     [SD]          [Spread]             |
//   | [Slowest]     [Fastest]     [Per second]         |  or the menu
//   +--------------------------------------------------+
//
// layout() turns the chrono's state into a View: exactly what is on the screen, already as text.
// changes() compares two Views and lists the parts to repaint; paint() draws any part of a View.
// Painting always draws the whole scene, cut to the window it is given, so a partial repaint can
// never look different from a full one. No Arduino calls: tests/host runs all of this.
#pragma once
#include <stdint.h>

#include "gfx.h"
#include "pet.h"

namespace screens {

constexpr int W = 320, H = 240;

struct Model {
  uint8_t ink = 0;  // index into art::INKS
  pet::Look pet;
  // status line
  const char* reading = "MUZZLE";  // or "AT CHRONO"
  bool dart = false;
  const char* units = "fps";
  bool armed = false;
  bool auto_read = false;
  int wifi = 0;       // 0 off, 1 waiting for the phone, 2 phone connected
  int batt_pct = -1;  // -1 = unknown
  bool batt_low = false;
  // the last shot, in user units
  bool have_shot = false;
  float value = 0;
  int decimals = 1;  // 1 for fps, 2 for m/s
  int shot_no = 0;
  float snr_db = 0;
  bool weak = false;
  bool has_vs_avg = false;
  float vs_avg = 0;
  // the string, in user units
  int n = 0;
  float avg = 0, sd = 0, es = 0, lo = 0, hi = 0, rof = 0;
  const char* message = nullptr;  // said in a speech bubble (null = none)
  // menu instead of the statistics
  bool menu = false;
  int menu_index = 0, menu_count = 0;
  const char* menu_item = "";
  const char* menu_value = "";
};

// A View is compared byte by byte, so it starts out zeroed, padding included.
struct Status {
  char reading[12];
  char batt[6];
  uint8_t dart, auto_read, armed, wifi, batt_w, batt_low;
};
struct Number {
  char whole[5], frac[4], units[5];
  char word[8];  // instead of a number, before the first shot
  uint8_t splat, ink;
};
struct Line {
  char bubble[44];
  char shot[16], delta[20], signal[10], hint[28];
  uint8_t weak, hearts, show_hearts;
};
struct Tile {
  char label[12], value[10];
};
struct Lower {
  Tile tile[6];
  char item[20], value[28], page[8];
  uint8_t menu;
};
struct Splash {
  char top[8], bottom[8], text[40];
  uint8_t on;
};
struct View {
  uint8_t ink;
  Splash splash;
  Status status;
  Number number;
  pet::Look pet;
  Line line;
  Lower lower;
};

// Hearts for how even the string is: 5 when the SD is under 0.7% of the average, down to 1.
int hearts(int n, float avg, float sd);

void layout(const Model& m, View& v);
void layoutSplash(uint8_t ink, const char* top, const char* bottom, const char* text, const pet::Look& pet, View& v);
// Parts of the screen where b differs from a, most important first. Returns how many (at most max).
int changes(const View& a, const View& b, gfx::Rect* out, int max);
void paint(gfx::Canvas& c, const View& v);

// Keeps a screen up to date a piece at a time, so the caller can stop in between (when a shot
// starts, for instance) and carry on later.
class Painter {
 public:
  typedef void (*Push)(const gfx::Rect& r, uint16_t* px);
  // Draw at most one piece (up to PIECE pixels) of whatever differs between the screen and v.
  // Returns true while there is more to do.
  bool step(const View& v, Push push);
  void invalidate() { valid_ = false, count_ = 0; }  // the screen holds something else

  static constexpr int PIECE = 6400;

 private:
  View shown_, target_;
  gfx::Rect todo_[12];
  int count_ = 0, at_ = 0;
  bool valid_ = false;
  uint16_t px_[PIECE];
};

}  // namespace screens

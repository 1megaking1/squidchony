// Draws the chrono's screen on a PC, with the firmware's own code: one picture per situation.
//   ./preview DIR     writes DIR/<name>.ppm (320x240)
#include <math.h>
#include <stdio.h>
#include <string.h>

#include <algorithm>
#include <functional>
#include <string>
#include <vector>

#include "screens.h"

using namespace screens;

static void save(const std::string& path, const View& v) {
  std::vector<uint16_t> px(W * H);
  gfx::Canvas c(px.data(), {0, 0, W, H});
  paint(c, v);
  FILE* f = fopen(path.c_str(), "wb");
  if (!f) return;
  fprintf(f, "P6 %d %d 255\n", W, H);
  for (uint16_t p : px) {
    const int r = p >> 11, g = p >> 5 & 63, b = p & 31;
    const uint8_t rgb[3] = {(uint8_t)(r << 3 | r >> 2), (uint8_t)(g << 2 | g >> 4), (uint8_t)(b << 3 | b >> 2)};
    fwrite(rgb, 1, 3, f);
  }
  fclose(f);
}

static pet::Look moodAt(uint32_t fed, uint32_t ms, std::function<void(pet::Pet&, pet::Input&)> setup) {
  pet::Pet p;
  pet::Input in;
  in.fed = fed;
  p.begin(0, fed);
  in.now_ms = 4000;  // past the hello
  p.update(in);
  setup(p, in);
  p.update(in);
  in.now_ms += ms;
  p.update(in);
  return p.look();
}

int main(int argc, char** argv) {
  const std::string dir = argc > 1 ? argv[1] : ".";
  Model m;
  m.batt_pct = 82;
  m.wifi = 1;
  // Speeds in the order they were shot; the statistics are worked out from them.
  std::vector<float> burst = {283.6f, 286.1f, 284.4f, 285.9f, 283.1f, 287.2f, 284.8f, 286.6f, 283.9f, 285.2f, 282.3f, 287.4f};
  auto shots = [](Model& a, const std::vector<float>& v, float scale = 1) {
    double sum = 0, sq = 0;
    for (float x : v) sum += x * scale;
    const double avg = sum / v.size();
    for (float x : v) sq += (x * scale - avg) * (x * scale - avg);
    a.have_shot = true;
    a.shot_no = a.n = (int)v.size();
    a.value = v.back() * scale;
    a.avg = (float)avg;
    a.sd = v.size() > 1 ? (float)sqrt(sq / (v.size() - 1)) : 0;
    a.lo = *std::min_element(v.begin(), v.end()) * scale;
    a.hi = *std::max_element(v.begin(), v.end()) * scale;
    a.es = a.hi - a.lo;
    a.rof = v.size() > 2 ? 6.4f : 0;
    a.snr_db = 28;
    a.has_vs_avg = v.size() > 1;
    a.vs_avg = a.value - a.avg;
  };
  auto out = [&](const char* name, const Model& a) {
    View v;
    layout(a, v);
    save(dir + "/" + name + ".ppm", v);
  };
  {
    Model a = m;
    a.pet = moodAt(0, 100, [](pet::Pet&, pet::Input&) {});
    out("01-new", a);
    a.armed = true;
    a.pet = moodAt(3, 100, [](pet::Pet&, pet::Input& in) { in.measuring = true; });
    out("02-go", a);
  }
  {
    Model a = m;
    shots(a, {283.6f});
    a.armed = true;
    a.pet = moodAt(30, 60, [](pet::Pet& p, pet::Input& in) { in.measuring = true; p.update(in); p.shot(in.now_ms, pet::Heard::Good); });
    out("03-first", a);
    shots(a, burst);
    a.wifi = 2;
    a.pet = moodAt(30, 100, [](pet::Pet&, pet::Input& in) { in.measuring = true; });
    out("04-string", a);
    a.armed = false;
    a.ink = 1;
    a.pet = moodAt(120, 100, [](pet::Pet& p, pet::Input& in) { in.measuring = true; p.update(in); p.shot(in.now_ms, pet::Heard::Good); in.measuring = false; });
    burst.push_back(285.1f);
    shots(a, burst);
    out("05-dance", a);
    a.ink = 2;
    a.pet = moodAt(499, 1800, [](pet::Pet&, pet::Input& in) { in.fed = 500; });
    burst.push_back(284.3f);
    shots(a, burst);
    a.message = "Bow to Chrony, Squid Royalty!";
    out("06-bubble", a);
    a.message = nullptr;
    a.ink = 3;
    a.weak = true;
    a.dart = true;
    a.pet = moodAt(40, 100, [](pet::Pet& p, pet::Input& in) { p.shot(in.now_ms, pet::Heard::Weak); });
    shots(a, {131.6f, 128.9f, 133.2f, 130.4f, 132.0f, 104.7f});
    a.snr_db = 9;
    out("07-weak", a);
    a.weak = false;
    a.dart = false;
    a.ink = 4;
    a.units = "m/s";
    a.decimals = 2;
    a.pet = moodAt(40, 200, [](pet::Pet&, pet::Input& in) { in.idle_ms = 60000; });
    shots(a, burst, 0.3048f);
    a.auto_read = true;
    out("08-sleepy", a);
  }
  {
    Model a = m;
    burst.resize(12);
    shots(a, burst);
    a.menu = true;
    a.menu_index = 9;
    a.menu_count = 12;
    a.menu_item = "Ink";
    a.menu_value = "Bubblegum";
    a.pet = moodAt(30, 100, [](pet::Pet&, pet::Input& in) { in.menu = true; });
    out("09-menu", a);
    a.menu = false;
    a.batt_pct = 6;
    a.batt_low = true;
    a.message = "Battery low: charge soon";
    a.pet = moodAt(30, 100, [](pet::Pet&, pet::Input& in) { in.batt_low = true; });
    out("10-low", a);
    a.batt_low = false;
    a.batt_pct = 64;
    a.message = "Chrony hatched!";
    shots(a, {283.6f});
    a.pet = moodAt(0, 1800, [](pet::Pet&, pet::Input& in) { in.fed = 1; });
    out("11-hatch", a);
  }
  {
    View v;
    pet::Pet p;
    p.begin(0, 30);
    layoutSplash(0, "SQUID", "CHRONY", "Keep holding MODE", p.look(), v);
    save(dir + "/12-hello.ppm", v);
    pet::Look bye = p.look();
    bye.pose = art::SLEEP_A;
    bye.fx[0] = pet::Fx{art::I_ZED, 3, 80, 4};
    layoutSplash(3, "NIGHT", "NIGHT!", "Hold MODE to wake me", bye, v);
    save(dir + "/13-bye.ppm", v);
  }
  return 0;
}

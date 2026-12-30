// Draws the chrono's screen on a PC, with the firmware's own code: one picture per situation.
//   ./preview DIR     writes DIR/<name>.ppm (320x240)
#include <stdio.h>
#include <string.h>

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
  auto shot = [&](Model& a, int n, float v, float avg, float sd) {
    a.have_shot = true;
    a.shot_no = a.n = n;
    a.value = v;
    a.avg = avg;
    a.sd = sd;
    a.es = sd * 3.1f;
    a.lo = avg - sd * 1.7f;
    a.hi = avg + sd * 1.4f;
    a.rof = 6.4f;
    a.snr_db = 28;
    a.has_vs_avg = n > 1;
    a.vs_avg = v - avg;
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
    shot(a, 1, 283.6f, 283.6f, 0);
    a.armed = true;
    a.pet = moodAt(30, 60, [](pet::Pet& p, pet::Input& in) { in.measuring = true; p.update(in); p.shot(in.now_ms, pet::Heard::Good); });
    out("03-first", a);
    shot(a, 12, 287.4f, 284.9f, 1.62f);
    a.wifi = 2;
    a.pet = moodAt(30, 100, [](pet::Pet&, pet::Input& in) { in.measuring = true; });
    out("04-string", a);
    a.armed = false;
    a.ink = 1;
    a.pet = moodAt(120, 100, [](pet::Pet& p, pet::Input& in) { in.measuring = true; p.update(in); p.shot(in.now_ms, pet::Heard::Good); in.measuring = false; });
    shot(a, 13, 285.1f, 284.9f, 1.56f);
    out("05-dance", a);
    a.ink = 2;
    a.pet = moodAt(600, 100, [](pet::Pet&, pet::Input&) {});
    shot(a, 14, 291.3f, 285.4f, 4.2f);
    a.message = "New string: String 4";
    out("06-bubble", a);
    a.message = nullptr;
    a.ink = 3;
    a.weak = true;
    a.snr_db = 9;
    a.dart = true;
    a.pet = moodAt(40, 100, [](pet::Pet& p, pet::Input& in) { p.shot(in.now_ms, pet::Heard::Weak); });
    shot(a, 15, 104.7f, 131.0f, 9.0f);
    a.snr_db = 9;
    out("07-weak", a);
    a.weak = false;
    a.dart = false;
    a.ink = 4;
    a.units = "m/s";
    a.decimals = 2;
    a.pet = moodAt(40, 200, [](pet::Pet&, pet::Input& in) { in.idle_ms = 60000; });
    shot(a, 16, 87.52f, 86.91f, 0.41f);
    a.auto_read = true;
    out("08-sleepy", a);
  }
  {
    Model a = m;
    shot(a, 12, 287.4f, 284.9f, 1.62f);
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
    a.ink = 0;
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

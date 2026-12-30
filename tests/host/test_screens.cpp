// Host tests for the screen and the squid (firmware/squidchrony/gfx.*, screens.*, pet.*).
// Exits non-zero if a check fails. For pictures of the screens, see preview.cpp.
#include <cstdio>
#include <cstring>
#include <random>
#include <string>
#include <vector>

#include "screens.h"
#include "settings.h"

using namespace screens;

namespace {

int g_failures = 0;
void check(bool ok, const char* what) {
  std::printf("  [%s] %s\n", ok ? "PASS" : "FAIL", what);
  if (!ok) g_failures++;
}

std::vector<uint16_t> screen(W* H);  // the pretend glass
long pushed = 0;
int largest = 0;

void push(const gfx::Rect& r, uint16_t* px) {
  if (r.x < 0 || r.y < 0 || r.x + r.w > W || r.y + r.h > H || r.w <= 0 || r.h <= 0) {
    std::printf("  [FAIL] a piece outside the screen: %d,%d %dx%d\n", r.x, r.y, r.w, r.h);
    g_failures++;
    return;
  }
  for (int y = 0; y < r.h; y++) memcpy(&screen[(r.y + y) * W + r.x], px + y * r.w, r.w * 2);
  pushed += r.w * r.h;
  if (r.w * r.h > largest) largest = r.w * r.h;
}

std::vector<uint16_t> whole(const View& v) {
  std::vector<uint16_t> px(W * H);
  gfx::Canvas c(px.data(), {0, 0, W, H});
  paint(c, v);
  return px;
}

// The first pixel that differs, or -1.
int firstDifference(const std::vector<uint16_t>& a, const std::vector<uint16_t>& b) {
  for (size_t i = 0; i < a.size(); i++)
    if (a[i] != b[i]) return (int)i;
  return -1;
}

const char* const MESSAGES[] = {
    "New string: String 12", "Battery low: charge soon", "Log full: start a new string", "Echo clipped: move back",
    "Deleted the last shot", "No shots to delete", "No reading: weak echo", "Let go: menu. Hold: off",
    "Let go: done. Hold: off", "Off in 30 s: tap a button", "Radar warming up", "No flash storage set up",
    "Wi-Fi CHRONO-ABCD", "Calibration x1.0123", "Sir Inks-alo hatched!", "Sir Inks-alo grew into a Squirt!",
    "Sir Inks-alo is a Sharpshooter now!", "Bow to Sir Inks-alo, Squid Royalty!"};

void testRedraw() {
  std::printf("Drawing\n");
  std::mt19937 rng(7);
  auto pick = [&](int n) { return (int)(rng() % (unsigned)n); };
  static Painter painter;
  pet::Pet squid;
  pet::Input in;
  Model m;
  std::string value;
  static View v;
  squid.begin(0, 0);
  int bad = 0, rounds = 0;
  for (int i = 0; i < 6000; i++) {
    // One or two things change at a time, as they do in use.
    for (int k = pick(3); k >= 0; k--) switch (pick(16)) {
        case 0: m.armed = in.measuring = pick(2); break;
        case 1:
          m.have_shot = pick(12) > 0;
          m.value = (float)pick(10000) / 10;
          m.shot_no = pick(1000);
          break;
        case 2: m.decimals = 1 + pick(2), m.units = m.decimals == 2 ? "m/s" : "fps"; break;
        case 3:
          m.n = pick(50);
          m.avg = 80 + pick(300), m.sd = pick(900) / 100.0f, m.es = m.sd * 3, m.lo = m.avg - 5, m.hi = m.avg + 5;
          m.rof = pick(200) / 10.0f;
          break;
        case 4: m.message = pick(2) ? MESSAGES[pick(sizeof MESSAGES / sizeof MESSAGES[0])] : nullptr; break;
        case 5: m.menu = in.menu = pick(3) == 0; break;
        case 6: m.menu_index = pick(12), m.menu_count = 12, m.menu_item = pick(2) ? "Projectile" : "Ink"; break;
        case 7: m.menu_value = pick(2) ? "Sharpshooter, 400 to go" : "Off"; break;
        case 8: m.batt_pct = pick(102) - 1, m.batt_low = in.batt_low = m.batt_pct < 10; break;
        case 9: m.wifi = pick(3), m.auto_read = pick(2), m.dart = pick(2); break;
        case 10: if (pick(8) == 0) m.ink = (uint8_t)pick(art::INK_N); break;
        case 11: squid.shot(in.now_ms, (pet::Heard)pick(3)), in.fed++; break;
        case 12: squid.tickle(); break;
        case 13: m.has_vs_avg = pick(2), m.vs_avg = pick(4000) / 10.0f - 200; break;
        case 14: m.weak = pick(2), m.snr_db = 5 + pick(40); break;
        default: if (pick(10) == 0) in.fed = pick(700); break;
      }
    in.now_ms += 25 + pick(400);
    in.idle_ms = pick(20) ? 0 : 90000;
    squid.update(in);
    m.pet = squid.look();
    m.reading = pick(200) ? "MUZZLE" : "AT CHRONO";
    layout(m, v);
    if (pick(40) == 0) layoutSplash(m.ink, "NIGHT", "NIGHT!", "Hold MODE to wake me", m.pet, v);
    // Sometimes only part of it gets drawn before things change again.
    int steps = pick(4) ? 1000 : pick(5);
    while (steps-- > 0 && painter.step(v, push)) {
    }
    if (steps < 0) continue;
    rounds++;
    const int d = firstDifference(screen, whole(v));
    if (d >= 0 && bad++ < 3) std::printf("    round %d: pixel %d,%d differs\n", i, d % W, d / W);
  }
  check(rounds > 3000 && bad == 0, "redrawing only what changed gives the same picture as drawing it all");
  check(largest <= Painter::PIECE, "no piece is larger than its buffer");

  // How much has to be sent while measuring: a blink, and a new shot.
  in = pet::Input();
  in.fed = 30;
  in.measuring = true;
  squid.begin(0, 30);
  in.now_ms = 100;
  squid.update(in);
  m = Model();
  m.armed = true;
  auto draw = [&] {
    m.pet = squid.look();
    layout(m, v);
    pushed = 0;
    while (painter.step(v, push)) {
    }
    return pushed;
  };
  draw();
  in.now_ms = 3000;
  squid.update(in);
  check(draw() == 0, "nothing is drawn while it just listens");
  in.now_ms = 100 + 5900;
  squid.update(in);
  const long blink = draw();
  check(blink > 0 && blink < 2500, "a blink only redraws the eyes");
  std::printf("    blink %ld pixels, ", blink);
  m.have_shot = true;
  m.value = 285.4f;
  m.shot_no = 1;
  std::printf("first shot %ld pixels of %d\n", draw(), W * H);
}

void testFit() {
  std::printf("Text fits\n");
  bool ok = true;
  auto fits = [&](const char* what) {
    check(ok, what);
    ok = true;
  };
  auto need = [&](const art::Font& f, const char* s, int room) {
    const int w = gfx::textWidth(f, s);
    if (w <= room) return;
    std::printf("    \"%s\" needs %d of %d pixels\n", s, w, room);
    ok = false;
  };
  for (const char* s : MESSAGES) need(art::TINY, s, 290);
  Model wide;
  wide.message = "Bow to WWWWWWWWWWWW, Squid Royalty!";  // the widest name there can be
  static View w;
  layout(wide, w);
  need(art::TINY, w.line.bubble, 290);
  fits("every message fits the speech bubble");

  Model m;
  m.have_shot = m.has_vs_avg = true;
  static View v;
  for (float value : {8.8f, 99.9f, 101.1f, 288.8f, 444.4f, 999.9f, 5000.0f})
    for (int d = 1; d <= 2; d++) {
      m.value = value;
      m.decimals = d;
      layout(m, v);
      const int w = gfx::textWidth(art::BIG, v.number.whole) + gfx::textWidth(art::WORD, v.number.frac);
      if (w > 206 || !v.number.whole[0] || (value < 800 && !v.number.frac[1])) {
        std::printf("    %.2f with %d decimals: %s%s is %d wide\n", (double)value, d, v.number.whole, v.number.frac, w);
        ok = false;
      }
    }
  m.decimals = 1;
  for (int tenths = 300; tenths < 4500; tenths++) {
    m.value = tenths / 10.0f;
    layout(m, v);
    ok = ok && v.number.frac[1];
  }
  fits("every speed fits its splat, up to 450 fps with its decimal");

  for (int n : {2, 25, 400})
    for (float delta : {-0.1f, 12.3f, -126.8f})
      for (int weak = 0; weak < 2; weak++)
        for (float sd : {1.0f, 30.0f}) {
          m.value = 280;
          m.shot_no = m.n = n;
          m.vs_avg = delta;
          m.weak = weak;
          m.snr_db = 38;
          m.avg = 280;
          m.sd = sd;
          m.decimals = 2;
          layout(m, v);
          const Line& l = v.line;
          const int w = 12 + gfx::textWidth(art::TXT, l.shot) + (l.delta[0] ? 12 + gfx::textWidth(art::TXT, l.delta) : 0) +
                        (l.signal[0] ? 12 + gfx::textWidth(art::TINY, l.signal) : 0);
          if (w > (l.show_hearts ? 226 : 310) || (weak && !l.signal[0])) {
            std::printf("    \"%s %s %s\" is %d wide\n", l.shot, l.delta, l.signal, w);
            ok = false;
          }
        }
  fits("the shot line stays clear of the hearts, and always says when an echo was weak");

  for (const char* s : {"Average", "SD", "Spread", "Slowest", "Fastest", "Per second"}) need(art::TINY, s, 88);
  for (const char* s : {"999.9", "888.88", "99.999", "188.88"}) need(art::MID, s, 88);
  need(art::TXT, "Sharpshooter, 400 to go", 240);
  need(art::TXT, "Squid Royalty: 123456789", 240);
  need(art::TXT, "WWWWWWWWWWWW", 236);
  need(art::TXT, "Battery empty: charge it", 270);
  need(art::TXT, "Release MODE to turn off", 270);
  for (const char* s : {"CHRONY", "NIGHT!", "POWER"}) need(art::WORD, s, 206);
  fits("tiles, menu and splash texts fit");
  int x = 10 + gfx::textWidth(art::TXT, "AT CHRONO") + 9 + 28 + 14;
  check(x < 214 && 277 - gfx::textWidth(art::TXT, "100%") > 214 + 18, "the status line has room for everything");

  bool same = art::INK_N == INK_PACKS;
  for (int i = 0; i < art::INK_N && same; i++) same = !strcmp(art::INKS[i].key, inkName((uint8_t)i));
  check(same, "the ink packs match the settings");
}

void testHearts() {
  std::printf("Hearts\n");
  check(hearts(2, 280, 0.1f) == 0 && hearts(5, 0, 1) == 0, "none before the third shot");
  check(hearts(5, 280, 1.0f) == 5 && hearts(5, 280, 3.0f) == 4 && hearts(5, 280, 5.0f) == 3 && hearts(5, 280, 8.0f) == 2 &&
            hearts(5, 280, 30.0f) == 1,
        "steadier strings earn more");
}

struct Life {
  pet::Pet p;
  pet::Input in;
  int grew = 0;
  explicit Life(uint32_t fed) {
    in.fed = fed;
    p.begin(0, fed);
  }
  void run(uint32_t ms) {
    for (const uint32_t end = in.now_ms + ms; in.now_ms < end; in.now_ms += 25) grew += p.update(in);
  }
};

void testPet() {
  using pet::Heard;
  using pet::Mood;
  std::printf("The squid\n");
  check(pet::stageFor(0) == art::EGG && pet::stageFor(1) == art::HATCHLING && pet::stageFor(24) == art::HATCHLING &&
            pet::stageFor(25) == art::SQUIRT && pet::stageFor(100) == art::SHARPSHOOTER &&
            pet::stageFor(100000) == art::ROYALTY,
        "it grows up with the shots it hears");
  {
    Life a(30);
    a.run(1000);
    const bool hello = a.p.mood() == Mood::Hello;
    a.run(3000);
    check(hello && a.p.mood() == Mood::Idle, "says hello, then settles down");
    a.p.tickle();
    a.run(100);
    const bool giggles = a.p.mood() == Mood::Tickled;
    a.run(3000);
    check(giggles && a.p.mood() == Mood::Idle, "giggles when tickled");
    a.in.idle_ms = 60000;
    a.run(100);
    check(a.p.mood() == Mood::Sleepy, "naps when nobody is around");
    a.in.batt_low = true;
    a.run(100);
    check(a.p.mood() == Mood::Tired, "is tired when the battery is low");
    a.in.menu = true;
    a.run(100);
    check(a.p.mood() == Mood::Curious, "looks at the menu when it opens");
  }
  {
    Life a(30);
    a.run(4000);
    a.in.measuring = true;
    a.run(500);
    check(a.p.mood() == Mood::Listening, "listens while measuring");
    a.p.tickle();
    a.run(100);
    check(a.p.mood() == Mood::Listening, "isn't distracted from it");
    a.p.shot(a.in.now_ms, Heard::Good);
    a.run(100);
    const bool cheer = a.p.mood() == Mood::Cheer;
    // One picture for the whole cheer: nothing moves on the screen while the radar listens.
    pet::Look k = a.p.look();
    bool still = true;
    for (int i = 0; i < 25; i++) {
      a.run(25);
      const pet::Look n = a.p.look();
      still = still && !memcmp(&k, &n, sizeof k);
    }
    check(cheer && still, "cheers at a shot, holding still");
    a.run(1000);
    a.p.shot(a.in.now_ms, Heard::Weak);
    a.run(50);
    const bool huh = a.p.mood() == Mood::Confused;
    a.p.shot(a.in.now_ms, Heard::Odd);
    a.run(50);
    check(huh && a.p.mood() == Mood::Dizzy, "is puzzled by a weak echo and dizzy from an odd speed");
    a.in.measuring = false;
    a.run(100);
    const bool dance = a.p.mood() == Mood::Dance;
    a.run(3000);
    check(dance && a.p.mood() == Mood::Idle, "dances when the shooting stops");
    a.in.measuring = true;
    a.run(500);
    a.in.measuring = false;
    a.run(100);
    check(a.p.mood() == Mood::Idle, "but not without a shot");
  }
  {
    Life a(0);
    a.run(4000);
    a.in.measuring = true;
    a.run(500);
    a.p.shot(a.in.now_ms, Heard::Good);
    a.in.fed = 1;
    a.run(600);
    check(a.p.stage() == art::EGG && !a.grew, "an egg keeps still until the shooting pauses");
    a.in.measuring = false;
    a.run(300);
    const bool wriggles = a.p.mood() == Mood::Growing || a.p.mood() == Mood::Dance;
    a.run(5000);
    check(wriggles && a.p.stage() == art::HATCHLING && a.grew == 1, "then hatches, once");
    a.run(5000);
    check(a.grew == 1 && a.p.mood() == Mood::Idle, "and gets on with its life");
    a.in.measuring = true;
    a.in.fed = 25;
    a.run(5000);
    check(a.p.stage() == art::SQUIRT && a.grew == 2, "with auto read it grows without the show");
    a.in.fed = 0;
    a.run(100);
    check(a.p.stage() == art::EGG, "a new egg starts over");
  }
  bool drawn = true;
  for (int s = 0; s < art::STAGE_N; s++)
    for (int p = 0; p < art::POSE_N; p++) drawn = drawn && art::FRAMES[s][p] != nullptr;
  check(drawn, "there is a picture for every pose at every age");
}

}  // namespace

int main() {
  testRedraw();
  testFit();
  testHearts();
  testPet();
  std::printf("\n%s (%d failure%s)\n", g_failures ? "FAILED" : "ALL CHECKS PASSED", g_failures, g_failures == 1 ? "" : "s");
  return g_failures ? 1 : 0;
}

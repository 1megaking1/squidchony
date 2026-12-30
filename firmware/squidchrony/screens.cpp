#include "screens.h"

#include <math.h>
#include <stdio.h>
#include <string.h>

namespace screens {
namespace {

using namespace art;
using gfx::Canvas;
using gfx::CENTER;
using gfx::LEFT;
using gfx::Rect;
using gfx::RIGHT;

constexpr Rect R_ALL{0, 0, W, H};
constexpr Rect R_STATUS{0, 0, W, 30};
constexpr Rect R_NUMBER{0, 28, 216, 106};
constexpr Rect R_PET{214, 24, 106, 112};  // with room to wriggle
constexpr Rect R_LINE{0, 126, W, 33};
constexpr Rect R_LOWER{0, 159, W, 81};
constexpr int PET_X = 217, PET_Y = 28, PET_SCALE = 3;
constexpr int SPLASH_PET_Y = 52;
constexpr int BUBBLE_Y = 135, BUBBLE_H = 22, BUBBLE_ROOM = 290;
constexpr int NUMBER_ROOM = 206;  // the outline takes 5 more on each side

Rect tileRect(int i) { return {(int16_t)(2 + 106 * (i % 3)), (int16_t)(159 + 40 * (i / 3)), 104, 40}; }

template <size_t N>
void copy(char (&to)[N], const char* from) {
  size_t i = 0;
  for (; from && from[i] && i + 1 < N; i++) to[i] = from[i];
  for (; i < N; i++) to[i] = 0;
}
// printf into a zeroed field, so equal text means equal bytes.
template <size_t N, class... A>
void put(char (&to)[N], const char* fmt, A... a) {
  memset(to, 0, N);
  snprintf(to, N, fmt, a...);
  size_t n = strlen(to);
  memset(to + n, 0, N - n);
}

// ---------------------------------------------------------------- painting

void paintStatus(Canvas& c, const View& v) {
  const Status& s = v.status;
  const uint16_t* ink = INKS[v.ink].ink;
  const uint16_t band = s.armed ? ink[1] : CARD, on = s.armed ? DARK : TEXT;
  c.mask(DRIPS[0], 0, 0, band);
  int x = 10 + c.text(TXT, 10, 4, s.reading, on) + 9;
  if (s.dart) {
    c.icon(I_DART, x, 4, 2, INKS[v.ink].pal);
    x += 28;
  } else {
    c.icon(I_PAINT, x, 3, 2, INKS[v.ink].pal);
    x += 20;
  }
  if (s.auto_read) c.icon(I_AUTO, x, 3, 2, on);
  if (s.wifi) c.icon(I_WIFI, 214, 4, 2, s.wifi == 2 ? on : gfx::mix(band, on, 13));
  c.text(TXT, 277, 4, s.batt, on, RIGHT);
  c.mask(TANK[0], 281, 2, on);
  c.rect({315, 7, 3, 6}, on);
  c.mask(TANK_IN[0], 284, 5, band);
  c.clip({284, 5, s.batt_w, 10});
  c.mask(TANK_IN[0], 284, 5, s.batt_low ? RED : s.armed ? DARK : ink[1]);
  c.unclip();
}

void sticker(Canvas& c, const Font& f, int x, int y, const char* s, uint16_t color, gfx::Align al = LEFT) {
  c.edge(f, x, y, s, LINE, al);
  c.text(f, x, y, s, color, al);
}

void paintNumber(Canvas& c, const View& v) {
  const Number& n = v.number;
  c.mask(SPLATS[n.splat], R_NUMBER.x, R_NUMBER.y, INKS[v.ink].ink[n.ink]);
  if (n.word[0]) {
    sticker(c, WORD, 108, R_NUMBER.y + 37, n.word, TEXT, CENTER);
    return;
  }
  const int y = R_NUMBER.y + 24, big = gfx::textWidth(BIG, n.whole), small = gfx::textWidth(WORD, n.frac);
  const int uw = gfx::textWidth(TINY, n.units) + 14, fy = y + BIG.cap - WORD.cap;
  // In the middle, unless that would push the units off the right-hand side.
  int x = 108 - (big + small) / 2;
  if (x + big + 6 + uw > R_NUMBER.w) x = R_NUMBER.w - 6 - uw - big;
  c.edge(BIG, x, y, n.whole, LINE);
  c.edge(WORD, x + big, fy, n.frac, LINE);
  c.text(BIG, x, y, n.whole, TEXT);
  c.text(WORD, x + big, fy, n.frac, TEXT);
  c.pill({(int16_t)(x + big + 6), (int16_t)(y + 3), (int16_t)uw, 18}, LINE);
  c.text(TINY, x + big + 13, y + 7, n.units, TEXT);
}

void paintPet(Canvas& c, const View& v, int x, int y) {
  const pet::Look& p = v.pet;
  if (p.hidden) return;
  const Ink& ink = INKS[v.ink];
  c.mask(FLOOR[0], x + 1, y + 86, CARD);
  if (p.pop) {
    c.mask(BURST[p.pop % 3], x - 1, y - 4, ink.ink[1 + p.pop % 2]);
  }
  c.frame(FRAMES[p.stage][p.pose], x + p.dx, y + p.dy, PET_SCALE, ink.pal);
  for (const pet::Fx& f : p.fx)
    if (f.icon < ICON_N) c.icon((IconId)f.icon, x + f.x, y + f.y, f.scale, ink.pal);
}

void paintBubble(Canvas& c, const char* s, int tail_x) {
  for (int i = 0; i < 9; i++) c.rect({(int16_t)(tail_x + i / 2), (int16_t)(BUBBLE_Y - i), (int16_t)(12 - i), 1}, TEXT);
  c.pill({4, BUBBLE_Y, 312, BUBBLE_H}, TEXT);
  const bool small = gfx::textWidth(TXT, s) > BUBBLE_ROOM;
  c.text(small ? TINY : TXT, 16, BUBBLE_Y + (small ? 6 : 5), s, DARK);
}

void paintLine(Canvas& c, const View& v) {
  const Line& l = v.line;
  const Ink& ink = INKS[v.ink];
  if (l.bubble[0]) {
    paintBubble(c, l.bubble, 252);
    return;
  }
  const int y = BUBBLE_Y + 5;
  if (l.hint[0]) {
    c.text(TXT, 12, y, l.hint, TEXT);
  } else {
    int x = 12 + c.text(TXT, 12, y, l.shot, TEXT) + 12;
    if (l.delta[0]) x += c.text(TXT, x, y, l.delta, ink.ink[1]) + 12;
    c.text(TINY, x, y + 2, l.signal, l.weak ? GOLD : DIM);
  }
  if (l.show_hearts)
    for (int i = 0; i < 5; i++) {
      if (i < l.hearts) c.icon(I_HEART, 236 + i * 16, y - 1, 2, ink.pal);
      else c.icon(I_HEART_EMPTY, 236 + i * 16, y - 1, 2, CARD_LIT);
    }
}

void paintLower(Canvas& c, const View& v) {
  const Lower& l = v.lower;
  const uint16_t* ink = INKS[v.ink].ink;
  if (!l.menu) {
    for (int i = 0; i < 6; i++) {
      const Rect r = tileRect(i);
      if (!c.sees(r)) continue;
      c.mask(CARDS[i % 3], r.x, r.y, CARD);
      c.text(TINY, r.x + 12, r.y + 5, l.tile[i].label, ink[(i + i / 3) % 3]);
      c.text(MID, r.x + 11, r.y + 20, l.tile[i].value, TEXT);
    }
    return;
  }
  c.mask(PANEL[0], 2, 160, CARD);
  const bool long_name = gfx::textWidth(MID, l.item) > 236;
  c.text(long_name ? TXT : MID, 18, long_name ? 169 : 167, l.item, TEXT);
  c.text(TINY, 303, 171, l.page, DIM, RIGHT);
  c.pill({16, 189, 288, 24}, ink[1]);
  c.icon(I_LEFT, 25, 194, 2, DARK);
  c.icon(I_RIGHT, 287, 194, 2, DARK);
  c.text(TXT, 160, 195, l.value, DARK, CENTER);
  c.text(TINY, 160, 220, "MODE: next     READ: change     Hold: done", DIM, CENTER);
}

void paintSplash(Canvas& c, const View& v) {
  const Splash& s = v.splash;
  const uint16_t* ink = INKS[v.ink].ink;
  c.mask(SPLATS[1], 4, 12, CARD);
  c.mask(SPLATS[3], 10, 72, CARD);
  c.mask(POPS[0], 232, -8, ink[2]);
  c.mask(POPS[1], -14, 128, ink[1]);
  c.mask(POPS[2], 270, 176, ink[0]);
  int k = 0;
  for (int line = 0; line < 2; line++) {
    const char* t = line ? s.bottom : s.top;
    // One letter at a time: each in its own ink, bouncing a little.
    for (int pass = 0; pass < 2; pass++) {
      int x = 110 - gfx::textWidth(WORD, t) / 2;
      for (int i = 0; t[i]; i++) {
        const char one[2] = {t[i], 0};
        const int y = 42 + line * 48 + ((i + line) % 2 ? 4 : 0);
        x += pass ? c.text(WORD, x, y, one, ink[(i + line + k) % 3]) : c.edge(WORD, x, y, one, LINE);
      }
    }
    if (!t[0]) k++;
  }
  paintPet(c, v, PET_X, SPLASH_PET_Y);
  if (s.text[0]) {
    const int w = gfx::textWidth(TXT, s.text) + 32;
    c.pill({(int16_t)(160 - w / 2), 188, (int16_t)w, 24}, TEXT);
    c.text(TXT, 160, 194, s.text, DARK, CENTER);
  }
}

// The part of the squid's box that two pictures of it draw differently.
Rect frameChange(const pet::Look& a, const pet::Look& b, int x, int y) {
  const uint8_t *p = FRAMES[a.stage][a.pose], *q = FRAMES[b.stage][b.pose];
  int x0 = FRAME_W, x1 = 0, y0 = FRAME_H, y1 = 0;
  for (int j = 0; j < FRAME_H; j++)
    for (int i = 0; i < FRAME_W / 2; i++)
      if (p[j * (FRAME_W / 2) + i] != q[j * (FRAME_W / 2) + i]) {
        if (2 * i < x0) x0 = 2 * i;
        if (2 * i + 2 > x1) x1 = 2 * i + 2;
        if (j < y0) y0 = j;
        if (j + 1 > y1) y1 = j + 1;
      }
  Rect r;
  if (x1 <= x0) return r;
  r.x = (int16_t)(x + b.dx + x0 * PET_SCALE);
  r.y = (int16_t)(y + b.dy + y0 * PET_SCALE);
  r.w = (int16_t)((x1 - x0) * PET_SCALE);
  r.h = (int16_t)((y1 - y0) * PET_SCALE);
  return r;
}

template <class T>
bool same(const T& a, const T& b) {
  return !memcmp(&a, &b, sizeof(T));
}

}  // namespace

int hearts(int n, float avg, float sd) {
  if (n < 3 || !(avg > 0)) return 0;
  const float r = sd / avg;
  return r <= 0.007f ? 5 : r <= 0.012f ? 4 : r <= 0.020f ? 3 : r <= 0.035f ? 2 : 1;
}

void layout(const Model& m, View& v) {
  memset((void*)&v, 0, sizeof v);
  v.ink = m.ink < INK_N ? m.ink : 0;
  memcpy((void*)&v.pet, (const void*)&m.pet, sizeof v.pet);

  Status& s = v.status;
  copy(s.reading, m.reading);
  s.dart = m.dart;
  s.auto_read = m.auto_read;
  s.armed = m.armed;
  s.wifi = (uint8_t)m.wifi;
  s.batt_low = m.batt_low;
  if (m.batt_pct < 0) {
    copy(s.batt, "--");
  } else {
    put(s.batt, "%d%%", m.batt_pct > 100 ? 100 : m.batt_pct);
    s.batt_w = (uint8_t)(m.batt_pct >= 100 ? 28 : 2 + m.batt_pct * 26 / 100);
  }

  const int d = m.decimals == 2 ? 2 : 1;
  Number& n = v.number;
  if (m.have_shot) {
    float f = m.value > 0 ? (m.value < 999.9f ? m.value : 999.9f) : 0;
    char b[16];
    snprintf(b, sizeof b, "%.*f", d, (double)f);
    char* dot = strchr(b, '.');
    if (dot) {
      copy(n.frac, dot);
      *dot = 0;
    }
    copy(n.whole, b);
    // A long number (100 m/s and up) gives up decimals rather than run off its place.
    auto wide = [&] { return gfx::textWidth(BIG, n.whole) + gfx::textWidth(WORD, n.frac) > NUMBER_ROOM; };
    if (wide()) n.frac[2] = 0;
    if (wide()) copy(n.frac, "");
    copy(n.units, m.units);
    n.splat = (uint8_t)(m.shot_no * 2 % 5);
    n.ink = (uint8_t)(m.shot_no % 3);
  } else {
    copy(n.word, m.armed ? "GO!" : "READY?");
    n.ink = m.armed ? 1 : 0;
    n.splat = m.armed ? 3 : 0;
  }

  Line& l = v.line;
  if (m.message) {
    copy(l.bubble, m.message);
    for (size_t n = strlen(l.bubble); n && gfx::textWidth(TINY, l.bubble) > BUBBLE_ROOM;) l.bubble[--n] = 0;
  } else {
    l.hearts = (uint8_t)hearts(m.n, m.avg, m.sd);
    l.show_hearts = l.hearts > 0;
    if (m.have_shot) {
      put(l.shot, "Shot %d", m.shot_no);
      if (m.has_vs_avg) put(l.delta, "%+.*f vs avg", d, (double)m.vs_avg);
      put(l.signal, m.weak ? "weak %d" : "%d dB", (int)lroundf(m.snr_db));
      l.weak = m.weak;
      // Next to the hearts there isn't always room for everything: shorten, then leave out.
      const int room = l.show_hearts ? 212 : 296;
      auto wide = [&] {
        const int s = gfx::textWidth(TXT, l.shot), e = gfx::textWidth(TXT, l.delta), g = gfx::textWidth(TINY, l.signal);
        return s + (e ? 12 + e : 0) + (g ? 12 + g : 0) > room;
      };
      if (wide() && l.delta[0]) put(l.delta, "%+.*f", d, (double)m.vs_avg);
      if (wide() && l.weak) copy(l.delta, "");
      if (wide()) copy(l.signal, "");
    } else {
      copy(l.hint, m.armed ? "Listening..." : m.auto_read ? "Just shoot!" : "Hold READ, then shoot");
    }
  }

  Lower& w = v.lower;
  w.menu = m.menu;
  if (m.menu) {
    copy(w.item, m.menu_item);
    copy(w.value, m.menu_value);
    put(w.page, "%d/%d", (m.menu_index + 1) % 100, m.menu_count % 100);
    return;
  }
  static const char* const labels[6] = {"Average", "SD", "Spread", "Slowest", "Fastest", "Per second"};
  const float value[6] = {m.avg, m.sd, m.es, m.lo, m.hi, m.rof};
  const int need[6] = {1, 2, 2, 1, 1, 2}, digits[6] = {d, d + 1, d, d, d, 1};
  for (int i = 0; i < 6; i++) {
    copy(w.tile[i].label, labels[i]);
    if (m.n >= need[i] && (i != 5 || m.rof > 0)) put(w.tile[i].value, "%.*f", digits[i], (double)value[i]);
    else copy(w.tile[i].value, "-");
  }
}

void layoutSplash(uint8_t ink, const char* top, const char* bottom, const char* text, const pet::Look& pet, View& v) {
  memset((void*)&v, 0, sizeof v);
  v.ink = ink < INK_N ? ink : 0;
  v.splash.on = 1;
  copy(v.splash.top, top);
  copy(v.splash.bottom, bottom);
  copy(v.splash.text, text);
  memcpy((void*)&v.pet, (const void*)&pet, sizeof v.pet);
}

int changes(const View& a, const View& b, Rect* out, int max) {
  int n = 0;
  auto add = [&](const Rect& r) {
    const Rect c = gfx::overlap(r, R_ALL);
    if (c.empty()) return;
    if (n < max) out[n++] = c;
    else out[0] = R_ALL;  // no room to say it: everything
  };
  if (a.ink != b.ink || !same(a.splash, b.splash)) {
    add(R_ALL);
    return n;
  }
  const int py = b.splash.on ? SPLASH_PET_Y : PET_Y;
  if (!same(a.number, b.number)) add(R_NUMBER);
  if (!same(a.status, b.status)) add(R_STATUS);
  if (!same(a.line, b.line)) add(R_LINE);
  if (!same(a.pet, b.pet)) {
    pet::Look p = a.pet;
    p.pose = b.pet.pose;
    if (same(p, b.pet)) add(frameChange(a.pet, b.pet, PET_X, py));  // only the picture changed
    else add({R_PET.x, (int16_t)(py - 4), R_PET.w, R_PET.h});
  }
  if (a.lower.menu != b.lower.menu || (b.lower.menu && !same(a.lower, b.lower))) {
    add(R_LOWER);
  } else {
    for (int i = 0; i < 6; i++)
      if (!same(a.lower.tile[i], b.lower.tile[i])) add(tileRect(i));
  }
  return n;
}

void paint(Canvas& c, const View& v) {
  c.fill(BG);
  c.mask(SPECKS[0], 0, 0, SPECK);
  if (v.splash.on) {
    paintSplash(c, v);
    return;
  }
  if (c.sees(R_NUMBER)) paintNumber(c, v);
  if (c.sees(R_PET)) paintPet(c, v, PET_X, PET_Y);
  if (c.sees(R_STATUS)) paintStatus(c, v);
  if (c.sees(R_LINE)) paintLine(c, v);
  if (c.sees(R_LOWER)) paintLower(c, v);
}

bool Painter::step(const View& v, Push push) {
  if (at_ >= count_) {
    // Nothing under way: see what changed. The view is copied, so a piece drawn later in this
    // round still belongs to the same picture.
    at_ = 0;
    count_ = valid_ ? changes(shown_, v, todo_, sizeof todo_ / sizeof todo_[0]) : 1;
    if (!valid_) todo_[0] = R_ALL;
    if (!count_) return false;
    memcpy((void*)&target_, (const void*)&v, sizeof target_);
  }
  Rect& r = todo_[at_];
  Rect piece = r;
  const int rows = PIECE / r.w;
  if (piece.h > rows) piece.h = (int16_t)rows;
  Canvas c(px_, piece);
  paint(c, target_);
  push(piece, px_);
  r.y = (int16_t)(r.y + piece.h);
  r.h = (int16_t)(r.h - piece.h);
  if (r.h <= 0) at_++;
  if (at_ < count_) return true;
  memcpy((void*)&shown_, (const void*)&target_, sizeof shown_);
  valid_ = true;
  return true;  // v may have moved on while this was being drawn
}

}  // namespace screens

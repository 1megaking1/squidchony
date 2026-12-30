#include "gfx.h"

#include <math.h>

namespace gfx {

Rect overlap(const Rect& a, const Rect& b) {
  int x0 = a.x > b.x ? a.x : b.x, y0 = a.y > b.y ? a.y : b.y;
  int x1 = a.x + a.w < b.x + b.w ? a.x + a.w : b.x + b.w;
  int y1 = a.y + a.h < b.y + b.h ? a.y + a.h : b.y + b.h;
  Rect r;
  r.x = (int16_t)x0;
  r.y = (int16_t)y0;
  r.w = (int16_t)(x1 > x0 ? x1 - x0 : 0);
  r.h = (int16_t)(y1 > y0 ? y1 - y0 : 0);
  return r;
}

uint16_t mix(uint16_t a, uint16_t b, int t) {
  // Spread the three channels out so all of them blend in one multiplication.
  const uint32_t M = 0x07E0F81F;
  uint32_t p = (a | (uint32_t)a << 16) & M, q = (b | (uint32_t)b << 16) & M;
  uint32_t r = (p + (((q - p) * (uint32_t)t) >> 5)) & M;
  return (uint16_t)(r | r >> 16);
}

void Canvas::rect(const Rect& r, uint16_t c) {
  Rect o = overlap(clip_, r);
  for (int y = o.y; y < o.y + o.h; y++) {
    uint16_t* p = row(y) + o.x;
    for (int i = 0; i < o.w; i++) p[i] = c;
  }
}

void Canvas::mask(const uint8_t* d, int w, int h, int x, int y, uint16_t c, int alpha) {
  const int cx0 = clip_.x, cx1 = clip_.x + clip_.w, cy1 = clip_.y + clip_.h;
  if (x >= cx1 || x + w <= cx0 || y >= cy1 || y + h <= clip_.y) return;
  for (int j = 0; j < h && y + j < cy1; j++) {
    const bool on = y + j >= clip_.y;
    uint16_t* p = on ? row(y + j) : nullptr;
    int i = x;
    const int end = x + w;
    while (i < end) {
      const uint8_t b = *d++;
      if (b & 0x80) {
        if (on && i >= cx0 && i < cx1) p[i] = mix(p[i], c, ((b & 0x7F) * alpha + 63) / 127);
        i++;
        continue;
      }
      const int n = (b & 0x3F) + 1;
      if ((b & 0x40) && on) {
        int a = i < cx0 ? cx0 : i, z = i + n > cx1 ? cx1 : i + n;
        if (alpha >= 32)
          for (; a < z; a++) p[a] = c;
        else
          for (; a < z; a++) p[a] = mix(p[a], c, alpha);
      }
      i += n;
    }
  }
}

void Canvas::pill(const Rect& r, uint16_t c) {
  // Corners from a rounded square mask; everything between them is straight.
  if (!sees(r)) return;
  const int rad = r.h / 2 < r.w / 2 ? r.h / 2 : r.w / 2;
  for (int j = 0; j < r.h; j++) {
    int k = j < rad ? rad - 1 - j : (j >= r.h - rad ? j - (r.h - rad) : -1);
    float in = 0;  // how far the round edge is from the end of the row
    if (k >= 0) in = rad - sqrtf((float)rad * rad - (k + 0.5f) * (k + 0.5f));
    const int whole = (int)in;
    const int part = 32 - (int)((in - whole) * 32);
    rect({(int16_t)(r.x + whole + 1), (int16_t)(r.y + j), (int16_t)(r.w - 2 * whole - 2), 1}, c);
    for (int side = 0; side < 2; side++) {
      const int px = side ? r.x + r.w - 1 - whole : r.x + whole, py = r.y + j;
      if (px >= clip_.x && px < clip_.x + clip_.w && py >= clip_.y && py < clip_.y + clip_.h) {
        uint16_t* p = row(py) + px;
        *p = mix(*p, c, part);
      }
    }
  }
}

static const art::Glyph* find(const art::Font& f, const art::Glyph* set, char ch) {
  uint8_t u = (uint8_t)ch;
  if (u < f.first || u > f.last) {
    if (f.first > '?' || f.last < '?') return nullptr;
    u = '?';
  }
  return set + (u - f.first);
}

int textWidth(const art::Font& f, const char* s) {
  int w = 0;
  for (; *s; s++) {
    if (((uint8_t)*s & 0xC0) == 0x80) continue;  // the rest of a letter these fonts don't have
    const art::Glyph* g = find(f, f.glyphs, *s);
    if (g) w += g->adv;
  }
  return w;
}

int Canvas::letters(const art::Font& f, const art::Glyph* glyphs, const uint8_t* data, int x, int y, const char* s, uint16_t c, Align al) {
  const int width = textWidth(f, s);
  if (al == CENTER) x -= width / 2;
  if (al == RIGHT) x -= width;
  for (; *s; s++) {
    if (((uint8_t)*s & 0xC0) == 0x80) continue;
    const art::Glyph* g = find(f, glyphs, *s);
    if (!g) continue;
    if (g->w) mask(data + g->data, g->w, g->h, x + g->x, y + g->y, c, 32);
    x += g->adv;
  }
  return width;
}

int Canvas::text(const art::Font& f, int x, int y, const char* s, uint16_t c, Align al) {
  return letters(f, f.glyphs, f.data, x, y, s, c, al);
}

int Canvas::edge(const art::Font& f, int x, int y, const char* s, uint16_t c, Align al) {
  return f.edge_glyphs ? letters(f, f.edge_glyphs, f.edge_data, x, y, s, c, al) : textWidth(f, s);
}

void Canvas::frame(const uint8_t* px, int x, int y, int scale, const uint16_t* pal) {
  const Rect o = overlap(clip_, {(int16_t)x, (int16_t)y, (int16_t)(art::FRAME_W * scale), (int16_t)(art::FRAME_H * scale)});
  for (int j = o.y; j < o.y + o.h; j++) {
    const uint8_t* line = px + (j - y) / scale * (art::FRAME_W / 2);
    uint16_t* p = row(j);
    for (int i = o.x; i < o.x + o.w; i++) {
      const int u = (i - x) / scale;
      const uint8_t v = u & 1 ? line[u >> 1] & 15 : line[u >> 1] >> 4;
      if (v) p[i] = pal[v];
    }
  }
}

void Canvas::icon(art::IconId id, int x, int y, int scale, const uint16_t* pal) {
  const art::Icon& k = art::ICONS[id];
  for (int j = 0; j < k.h; j++)
    for (int i = 0; i < k.w; i++) {
      const uint8_t v = k.px[j * k.w + i];
      if (v) rect({(int16_t)(x + i * scale), (int16_t)(y + j * scale), (int16_t)scale, (int16_t)scale}, pal[v]);
    }
}

void Canvas::icon(art::IconId id, int x, int y, int scale, uint16_t c) {
  uint16_t pal[16];
  for (uint16_t& v : pal) v = c;
  icon(id, x, y, scale, pal);
}

}  // namespace gfx

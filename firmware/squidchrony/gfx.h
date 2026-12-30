// Drawing into a small window of the screen: colours, soft shapes, text and chunky pixel art.
//
// The whole screen doesn't fit in memory comfortably, so a picture is painted one window at a
// time: every drawing call takes screen coordinates and only touches what falls inside. Plain
// C++, so tests/host runs the same code and turns it into images.
#pragma once
#include <stdint.h>

#include "art.h"

namespace gfx {

struct Rect {
  int16_t x = 0, y = 0, w = 0, h = 0;
  bool empty() const { return w <= 0 || h <= 0; }
};
Rect overlap(const Rect& a, const Rect& b);

// Colour part of the way from a to b; t runs from 0 to 32.
uint16_t mix(uint16_t a, uint16_t b, int t);

enum Align : uint8_t { LEFT, CENTER, RIGHT };

int textWidth(const art::Font& f, const char* s);

class Canvas {
 public:
  Canvas(uint16_t* px, const Rect& window) : px_(px), win_(window), clip_(window) {}
  const Rect& window() const { return win_; }
  bool sees(const Rect& r) const { return !overlap(clip_, r).empty(); }
  void clip(const Rect& r) { clip_ = overlap(win_, r); }  // draw only inside r from now on
  void unclip() { clip_ = win_; }

  void fill(uint16_t c) { rect(win_, c); }
  void rect(const Rect& r, uint16_t c);
  void mask(const art::Mask& m, int x, int y, uint16_t c, int alpha = 32) { mask(m.data, m.w, m.h, x, y, c, alpha); }
  // A pill of any width: round ends, h tall (up to 24).
  void pill(const Rect& r, uint16_t c);
  // y is the top of a capital letter. Returns the width.
  int text(const art::Font& f, int x, int y, const char* s, uint16_t c, Align al = LEFT);
  // The same letters grown outwards; draw this first, then the text on top.
  int edge(const art::Font& f, int x, int y, const char* s, uint16_t c, Align al = LEFT);
  void frame(const uint8_t* px, int x, int y, int scale, const uint16_t* pal);
  void icon(art::IconId id, int x, int y, int scale, const uint16_t* pal);
  void icon(art::IconId id, int x, int y, int scale, uint16_t c);  // all one colour

 private:
  void mask(const uint8_t* data, int w, int h, int x, int y, uint16_t c, int alpha);
  int letters(const art::Font& f, const art::Glyph* glyphs, const uint8_t* data, int x, int y, const char* s, uint16_t c, Align al);
  uint16_t* row(int y) { return px_ + (y - win_.y) * win_.w - win_.x; }
  uint16_t* px_;
  Rect win_, clip_;
};

}  // namespace gfx

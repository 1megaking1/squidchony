#include "display.h"

#include <Adafruit_GFX.h>
#include <Adafruit_ST7789.h>
#include <Arduino.h>
#include <SPI.h>

#include "config.h"

namespace display {
namespace {

Adafruit_ST7789 tft(&SPI, PIN_TFT_CS, PIN_TFT_DC, PIN_TFT_RST);
screens::Painter painter;
bool bl_on = false;

void push(const gfx::Rect& r, uint16_t* px) { tft.drawRGBBitmap(r.x, r.y, px, r.w, r.h); }

}  // namespace

void begin() {
  pinMode(PIN_TFT_BL, OUTPUT);
  digitalWrite(PIN_TFT_BL, LOW);
  SPI.setRX(PIN_SPI_MISO);
  SPI.setTX(PIN_SPI_MOSI);
  SPI.setSCK(PIN_SPI_SCK);
  tft.init(240, 320);
  tft.setRotation(1);  // landscape, 320 wide
  tft.setSPISpeed(40000000);
  tft.fillScreen(art::BG);
  invalidate();
  setBacklight(true);
}

void setBacklight(bool on) {
  bl_on = on;
  digitalWrite(PIN_TFT_BL, on ? HIGH : LOW);
}

bool backlight() { return bl_on; }

bool update(const screens::View& v) { return painter.step(v, push); }

void show(const screens::View& v) {
  while (painter.step(v, push)) {
  }
}

void invalidate() { painter.invalidate(); }

}  // namespace display

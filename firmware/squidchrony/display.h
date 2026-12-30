// The 2.0" 320x240 ST7789 screen (Adafruit 4311), in landscape. What it shows is decided and
// painted in screens.cpp; this only sends the finished pixels to the glass.
//
// The caller draws only while no shot is being measured: SPI traffic and the LED current steps
// can couple into the radar amplifier.
#pragma once
#include <stdint.h>

#include "screens.h"

namespace display {

void begin();
void setBacklight(bool on);
bool backlight();
// Draw one piece of whatever changed (a few milliseconds). Returns true while there may be more
// to do, so the caller can stop in between, for instance when a shot starts.
bool update(const screens::View& v);
void show(const screens::View& v);  // draw all of it now
void invalidate();                  // redraw everything next time

}  // namespace display

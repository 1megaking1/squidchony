// Stands in for the Arduino core, just enough to run controls.cpp on a PC (test_lights.cpp).
#pragma once
#include <stdint.h>

typedef unsigned int uint;
enum { LOW = 0, HIGH = 1, INPUT_PULLUP = 2 };
void pinMode(int pin, int mode);
int digitalRead(int pin);
uint32_t millis();
void delayMicroseconds(unsigned int us);

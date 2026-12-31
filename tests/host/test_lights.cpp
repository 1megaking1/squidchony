// Host tests for the lights in the buttons: what the colors mean (lights.cpp), and whether the
// real pin code (controls.cpp) lights exactly those colors on both kinds of button, the ones
// whose shared wire goes to 5 V and the ones where it goes to ground.
#include <cstdio>
#include <string>

#include "config.h"
#include "controls.h"
#include "hardware/gpio.h"
#include "lights.h"

namespace {

int g_failures = 0;
void check(bool ok, const char* what) {
  std::printf("  [%s] %s\n", ok ? "PASS" : "FAIL", what);
  if (!ok) g_failures++;
}

// ---------------------------------------------------------------- the pins, and the LEDs on them

struct Pin {
  bool out = false, value = false, pull_down = false, input = false;
} pins[30];

constexpr float V_IO = 3.3f;
float rail = 5.0f;     // the shared wire of both lights: 5 V, or 0 for ground
bool to_ground = false;  // which way round the LEDs are

struct Led {
  int pin;
  float drop;  // where it starts to glow
};
const Led READ_LEDS[] = {{PIN_READ_RED, 1.6f}, {PIN_READ_GREEN, 2.2f}, {PIN_READ_BLUE, 2.5f}};
const Led MODE_LEDS[] = {{PIN_MODE_RED, 1.6f}, {PIN_MODE_GREEN, 2.2f}, {PIN_MODE_BLUE, 2.5f}};

float voltage(int pin) {
  const Pin& p = pins[pin];
  if (p.out) return p.value ? V_IO : 0.0f;
  for (const Led* set : {READ_LEDS, MODE_LEDS})
    for (int i = 0; i < 3; i++)
      if (set[i].pin == pin && !to_ground && rail > set[i].drop) return rail - set[i].drop;  // held up by the LED
  return 0.0f;
}

float across(const Led& l) { return to_ground ? voltage(l.pin) - rail : rail - voltage(l.pin); }

// Which LEDs carry current. Only a driven pin can: one that lets go passes nothing.
uint8_t lit(const Led* set) {
  uint8_t c = 0;
  for (int i = 0; i < 3; i++)
    if ((pins[set[i].pin].out || pins[set[i].pin].pull_down) && across(set[i]) >= set[i].drop) c |= 1 << i;
  return c;
}

}  // namespace

void gpio_init(uint p) { pins[p] = Pin{false, false, true, true}; }  // the pull-down is on after a reset
void gpio_set_dir(uint p, bool out) { pins[p].out = out; }
void gpio_put(uint p, bool value) { pins[p].value = value; }
bool gpio_get(uint p) { return pins[p].input && voltage(p) >= 2.0f; }
void gpio_pull_down(uint p) { pins[p].pull_down = true; }
void gpio_disable_pulls(uint p) { pins[p].pull_down = false; }
void gpio_set_input_enabled(uint p, bool on) { pins[p].input = on; }
void gpio_set_drive_strength(uint, enum gpio_drive_strength) {}
void pinMode(int, int) {}
int digitalRead(int) { return HIGH; }  // no button pressed
uint32_t millis() { return 0; }
void delayMicroseconds(unsigned int) {}

namespace {

using namespace lights;

void testPins() {
  std::printf("The pins\n");
  for (const bool ground : {false, true}) {
    to_ground = ground;
    rail = ground ? 0.0f : 5.0f;
    controls::begin();
    check(!lit(READ_LEDS) && !lit(MODE_LEDS), ground ? "shared on ground: dark at power-on" : "shared on 5 V: dark at power-on");
    bool right = true, tidy = true;
    for (int from = 0; from < 8; from++) {
      for (int to = 0; to < 8; to++) {
        controls::setLights({(Color)from, (Color)to});
        controls::setLights({(Color)to, (Color)from});
        right &= lit(READ_LEDS) == to && lit(MODE_LEDS) == from;
        for (const Led* set : {READ_LEDS, MODE_LEDS})
          for (int i = 0; i < 3; i++) tidy &= !pins[set[i].pin].pull_down && !pins[set[i].pin].input && voltage(set[i].pin) <= 3.6f;
      }
    }
    check(right, "every color, from every other color, on both buttons");
    check(tidy, "no pull-down or input left on, and no pin above 3.6 V");
  }

  // Power from USB alone: the 5 V rail is dead until MODE switches the battery on.
  to_ground = false;
  rail = 0.0f;
  controls::begin();
  controls::setLights({BLUE, BLUE});
  controls::setLights({OFF, OFF});
  rail = 5.0f;
  controls::setLights({GREEN, BLUE});
  check(lit(READ_LEDS) == GREEN && lit(MODE_LEDS) == BLUE, "right as soon as the 5 V comes up");
  controls::setLights({});
  check(!lit(READ_LEDS) && !lit(MODE_LEDS), "both off");
}

void testMeaning() {
  std::printf("What the colors mean\n");
  Lights l;
  Input in;
  auto read = [&](uint32_t t) { in.now_ms = t; return l.update(in).read; };
  auto mode = [&](uint32_t t) { in.now_ms = t; return l.update(in).mode; };

  l.hello(1000);
  check(read(1000) == RED && mode(1299) == RED && read(1300) == GREEN && mode(1600) == BLUE && read(1900) == OFF && mode(1900) == OFF,
        "start-up check: both red, green, blue, then off");

  in.want_measure = true;
  check(read(2000) == BLUE, "READ: blue while the radar warms up");
  in.measuring = true;
  check(read(2500) == GREEN, "READ: green when ready");
  l.heard(3000, true);
  check(read(3000) == WHITE && read(3249) == WHITE && read(3250) == GREEN, "READ: white flash for a good shot, then green again");
  l.heard(4000, false);
  check(read(4000) == RED && read(4599) == RED && read(4600) == GREEN, "READ: red flash for no clear reading");
  l.heard(5000, false);
  l.heard(5100, true);
  check(read(5100) == WHITE && read(5400) == GREEN, "READ: the latest shot counts");
  bool steady = true;
  for (uint32_t t = 6000; t < 7000; t += 10) {
    if (t % 100 == 0) l.heard(t, true);
    steady &= read(t) == WHITE;
  }
  check(steady, "READ: steady white through a 10 per second burst");
  l.heard(8000, true);
  in.want_measure = in.measuring = false;
  check(read(8100) == WHITE && read(8300) == OFF, "READ: letting go right after the shot still shows the flash");
  l.heard(0xFFFFFFF0u, true);
  check(read(0x10) == WHITE && read(300) == OFF, "READ: the clock running over after 49 days doesn't matter");

  check(mode(9000) == OFF, "MODE: dark with Wi-Fi off");
  in.wifi = true;
  int on = 0;
  for (uint32_t t = 10000; t < 12000; t += 10) on += mode(t) == BLUE;
  check(on == 100, "MODE: blinks blue while waiting for a phone");
  in.measuring = true;
  steady = true;
  for (uint32_t t = 12000; t < 14000; t += 10) steady &= mode(t) == BLUE;
  check(steady, "MODE: doesn't blink while measuring");
  in.measuring = false;
  in.phone = true;
  steady = true;
  for (uint32_t t = 14000; t < 16000; t += 10) steady &= mode(t) == BLUE;
  check(steady, "MODE: steady blue with a phone connected");
  in.batt_low = true;
  check(mode(16000) == RED, "MODE: a low battery comes first");
  in.wifi = in.phone = false;
  check(mode(16500) == RED, "MODE: ...with Wi-Fi off too");
}

}  // namespace

int main() {
  testMeaning();
  testPins();
  std::printf("\n%s (%d failure%s)\n", g_failures ? "FAILED" : "ALL CHECKS PASSED", g_failures, g_failures == 1 ? "" : "s");
  return g_failures ? 1 : 0;
}

#include "controls.h"

#include <Arduino.h>
#include <hardware/gpio.h>

#include "config.h"

namespace controls {
namespace {

constexpr uint32_t DEBOUNCE_MS = 25;

struct Button {
  int pin;
  Event down, up, click, lng, off;  // off = NONE: this button has no hold-to-turn-off
  bool stable = false;  // debounced pressed state
  bool raw = false;
  uint32_t raw_since = 0;
  uint32_t down_at = 0;
  bool off_sent = false;
  bool ignore = false;  // this press is the one that switched the chrono on: no events
};

Button read_btn{PIN_BTN_READ, READ_DOWN, READ_UP, READ_CLICK, READ_LONG, NONE};
Button mode_btn{PIN_BTN_MODE, MODE_DOWN, MODE_UP, MODE_CLICK, MODE_LONG, MODE_OFF};

Event queue[8];
uint8_t q_head = 0, q_tail = 0;

void push(Event e) {
  uint8_t next = (q_head + 1) & 7;
  if (next == q_tail) return;  // full: drop
  queue[q_head] = e;
  q_head = next;
}

void update(Button& b, uint32_t now) {
  bool r = digitalRead(b.pin) == LOW;
  if (r != b.raw) {
    b.raw = r;
    b.raw_since = now;
  }
  if (b.raw != b.stable && now - b.raw_since >= DEBOUNCE_MS) {
    b.stable = b.raw;
    if (b.stable) {
      b.down_at = now;
      b.off_sent = false;
      b.ignore = false;
      push(b.down);
    } else if (b.ignore) {
      b.ignore = false;  // released the power-on press: nothing to report
    } else {
      push(b.up);
      uint32_t held = now - b.down_at;
      if (!b.off_sent) push(held < LONG_MS ? b.click : b.lng);
    }
  }
  if (b.stable && !b.ignore && b.off != NONE && !b.off_sent && now - b.down_at >= OFF_MS) {
    b.off_sent = true;
    push(b.off);
  }
}

void init(Button& b, uint32_t now) {
  pinMode(b.pin, INPUT_PULLUP);
  delayMicroseconds(50);  // let the pull-up charge the line
  b.raw = b.stable = digitalRead(b.pin) == LOW;
  b.raw_since = b.down_at = now;
  b.ignore = b.stable;
}

// A button's light: a pin for each color, and one shared wire that goes to 5 V or to ground,
// whichever way the button is made. A color is on when its pin pulls low (shared on 5 V) or
// drives high (shared on ground), and off when the pin lets go. Letting go matters on 5 V: a
// pin held at 3.3 V would leave enough across a red LED to glow.
struct Light {
  uint pin[3];  // red, green, blue: bits 0-2 of a Color
  uint8_t shown = lights::OFF;
  bool on_5v = false;
};

Light read_light{{PIN_READ_RED, PIN_READ_GREEN, PIN_READ_BLUE}};
Light mode_light{{PIN_MODE_RED, PIN_MODE_GREEN, PIN_MODE_BLUE}};

void init(Light& l) {
  for (uint p : l.pin) {
    gpio_init(p);
    gpio_disable_pulls(p);
    gpio_set_input_enabled(p, false);
    gpio_set_drive_strength(p, GPIO_DRIVE_STRENGTH_12MA);
  }
}

// With the shared wire on 5 V, a pin that is only pulled down weakly still reads high: the LED
// holds it up. The input is enabled just for the reading, because on early RP2350s an enabled
// input overpowers the pull-down (erratum E9).
bool sharedOn5V(const Light& l) {
  for (uint p : l.pin) gpio_pull_down(p);
  delayMicroseconds(200);
  bool high = false;
  for (uint p : l.pin) {
    gpio_set_input_enabled(p, true);
    delayMicroseconds(2);
    high |= gpio_get(p);
    gpio_set_input_enabled(p, false);
    gpio_disable_pulls(p);
  }
  return high;
}

void show(Light& l, uint8_t color) {
  if (color == l.shown) return;
  // Look again every time it comes on: on USB power alone the 5 V isn't there yet.
  if (l.shown == lights::OFF) l.on_5v = sharedOn5V(l);
  l.shown = color;
  for (int i = 0; i < 3; i++) {
    gpio_put(l.pin[i], !l.on_5v);
    gpio_set_dir(l.pin[i], color >> i & 1);
  }
}

}  // namespace

bool begin() {
  uint32_t now = millis();
  init(read_btn, now);
  init(mode_btn, now);
  init(read_light);
  init(mode_light);
  return mode_btn.stable;
}

Event poll(uint32_t now) {
  update(read_btn, now);
  update(mode_btn, now);
  if (q_tail == q_head) return NONE;
  Event e = queue[q_tail];
  q_tail = (q_tail + 1) & 7;
  return e;
}

bool readHeld() { return read_btn.stable && !read_btn.ignore; }
bool modeHeld() { return mode_btn.stable; }

uint32_t modeHeldMs(uint32_t now) {
  return mode_btn.stable && !mode_btn.ignore ? now - mode_btn.down_at : 0;
}

void setLights(const lights::Pair& p) {
  show(read_light, p.read);
  show(mode_light, p.mode);
}

}  // namespace controls

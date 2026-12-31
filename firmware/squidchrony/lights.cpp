#include "lights.h"

namespace lights {

void Lights::hello(uint32_t now_ms) {
  hello_ = true;
  hello_ms_ = now_ms;
}

void Lights::heard(uint32_t now_ms, bool clear) {
  flash_ = clear ? WHITE : RED;
  flash_ms_ = now_ms;
}

Pair Lights::update(const Input& in) {
  if (hello_) {
    static const Color step[] = {RED, GREEN, BLUE};
    const uint32_t i = (in.now_ms - hello_ms_) / HELLO_MS;
    if (i < 3) return {step[i], step[i]};
    hello_ = false;
  }

  Pair p;
  if (flash_ && in.now_ms - flash_ms_ >= (flash_ == WHITE ? GOT_IT_MS : AGAIN_MS)) flash_ = OFF;
  p.read = flash_ ? flash_ : in.measuring ? GREEN : in.want_measure ? BLUE : OFF;

  if (in.batt_low) {
    p.mode = RED;
  } else if (in.wifi) {
    // While measuring it stays on instead of blinking: nothing should switch as a shot goes by.
    const bool on = in.phone || in.measuring || (in.now_ms / BLINK_MS) % 2;
    p.mode = on ? BLUE : OFF;
  }
  return p;
}

}  // namespace lights

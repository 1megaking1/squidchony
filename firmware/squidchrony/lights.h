// What the lights in the READ and MODE buttons mean.
//
//   READ  blue: the radar is warming up    green: ready, shoot
//         white flash: got the shot        red flash: no clear reading, shoot again
//   MODE  red: battery low                 blue: a phone is connected (blinks while waiting for one)
//
// Each color is only ever fully on or off: dimming would be noise in the radar band.
// This class only decides; controls.cpp drives the pins. Portable C++ (host-tested).
#pragma once
#include <stdint.h>

namespace lights {

enum Color : uint8_t { OFF = 0, RED = 1, GREEN = 2, BLUE = 4, WHITE = RED | GREEN | BLUE };

constexpr uint32_t HELLO_MS = 300;  // each color of the start-up check
constexpr uint32_t GOT_IT_MS = 250;
constexpr uint32_t AGAIN_MS = 600;
constexpr uint32_t BLINK_MS = 500;

struct Input {
  uint32_t now_ms = 0;
  bool want_measure = false;  // READ held, auto read, or the phone's Measure switch
  bool measuring = false;     // ...and the radar has warmed up
  bool wifi = false;
  bool phone = false;         // a phone is on the chrono's Wi-Fi
  bool batt_low = false;
};

struct Pair {
  Color read = OFF;
  Color mode = OFF;
};

class Lights {
 public:
  // Start-up check: both buttons go red, green, blue, so a wire in the wrong hole shows.
  void hello(uint32_t now_ms);
  // A shot went by. clear: it gave a reading to trust.
  void heard(uint32_t now_ms, bool clear);
  Pair update(const Input& in);

 private:
  Color flash_ = OFF;
  uint32_t flash_ms_ = 0;  // when it started
  bool hello_ = false;
  uint32_t hello_ms_ = 0;
};

}  // namespace lights

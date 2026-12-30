// Chrony, the squid who lives in the chronograph: what mood it's in and how to draw it.
//
// It hatches with the first shot it hears and grows as the shots add up. It never gets ill and
// never dies; it just waits, and naps when nobody is around. While the radar is measuring it
// holds still and listens, so the screen (and the wires to it) stay quiet: only a blink every
// few seconds, and one change of face per shot.
//
// No Arduino calls: the same code runs in tests/host.
#pragma once
#include <stdint.h>

#include "art.h"

namespace pet {

enum class Mood : uint8_t { Hello, Idle, Listening, Cheer, Dance, Confused, Dizzy, Tickled, Curious, Sleepy, Tired, Growing };
enum class Heard : uint8_t { Good, Weak, Odd };  // Odd: far from the rest of the string

struct Fx {
  uint8_t icon = art::ICON_N;  // ICON_N: nothing
  uint8_t scale = 0;
  int16_t x = 0, y = 0;  // from the corner of the squid's box
};

// Everything needed to draw it. Compared byte by byte to see whether anything changed.
struct Look {
  uint8_t stage = art::EGG, pose = art::IDLE_A;
  int8_t dx = 0, dy = 0;
  uint8_t pop = 0;  // 1 to 3: a splat of that ink behind it
  uint8_t hidden = 0;
  Fx fx[2];
};

// How grown up it is after hearing this many shots, and the names of the stages.
art::Stage stageFor(uint32_t fed);
uint32_t stageStart(art::Stage s);  // shots needed for a stage
const char* stageName(art::Stage s);
// Holding still, and tucked in: for the pictures at switching on and off.
Look posed(art::Stage s, art::Pose p);
Look asleep(art::Stage s);

struct Input {
  uint32_t now_ms = 0;
  uint32_t idle_ms = 0;  // since anyone last used the chrono
  uint32_t fed = 0;      // shots heard in its life
  bool measuring = false, menu = false, batt_low = false;
};

class Pet {
 public:
  void begin(uint32_t now, uint32_t fed);
  void shot(uint32_t now, Heard h);
  void missed(uint32_t now) { shot(now, Heard::Weak); }  // a shot it couldn't read
  void tickle() { tickled_ = true; }
  // Call every pass. True once when it has just grown into a new stage.
  bool update(const Input& in);
  Look look() const;
  Mood mood() const { return mood_; }
  art::Stage stage() const { return stage_; }

 private:
  void set(Mood m, uint32_t now, uint32_t hold_ms);
  Mood mood_ = Mood::Hello;
  art::Stage stage_ = art::EGG;
  uint32_t since_ = 0, until_ = 0, now_ = 0;
  uint16_t heard_ = 0;  // shots since it started listening
  bool measuring_ = false, grown_ = false, tickled_ = false;
};

}  // namespace pet

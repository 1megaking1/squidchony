#include "pet.h"

namespace pet {
namespace {

using namespace art;

constexpr uint32_t NAP_AFTER_MS = 45000;
constexpr uint32_t GROW_MS = 3200, GROW_SWAP_MS = 1300;

Fx fx(IconId icon, int scale, int x, int y) {
  Fx f;
  f.icon = icon;
  f.scale = (uint8_t)scale;
  f.x = (int16_t)x;
  f.y = (int16_t)y;
  return f;
}
// The egg and the hatchling are short, so things float lower beside them.
Look lowered(Look k) {
  for (Fx& f : k.fx) {
    if (k.stage <= HATCHLING && f.icon != ICON_N && f.y < 40) f.y += 24;
  }
  return k;
}

}  // namespace

Stage stageFor(uint32_t fed) {
  int s = 0;
  while (s + 1 < STAGE_N && fed >= STAGE_START[s + 1]) s++;
  return (Stage)s;
}
uint32_t stageStart(Stage s) { return s < STAGE_N ? STAGE_START[s] : 0; }
const char* stageName(Stage s) { return s < STAGE_N ? STAGE_NAME[s] : ""; }

Look posed(Stage s, Pose p) {
  Look k;
  k.stage = s;
  k.pose = p;
  return k;
}
Look asleep(Stage s) {
  Look k = posed(s, SLEEP_A);
  k.fx[0] = fx(I_ZED, 3, 78, 8);
  return lowered(k);
}

void Pet::set(Mood m, uint32_t now, uint32_t hold_ms) {
  if (m != mood_ || hold_ms) since_ = now;
  mood_ = m;
  until_ = now + hold_ms;
}

void Pet::begin(uint32_t now, uint32_t fed) {
  stage_ = stageFor(fed);
  now_ = now;
  set(Mood::Hello, now, 3000);
}

void Pet::shot(uint32_t now, Heard h) {
  if (mood_ == Mood::Growing) return;
  if (h != Heard::Weak) heard_++;
  // While measuring it only pulls one face per shot; a burst just keeps the face up.
  Mood m = h == Heard::Good ? Mood::Cheer : h == Heard::Odd ? Mood::Dizzy : Mood::Confused;
  set(m, now, measuring_ ? 900 : 1600);
}

bool Pet::update(const Input& in) {
  now_ = in.now_ms;
  const bool stopped = measuring_ && !in.measuring;
  measuring_ = in.measuring;
  if (stopped && heard_) {
    heard_ = 0;
    set(Mood::Dance, now_, 2400);
  } else if (tickled_ && !measuring_ && mood_ != Mood::Growing) {
    set(Mood::Tickled, now_, 1800);
  }
  tickled_ = false;
  if (stageFor(in.fed) < stage_) stage_ = stageFor(in.fed);  // started over with a new egg
  // No show while measuring: once the shooting pauses it simply appears in its new shape.
  if (measuring_ && stageFor(in.fed) > stage_ && now_ - since_ > 1500) {
    stage_ = stageFor(in.fed);
    set(Mood::Listening, now_, 0);
    return true;
  }
  if (mood_ == Mood::Growing && measuring_) set(Mood::Listening, now_, 0);
  if (mood_ == Mood::Growing) {
    if (!grown_ && now_ - since_ >= GROW_SWAP_MS) {
      stage_ = stageFor(in.fed);
      return grown_ = true;
    }
    if ((int32_t)(until_ - now_) > 0) return false;
  } else if (!measuring_ && stageFor(in.fed) > stage_) {
    grown_ = false;
    set(Mood::Growing, now_, GROW_MS);
    return false;
  }
  const bool temporary = mood_ == Mood::Cheer || mood_ == Mood::Dizzy || mood_ == Mood::Confused ||
                         (!measuring_ && (mood_ == Mood::Hello || mood_ == Mood::Dance || mood_ == Mood::Tickled));
  if (temporary && (int32_t)(until_ - now_) > 0) return false;
  Mood next = Mood::Idle;
  if (measuring_) next = Mood::Listening;
  else if (in.menu) next = Mood::Curious;
  else if (in.batt_low) next = Mood::Tired;
  else if (in.idle_ms > NAP_AFTER_MS) next = Mood::Sleepy;
  if (next != mood_) set(next, now_, 0);
  return false;
}

Look Pet::look() const {
  Look k;
  k.stage = stage_;
  const uint32_t t = now_ - since_;
  auto two = [&](uint32_t ms, Pose a, Pose b) { return t / ms % 2 ? b : a; };  // Tamagotchi-style: two pictures, back and forth
  const bool odd = t / 600 % 2;
  switch (mood_) {
    case Mood::Hello:
      k.pose = two(350, WAVE_A, WAVE_B);
      break;
    case Mood::Idle: {
      const uint32_t c = t % 9000;
      k.pose = (c > 2400 && c < 2540) || (c > 7200 && c < 7340) ? BLINK : c > 4800 && c < 6000 ? LOOK : odd ? IDLE_B : IDLE_A;
      break;
    }
    case Mood::Listening:
      k.pose = t % 6000 > 5850 ? LISTEN_BLINK : LISTEN;
      k.fx[0] = fx(I_WAVES, 2, 86, 10);
      break;
    case Mood::Cheer:
      k.pose = measuring_ ? HAPPY_A : two(260, HAPPY_A, HAPPY_B);
      if (k.pose == HAPPY_A) k.dy = -4;
      k.fx[0] = fx(I_SPARK, 2, 2, 10);  // up in the corners, clear of the number beside the squid
      k.fx[1] = fx(I_SPARK, 2, 86, 2);
      break;
    case Mood::Dance:
      k.pose = two(300, DANCE_L, DANCE_R);
      k.dy = t / 150 % 2 ? 0 : -3;
      k.fx[t / 600 % 2] = t / 600 % 2 ? fx(I_NOTE, 2, 2, 66) : fx(I_NOTE, 2, 86, 60);
      break;
    case Mood::Confused:
      k.pose = CONFUSED;
      k.fx[0] = fx(I_QUESTION, 3, 86, 0);
      break;
    case Mood::Dizzy:
      k.pose = measuring_ ? DIZZY_A : two(320, DIZZY_A, DIZZY_B);
      k.fx[0] = fx(I_STAR, 2, k.pose == DIZZY_A ? 10 : 78, 2);
      break;
    case Mood::Tickled:
      k.pose = two(200, HAPPY_B, HAPPY_A);
      k.fx[0] = fx(I_HEART, 2, 0, odd ? 20 : 26);
      k.fx[1] = fx(I_HEART, 2, 88, odd ? 10 : 4);
      break;
    case Mood::Curious:
      k.pose = t % 4000 > 3850 ? BLINK : LOOK;
      break;
    case Mood::Sleepy: {
      const bool in_breath = t / 1100 % 2;
      k.pose = in_breath ? SLEEP_B : SLEEP_A;
      k.fx[0] = fx(I_ZED, 2, 76, in_breath ? 8 : 12);
      if (in_breath) k.fx[1] = fx(I_ZED, 2, 90, 0);
      break;
    }
    case Mood::Tired:
      k.pose = two(900, TIRED_A, TIRED_B);
      k.fx[0] = fx(I_SWEAT, 2, 88, odd ? 22 : 16);
      break;
    case Mood::Growing:
      if (!grown_) {  // wriggling harder and harder
        k.pose = t / (t < 700 ? 160 : 90) % 2 ? DANCE_R : DANCE_L;
        k.dx = t / 90 % 2 ? 2 : -2;
      } else {
        k.pose = two(300, STAR, HAPPY_A);
        k.pop = (uint8_t)(1 + t / 300 % 3);
        k.fx[0] = fx(I_STAR, 2, 0, odd ? 60 : 8);
        k.fx[1] = fx(I_STAR, 2, 88, odd ? 8 : 60);
      }
      break;
  }
  return lowered(k);
}

}  // namespace pet

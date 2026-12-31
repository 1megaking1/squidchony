# Using the chrono

## Quick start

1. Hold MODE for about a second to switch it on, until the readings appear and both buttons go
   red, green, blue. The squid tells you the Wi-Fi name (`CHRONO-xxxx`) for a few seconds.
2. Hold it upright on top of the barrel, like an X-Radar: radar end down, about an inch behind
   the muzzle, the screen facing you. Or stand it on its head 3–6 ft in front of the muzzle, aimed
   back at it, with the shot passing 3–4 in above the radar, and use your phone. Pick the same
   mounting in the menu or on the phone, and for downrange enter the distance.
3. **Hold READ and shoot once it's green.** Let go when you're done. Each shot appears as a big
   number with the string's statistics underneath. Or turn on Auto read and just shoot.

## Buttons

| Button | Press | Does |
|---|---|---|
| READ | hold | measure while held |
| READ | click | tickle the squid |
| MODE | hold about 1 s, while off | switch on |
| MODE | click | start a new string |
| MODE | hold about 1 s and let go | open the menu |
| MODE | hold 3 s | switch off (shots and settings are saved first) |

The first press after the screen has timed out only wakes it (holding READ still measures).
While you hold MODE, the screen says what letting go will do.

**Menu:** MODE moves to the next item, READ changes it, holding MODE closes the menu (it also
closes after 30 s). Items: projectile, report (muzzle or at the chrono), units, sensitivity,
mounting, distance (downrange only), auto read, auto off, Wi-Fi, delete last shot, ink, and the
squid itself (how many shots until it grows).

## The lights

| Button | Light | Means |
|---|---|---|
| READ | blue | the radar is waking up (half a second) |
| READ | green | ready: shoot |
| READ | white flash | got the shot |
| READ | red flash | no clear reading: shoot again |
| MODE | blue | a phone is connected |
| MODE | blinking blue | waiting for a phone |
| MODE | red | battery low: charge soon |

READ is dark when it isn't measuring, and MODE is dark with Wi-Fi off. In a fast burst READ stays
white until the burst is over. When the chrono switches on, both buttons go red, green, blue once,
so you can see that every color works. The buttons on the phone page's squid light up the same way.

## The screen

![Six screens: ready, listening, a string of shots, a weak echo, the menu, low battery](images/screen.png)

- **Top strip:** what the big number is (MUZZLE or AT CHRONO), a paintball or a dart, a clock when
  Auto read is on, the Wi-Fi sign (dim until a phone connects), and the battery. The dripping
  paint turns neon while it's measuring.
- **The big number** is the last shot.
- **Below it:** the shot's number in this string, how far it was from the average, and how far the
  echo stood above the noise (dB). "weak" in yellow means the echo was weak or the track didn't
  fit well; treat that reading with suspicion.
- **Hearts** show how consistent the string is, from the third shot on. Five hearts means the SD
  is at most 0.7% of the average (2 fps at 285), four at most 1.2% (3.4 fps), three 2% (5.7 fps),
  two 3.5% (10 fps), and one is anything wilder.
- **The tiles:** average, SD, spread (fastest minus slowest), slowest, fastest, and shots per
  second in the latest burst (3+ shots under 0.6 s apart).
- **Messages** come up in the squid's speech bubble: "New string", "No reading: weak echo", "Echo
  clipped: move back", "Battery low: charge soon", "Radar warming up", "Off in 15 s: tap a button".

## The squid

Chrony lives in the chrono and grows up on the shots it hears. It never gets hungry and can't
die, so there's nothing to look after.

| Shots heard | It is |
|---|---|
| 0 | an egg |
| 1 | a Hatchling |
| 25 | a Squirt |
| 100 | a Sharpshooter |
| 500 | Squid Royalty |

It listens while you hold READ, cheers at a good reading, looks puzzled at a weak one, and gets
dizzy when a shot is far off the rest of its string. Let go of READ and it dances. It naps
when nothing has happened for 45 seconds, looks tired when the battery is low, and likes being
tickled (click READ, or tap it on the phone). It sits still while measuring, because redrawing the
screen is electrical noise the radar can do without.

**Ink** sets the colors of the screen and the phone page: Bubblegum, Orange Fizz, Grape Soda, Blue
Razz or Melon, or "Surprise me" for new ink with every string. Pick it in the menu or on the
phone. The phone page also has the squid's name (up to 12 plain letters) and "Start over with a
new egg".

## Switching on and off

- **On:** hold MODE about a second ("Keep holding MODE" shows until it's ready). A quick tap
  does nothing, so it won't switch on from a knock in a bag. If something keeps MODE pressed,
  it switches back off after 10 seconds (but keep MODE from being pressed in the bag anyway:
  while it's held, the chrono can't fully cut its power).
- **Off:** hold MODE for 3 seconds, or tap "Turn the chrono off" on the phone page.
- **Auto off:** after 15 minutes without use it switches itself off. Every shot and button
  press counts as use, and so does having the phone page open; just holding READ doesn't. In
  the last 15 seconds the screen counts down, and any button keeps it on. Set it in the menu
  (5, 15, 30 or 60 minutes, or never) or on the phone (any number of minutes, 0 = never).
- **Flat battery:** below 6.4 V it saves and switches itself off.
- **Off, it draws almost nothing** (only the battery's protection and charger boards), so a
  charged battery lasts for months in a bag.

**The radar sleeps between strings.** It's powered while you hold READ (or with Auto read on,
or while the phone's Measure is on) and for a minute after. Waking it takes half a second
("Radar warming up"), so press READ a moment before the first shot of a string. On the phone
the status shows "Radar asleep" or "Warming up". `radar_hold_s` (see docs/firmware.md) sets
the minute; 0 keeps the radar on whenever the chrono is on.

## The phone

Join `CHRONO-xxxx` in Settings > Wi-Fi (it says "No Internet Connection"; that's expected),
then open Safari to `192.168.4.1` or `chrono.local`. Add it to the Home Screen once and it opens
from its own squid icon. The page shows the same numbers and the same squid, plus a chart, the
shot log, earlier strings, and the settings. It follows the phone's light or dark mode.

![The phone page: the squid with the last shot on its belly, the chart, and the squid's own card](images/phone.png)

On the phone you can:

- **Measure** without touching the chrono (it measures until you tap again, or for a minute
  after the phone goes away).
- **Delete last** (with undo), rename strings, start a new string.
- **Export CSV** (download to Files or copy).
- **Calibrate:** shoot a string through this and another chrono, type in the other one's
  average, tap Calibrate. Later shots are scaled to match (each radar module's frequency is a
  little off from 24.125 GHz, up to about ±0.4%).
- **Last shot (WAV):** download the raw samples of the last shot, for working on the signal
  processing.

## Getting good readings

- **Downrange:** keep the line of fire within a few inches of the radar's face. The fit
  corrects for the angle, but a small angle means a stronger, cleaner echo. Farther away is
  fine for paintballs; darts give much weaker echoes, so start at 3 ft.
- **On the barrel:** hold it square to the barrel, so that the radar looks straight along it, and
  about an inch behind the muzzle. The radar sits next to the marker's moving parts (or a
  blaster's flywheels) this way, so if readings drop out, try downrange. If your foot or barrel
  is much taller or shorter than in the plans, enter the two mount distances on the phone.
- "No reading: weak echo" often: move closer, set sensitivity High, or raise the amplifier
  gain one step (docs/hardware.md).
- "Echo clipped" often: move back, or lower the gain one step.
- Speeds from shots marked WEAK, or with a low dB, are the least trustworthy.

## Battery and charging

Charge over the charger's USB-C socket from a phone charger; it takes a few hours. It can be
on or off while charging, but don't measure while it charges: the charger's switching shows up
as noise. If you leave it on, it switches itself off after the Auto off time and the charger
then finishes normally. The battery shows LOW! below 6.6 V; charge soon after that.

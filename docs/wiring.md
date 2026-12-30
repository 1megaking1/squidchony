# Wiring map

Every part, leg and wire for the solderable half-size breadboards (ElectroCookie, the 5-pack
with a mini board: Amazon B07ZYNWJ1S). It takes **two** of the five boards:

- **Main board:** the Pico, both power switches, the 5 V regulator, both button LED drivers
  and the battery reading. The battery, the buttons and the screen wire to it.
- **Radar board:** the amplifier and its own quiet 5 V supply. It gets its own board because
  it has to sit in the copper-shielded radar chamber, right behind the radar, which plugs into
  its back.

The two boards are joined by four wires. Nothing here has been built yet, so go through the
[meter checks](#check-it-before-the-pico-and-the-radar-go-in) as you go: they catch a wrong
wire before it can hurt the Pico or the radar.

> **Wired something already?** The Pico's pins moved to make this layout fit. Use the pins
> below and flash the newest firmware: older firmware uses the old pins.

## Reading the map

- Holes are named row first: **21A** is row 21, column A.
- In each row, A to E are joined together and F to J are joined together. The gap down the
  middle splits them.
- **L+** and **L−** are the two long rails on the left, **R+** and **R−** the ones on the
  right, and the number after them is the row: L−24 is the left − rail beside row 24.
- **The left rails are not joined to the right rails** on this board. Jumpers do that where
  it's wanted.
- Yellow legs cross other strips. Slip a bit of insulation (stripped from hookup wire) over
  those before you fit them.
- Drawings show the parts side, with the USB socket at the top.

Your boards may differ slightly from the published drawing this map is based on. Before
soldering, check with a meter that 1A beeps to 1E, that 1E doesn't beep to 1F, and that L+1
beeps to L+30.

## Main board

![Main board wiring map](wiring/main-board.svg)

<!-- main-board:begin -->
### Parts, in the order to fit them

| Part | Value | Holes | Job |
|---|---|---|---|
| **Lying flat** |  |  |  |
| R12 | 10k | 20D and 25D; insulate both legs | GP15 to Q3's base: holds the power on |
| R15 | 10k | 20G and 24G; insulate both legs | GP16 to Q4's base: radar on |
| D3 | 1N5817 | plain end 30A, banded end 28E | reverse-battery protection |
| R11 | 100k | 26C and 28C | turns Q1 off when nothing holds it on |
| R13 | 100k | 25A and L−25 | keeps Q3 off while the Pico sleeps |
| R18 | 4.7k | 19B and 23B; insulate the leg in 23B | GP14 to Q6's base |
| D2 | 1N4148 | plain end 17A, banded end 21A; insulate both legs | lets GP13 read the MODE button |
| D1 | 1N4148 | plain end 26E, banded end 21E; insulate both legs | lets the MODE button switch Q1 on |
| R16 | 100k | 20J and 18J | keeps the radar off while the Pico starts |
| R17 | 4.7k | 19I and 22I | GP17 to Q5's base |
| R14 | 100k | 25J and 27J | turns Q2 off when Q4 lets go |
| R19 | 470k | 27H and 30H | battery reading, top half |
| R20 | 100k | 30F and 28F | battery reading, bottom half |
| D4 | 1N5817 | plain end R+5, banded end 2J | stops USB feeding back into the battery |
| **Small transistors, chips and sockets** |  |  |  |
| Q6 | 2N3904 | C 22C, B 23C, E 24C; flat side to the right | switches the MODE LED |
| Q3 | 2N3904 | E 24B, B 25B, C 26B; flat side to the left | holds Q1 on |
| Q5 | 2N3904 | C 21H, B 22H, E 23H; flat side to the right | switches the READ LED |
| Q4 | 2N3904 | E 23I, B 24I, C 25I; flat side to the left | switches Q2 |
| **Capacitors** |  |  |  |
| C14 | 1 nF | 9J and 8J | last filter before the Pico's analog input |
| C13 | 100 nF | 30G and 28G | smooths the battery reading |
| C12 | 100 µF | + R+26, − R−26 | 5 V output capacitor |
| C11 | 470 µF | + L+29, − L−29 | battery-side capacitor |
| **Tall ones last** |  |  |  |
| Q1 | FQP27P06 | G 26D, D 27D, S 28D; printed face to the left | main power switch |
| Q2 | FQP27P06 | G 25G, D 26G, S 27G; printed face to the left | radar power switch |
| U2 | MIC2940A-5.0 | IN 27I, GND 28I, OUT 29I; printed face to the left | 5 V regulator |

### Jumper wires

| Wire | From | To | Job |
|---|---|---|---|
| W1 | B1 | B2 | joins the two ground rails |
| W2 | 27E | 27F | switched battery to the right half |
| W3 | 27A | L+27 | switched battery to the left + rail |
| W4 | 24A | L−24 | ground for Q3 and Q6 |
| W5 | 8A | L−8 | Pico ground to the left rail |
| W6 | 23J | R−23 | ground for Q4 and Q5 |
| W7 | 28J | R−28 | ground for U2 |
| W8 | 29J | R+29 | 5 V to the right + rail |
| W9 | 13J | R−13 | Pico ground to the right rail |
| W10 | 30J | 10J | battery reading to GP26 |

### Wires that leave the board

| Wire | Hole | Goes to | Carries |
|---|---|---|---|
| BATTERY + | 30E | BMS board, P+ | battery + |
| BATTERY − | L−26 | BMS board, P− | ground |
| MODE switch | 21C | MODE button, NO contact | MODE button |
| MODE switch GND | 18B | MODE button, C contact | ground |
| MODE LED − | 22A | MODE button, LED − | MODE LED − |
| MODE LED + | R+22 | MODE button, LED + | 5 V |
| READ switch | 16A | READ button, NO contact | GP12, READ button |
| READ switch GND | 13A | READ button, C contact | ground |
| READ LED − | 21J | READ button, LED − | READ LED − |
| READ LED + | R+20 | READ button, LED + | 5 V |
| Screen MISO | 1A | screen MISO | GP0, screen MISO |
| Screen TCS | 2A | screen TCS | GP1, screen TCS |
| Screen GND | 3A | screen GND | ground |
| Screen SCK | 4A | screen SCK | GP2, screen SCK |
| Screen MOSI | 5A | screen MOSI | GP3, screen MOSI |
| Screen DC | 6A | screen DC | GP4, screen DC |
| Screen RST | 7A | screen RST | GP5, screen RST |
| Screen Lite | 9A | screen Lite | GP6, screen Lite |
| Screen SDCS | 10A | screen SDCS | GP7, screen SDCS |
| Screen VIN | 5J | screen VIN (3.3 V) | 3.3 V |
| Radar + | 26F | radar board, 3H | Radar + |
| Radar GND | 23F | radar board, 5H | ground |
| Signal | 9I | radar board, 19H | signal to the Pico |
| Signal GND | 8I | radar board, 21H | ground |

<details><summary>What every strip carries (handy with a multimeter)</summary>

Rails: L+ switched battery, L− ground, R+ 5 V, R− ground.

| Row | A–E | F–J |
|---|---|---|
| 1 | GP0, screen MISO | – |
| 2 | GP1, screen TCS | Pico supply (VSYS) |
| 3 | ground | ground |
| 4 | GP2, screen SCK | – |
| 5 | GP3, screen MOSI | 3.3 V |
| 6 | GP4, screen DC | – |
| 7 | GP5, screen RST | – |
| 8 | ground | ground |
| 9 | GP6, screen Lite | signal to the Pico |
| 10 | GP7, screen SDCS | battery reading |
| 11 | – | – |
| 12 | – | – |
| 13 | ground | ground |
| 14 | – | – |
| 15 | – | – |
| 16 | GP12, READ button | – |
| 17 | GP13, reads MODE | – |
| 18 | ground | ground |
| 19 | GP14, MODE LED | GP17, READ LED |
| 20 | GP15, power hold | GP16, radar switch |
| 21 | MODE button | READ LED − |
| 22 | MODE LED − | Q5's base |
| 23 | Q6's base | ground |
| 24 | ground | Q4's base |
| 25 | Q3's base | Q2's gate |
| 26 | Q1's gate | Radar + |
| 27 | switched battery | switched battery |
| 28 | battery, after D3 | ground |
| 29 | – | 5 V |
| 30 | battery + | battery reading |

</details>
<!-- main-board:end -->

## Radar board

![Radar board wiring map](wiring/radar-board.svg)

<!-- radar-board:begin -->
### Parts, in the order to fit them

| Part | Value | Holes | Job |
|---|---|---|---|
| **Lying flat** |  |  |  |
| R21 | 10 Ω | 6F and 6E | supply filter |
| R22 | 10 Ω | 7C and 9C | radar supply filter (three in parallel) |
| R23 | 10 Ω | 7D and 9D | radar supply filter |
| R24 | 10 Ω | 9F and 9E | radar supply filter |
| R4 | 4.7k | 12C and 16C; insulate both legs | first stage input |
| R6 | 4.7k | 13H and 17H; insulate the leg in 17H | second stage input |
| R5 | 4.7k | 17B and 20B | 2.5 V reference to the op-amp |
| R2 | 10k | 20F and 20E | makes the 2.5 V reference |
| R3 | 10k | 20A and L−20 | makes the 2.5 V reference |
| R26 | 10k | 16J and 19J | output divider, top |
| R27 | 15k | 19I and 21I | output divider, bottom |
| FB1 | ferrite | 3G and 6G | keeps digital noise out |
| **Small transistors, chips and sockets** |  |  |  |
| U1 | OPA2365 | pins 1–4 in 15E–18E, pins 5–8 in 18F–15F (pin 1 and the dot at the top left) | the amplifier, on its adapter board |
| U3 | MCP1702-5.0 | GND 5B, IN 6B, OUT 7B; flat side to the left | quiet 5 V |
| C3 | 22 nF | 10D and 12D; in a socket | low cutoff, stage 1 |
| C8 | 22 nF | 15A and 13A; in a socket | low cutoff, stage 2 |
| R7 | 220k | 16D and 15D; in a socket | gain, stage 1 |
| C6 | 27 pF | 16B and 15B; in a socket | high cutoff, stage 1 |
| R8 | 220k | 17G and 16G; in a socket | gain, stage 2 |
| C7 | 27 pF | 17I and 16I; in a socket | high cutoff, stage 2 |
| C20 | 100 nF | soldered on top of U1, from its pin 8 to its pin 4 | op-amp supply, right on U1's pins 8 and 4 |
| **Capacitors** |  |  |  |
| C21 | 100 nF | 17C and 18C | quiets the reference |
| C16 | 1 µF | 6D and 4D | U3 input |
| C17 | 1 µF | 7I and 5I | U3 output |
| C4 | 10 µF | + 20D, − 22D | steadies the reference |
| C19 | 10 µF | + R+17, − R−17 | op-amp supply |
| C15 | 470 µF | + 6A, − L−6 | supply filter |
| C18 | 1000 µF | + 9A, − L−11 | radar supply filter |

### Jumper wires

| Wire | From | To | Job |
|---|---|---|---|
| W1 | 4A | L−4 | ground to the left rail |
| W2 | 5C | 4C | ground for U3 |
| W3 | 5E | 5F | ground to the right half |
| W4 | 5J | R−5 | ground to the right rail |
| W5 | 7E | 7F | quiet 5 V to the right half |
| W6 | 7J | R+7 | quiet 5 V to the right + rail |
| W7 | 9J | R+9 | 5 V for R24 |
| W8 | 11C | L−13 | radar ground |
| W9 | 13E | 13F | stage 1 to stage 2 |
| W10 | 15J | R+15 | 5 V for U1 |
| W11 | 18A | L−18 | ground for U1 |
| W12 | 20J | R+20 | 5 V for the reference |
| W13 | 21J | R−21 | output ground |
| W14 | 22A | L−22 | ground for C4 |
| W15 | 17D | 18G | reference to U1 pin 5 (**on the back**) |

### Wires that leave the board

| Wire | Hole | Goes to | Carries |
|---|---|---|---|
| Radar + | 3H | main board, 26F | Radar + |
| Radar GND | 5H | main board, 23F | ground |
| Signal | 19H | main board, 9I | signal to the Pico |
| Signal GND | 21H | main board, 8I | ground |

<details><summary>What every strip carries (handy with a multimeter)</summary>

Rails: L+ –, L− ground, R+ quiet 5 V, R− ground.

| Row | A–E | F–J |
|---|---|---|
| 1 | – | – |
| 2 | – | – |
| 3 | – | Radar + |
| 4 | ground | – |
| 5 | ground | ground |
| 6 | U3's input | after FB1 |
| 7 | quiet 5 V | quiet 5 V |
| 8 | – | – |
| 9 | radar supply | quiet 5 V |
| 10 | radar signal | – |
| 11 | ground | – |
| 12 | C3 to R4 | – |
| 13 | C8 to R6 | C8 to R6 |
| 14 | – | – |
| 15 | stage 1 output | quiet 5 V |
| 16 | stage 1 input | stage 2 output |
| 17 | 2.5 V reference | stage 2 input |
| 18 | ground | 2.5 V reference |
| 19 | – | signal to the Pico |
| 20 | 2.5 V divider | quiet 5 V |
| 21 | – | ground |
| 22 | ground | – |

</details>
<!-- radar-board:end -->

## Order of work

1. Flat parts first, then the jumper wires. On the main board, R12 and R15 must go in before
   the Pico, because their top legs end up underneath it.
2. Transistors, chips and small capacitors, then the big capacitors, then the three tall parts
   (Q1, Q2 and U2).
3. The wires that leave the board. Twist these together in pairs: Radar + with Radar GND, and
   Signal with Signal GND.
4. The meter checks below.
5. **The Pico last**, with its USB socket at the top edge, then the radar.

Things to watch:

- The metal backs of Q1, Q2 and U2 are live, and each carries something different: switched
  battery, radar supply and ground. Keep them from touching each other and the copper foil.
- On the main board, never join the pair of holes at the top edge (above row 1): that would
  connect the battery to the 5 V rail. The pair at the bottom edge is W1. On the radar board,
  leave both pairs open.
- The Pico covers the main board's upper middle screw hole. Mount that board by its corner
  holes (M2).
- Keep metal away from the Wi-Fi antenna, the end of the Pico at row 20.
- Unplug the battery and USB whenever you solder.
- If your buttons' LEDs are bare ones (no built-in resistor), put 150 Ω in the LED + wire.

## Check it before the Pico and the radar go in

**With everything off**, the meter on ohms, the black probe on L−:

| Board | Red probe on | You want |
|---|---|---|
| Main | R− | under 1 Ω |
| Main | L+, R+, 30E, 26F, 2J | not a short; it may start low and climb while a capacitor charges |
| Radar | R− | under 1 Ω |
| Radar | 3H, R+, 9B | not a short |

**Battery on, no Pico, no radar**, the meter on volts, the black probe on L−:

| Do this | Red probe on | You want |
|---|---|---|
| Nothing yet | L+ | close to 0 V |
| Join 21C to L− with a bit of wire (this is what pressing MODE does) | L+ | battery voltage, less about 0.3 V |
| Same | R+ | 4.9 to 5.1 V |
| Same | 2J (feeds the Pico) | 4.6 to 5.0 V |
| Same | 10J (battery reading) | the L+ voltage ÷ 5.7: 1.3 to 1.4 V |
| Same, and also join 20F to R+ | 26F | the same as L+ |
| Take both wires away | L+ | falls back to 0 V within a few seconds |

Then connect the radar board (still without the radar) and join 21C to L− and 20F to R+ again.
On the radar board, black probe on L−:

| Red probe on | You want |
|---|---|
| R+ | 4.9 to 5.1 V |
| 9B (radar VCC) | the same as R+ |
| 11B (radar GND) | 0 V |
| 17A (reference) | 2.4 to 2.6 V |
| 15D and 16F (both amplifier outputs) | 2.4 to 2.6 V |
| 19H (signal to the Pico) | 1.4 to 1.6 V |

All good? Take the battery off, wait a minute, fit the Pico, and plug the radar in. First check
the names printed beside its pins against **V, S and G** on the map: clones don't all agree, and
the wrong way round would damage it.

## Fitting it in the case

- The radar plugs into the **back** of the radar board, with its flat copper squares facing
  away from the board. It covers rows 5 to 15.
- The radar board has the same size and corner holes as the main board, so the two can stack
  on standoffs. Put the copper-foil wall between them, with the four wires through one small
  hole.
- Ground the foil at one point only, beside U3: 4B on the radar board.

## How the map is made

`python3 tools/wiring_map.py` draws both maps and writes the tables above. It also follows the
board's copper and the jumpers to check that every connection in the circuit is there, that
nothing else touches, that no hole is used twice and that no two parts are in each other's
way. To move a part, change its holes in that file and run it again. CI runs it with
`--check`.

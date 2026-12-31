# Wiring map

Every part, leg and wire for the solderable half-size breadboards (ElectroCookie, the 5-pack
with a mini board: Amazon B07ZYNWJ1S). It takes **two** of the five half-size boards:

- **Main board:** the Pico, the main power switch, the 5 V regulator and the battery reading.
  The battery, the screen and both buttons with their lights wire to it.
- **Radar board:** the radar plugs into this one. It also holds the amplifier, its own quiet 5 V
  supply and the switch that turns them on. It's a separate board so that it can sit in the
  copper-shielded front half of the case.

Five wires join the two boards. **The mini board isn't needed:** everything fits without it,
and the radar circuit wouldn't fit on it (it has no power rails, and the amplifier and the big
capacitors take most of the room).

The two boards go [back to back](#how-it-fits-together), with a grounded copper plate between
them. The tallest parts lie on their sides, so the case is only about 37 mm (1½ in) thick.

Nothing here has been built yet, so go through the
[meter checks](#check-it-before-the-pico-and-the-radar-go-in) as you go: they catch a wrong
wire before it can hurt the Pico or the radar.

> **Started from an earlier map?** On the radar board, the radar has moved to the middle of the
> case. Its socket, R2, R3, C3, C4 and the jumpers W9, W10 and W14 to W17 have new holes; everything
> else on that board stays where it was. The main board last changed for the RGB lights in the
> buttons. Follow this version and flash the newest firmware. If older firmware has already run on
> your Pico, also set the bore line to 31 mm on the phone (Settings, Radar position).

## Reading the maps

- Holes are named row first: **21A** is row 21, column A.
- In each row, A to E are joined together and F to J are joined together. The gap down the
  middle splits them.
- **L+** and **L−** are the two long rails on the left, **R+** and **R−** the ones on the
  right, and the number after them is the row: L−24 is the left − rail beside row 24.
- **The left rails are not joined to the right rails** on this board. Jumpers do that where
  it's wanted.
- Every part is drawn at its real size and shape, seen from above, turned the way it goes in.
  Look for the flat side of a small transistor, the band on a diode, the stripe
  (minus) on a big capacitor and the dot on the amplifier chip.
- Q1, Q2 and U2 are drawn lying flat with their metal side up, and C11, C12, C15 and C18 lying
  on their sides. Bend their legs to fit.
- A small circle with a single leg is a part standing on end over one of its holes, with its
  other leg bent over to the second hole: R7, R8, R12, R16, D2 and D3.
- No part covers another part, a leg or a wire, with two exceptions. C20 lies on top of U1 on
  purpose. The radar plugs in last, above four of the wires, so the map only shows its outline.
- Yellow legs (radar board only) cross other strips. Slip a bit of insulation (stripped from
  hookup wire) over those before you fit them.

Your boards may differ slightly from the published drawing this map is based on. Before
soldering, check with a meter that 1A beeps to 1E, that 1E doesn't beep to 1F, and that L+1
beeps to L+30.

## Main board

![Map of the main board: the Pico at the top, the power parts at the bottom, and the wires to the battery, buttons and screen](wiring/main-board.svg)

### Parts by number

![Every part on the main board: its shape, number, what it is, what it does and which holes it goes in](wiring/main-board-parts.svg)

<!-- main-board:begin -->
<details><summary>The same lists as text</summary>

| Number | What it is | Job | Holes |
|---|---|---|---|
| **Resistors** | *either way round* |  |  |
| **R11** | 100 kΩ resistor<br>bands: brown black black orange brown | turns Q1 off when nothing holds it on | 27C and 29C |
| **R12** | 10 kΩ resistor<br>bands: brown black black red brown | GP15 to Q3's base: holds the power on | 20B and 21B<br>stands up over 20B |
| **R13** | 100 kΩ resistor<br>bands: brown black black orange brown | keeps Q3 off until the Pico says so | 21E and 23D |
| **R19** | 470 kΩ resistor<br>bands: yellow violet black orange brown | battery reading, top half | 28E and 30F |
| **R20** | 100 kΩ resistor<br>bands: brown black black orange brown | battery reading, bottom half | 30J and R−30 |
| **Diodes** | *the band must be at the marked end* |  |  |
| **D1** | 1N4148 diode<br>small glass tube with a black band | lets the MODE button switch Q1 on | band end in 28F<br>other end in 27E |
| **D2** | 1N4148 diode<br>small glass tube with a black band | lets GP28 read the MODE button | band end in 28H<br>other end in 29H<br>stands up over 29H, band on top |
| **D3** | 1N5817 diode<br>black tube with a pale band | protects against a battery put in backwards | band end in 29D<br>other end in 30D<br>stands up over 30D, band on top |
| **D4** | 1N5817 diode<br>black tube with a pale band | stops USB feeding back into the battery | band end in 2I<br>other end in R+2 |
| **Small transistors and chips** | *the flat side, or the dot, matters* |  |  |
| **Q3** | 2N3904 transistor<br>printed 2N3904 | holds Q1 on | E in 25B, B in 26B, C in 27B<br>flat side to the left |
| **Small capacitors** | *either way round* |  |  |
| **C13** | 100 nF capacitor<br>printed 104 | smooths the battery reading | 10I and 13I |
| **C14** | 1 nF capacitor<br>printed 102 | last filter before the Pico's analog input | 9J and 8J |
| **Big capacitors** | *+ and − matter* |  |  |
| **C11** | 470 µF capacitor, 16 V<br>round can with its value printed on it | steadies the battery power | + in L+18 (long leg)<br>− in L−18 (stripe side)<br>lies on its side, toward the top |
| **C12** | 100 µF capacitor, 25 V<br>round can with its value printed on it | steadies the 5 V, right at U2 | + in 24E (long leg)<br>− in 23E (stripe side)<br>lies on its side, toward the right |
| **Power parts** | *lay them flat, metal side up, with tape over the metal* |  |  |
| **Q1** | FQP27P06 MOSFET<br>printed FQP27P06 | main power switch | G in 27A, D in 28A, S in 29A<br>lies flat, past the left edge |
| **U2** | MIC2940A regulator, 5 V<br>printed MIC2940A-5.0 | makes 5 V for the Pico and the button lights | IN in 22A, GND in 23A,<br>OUT in 24A<br>lies flat, past the left edge |
| **Last** | *after the meter checks* |  |  |
| **PICO** | Raspberry Pi Pico 2 WH<br>USB socket at the top edge | the controller | left pins: 1C–20C<br>right pins: 1H–20H |

| Wire | From | To | Job |
|---|---|---|---|
| W1 | bottom edge, left | bottom edge, right | joins the two ground rails |
| W2 | 8A | L−8 | Pico ground to the left rail |
| W3 | 13J | R−13 | Pico ground to the right rail |
| W4 | 21D | 26D | power hold, down to Q3 |
| W5 | 23C | 25C | ground for U2 |
| W6 | 25E | R−26 | U2 and Q3 to the right rail |
| W7 | 28B | 22B | switched battery to U2 |
| W8 | 22C | L+20 | switched battery to the left + rail |
| W9 | 24D | R+25 | 5 V to the right + rail |
| W10 | 7J | 29J | MODE button, down to D2 |
| W11 | 10J | 30I | battery reading to GP26 |

</details>

### Wires that leave the board

| Wire | Hole | Goes to | Carries |
|---|---|---|---|
| BATTERY + | 30B | BMS board, P+ | battery + |
| BATTERY − | R−29 | BMS board, P− | ground |
| READ switch | 12J | READ button, wire 1 (green) | GP22, READ button |
| READ switch GND | R−11 | READ button, wire 2 (green) | ground |
| READ blue | 14J | READ button, wire 3 (blue) | GP21, READ blue |
| READ green | 15J | READ button, wire 4 (green) | GP20, READ green |
| READ red | 16J | READ button, wire 5 (red) | GP19, READ red |
| READ shared | R+10 or R−10 | READ button, wire 6 (black) | 5 V or ground ([which?](#the-black-wire)) |
| MODE switch | 28J | MODE button, wire 1 (green) | MODE button |
| MODE switch GND | R−27 | MODE button, wire 2 (green) | ground |
| MODE blue | 17J | MODE button, wire 3 (blue) | GP18, MODE blue |
| MODE green | 19J | MODE button, wire 4 (green) | GP17, MODE green |
| MODE red | 20J | MODE button, wire 5 (red) | GP16, MODE red |
| MODE shared | R+18 or R−18 | MODE button, wire 6 (black) | 5 V or ground ([which?](#the-black-wire)) |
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
| Radar on | 12A | radar board, 6A | GP9, radar on |
| Radar + | L+19 | radar board, 5B | switched battery |
| Radar GND | L−19 | radar board, L−15 | ground |
| Signal | 9I | radar board, 16J | signal to the Pico |
| Signal GND | 8I | radar board, R−15 | ground |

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
| 7 | GP5, screen RST | GP28, reads MODE |
| 8 | ground | ground |
| 9 | GP6, screen Lite | signal to the Pico |
| 10 | GP7, screen SDCS | battery reading |
| 11 | – | – |
| 12 | GP9, radar on | GP22, READ button |
| 13 | ground | ground |
| 14 | – | GP21, READ blue |
| 15 | – | GP20, READ green |
| 16 | – | GP19, READ red |
| 17 | – | GP18, MODE blue |
| 18 | ground | ground |
| 19 | – | GP17, MODE green |
| 20 | GP15, power hold | GP16, MODE red |
| 21 | Q3's base | – |
| 22 | switched battery | – |
| 23 | ground | – |
| 24 | 5 V | – |
| 25 | ground | – |
| 26 | Q3's base | – |
| 27 | Q1's gate | – |
| 28 | switched battery | MODE button |
| 29 | battery, after D3 | GP28, reads MODE |
| 30 | battery + | battery reading |

</details>
<!-- main-board:end -->

## The buttons

![The back of a button with its six numbered wires, the hole each one goes in for READ and for MODE, and the test for the black wire](wiring/buttons.svg)

This is for RGB buttons with six wires, the 3–6 V kind with the resistors built in. The lights
run straight from the Pico's pins, so there's nothing else to add. What the colors mean is in
[Using the chrono](using.md#the-lights).

### The black wire

The three colors share the black wire. On some buttons that wire is +, on others it's −, and
sellers rarely say which. The chrono works with both, but the wire has to go in the matching rail:

| Black is | READ | MODE | |
|---|---|---|---|
| + | R+10 | R+18 | the more common kind |
| − | R−10 | R−18 | green and blue are a little dimmer |

**Test it first:** set the meter to diode and touch wire 5 (red) with the red probe and wire 6
(black) with the black one.

- The red light glows, or the meter shows a number: **black is −**.
- Nothing? Swap the probes. If it lights up now, **black is +**.
- Nothing either way? Try a 3 V coin cell instead: its + side counts as the red probe.

Put it in the wrong rail and nothing breaks; that button just stays dark. Move the wire to the
other hole.

## Radar board

![Map of the radar board: its supply at the top, the amplifier in the middle, and a dashed square at the bottom where the radar plugs in. A small picture shows the board with the radar in place](wiring/radar-board.svg)

### Parts by number

![Every part on the radar board: its shape, number, what it is, what it does and which holes it goes in](wiring/radar-board-parts.svg)

<!-- radar-board:begin -->
<details><summary>The same lists as text</summary>

| Number | What it is | Job | Holes |
|---|---|---|---|
| **Resistors** | *either way round* |  |  |
| **R2** | 10 kΩ resistor<br>bands: brown black black red brown | makes the 2.5 V reference, top half | R+30 and 30J |
| **R3** | 10 kΩ resistor<br>bands: brown black black red brown | makes the 2.5 V reference, bottom half | 25I and 23I |
| **R4** | 4.7 kΩ resistor<br>bands: yellow violet black brown brown | with R7, sets how much stage 1 amplifies | 23B and 20B |
| **R5** | 4.7 kΩ resistor<br>bands: yellow violet black brown brown | takes the 2.5 V reference to U1 | 22H and 25H |
| **R6** | 4.7 kΩ resistor<br>bands: yellow violet black brown brown | with R8, sets how much stage 2 amplifies | 17H and 21H<br>insulate the leg in 17H<br>insulate the leg in 21H |
| **R7** | 220 kΩ resistor<br>bands: red red black orange brown | sets how much stage 1 amplifies | 20D and 19D<br>stands up over 20D<br>use a socket: you may swap it |
| **R8** | 220 kΩ resistor<br>bands: red red black orange brown | sets how much stage 2 amplifies | 21G and 20G<br>stands up over 21G<br>use a socket: you may swap it |
| **R14** | 100 kΩ resistor<br>bands: brown black black orange brown | turns Q2 off when Q4 lets go | 3C and 5C |
| **R15** | 10 kΩ resistor<br>bands: brown black black red brown | GP9 to Q4's base: radar on | 6D and 2D<br>insulate the leg in 2D<br>insulate the leg in 6D |
| **R16** | 100 kΩ resistor<br>bands: brown black black orange brown | keeps the radar off while the Pico starts | 6C and 7D<br>stands up over 6C |
| **R21** | 10 Ω resistor<br>bands: brown black black gold brown | smooths the battery power, with C15 | 3I and 7I |
| **R22** | 10 Ω resistor<br>bands: brown black black gold brown | smooths the radar's 5 V, with C18 | 9H and 14H |
| **R23** | 10 Ω resistor<br>bands: brown black black gold brown | side by side with R22 | 9G and 14G |
| **R24** | 10 Ω resistor<br>bands: brown black black gold brown | side by side with R22 and R23 | 9I and 14I |
| **R26** | 10 kΩ resistor<br>bands: brown black black red brown | scales the signal for the Pico, top half | 20I and 16I<br>insulate the leg in 16I<br>insulate the leg in 20I |
| **R27** | 15 kΩ resistor<br>bands: brown green black red brown | scales the signal for the Pico, bottom half | 16G and 18G |
| **Ferrite bead** | *either way round* |  |  |
| **FB1** | Ferrite bead<br>gray bead on a wire | keeps the Pico's noise out of the radar | 4E and 3F |
| **Small transistors and chips** | *the flat side, or the dot, matters* |  |  |
| **Q4** | 2N3904 transistor<br>printed 2N3904 | switches Q2 on | E in 1E, B in 2E, C in 3E<br>flat side to the left |
| **U1** | OPA2365 amplifier<br>chip soldered to its blue adapter first | amplifies the radar's tiny signal, twice | pins 1–4: 19E–22E<br>pins 5–8: 22F–19F<br>dot at the top left |
| **U3** | MCP1702 regulator, 5 V<br>printed 1702; looks like a 2N3904, so read it | makes quiet 5 V for the radar and U1 | GND in 7C, IN in 8C,<br>OUT in 9C<br>flat side to the left |
| **Small capacitors** | *either way round* |  |  |
| **C3** | 22 nF film capacitor<br>red box, printed .022 or 22n | blocks slow things like hands, stage 1 | 28I and 26I<br>use a socket: you may swap it |
| **C6** | 27 pF capacitor<br>printed 270 (or 27) | cuts noise above the signal, stage 1 | 20C and 19C<br>use a socket: you may swap it |
| **C7** | 27 pF capacitor<br>printed 270 (or 27) | cuts noise above the signal, stage 2 | 21J and 20J<br>use a socket: you may swap it |
| **C8** | 22 nF film capacitor<br>red box, printed .022 or 22n | blocks slow things like hands, stage 2 | 19A and 17A<br>use a socket: you may swap it |
| **C16** | 1 µF capacitor<br>printed 105 | steadies the power into U3 | 7F and 7E |
| **C17** | 1 µF capacitor<br>printed 105 | steadies the 5 V out of U3 | R+8 and R−6 |
| **C20** | 100 nF capacitor<br>printed 104 | steadies U1's power | on top of U1,<br>from its pin 8 to its pin 4 |
| **C21** | 100 nF capacitor<br>printed 104 | steadies the 2.5 V reference | 21C and 22C |
| **Big capacitors** | *+ and − matter* |  |  |
| **C4** | 10 µF capacitor, 50 V<br>round can with its value printed on it | steadies the 2.5 V reference | + in 30I (long leg)<br>− in 29I (stripe side)<br>stands up |
| **C15** | 470 µF capacitor, 16 V<br>round can with its value printed on it | smooths the battery power into U3 | + in L+9 (long leg)<br>− in L−9 (stripe side)<br>lies on its side, toward the bottom |
| **C18** | 1000 µF capacitor, 16 V<br>round can with its value printed on it | smooths the radar's 5 V | + in 14F (long leg)<br>− in 12F (stripe side)<br>lies on its side, toward the left |
| **C19** | 10 µF capacitor, 50 V<br>round can with its value printed on it | steadies U1's power | + in R+21 (long leg)<br>− in R−21 (stripe side)<br>stands up |
| **Power parts** | *lay them flat, metal side up, with tape over the metal* |  |  |
| **Q2** | FQP27P06 MOSFET<br>printed FQP27P06 | switches the radar board on and off | G in 3A, D in 4A, S in 5A<br>lies flat, past the left edge |
| **Radar socket** | *the radar itself plugs in after the meter checks* |  |  |
| **V S G** | 3-pin socket for the radar<br>check your radar's printing against V S G | the radar plugs into it | V = VCC, in 27G<br>S = IF, the signal, in 28G<br>G = GND, in 29G<br>gold squares face out |

| Wire | From | To | Job |
|---|---|---|---|
| W1 | bottom edge, left | bottom edge, right | joins the two ground rails |
| W2 | 1A | L−1 | ground for Q4 |
| W3 | 7A | L−7 | ground for U3 and C16 |
| W4 | 7G | 8E | filtered battery to U3 |
| W5 | 8A | L+8 | filtered battery to C15 |
| W6 | 9E | 9F | quiet 5 V to the right half |
| W7 | 9J | R+9 | quiet 5 V to the right + rail |
| W8 | 12J | R−12 | ground for C18 |
| W9 | 14J | 27J | 5 V for the radar, down to its socket |
| W10 | 26F | 23C | radar signal, from C3 to R4 |
| W11 | 17E | 17F | stage 1 to stage 2 |
| W12 | 18J | R−18 | output ground |
| W13 | 19J | R+19 | 5 V for U1 |
| W14 | 22D | 23G | ground for U1, to the right half |
| W15 | 23J | R−23 | ground for U1 and R3, to the rail |
| W16 | 25F | 30F | 2.5 V reference, down to R2 and C4 |
| W17 | 29J | R−29 | ground for the radar and C4 |
| W18 | 21D | 22G | reference to U1 pin 5 (**on the back**) |

</details>

### Wires that leave the board

| Wire | Hole | Goes to | Carries |
|---|---|---|---|
| Signal | 16J | main board, 9I | signal to the Pico |
| Signal GND | R−15 | main board, 8I | ground |
| Radar on | 6A | main board, 12A | radar on |
| Radar GND | L−15 | main board, L−19 | ground |
| Radar + | 5B | main board, L+19 | switched battery |
| Copper | 7B | the copper plate | ground |

<details><summary>What every strip carries (handy with a multimeter)</summary>

Rails: L+ U3's input, L− ground, R+ quiet 5 V, R− ground.

| Row | A–E | F–J |
|---|---|---|
| 1 | ground | – |
| 2 | Q4's base | – |
| 3 | Q2's gate | after FB1 |
| 4 | switched radar supply | – |
| 5 | switched battery | – |
| 6 | radar on | – |
| 7 | ground | U3's input |
| 8 | U3's input | – |
| 9 | quiet 5 V | quiet 5 V |
| 10 | – | – |
| 11 | – | – |
| 12 | – | ground |
| 13 | – | – |
| 14 | – | radar supply |
| 15 | – | – |
| 16 | – | signal to the Pico |
| 17 | C8 to R6 | C8 to R6 |
| 18 | – | ground |
| 19 | stage 1 output | quiet 5 V |
| 20 | stage 1 input | stage 2 output |
| 21 | 2.5 V reference | stage 2 input |
| 22 | ground | 2.5 V reference |
| 23 | C3 to R4 | ground |
| 24 | – | – |
| 25 | – | 2.5 V divider |
| 26 | – | C3 to R4 |
| 27 | – | radar supply |
| 28 | – | radar signal |
| 29 | – | ground |
| 30 | – | 2.5 V divider |

</details>
<!-- radar-board:end -->

## Order of work

1. Lowest parts first: resistors, diodes and the jumper wires. Then the small transistors,
   chips and capacitors, then the big capacitors, then the power parts (Q1, Q2 and U2) and the
   radar's socket. The parts tables are in this order.
   - Bend the legs of a part that lies down before you solder it, then hold it against the map:
     check + and − on a capacitor, and that the metal side is up on Q1, Q2 and U2.
   - Solder the amplifier chip to its adapter before the adapter goes on the board.
2. The wires that leave the board. Twist these together in pairs: Radar + with Radar GND, and
   Signal with Signal GND. [Test each button's black wire](#the-black-wire) before you solder it.
3. The meter checks below.
4. **The Pico last**, with its USB socket at the top edge, then the radar. Once the radar is in,
   it covers W1, W10, W14 and W16, so finish the checks before that.
5. Cut every leg on the back of both boards to under 2 mm. The Pico's pins stick out about 4 mm,
   so they need it too: the copper plate goes right behind them.
6. Cover the metal of Q1, Q2 and U2 with tape, and put a dab of hot glue under each part that
   lies down so that nothing rattles.

Things to watch:

- **Q1's and Q2's metal carries battery power, and U2's is ground.** Lying flat, they're close to
  the wall of the case, so keep the copper foil away from Q2 even with the tape on.
- Leave the pair of holes at the top edge (above row 1) empty on both boards: joining them
  would connect the battery to 5 V. The pair at the bottom edge is W1.
- Keep metal away from the Wi-Fi antenna, the end of the Pico at row 20.
- Unplug the battery and USB whenever you solder.
- If your buttons' lights have no resistors built in, put 150 Ω in each of the three color wires
  (3, 4 and 5).

## Check it before the Pico and the radar go in

With the Pico out, the holes for its pins make handy test points.

**With everything off**, the meter on ohms, the black probe on L−:

| Board | Red probe on | You want |
|---|---|---|
| Main | R− | under 1 Ω |
| Main | L+, R+, 2H | not a short; it may start low and climb while a capacitor charges |
| Radar | R− | under 1 Ω |
| Radar | L+, R+, 27F, 4B | not a short |

**Battery on, no Pico, no radar, radar board not connected yet**, the meter on volts, the black
probe on L−:

| Do this | Red probe on | You want |
|---|---|---|
| Nothing yet | L+ | close to 0 V |
| Hold MODE down (or join 28G, D1's banded leg, to L−) | L+ | battery voltage, less about 0.3 V |
| Same | R+ | 4.9 to 5.1 V |
| Same | 2H (feeds the Pico) | 4.6 to 5.0 V |
| Same | 10H (battery reading) | the L+ voltage ÷ 5.7: 1.2 to 1.4 V |
| Let go of MODE | L+ | falls back to 0 V within a few seconds |

Then connect the radar board, still without the radar. Hold MODE again and join 12C to R+ on the
main board with a bit of wire: that's the Pico's "radar on" pin. On the radar board, black probe
on L−:

| Red probe on | You want |
|---|---|
| 4B (after the switch, Q2) | the same as L+ on the main board |
| R+ | 4.9 to 5.1 V |
| 27F (radar VCC) | the same as R+ |
| 29F (radar GND) | 0 V |
| 22J (reference) | 2.4 to 2.6 V |
| 19B and 20H (both amplifier outputs) | 2.4 to 2.6 V |
| 16H (signal to the Pico) | 1.4 to 1.6 V |

Take the 12C wire away: 4B should fall back to 0 V.

All good? Take the battery off, wait a minute, fit the Pico, and plug the radar in with a bit of
foam under its metal can. First check the names printed beside its pins against **V, S and G** on
the map: clones don't all agree, and the wrong way round would damage it.

**Now the lights.** With the battery connected and the firmware on the Pico, hold MODE until it
switches on. Both buttons should go red, green, blue:

| You see | Do this |
|---|---|
| Red, green, blue on both | all good |
| The colors in another order | two color wires are swapped |
| One color missing | check that color's wire and hole |
| One button stays dark | move its [black wire](#the-black-wire) to the other rail |
| Dark on USB power, fine on the battery | normal when black is + |

## How it fits together

![The case from the side on a barrel, then its front and back beside an X-Radar, then standing downrange](wiring/stack.svg)

- **Back to back.** The radar board's parts face the front of the case, toward the shot. The main
  board's face the back, toward you. Turn the main board upside down, so that its USB end is
  behind the radar: then Q1, Q2 and U2 all reach past the boards on the same side.
- **One center line.** The radar, the screen and the barrel are all in the middle of the case. The
  boards themselves sit a little to one side, because Q1, Q2 and U2 need the room: 12.7 mm (½ in)
  from the outside of the case to the boards' edge on that side puts the radar in the middle.
- **The corners.** One M2 × 12 nylon screw goes through each corner: board, 2 mm spacer, plate,
  2 mm spacer, board, nut. Do this before the radar goes in, because its edge covers one of them.
  Don't use the two big holes in the middle.
- **The plate** is copper foil on a 1 mm sheet of plastic, with tape over both sides so that no
  leg can touch it. Foil goes up the sides of the radar's half too. **Ground it at one point
  only:** 7B on the radar board, beside U3.
- **The radar** plugs into the radar board with its gold squares facing out through the window and
  its metal can facing in, about 5 mm above the board. It hangs on three pins, so put a bit of foam
  under the can to hold it level.
- **The five wires** between the boards go round the edges of the plate, not through it: Radar on,
  Radar + and Radar GND on Q2's side, Signal and Signal GND on the other.
- **The screen** goes on the back, behind the Pico and right above the barrel. The buttons and the
  battery sit above the boards.
- **USB:** the Pico's socket faces the bottom end of the case. Leave an opening there and you can
  update the firmware without taking anything apart.
- **Wi-Fi:** the plate is also right behind the Pico's antenna. Try the phone's range before you
  close the case. If it's short, cut a notch in the plate behind the antenna (rows 9 to 14 of the
  radar board).

| | Size |
|---|---|
| Thick | about 37 mm (1½ in) |
| Wide | about 68 mm (2.7 in) |
| Tall, with a flat pack up to about 50 × 34 × 20 mm | about 150 mm (6 in) |
| Tall, with two 18650s in a holder | about 175 mm (7 in) |

Sizes come from the parts' datasheets. Measure yours before you print a case.

## How the maps are made

`python3 tools/wiring_map.py` draws all the pictures and writes the lists above. First it
follows the board's copper and the jumpers to check that every connection in the circuit is
there, that nothing else touches, that no hole is used twice and that the firmware uses the same
pins. Then it looks down on the board and checks that no part covers another part, a leg or a
wire, and that whatever is under the radar is low enough. To move a part, change its holes in
`tools/wiring/boards.py` and run it again. CI runs it with `--check`.

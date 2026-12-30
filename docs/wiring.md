# Wiring map

Every part, leg and wire for the solderable half-size breadboards (ElectroCookie, the 5-pack
with a mini board: Amazon B07ZYNWJ1S). It takes **two** of the five half-size boards:

- **Main board:** the Pico, the main power switch, the 5 V regulator, both button LED drivers
  and the battery reading. The battery, the buttons and the screen wire to it.
- **Radar board:** the amplifier, its own quiet 5 V supply and the switch that turns them on.
  It gets its own board because it has to sit in the copper-shielded radar half of the case,
  right behind the radar, which plugs into its back.

Five wires join the two boards. **The mini board isn't needed:** everything fits without it,
and the radar circuit wouldn't fit on it (it has no power rails, and the amplifier and the big
capacitors take most of the room).

The two boards [stack like a sandwich](#how-it-stacks-up), with a grounded copper plate between
them.

Nothing here has been built yet, so go through the
[meter checks](#check-it-before-the-pico-and-the-radar-go-in) as you go: they catch a wrong
wire before it can hurt the Pico or the radar.

> **Started from an earlier map?** Nearly every hole on the main board has changed, and so have
> three of the Pico's pins (the MODE button, its LED and the radar switch). Follow this version
> on both boards and flash the newest firmware.

## Reading the maps

- Holes are named row first: **21A** is row 21, column A.
- In each row, A to E are joined together and F to J are joined together. The gap down the
  middle splits them.
- **L+** and **L−** are the two long rails on the left, **R+** and **R−** the ones on the
  right, and the number after them is the row: L−24 is the left − rail beside row 24.
- **The left rails are not joined to the right rails** on this board. Jumpers do that where
  it's wanted.
- Every part is drawn at its real size and shape, seen from above, turned the way it goes in.
  Look for the flat side or printed face of a transistor, the band on a diode, the stripe
  (minus) on a big capacitor and the dot on the amplifier chip.
- No part covers another part, a leg or a wire. The one exception is C20, which lies on top of
  U1 on purpose.
- Yellow legs cross other strips. Slip a bit of insulation (stripped from hookup wire) over
  those before you fit them.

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
| **R11** | 100 kΩ resistor<br>bands: brown black black orange brown | turns Q1 off when nothing holds it on | 28C and 30C |
| **R12** | 10 kΩ resistor<br>bands: brown black black red brown | GP15 to Q3's base: holds the power on | 22D and 25D |
| **R13** | 100 kΩ resistor<br>bands: brown black black orange brown | keeps Q3 off until the Pico says so | 25A and L−25 |
| **R17** | 4.7 kΩ resistor<br>bands: yellow violet black brown brown | GP17 to Q5's base | 19J and 22J |
| **R18** | 4.7 kΩ resistor<br>bands: yellow violet black brown brown | GP16 to Q6's base | 20I and 25I<br>insulate the leg in 25I |
| **R19** | 470 kΩ resistor<br>bands: yellow violet black orange brown | battery reading, top half | 30H and 27H |
| **R20** | 100 kΩ resistor<br>bands: brown black black orange brown | battery reading, bottom half | 10I and 13I |
| **Diodes** | *the band must be at the marked end* |  |  |
| **D1** | 1N4148 diode<br>small glass tube with a black band | lets the MODE button switch Q1 on | band end in 23E<br>other end in 26E |
| **D2** | 1N4148 diode<br>small glass tube with a black band | lets GP14 read the MODE button | band end in 23A<br>other end in 19A<br>insulate the leg in 23A |
| **D3** | 1N5817 diode<br>black tube with a pale band | protects against a battery put in backwards | band end in 30B<br>other end in 27B |
| **D4** | 1N5817 diode<br>black tube with a pale band | stops USB feeding back into the battery | band end in 2I<br>other end in R+2 |
| **Small transistors and chips** | *the flat side, or the dot, matters* |  |  |
| **Q3** | 2N3904 transistor<br>printed 2N3904 | holds Q1 on | E in 24B, B in 25B, C in 26B<br>flat side to the left |
| **Q5** | 2N3904 transistor<br>printed 2N3904 | switches the READ LED | E in 21G, B in 22G, C in 23G<br>flat side to the left |
| **Q6** | 2N3904 transistor<br>printed 2N3904 | switches the MODE LED | E in 24G, B in 25G, C in 26G<br>flat side to the left |
| **Small capacitors** | *either way round* |  |  |
| **C13** | 100 nF capacitor<br>printed 104 | smooths the battery reading | 27I and 29I |
| **C14** | 1 nF capacitor<br>printed 102 | last filter before the Pico's analog input | 9J and 8J |
| **Big capacitors** | *+ and − matter* |  |  |
| **C11** | 470 µF capacitor, 16 V<br>round can with its value printed on it | steadies the battery power | + in L+13 (long leg)<br>− in L−13 (stripe side) |
| **C12** | 100 µF capacitor, 25 V<br>round can with its value printed on it | steadies the 5 V | + in R+19 (long leg)<br>− in R−19 (stripe side) |
| **Tall ones** | *the printed face matters* |  |  |
| **Q1** | FQP27P06 MOSFET<br>printed FQP27P06 | main power switch | G in 28E, D in 29E, S in 30E<br>printed face to the left |
| **U2** | MIC2940A regulator, 5 V<br>printed MIC2940A-5.0 | makes 5 V for the Pico, screen and button LEDs | OUT in 28F, GND in 29F, IN in 30F<br>printed face to the right |
| **Last** | *after the meter checks* |  |  |
| **PICO** | Raspberry Pi Pico 2 WH<br>USB socket at the top edge | the controller | left pins: 1C–20C<br>right pins: 1H–20H |

| Wire | From | To | Job |
|---|---|---|---|
| W1 | bottom edge, left | bottom edge, right | joins the two ground rails |
| W2 | 20B | 22B | power hold, down to R12 |
| W3 | 24A | L−24 | ground for Q3 |
| W4 | 21C | 24C | ground for Q5, first half |
| W5 | 21E | 21F | ground for Q5, second half |
| W6 | 26C | 28D | Q3 and D1 to Q1's gate |
| W7 | 29A | L+29 | switched battery to the left + rail |
| W8 | 29D | 30I | switched battery to U2 and R19 |
| W9 | 8A | L−8 | Pico ground to the left rail |
| W10 | 13J | R−13 | Pico and R20 ground to the right rail |
| W11 | 24J | R−24 | ground for Q6 |
| W12 | 28J | R+28 | 5 V to the right + rail |
| W13 | 29J | R−29 | ground for U2 |
| W14 | 27J | 10J | battery reading to GP26 |

</details>

### Wires that leave the board

| Wire | Hole | Goes to | Carries |
|---|---|---|---|
| BATTERY + | 27A | BMS board, P+ | battery + |
| BATTERY − | L−26 | BMS board, P− | ground |
| MODE switch | 23B | MODE button, NO contact | MODE button |
| MODE switch GND | L−22 | MODE button, C contact | ground |
| MODE LED − | 26J | MODE button, LED − | MODE LED − |
| MODE LED + | R+25 | MODE button, LED + | 5 V |
| READ switch | 16A | READ button, NO contact | GP12, READ button |
| READ switch GND | L−15 | READ button, C contact | ground |
| READ LED − | 23J | READ button, LED − | READ LED − |
| READ LED + | R+22 | READ button, LED + | 5 V |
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
| Radar on | 17A | radar board, 23J | GP13, radar on |
| Radar + | L+18 | radar board, 29I | switched battery |
| Radar GND | L−19 | radar board, R−24 | ground |
| Signal | 9I | radar board, 19I | signal to the Pico |
| Signal GND | 8I | radar board, R−22 | ground |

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
| 17 | GP13, radar on | – |
| 18 | ground | ground |
| 19 | GP14, reads MODE | GP17, READ LED |
| 20 | GP15, power hold | GP16, MODE LED |
| 21 | ground | ground |
| 22 | GP15, power hold | Q5's base |
| 23 | MODE button | READ LED − |
| 24 | ground | ground |
| 25 | Q3's base | Q6's base |
| 26 | Q1's gate | MODE LED − |
| 27 | battery + | battery reading |
| 28 | Q1's gate | 5 V |
| 29 | switched battery | ground |
| 30 | battery, after D3 | switched battery |

</details>
<!-- main-board:end -->

## Radar board

![Map of the radar board: the amplifier in the middle, its supply at the top, and the radar plugged in on the back](wiring/radar-board.svg)

### Parts by number

![Every part on the radar board: its shape, number, what it is, what it does and which holes it goes in](wiring/radar-board-parts.svg)

<!-- radar-board:begin -->
<details><summary>The same lists as text</summary>

| Number | What it is | Job | Holes |
|---|---|---|---|
| **Resistors** | *either way round* |  |  |
| **R2** | 10 kΩ resistor<br>bands: brown black black red brown | makes the 2.5 V reference, top half | 20F and 20E |
| **R3** | 10 kΩ resistor<br>bands: brown black black red brown | makes the 2.5 V reference, bottom half | 20A and L−20 |
| **R4** | 4.7 kΩ resistor<br>bands: yellow violet black brown brown | with R7, sets how much stage 1 amplifies | 12B and 16B<br>insulate the leg in 12B |
| **R5** | 4.7 kΩ resistor<br>bands: yellow violet black brown brown | takes the 2.5 V reference to U1 | 17B and 20B |
| **R6** | 4.7 kΩ resistor<br>bands: yellow violet black brown brown | with R8, sets how much stage 2 amplifies | 13H and 17H |
| **R7** | 220 kΩ resistor<br>bands: red red black orange brown | sets how much stage 1 amplifies | 16D and 15D<br>stands up over 16D<br>use a socket: you may swap it |
| **R8** | 220 kΩ resistor<br>bands: red red black orange brown | sets how much stage 2 amplifies | 17G and 16G<br>stands up over 17G<br>use a socket: you may swap it |
| **R14** | 100 kΩ resistor<br>bands: brown black black orange brown | turns Q2 off when Q4 lets go | 27H and 29H |
| **R15** | 10 kΩ resistor<br>bands: brown black black red brown | GP13 to Q4's base: radar on | 23I and 26I |
| **R16** | 100 kΩ resistor<br>bands: brown black black orange brown | keeps the radar off while the Pico starts | 23F and 25F |
| **R21** | 10 Ω resistor<br>bands: brown black black gold brown | smooths the battery power, with C15 | 28A and L+28 |
| **R22** | 10 Ω resistor<br>bands: brown black black gold brown | smooths the radar's 5 V, with C18 | 5C and 9C |
| **R23** | 10 Ω resistor<br>bands: brown black black gold brown | side by side with R22 | 5D and 9D |
| **R24** | 10 Ω resistor<br>bands: brown black black gold brown | side by side with R22 and R23 | 9F and 9E |
| **R26** | 10 kΩ resistor<br>bands: brown black black red brown | scales the signal for the Pico, top half | 16J and 19J |
| **R27** | 15 kΩ resistor<br>bands: brown green black red brown | scales the signal for the Pico, bottom half | 19H and 21H |
| **Ferrite bead** | *either way round* |  |  |
| **FB1** | Ferrite bead<br>gray bead on a wire | keeps the Pico's noise out of the radar | 28F and 28E |
| **Small transistors and chips** | *the flat side, or the dot, matters* |  |  |
| **Q4** | 2N3904 transistor<br>printed 2N3904 | switches Q2 on | E in 25G, B in 26G, C in 27G<br>flat side to the left |
| **U1** | OPA2365 amplifier<br>chip soldered to its blue adapter first | amplifies the radar's tiny signal, twice | pins 1–4: 15E–18E<br>pins 5–8: 18F–15F<br>dot at the top left |
| **U3** | MCP1702 regulator, 5 V<br>printed 1702; looks like a 2N3904, so read it | makes quiet 5 V for the radar and U1 | GND in 3B, IN in 4B, OUT in 5B<br>flat side to the left |
| **Small capacitors** | *either way round* |  |  |
| **C3** | 22 nF film capacitor<br>red box, printed .022 or 22n | blocks slow things like hands, stage 1 | 10D and 12D<br>use a socket: you may swap it |
| **C6** | 27 pF capacitor<br>printed 270 (or 27) | cuts noise above the signal, stage 1 | 16C and 15C<br>use a socket: you may swap it |
| **C7** | 27 pF capacitor<br>printed 270 (or 27) | cuts noise above the signal, stage 2 | 17I and 16I<br>use a socket: you may swap it |
| **C8** | 22 nF film capacitor<br>red box, printed .022 or 22n | blocks slow things like hands, stage 2 | 15A and 13A<br>use a socket: you may swap it |
| **C16** | 1 µF capacitor<br>printed 105 | steadies the power into U3 | 4D and 2D |
| **C17** | 1 µF capacitor<br>printed 105 | steadies the 5 V out of U3 | 5H and 7H |
| **C20** | 100 nF capacitor<br>printed 104 | steadies U1's power | on top of U1,<br>from its pin 8 to its pin 4 |
| **C21** | 100 nF capacitor<br>printed 104 | steadies the 2.5 V reference | 17C and 18C |
| **Radar socket** | *on the BACK; solder it before C18 gets in the way* |  |  |
| **V S G** | 3-pin socket for the radar<br>check your radar's printing against V S G | the radar plugs into it | V = VCC, in 9B<br>S = IF, the signal, in 10B<br>G = GND, in 11B |
| **Big capacitors** | *+ and − matter* |  |  |
| **C4** | 10 µF capacitor, 50 V<br>round can with its value printed on it | steadies the 2.5 V reference | + in 20C (long leg)<br>− in 21D (stripe side) |
| **C15** | 470 µF capacitor, 16 V<br>round can with its value printed on it | smooths the battery power into U3 | + in L+6 (long leg)<br>− in L−6 (stripe side) |
| **C18** | 1000 µF capacitor, 16 V<br>round can with its value printed on it | smooths the radar's 5 V | + in 9A (long leg)<br>− in 11A (stripe side) |
| **C19** | 10 µF capacitor, 50 V<br>round can with its value printed on it | steadies U1's power | + in R+17 (long leg)<br>− in R−17 (stripe side) |
| **Tall ones** | *the printed face matters* |  |  |
| **Q2** | FQP27P06 MOSFET<br>printed FQP27P06 | switches the radar board on and off | G in 27J, D in 28J, S in 29J<br>printed face to the left |

| Wire | From | To | Job |
|---|---|---|---|
| W1 | bottom edge, left | bottom edge, right | joins the two ground rails |
| W2 | 2A | L−2 | ground for C16 |
| W3 | 3A | L−3 | ground for U3 |
| W4 | 4A | L+4 | filtered battery to U3 |
| W5 | 5E | 5F | quiet 5 V to the right half |
| W6 | 5J | R+5 | quiet 5 V to the right + rail |
| W7 | 7J | R−7 | ground for C17 |
| W8 | 9J | R+9 | 5 V for R24 |
| W9 | 11E | 11F | radar ground, first half |
| W10 | 11J | R−11 | radar ground, second half |
| W11 | 13E | 13F | stage 1 to stage 2 |
| W12 | 15J | R+15 | 5 V for U1 |
| W13 | 18A | L−18 | ground for U1 |
| W14 | 20J | R+20 | 5 V for the reference |
| W15 | 21A | L−21 | ground for C4 |
| W16 | 21J | R−21 | output ground |
| W17 | 25J | R−25 | ground for Q4 |
| W18 | 17D | 18G | reference to U1 pin 5 (**on the back**) |

</details>

### Wires that leave the board

| Wire | Hole | Goes to | Carries |
|---|---|---|---|
| Signal | 19I | main board, 9I | signal to the Pico |
| Signal GND | R−22 | main board, 8I | ground |
| Radar on | 23J | main board, 17A | radar on |
| Radar GND | R−24 | main board, L−19 | ground |
| Radar + | 29I | main board, L+18 | switched battery |
| Copper | 3E | the copper plate | ground |

<details><summary>What every strip carries (handy with a multimeter)</summary>

Rails: L+ U3's input, L− ground, R+ quiet 5 V, R− ground.

| Row | A–E | F–J |
|---|---|---|
| 1 | – | – |
| 2 | ground | – |
| 3 | ground | – |
| 4 | U3's input | – |
| 5 | quiet 5 V | quiet 5 V |
| 6 | – | – |
| 7 | – | ground |
| 8 | – | – |
| 9 | radar supply | quiet 5 V |
| 10 | radar signal | – |
| 11 | ground | ground |
| 12 | C3 to R4 | – |
| 13 | C8 to R6 | C8 to R6 |
| 14 | – | – |
| 15 | stage 1 output | quiet 5 V |
| 16 | stage 1 input | stage 2 output |
| 17 | 2.5 V reference | stage 2 input |
| 18 | ground | 2.5 V reference |
| 19 | – | signal to the Pico |
| 20 | 2.5 V divider | quiet 5 V |
| 21 | ground | ground |
| 22 | – | – |
| 23 | – | radar on |
| 24 | – | – |
| 25 | – | ground |
| 26 | – | Q4's base |
| 27 | – | Q2's gate |
| 28 | after FB1 | switched radar supply |
| 29 | – | switched battery |
| 30 | – | – |

</details>
<!-- radar-board:end -->

## Order of work

1. Lowest parts first: resistors, diodes and the jumper wires. Then the small transistors,
   chips and capacitors, then the big capacitors, then the tall ones (Q1, Q2 and U2). The parts
   tables are in this order.
   - The radar's socket goes on the **back** of the radar board, so its pins get soldered on
     the parts side, right beside C18. Fit it before C18.
   - Solder the amplifier chip to its adapter before the adapter goes on the board.
2. The wires that leave the board. Twist these together in pairs: Radar + with Radar GND, and
   Signal with Signal GND.
3. The meter checks below.
4. **The Pico last**, with its USB socket at the top edge, then the radar.

Things to watch:

- **Q1's and U2's metal backs face each other, about 2 mm apart, and must never touch.** Q1's
  carries the battery and U2's is ground. Cover Q1's back with heat-shrink or tape before you
  fit it. Q2's metal back is live too: keep it clear of the copper plate.
- Leave the pair of holes at the top edge (above row 1) empty on both boards: joining them
  would connect the battery to 5 V. The pair at the bottom edge is W1.
- Keep metal away from the Wi-Fi antenna, the end of the Pico at row 20.
- Unplug the battery and USB whenever you solder.
- If your buttons' LEDs are bare ones (no built-in resistor), put 150 Ω in the LED + wire.

## Check it before the Pico and the radar go in

With the Pico out, the holes for its pins make handy test points.

**With everything off**, the meter on ohms, the black probe on L−:

| Board | Red probe on | You want |
|---|---|---|
| Main | R− | under 1 Ω |
| Main | L+, R+, 2H | not a short; it may start low and climb while a capacitor charges |
| Radar | R− | under 1 Ω |
| Radar | L+, R+, 9B, 28G | not a short |

**Battery on, no Pico, no radar, radar board not connected yet**, the meter on volts, the black
probe on L−:

| Do this | Red probe on | You want |
|---|---|---|
| Nothing yet | L+ | close to 0 V |
| Hold MODE down (or join 23E, D1's banded leg, to L−) | L+ | battery voltage, less about 0.3 V |
| Same | R+ | 4.9 to 5.1 V |
| Same | 2H (feeds the Pico) | 4.6 to 5.0 V |
| Same | 10H (battery reading) | the L+ voltage ÷ 5.7: 1.2 to 1.4 V |
| Let go of MODE | L+ | falls back to 0 V within a few seconds |

Then connect the radar board, still without the radar. Hold MODE again and join 17C to R+ on the
main board with a bit of wire: that's the Pico's "radar on" pin. On the radar board, black probe
on L−:

| Red probe on | You want |
|---|---|
| 28G (after the switch, Q2) | the same as L+ on the main board |
| R+ | 4.9 to 5.1 V |
| 9B (radar VCC) | the same as R+ |
| 11B (radar GND) | 0 V |
| 17A (reference) | 2.4 to 2.6 V |
| 15D and 16J (both amplifier outputs) | 2.4 to 2.6 V |
| 19G (signal to the Pico) | 1.4 to 1.6 V |

Take the 17C wire away: 28G should fall back to 0 V.

All good? Take the battery off, wait a minute, fit the Pico, and plug the radar in. First check
the names printed beside its pins against **V, S and G** on the map: clones don't all agree, and
the wrong way round would damage it.

## How it stacks up

![The stack from the side: window, radar, radar board, grounded copper plate, main board, screen](wiring/stack.svg)

- The radar plugs into the **back** of the radar board, with its flat copper squares facing
  out through the window. It covers rows 5 to 15.
- The boards are the same size, so they stack on nylon M2 spacers through the corner holes.
  30 mm leaves room for the tallest parts and the copper plate. Don't use the two big holes in
  the middle.
- The plate is copper foil on a thin sheet of plastic, between the boards, with foil up the
  sides of the radar's half too. **Ground it at one point only:** 3E on the radar board, beside
  U3.
- The screen is on wires, so it can face either way. Strapped beside the barrel, the back of
  the chrono faces you, so the screen goes on the back, as drawn. Standing downrange, the front
  faces you: put the screen beside the window instead, outside the copper and level with the
  radar or behind it, so it stays out of the beam. (Or leave it on the back and read your
  phone.)
- The five wires go through one small hole in the plate. Put tape over the foil wherever
  something could touch it.
- That makes the case about 76 mm (3 in) deep. If that's too thick, put the boards side by side
  with copper between them instead. The wiring stays the same.

Sizes come from the parts' datasheets. Measure yours before you print a case.

## How the maps are made

`python3 tools/wiring_map.py` draws all the pictures and writes the lists above. First it
follows the board's copper and the jumpers to check that every connection in the circuit is
there, that nothing else touches, that no hole is used twice and that the firmware uses the same
pins. Then it looks down on the board and checks that no part covers another part, a leg or a
wire. To move a part, change its holes in `tools/wiring/boards.py` and run it again. CI runs it
with `--check`.

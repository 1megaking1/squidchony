#!/usr/bin/env python3
"""
Wiring maps for the chrono's two solderable breadboards, checked against the schematic.

    python3 tools/wiring_map.py            check both boards, then rewrite docs/wiring/*.svg
                                           and the tables in docs/wiring.md
    python3 tools/wiring_map.py --check    check only; fails if anything is wrong or if the
                                           drawings and tables are out of date (for CI)

Both boards are ElectroCookie's half-size solderable breadboard (30 rows, four power rails).
Hole positions come from the published drawing of that board.

Two things are written down separately and compared:
  - PLACEMENT: which hole every leg and every jumper goes into
  - SCHEMATIC: which legs must be connected (from docs/hardware.md)
It also compares the wiring with the pins in firmware/squidchrony/config.h.
The check follows the copper: it joins the holes the board connects, adds the jumpers, and then
makes sure every schematic net is one piece, no two nets touch, no hole is used twice, and no
two parts are in each other's way (real body sizes, with their heights).

Holes are written row first: 21A is row 21, column A. That way hole 1D can't be mistaken for
diode D1. Rails are L+ L- R+ R- with the row they are next to, e.g. R-28.
Standard library only. Sizes are in mils (0.001 inch) unless they say mm.
"""
import math
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "wiring"
DOC = ROOT / "docs" / "wiring.md"

# ------------------------------------------------------------------------------ boards


class Board:
    def __init__(self, name, w, h):
        self.name, self.w, self.h = name, w, h
        self.pos = {}    # hole -> (x, y)
        self.node = {}   # hole -> strip of copper it belongs to
        self.mounts = []  # (x, y, hole radius, ring radius)

    def add(self, hole, x, y, node):
        self.pos[hole] = (x, y)
        self.node[hole] = node


def half_size(name):
    b = Board(name, 2050, 3500)
    cols = dict(A=479, B=579, C=679, D=779, E=879, F=1179, G=1279, H=1379, I=1479, J=1579)
    for r in range(1, 31):
        y = 299 + 100 * (r - 1)
        for c, x in cols.items():
            b.add(f"{r}{c}", x, y, f"{r}{'L' if c in 'ABCDE' else 'R'}")
        for rail, x in {"L+": 104, "L-": 205, "R+": 1854, "R-": 1954}.items():
            b.add(f"{rail}{r}", x, y, rail)
    # Pairs of holes at the ends for joining the left and right rails.
    b.add("T1", 979, 99, "L+")
    b.add("T2", 1079, 99, "R+")
    b.add("B1", 979, 3399, "L-")
    b.add("B2", 1079, 3399, "R-")
    b.mounts = [(1030, 299, 63, 80), (1030, 3199, 63, 80), (330, 200, 43, 43), (1720, 200, 43, 43),
                (330, 3300, 43, 43), (1720, 3300, 43, 43)]
    return b


# ------------------------------------------------------------------------------ geometry


def rect(cx, cy, w, h, ang=0.0):
    c, s = math.cos(ang), math.sin(ang)
    return [(cx + x * c - y * s, cy + x * s + y * c)
            for x, y in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]


def circle(cx, cy, r, n=28):
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def inside(p, poly):
    x, y = p
    hit = False
    for i in range(len(poly)):
        (x1, y1), (x2, y2) = poly[i], poly[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            hit = not hit
    return hit


def seg_point(p, a, b):
    ax, ay = a
    dx, dy = b[0] - ax, b[1] - ay
    t = 0 if dx == dy == 0 else max(0, min(1, ((p[0] - ax) * dx + (p[1] - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(p[0] - ax - t * dx, p[1] - ay - t * dy)


def cross(a, b, c, d):
    def o(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return o(a, b, c) * o(a, b, d) < 0 and o(c, d, a) * o(c, d, b) < 0


def box(p):
    xs, ys = [v[0] for v in p], [v[1] for v in p]
    return min(xs), min(ys), max(xs), max(ys)


def apart(b1, b2, by=0):
    return b1[2] + by < b2[0] or b2[2] + by < b1[0] or b1[3] + by < b2[1] or b2[3] + by < b1[1]


def gap(p, q):
    """Distance between two polygons, 0 if they overlap."""
    if any(inside(v, q) for v in p) or any(inside(v, p) for v in q):
        return 0.0
    best = 1e9
    for i in range(len(p)):
        for j in range(len(q)):
            a, b, c, d = p[i - 1], p[i], q[j - 1], q[j]
            if cross(a, b, c, d):
                return 0.0
            best = min(best, seg_point(a, c, d), seg_point(b, c, d), seg_point(c, a, b), seg_point(d, a, b))
    return best


# ------------------------------------------------------------------------------ parts
#
# Body sizes in mils from the datasheets (maximum sizes for the round capacitors), and the height
# range in mm that each body fills above the board. A TO-220 rests on the shoulders of its legs,
# about 3.5 mm up, so a flat resistor or a wire may pass underneath its edge.

MM = 1 / 0.0254
FLAT = {  # length, diameter, height range mm
    "res": (130, 70, (0, 2.0)),      # Stackpole RNMF14, 3.3 x 1.8 mm
    "do35": (167, 79, (0, 2.2)),     # 1N4148
    "do41": (205, 107, (0, 2.9)),    # 1N5817
}
CANS = {"e8": 8.5 * MM / 2, "e5": 5.5 * MM / 2, "e10": 10.5 * MM / 2}   # radius, incl. sleeve
BOXES = {  # length along the legs, width, height range mm
    "k15": (150, 100, (0.5, 6)),     # Vishay K-series ceramic, 2.5 mm legs
    "c315": (150, 100, (0.5, 6)),    # KEMET C315 ceramic
    "fg24": (217, 138, (0.5, 7)),    # TDK 1 uF, 5 mm legs
    "mks2": (283, 98, (0, 7)),       # WIMA 22 nF film, 5 mm legs
}


class Part:
    def __init__(self, ref, value, kind, pins, what, face=None, socket=False, lean=(0, 0), inside=(),
                 slide=0):
        self.ref, self.value, self.kind, self.pins = ref, value, kind, pins
        self.what, self.face, self.socket = what, face, socket
        self.lean = lean      # how far the body leans away from the middle of its legs
        self.inside = inside  # pins joined inside the part (the Pico's grounds)
        self.slide = slide    # how far a flat part's body sits from the middle, toward its second hole

    def holes(self):
        """Holes, without the ^ that marks a leg soldered to the top of the pin already there."""
        return [h.lstrip("^") for _, h in self.pins]

    def shapes(self, b):
        """[(polygon, zmin, zmax)] for the collision check."""
        pts = [b.pos[h] for h in self.holes()]
        k = self.kind
        if k in FLAT:
            (x1, y1), (x2, y2) = pts
            ln, dia, z = FLAT[k]
            ang = math.atan2(y2 - y1, x2 - x1)
            return [(rect((x1 + x2) / 2 + self.slide * math.cos(ang), (y1 + y2) / 2 + self.slide * math.sin(ang),
                          ln, dia, ang), *z)]
        if k in CANS:
            cx, cy = sum(p[0] for p in pts) / 2 + self.lean[0], sum(p[1] for p in pts) / 2 + self.lean[1]
            return [(circle(cx, cy, CANS[k]), 0.3, 18)]
        if k in BOXES:
            (x1, y1), (x2, y2) = pts
            ln, wd, z = BOXES[k]
            return [(rect((x1 + x2) / 2, (y1 + y2) / 2, ln, wd, math.atan2(y2 - y1, x2 - x1)), *z)]
        if k in ("to92", "to220"):
            (cx, cy) = pts[1]
            fx, fy = {"left": (-1, 0), "right": (1, 0), "up": (0, -1), "down": (0, 1)}[self.face]
            if k == "to92":   # flat side 50 from the legs, round side 110
                front, back, width, z = 50, 110, 190, (3.0, 8.5)
            else:             # printed side 78 from the legs, metal tab 106
                front, back, width, z = 78, 106, 406, (3.5, 20)
            off = (front - back) / 2
            w, h = (front + back, width) if fx else (width, front + back)
            return [(rect(cx + fx * off, cy + fy * off, w, h), *z)]
        if k == "pico":
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
            return [(rect(cx, cy, 827, 2008), 2.5, 8), (rect(min(xs), cy, 98, 1998), 0, 2.5),
                    (rect(max(xs), cy, 98, 1998), 0, 2.5)]
        if k == "soic8":  # op-amp on its adapter board, on pin headers
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
            return [(rect(cx, cy, 425, 550), 2.5, 6), (rect(min(xs), cy, 98, 398), 0, 2.5),
                    (rect(max(xs), cy, 98, 398), 0, 2.5)]
        if k == "hair":  # resistor standing in a socket: body over the first hole
            return [(circle(*pts[0], 35), 1, 9), (circle(*pts[1], 12), 1, 9)]
        if k == "bead":
            (x1, y1), (x2, y2) = pts
            return [(rect((x1 + x2) / 2, (y1 + y2) / 2, 175, 138, math.atan2(y2 - y1, x2 - x1)), 0, 3.6)]
        if k == "ontop":  # lies on top of another part
            return []
        if k == "radar":  # plugs in on the back: nothing on this side but three solder joints
            return []
        raise ValueError(k)


class Wire:
    def __init__(self, ref, a, b, net, what, side="top", via=(), tag_at=0.5):
        self.ref, self.a, self.b, self.net, self.what = ref, a, b, net, what
        self.side, self.via, self.tag_at = side, via, tag_at  # tag_at: where its number goes, 0 to 1


class Lead:
    """A wire that leaves the board."""

    def __init__(self, ref, hole, net, to, group, side=None, lane=50, via=()):
        self.ref, self.hole, self.net, self.to, self.group = ref, hole, net, to, group
        # Drawing only: which edge it leaves by, how far below its row, and points it passes.
        self.side, self.lane, self.via = side, lane, via


PICO = {}  # pin number -> name
for _n, _name in enumerate(
        "GP0 GP1 GND GP2 GP3 GP4 GP5 GND GP6 GP7 GP8 GP9 GND GP10 GP11 GP12 GP13 GND GP14 GP15 "
        "GP16 GP17 GND GP18 GP19 GP20 GP21 GND GP22 RUN GP26 GP27 AGND GP28 VREF 3V3 3V3_EN GND VSYS VBUS".split(), 1):
    PICO[_n] = _name


# ------------------------------------------------------------------------------ main board
#
# USB socket at the top edge. Pico pins 1-20 are in column C and 21-40 in column H, rows 1-20.

GP = lambda n: f"PICO.{next(k for k, v in PICO.items() if v == f'GP{n}')}"  # noqa: E731


def pico_pins():
    return [(str(n), f"{n}C" if n <= 20 else f"{41 - n}H") for n in range(1, 41)]


def main_board():
    P, W, L = Part, Wire, Lead
    parts = [
        P("R12", "10k", "res", [("1", "20D"), ("2", "25D")], "GP15 to Q3's base: holds the power on"),
        P("R15", "10k", "res", [("1", "20G"), ("2", "24G")], "GP16 to Q4's base: radar on", slide=118),
        P("PICO", "Pico 2 WH", "pico", pico_pins(), "the controller",
          inside=("3", "8", "13", "18", "23", "28", "33", "38")),
        P("D3", "1N5817", "do41", [("A", "30A"), ("K", "28E")], "reverse-battery protection"),
        P("R11", "100k", "res", [("1", "26C"), ("2", "28C")], "turns Q1 off when nothing holds it on"),
        P("R13", "100k", "res", [("1", "25A"), ("2", "L-25")], "keeps Q3 off while the Pico sleeps", slide=30),
        P("R18", "4.7k", "res", [("1", "19B"), ("2", "23B")], "GP14 to Q6's base", slide=-72),
        P("D2", "1N4148", "do35", [("A", "17A"), ("K", "21A")], "lets GP13 read the MODE button"),
        P("D1", "1N4148", "do35", [("A", "26E"), ("K", "21E")], "lets the MODE button switch Q1 on"),
        P("R16", "100k", "res", [("1", "20J"), ("2", "18J")], "keeps the radar off while the Pico starts"),
        P("R17", "4.7k", "res", [("1", "19I"), ("2", "22I")], "GP17 to Q5's base"),
        P("R14", "100k", "res", [("1", "25J"), ("2", "27J")], "turns Q2 off when Q4 lets go"),
        P("R19", "470k", "res", [("1", "27H"), ("2", "30H")], "battery reading, top half"),
        P("R20", "100k", "res", [("1", "30F"), ("2", "28F")], "battery reading, bottom half"),
        P("D4", "1N5817", "do41", [("A", "R+5"), ("K", "2J")], "stops USB feeding back into the battery"),
        P("Q6", "2N3904", "to92", [("C", "22C"), ("B", "23C"), ("E", "24C")], "switches the MODE LED", face="right"),
        P("Q3", "2N3904", "to92", [("E", "24B"), ("B", "25B"), ("C", "26B")], "holds Q1 on", face="left"),
        P("Q5", "2N3904", "to92", [("C", "21H"), ("B", "22H"), ("E", "23H")], "switches the READ LED", face="right"),
        P("Q4", "2N3904", "to92", [("E", "23I"), ("B", "24I"), ("C", "25I")], "switches Q2", face="left"),
        P("C14", "1 nF", "k15", [("1", "9J"), ("2", "8J")], "last filter before the Pico's analog input"),
        P("C13", "100 nF", "k15", [("1", "30G"), ("2", "28G")], "smooths the battery reading"),
        P("C12", "100 \u00b5F", "e5", [("+", "R+26"), ("-", "R-26")], "5 V output capacitor"),
        P("C11", "470 \u00b5F", "e8", [("+", "L+29"), ("-", "L-29")], "battery-side capacitor", lean=(25, 0)),
        P("Q1", "FQP27P06", "to220", [("G", "26D"), ("D", "27D"), ("S", "28D")], "main power switch", face="left"),
        P("Q2", "FQP27P06", "to220", [("G", "25G"), ("D", "26G"), ("S", "27G")], "radar power switch", face="left"),
        P("U2", "MIC2940A-5.0", "to220", [("IN", "27I"), ("GND", "28I"), ("OUT", "29I")], "5 V regulator", face="left"),
    ]
    wires = [
        W("W1", "B1", "B2", "GND", "joins the two ground rails"),
        W("W2", "27E", "27F", "VSW", "switched battery to the right half"),
        W("W3", "27A", "L+27", "VSW", "switched battery to the left + rail"),
        W("W4", "24A", "L-24", "GND", "ground for Q3 and Q6"),
        W("W5", "8A", "L-8", "GND", "Pico ground to the left rail"),
        W("W6", "23J", "R-23", "GND", "ground for Q4 and Q5"),
        W("W7", "28J", "R-28", "GND", "ground for U2"),
        W("W8", "29J", "R+29", "5V", "5 V to the right + rail"),
        W("W9", "13J", "R-13", "GND", "Pico ground to the right rail"),
        W("W10", "30J", "10J", "VBAT", "battery reading to GP26",
          via=[(1700, 3140), (1700, 1240)]),
    ]
    leads = [
        L("BATTERY +", "30E", "BAT+", "BMS board, P+", "Battery", "bottom", via=((879, 3420), (560, 3480))),
        L("BATTERY \u2212", "L-26", "GND", "BMS board, P\u2212", "Battery"),
        L("MODE switch", "21C", "MODE", "MODE button, NO contact", "MODE button"),
        L("MODE switch GND", "18B", "GND", "MODE button, C contact", "MODE button"),
        L("MODE LED \u2212", "22A", "LED_M-", "MODE button, LED \u2212", "MODE button"),
        L("MODE LED +", "R+22", "5V", "MODE button, LED +", "MODE button"),
        L("READ switch", "16A", "GP12", "READ button, NO contact", "READ button"),
        L("READ switch GND", "13A", "GND", "READ button, C contact", "READ button"),
        L("READ LED \u2212", "21J", "LED_R-", "READ button, LED \u2212", "READ button"),
        L("READ LED +", "R+20", "5V", "READ button, LED +", "READ button"),
        L("Screen MISO", "1A", "GP0", "screen MISO", "Screen"),
        L("Screen TCS", "2A", "GP1", "screen TCS", "Screen"),
        L("Screen GND", "3A", "GND", "screen GND", "Screen"),
        L("Screen SCK", "4A", "GP2", "screen SCK", "Screen"),
        L("Screen MOSI", "5A", "GP3", "screen MOSI", "Screen"),
        L("Screen DC", "6A", "GP4", "screen DC", "Screen"),
        L("Screen RST", "7A", "GP5", "screen RST", "Screen"),
        L("Screen Lite", "9A", "GP6", "screen Lite", "Screen"),
        L("Screen SDCS", "10A", "GP7", "screen SDCS", "Screen"),
        L("Screen VIN", "5J", "3V3", "screen VIN (3.3 V)", "Screen"),
        L("Radar +", "26F", "RADAR+", "radar board, 3H", "Radar board", "bottom",
          via=((1124, 2790), (1124, 3400), (1350, 3480))),
        L("Radar GND", "23F", "GND", "radar board, 5H", "Radar board", "bottom",
          via=((1010, 2440), (1010, 2990), (926, 3080), (926, 3400), (955, 3480))),
        L("Signal", "9I", "SIG", "radar board, 19H", "Radar board"),
        L("Signal GND", "8I", "GND", "radar board, 21H", "Radar board", lane=-50),
    ]
    nets = {
        "GND": "Q3.E Q6.E Q5.E Q4.E R13.2 R16.2 R20.2 U2.GND C11.- C12.- C13.2 C14.2 "
               "PICO.3 PICO.8 PICO.13 PICO.18 PICO.23 PICO.28 PICO.33 PICO.38",
        "BAT+": "D3.A", "VIN": "D3.K Q1.S R11.2", "GATE1": "Q1.G R11.1 Q3.C D1.A",
        "GP15": f"{GP(15)} R12.1", "BASE3": "R12.2 Q3.B R13.1", "MODE": "D1.K D2.K", "GP13": f"{GP(13)} D2.A",
        "VSW": "Q1.D C11.+ U2.IN Q2.S R14.2 R19.1", "GATE2": "Q2.G R14.1 Q4.C",
        "GP16": f"{GP(16)} R15.1 R16.1", "BASE4": "R15.2 Q4.B", "RADAR+": "Q2.D",
        "GP14": f"{GP(14)} R18.1", "BASE6": "R18.2 Q6.B", "LED_M-": "Q6.C",
        "GP17": f"{GP(17)} R17.1", "BASE5": "R17.2 Q5.B", "LED_R-": "Q5.C",
        "5V": "U2.OUT C12.+ D4.A", "VSYS": "D4.K PICO.39", "3V3": "PICO.36",
        "VBAT": f"R19.2 R20.1 C13.1 {GP(26)}", "SIG": f"{GP(27)} C14.1",
        "GP12": GP(12), **{f"GP{n}": GP(n) for n in range(8)},
    }
    return half_size("main"), parts, wires, leads, nets


# ------------------------------------------------------------------------------ radar board
#
# The radar module plugs into a socket on the BACK, pins in 9B 10B 11B, and covers rows 5-15 there.


def radar_board():
    P, W, L = Part, Wire, Lead
    parts = [
        P("R21", "10 \u03a9", "res", [("1", "6F"), ("2", "6E")], "supply filter"),
        P("R22", "10 \u03a9", "res", [("1", "7C"), ("2", "9C")], "radar supply filter (three in parallel)"),
        P("R23", "10 \u03a9", "res", [("1", "7D"), ("2", "9D")], "radar supply filter"),
        P("R24", "10 \u03a9", "res", [("1", "9F"), ("2", "9E")], "radar supply filter"),
        P("R4", "4.7k", "res", [("1", "12C"), ("2", "16C")], "first stage input"),
        P("R6", "4.7k", "res", [("1", "13H"), ("2", "17H")], "second stage input"),
        P("R5", "4.7k", "res", [("1", "17B"), ("2", "20B")], "2.5 V reference to the op-amp"),
        P("R2", "10k", "res", [("1", "20F"), ("2", "20E")], "makes the 2.5 V reference"),
        P("R3", "10k", "res", [("1", "20A"), ("2", "L-20")], "makes the 2.5 V reference", slide=30),
        P("R26", "10k", "res", [("1", "16J"), ("2", "19J")], "output divider, top"),
        P("R27", "15k", "res", [("1", "19I"), ("2", "21I")], "output divider, bottom"),
        P("FB1", "ferrite", "bead", [("1", "3G"), ("2", "6G")], "keeps digital noise out"),
        P("U1", "OPA2365", "soic8", [("1", "15E"), ("2", "16E"), ("3", "17E"), ("4", "18E"),
                                     ("5", "18F"), ("6", "17F"), ("7", "16F"), ("8", "15F")],
          "the amplifier, on its adapter board"),
        P("U3", "MCP1702-5.0", "to92", [("GND", "5B"), ("IN", "6B"), ("OUT", "7B")], "quiet 5 V", face="left"),
        P("C3", "22 nF", "mks2", [("1", "10D"), ("2", "12D")], "low cutoff, stage 1", socket=True),
        P("C8", "22 nF", "mks2", [("1", "15A"), ("2", "13A")], "low cutoff, stage 2", socket=True),
        P("R7", "220k", "hair", [("1", "16D"), ("2", "15D")], "gain, stage 1", socket=True),
        P("C6", "27 pF", "c315", [("1", "16B"), ("2", "15B")], "high cutoff, stage 1", socket=True),
        P("R8", "220k", "hair", [("1", "17G"), ("2", "16G")], "gain, stage 2", socket=True),
        P("C7", "27 pF", "c315", [("1", "17I"), ("2", "16I")], "high cutoff, stage 2", socket=True),
        P("C21", "100 nF", "k15", [("1", "17C"), ("2", "18C")], "quiets the reference"),
        P("C16", "1 \u00b5F", "fg24", [("1", "6D"), ("2", "4D")], "U3 input"),
        P("C17", "1 \u00b5F", "fg24", [("1", "7I"), ("2", "5I")], "U3 output"),
        P("C4", "10 \u00b5F", "e5", [("+", "20D"), ("-", "22D")], "steadies the reference"),
        P("C19", "10 \u00b5F", "e5", [("+", "R+17"), ("-", "R-17")], "op-amp supply"),
        P("C20", "100 nF", "ontop", [("1", "^15F"), ("2", "^18E")], "op-amp supply, right on U1's pins 8 and 4"),
        P("C15", "470 \u00b5F", "e8", [("+", "6A"), ("-", "L-6")], "supply filter"),
        P("C18", "1000 \u00b5F", "e10", [("+", "9A"), ("-", "L-11")], "radar supply filter"),
        P("RADAR", "CDM324", "radar", [("VCC", "9B"), ("IF", "10B"), ("GND", "11B")], "plugs in from the back"),
    ]
    wires = [
        W("W1", "4A", "L-4", "GND", "ground to the left rail"),
        W("W2", "5C", "4C", "GND", "ground for U3"),
        W("W3", "5E", "5F", "GND", "ground to the right half"),
        W("W4", "5J", "R-5", "GND", "ground to the right rail"),
        W("W5", "7E", "7F", "5VA", "quiet 5 V to the right half"),
        W("W6", "7J", "R+7", "5VA", "quiet 5 V to the right + rail"),
        W("W7", "9J", "R+9", "5VA", "5 V for R24"),
        W("W8", "11C", "L-13", "GND", "radar ground", via=[(540, 1380), (460, 1420), (342, 1440)]),
        W("W9", "13E", "13F", "N2", "stage 1 to stage 2"),
        W("W10", "15J", "R+15", "5VA", "5 V for U1"),
        W("W11", "18A", "L-18", "GND", "ground for U1"),
        W("W12", "20J", "R+20", "5VA", "5 V for the reference"),
        W("W13", "21J", "R-21", "GND", "output ground"),
        W("W14", "22A", "L-22", "GND", "ground for C4"),
        W("W15", "17D", "18G", "VREF", "reference to U1 pin 5", side="back", tag_at=0.94),
    ]
    leads = [
        L("Radar +", "3H", "RADAR+", "main board, 26F", "Main board"),
        L("Radar GND", "5H", "GND", "main board, 23F", "Main board"),
        L("Signal", "19H", "SIG", "main board, 9I", "Main board"),
        L("Signal GND", "21H", "GND", "main board, 8I", "Main board"),
    ]
    nets = {
        "GND": "U3.GND C15.- C16.2 C17.2 C18.- RADAR.GND U1.4 C21.2 C4.- R3.2 C19.- C20.2 R27.2",
        "RADAR+": "FB1.1", "FILT1": "FB1.2 R21.1", "FILT2": "R21.2 C15.+ C16.1 U3.IN",
        "5VA": "U3.OUT C17.1 R22.1 R23.1 R24.1 U1.8 C19.+ C20.1 R2.1",
        "VRAD": "R22.2 R23.2 R24.2 C18.+ RADAR.VCC",
        "IF": "RADAR.IF C3.1", "N1": "C3.2 R4.1", "INV1": "R4.2 U1.2 R7.1 C6.1",
        "OUT1": "U1.1 R7.2 C6.2 C8.1", "N2": "C8.2 R6.1", "INV2": "R6.2 U1.6 R8.1 C7.1",
        "OUT2": "U1.7 R8.2 C7.2 R26.1", "VREF": "U1.3 U1.5 R5.1 C21.1",
        "BIAS": "R5.2 R2.2 R3.1 C4.+", "SIG": "R26.2 R27.1",
    }
    return half_size("radar"), parts, wires, leads, nets


# ------------------------------------------------------------------------------ checks


SOLID_GROUND = "U2.GND Q3.E Q4.E Q5.E Q6.E C11.- C12.- C13.2 R13.2 R20.2 PICO.8 PICO.28".split()


def connect(b, parts, wires, through=True):
    """Union of the board's copper and the wires: hole -> group id. With through=False, the
    pins that a part joins internally (the Pico's grounds) don't count."""
    up = {n: n for n in set(b.node.values())}

    def find(n):
        while up[n] != n:
            n = up[n]
        return n

    for w in wires:
        up[find(b.node[w.a])] = find(b.node[w.b])
    for p in parts if through else ():
        at = [b.node[h] for (name, _), h in zip(p.pins, p.holes()) if name in p.inside]
        for n in at[1:]:
            up[find(n)] = find(at[0])
    return lambda hole: find(b.node[hole])


def check(b, parts, wires, leads, nets):
    """Returns (problems, legs that cross other live pads and need insulation)."""
    bad, sleeve = [], {}
    used = {}

    def take(hole, who):
        if hole not in b.pos:
            bad.append(f"{who}: there is no hole {hole}")
        elif hole in used:
            bad.append(f"{who} and {used[hole]} both use {hole}")
        else:
            used[hole] = who

    pin_hole, refs = {}, set()
    for p in parts:
        if p.ref in refs:
            bad.append(f"{p.ref} appears twice")
        refs.add(p.ref)
        for (name, raw), hole in zip(p.pins, p.holes()):
            pin_hole[f"{p.ref}.{name}"] = hole
            if raw.startswith("^"):
                if hole not in used:
                    bad.append(f"{p.ref}.{name}: nothing in {hole} to solder to")
            else:
                take(hole, f"{p.ref}.{name}")
    for w in wires:
        take(w.a, w.ref)
        take(w.b, w.ref)
    for ld in leads:
        take(ld.hole, ld.ref)
    if bad:
        return bad, sleeve

    # --- the copper against the schematic
    group = connect(b, parts, wires)
    want = {}
    for net, pins in nets.items():
        for pin in pins.split():
            if pin in want:
                bad.append(f"schematic lists {pin} twice")
            want[pin] = net
    net_groups, group_net = {}, {}
    for pin, hole in pin_hole.items():
        net = want.get(pin, f"nc:{pin}")
        if pin not in want and not pin.startswith("PICO."):
            bad.append(f"{pin} is not in the schematic")
        net_groups.setdefault(net, set()).add(group(hole))
        group_net.setdefault(group(hole), set()).add(net)
    for w in wires:
        group_net.setdefault(group(w.a), set()).add(w.net)
    for ld in leads:
        group_net.setdefault(group(ld.hole), set()).add(ld.net)
    for pin in want:
        if pin not in pin_hole:
            bad.append(f"schematic pin {pin} is not on the board")
    for net, gs in net_groups.items():
        if len(gs) > 1:
            bad.append(f"net {net} is in {len(gs)} separate pieces")
    for x, hole in [(w, h) for w in wires for h in (w.a, w.b)] + [(ld, ld.hole) for ld in leads]:
        if group(hole) not in net_groups.get(x.net, ()):
            bad.append(f"{x.ref} in {hole} doesn't reach {x.net}")
    # Supply current shouldn't have to find its way back through the Pico's own ground pins.
    own = connect(b, parts, wires, through=False)
    if len({own(pin_hole[pin]) for pin in SOLID_GROUND if pin in pin_hole}) > 1:
        bad.append("part of the ground only connects through the Pico")
    for g, ns in group_net.items():
        if len(ns) > 1:
            bad.append(f"these nets touch: {', '.join(sorted(ns))}")

    def net_of(hole):
        return next(iter(group_net.get(group(hole), {None})))

    # --- things in each other's way
    solids = []  # (polygon, zmin, zmax, owner)
    for p in parts:
        body = p.shapes(b)
        for poly, z0, z1 in body:
            solids.append((poly, z0, z1, p.ref))
        top = max([z0 for _, z0, _ in body if z0 > 1.5], default=1.2)
        for (_, raw), hole in zip(p.pins, p.holes()):
            if not raw.startswith("^"):
                solids.append((circle(*b.pos[hole], 18, 12), 0, top, p.ref))
    for w in wires:
        if w.side != "back":
            solids += [(circle(*b.pos[h], 18, 12), 0, 2.4, w.ref) for h in (w.a, w.b)]
    for ld in leads:
        solids.append((circle(*b.pos[ld.hole], 18, 12), 0, 9, ld.ref))
    boxes = [box(poly) for poly, *_ in solids]
    for i, (p1, a0, a1, r1) in enumerate(solids):
        for j in range(i + 1, len(solids)):
            p2, b0, b1, r2 = solids[j]
            if r1 != r2 and a0 < b1 and b0 < a1 and not apart(boxes[i], boxes[j]) and gap(p1, p2) == 0:
                bad.append(f"{r1} and {r2} are in the same place")
    xs, ys = [0, b.w], [0, b.h]
    for poly, _, _, r in solids:
        if any(not (xs[0] - 1 <= x <= xs[1] + 1 and ys[0] - 1 <= y <= ys[1] + 1) for x, y in poly):
            bad.append(f"{r} hangs over the edge of the board")

    # --- bare legs lying across other holes
    flat = {p.ref: p for p in parts if p.kind in FLAT or p.kind == "bead"}
    for p in flat.values():
        poly = p.shapes(b)[0][0]
        (h1, h2) = p.holes()
        a, c = b.pos[h1], b.pos[h2]
        for hole, xy in b.pos.items():
            if hole in (h1, h2) or seg_point(xy, a, c) > 44 or inside(xy, poly):
                continue
            end = h1 if math.dist(xy, a) < math.dist(xy, c) else h2
            if hole in used:
                if net_of(hole) != net_of(end):
                    bad.append(f"{p.ref}'s leg from {end} runs over {used[hole]} in {hole}")
            elif group(hole) in group_net and net_of(hole) != net_of(end):
                sleeve.setdefault(p.ref, set()).add(end)

    # --- wires on the front have to find a way through
    for w in wires:
        if w.side == "back":
            continue
        path = [b.pos[w.a], *w.via, b.pos[w.b]]
        for (poly, z0, z1, r), bx in zip(solids, boxes):
            if r == w.ref or r != "PICO" and (z0 >= 2.5 or z1 <= 3.7) or apart(box(path), bx, 30):
                continue  # runs underneath, or hops over a flat part or another wire
            for s, e in zip(path, path[1:]):
                n = max(2, int(math.dist(s, e) / 12))
                for i in range(n + 1):
                    pt = (s[0] + (e[0] - s[0]) * i / n, s[1] + (e[1] - s[1]) * i / n)
                    near = min(seg_point(pt, poly[k - 1], poly[k]) for k in range(len(poly)))
                    if inside(pt, poly) or near < 26:
                        bad.append(f"{w.ref} runs into {r} near {pt[0]:.0f},{pt[1]:.0f}")
                        break
                else:
                    continue
                break
    return bad, sleeve


# ------------------------------------------------------------------------------ drawing

S = 0.62                      # pixels per mil
MX, MT, MB = 400, 150, 215    # margins: sides, top, bottom
NUMBERS = (415, 1643)         # where the row numbers go, clear of parts and rails
NET_COLOR = {
    "GND": "#8b93a7", "BAT+": "#ff3b30", "VSW": "#ff3b30", "RADAR+": "#ff3b30", "5V": "#ff9500", "5VA": "#ff9500",
    "3V3": "#ffd60a", "VBAT": "#32d74b", "SIG": "#32d74b", "N2": "#32d74b", "VREF": "#bf5af2",
    "MODE": "#64d2ff", "GP12": "#64d2ff", "LED_M-": "#ff6bcb", "LED_R-": "#ff6bcb",
}
SCREEN_COLOR = "#a8a4ff"


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;")


class Svg:
    def __init__(self, w, h):
        self.w, self.h, self.out = w, h, []

    def add(self, t):
        self.out.append(t)

    def text(self, x, y, t, size=15, fill="#fff", anchor="middle", weight=600, rot=0, halo=None, mono=False):
        tr = f' transform="rotate({rot} {x:.1f} {y:.1f})"' if rot else ""
        ha = f' stroke="{halo}" stroke-width="{size * 0.26:.1f}" paint-order="stroke" stroke-linejoin="round"' if halo else ""
        fam = ' font-family="ui-monospace,Menlo,Consolas,monospace"' if mono else ""
        self.add(f'<text x="{x:.1f}" y="{y + size * 0.35:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" '
                 f'font-weight="{weight}"{ha}{fam}{tr}>{esc(t)}</text>')

    def poly(self, pts, extra):
        self.add(f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" {extra}/>')

    def done(self):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" '
                'font-family="-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif">\n' + "\n".join(self.out) + "\n</svg>\n")


def draw(b, parts, wires, leads, title, sub, sleeve=(), marks=(), notes=(), key=()):
    g = Svg(int(b.w * S + 2 * MX), int(b.h * S + MT + MB))
    X = lambda x: MX + x * S  # noqa: E731
    Y = lambda y: MT + y * S  # noqa: E731
    at = lambda hole: (X(b.pos[hole][0]), Y(b.pos[hole][1]))  # noqa: E731
    P = lambda poly: [(X(x), Y(y)) for x, y in poly]  # noqa: E731
    g.add(f'<rect width="{g.w}" height="{g.h}" fill="#fff"/>')
    g.text(MX, 48, title, 36, "#15172b", "start", 800)
    g.text(MX, 90, sub, 20, "#4a4f68", "start", 500)
    # the bare board
    g.add(f'<rect x="{X(0):.1f}" y="{Y(0):.1f}" width="{b.w * S:.1f}" height="{b.h * S:.1f}" rx="26" fill="#15161b"/>')
    for x, y, r, ring in b.mounts:
        g.add(f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="{ring * S:.1f}" fill="#6b6440"/>'
              f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="{r * S:.1f}" fill="#fff"/>')
    for r in range(1, 31):  # the copper that joins the holes
        for a, z in (("A", "E"), ("F", "J")):
            (x1, y), (x2, _) = at(f"{r}{a}"), at(f"{r}{z}")
            g.add(f'<path d="M{x1:.1f} {y:.1f}H{x2:.1f}" stroke="#2d3040" stroke-width="13" stroke-linecap="round"/>')
    for rail, col in (("L+", "#5a2330"), ("R+", "#5a2330"), ("L-", "#23365a"), ("R-", "#23365a")):
        (x, y1), (_, y2) = at(f"{rail}1"), at(f"{rail}30")
        g.add(f'<path d="M{x:.1f} {y1:.1f}V{y2:.1f}" stroke="{col}" stroke-width="13" stroke-linecap="round"/>')
        for y in (y1 - 38, y2 + 38):
            g.text(x, y, "+" if rail[1] == "+" else "\u2212", 28, "#ff6b6b" if rail[1] == "+" else "#6ea8ff", weight=800)
    used = {h for p in parts for h in p.holes()} | {h for w in wires for h in (w.a, w.b)} | {ld.hole for ld in leads}
    for hole, (x, y) in b.pos.items():
        g.add(f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="{12 if hole in used else 9.5}" fill="#b7a878"/>'
              f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="6" fill="#0b0c10"/>')
    for c in "ABCDEFGHIJ":
        for row, dy in ((1, -34), (30, 34)):
            x, y = at(f"{row}{c}")
            g.text(x, y + dy, c, 19, "#fff", weight=700)
    color = lambda net, grp="": NET_COLOR.get(net, SCREEN_COLOR if grp == "Screen" else "#64d2ff")  # noqa: E731

    def legs(p, col="#d9dce6"):
        for (n, raw), h in zip(p.pins, p.holes()):
            x, y = at(h)
            g.add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7.5" fill="{col}" stroke="#0b0c10" stroke-width="1.5"/>')

    def tag(x, y, t, size=15, fill="#fff", ink="#15172b", rot=0):
        w = len(t) * size * 0.60 + 10
        tr = f' transform="rotate({rot} {x:.1f} {y:.1f})"' if rot else ""
        g.add(f'<rect x="{x - w / 2:.1f}" y="{y - size * 0.72:.1f}" width="{w:.1f}" height="{size * 1.44:.1f}" rx="5" fill="{fill}"{tr}/>')
        g.text(x, y, t, size, ink, weight=800, rot=rot)

    def flat(p):
        (x1, y1), (x2, y2) = (at(h) for h in p.holes())
        body = P(p.shapes(b)[0][0])
        cx, cy = sum(v[0] for v in body) / 4, sum(v[1] for v in body) / 4
        ang = math.degrees(math.atan2(y2 - y1, x2 - x1))
        g.add(f'<path d="M{x1:.1f} {y1:.1f}L{x2:.1f} {y2:.1f}" stroke="#0b0c10" stroke-width="9"/>'
              f'<path d="M{x1:.1f} {y1:.1f}L{x2:.1f} {y2:.1f}" stroke="#d9dce6" stroke-width="5.5"/>')
        for end in sorted(dict(sleeve).get(p.ref, ())):
            (xa, ya), (xb, yb) = at(end), (cx, cy)
            ln = math.dist((xa, ya), (xb, yb))
            xs, ys = xa + (xb - xa) * 12 / ln, ya + (yb - ya) * 12 / ln
            g.add(f'<path d="M{xs:.1f} {ys:.1f}L{cx:.1f} {cy:.1f}" stroke="#0b0c10" stroke-width="14"/>'
                  f'<path d="M{xs:.1f} {ys:.1f}L{cx:.1f} {cy:.1f}" stroke="#ffe14d" stroke-width="10.5"/>')
        look = {"res": ("#8fd3ea", "#103a49"), "do35": ("#ff9d5c", "#4a1c00"), "do41": ("#3a3d4d", "#fff"),
                "bead": ("#767b8f", "#fff")}[p.kind]
        g.poly(body, f'fill="{look[0]}" stroke="#0b0c10" stroke-width="2" stroke-linejoin="round"')
        if "K" in dict(p.pins):  # band at the cathode
            t = 0.36 if p.kind == "do35" else 0.37
            ln = FLAT[p.kind][0] * S
            u = math.radians(ang)
            bx, by = cx + math.cos(u) * ln * t, cy + math.sin(u) * ln * t
            hw = FLAT[p.kind][1] * S / 2
            nx, ny = -math.sin(u) * hw, math.cos(u) * hw
            g.add(f'<path d="M{bx - nx:.1f} {by - ny:.1f}L{bx + nx:.1f} {by + ny:.1f}" stroke="{"#15172b" if p.kind == "do35" else "#e8eaf2"}" stroke-width="9"/>')
        legs(p)

    def flat_label(p):
        look = {"res": ("#8fd3ea", "#103a49"), "do35": ("#ff9d5c", "#4a1c00"), "do41": ("#3a3d4d", "#fff"),
                "bead": ("#767b8f", "#fff")}[p.kind]
        (x1, y1), (x2, y2) = (at(h) for h in p.holes())
        body = P(p.shapes(b)[0][0])
        cx, cy = sum(v[0] for v in body) / 4, sum(v[1] for v in body) / 4
        ang = math.degrees(math.atan2(y2 - y1, x2 - x1))
        rot = ang if -90 < ang <= 90 else ang - 180
        if rot % 180 == 90:
            rot = -90  # upright labels all read the same way
        if p.kind == "res":
            g.text(cx, cy, f"{p.ref} {p.value}".replace(" \u03a9", "\u03a9"), 14, look[1], weight=800, rot=rot, halo=look[0])
        else:  # two lines across the width
            u, off = math.radians(rot), 9 if p.kind == "do35" else 11
            k = 0 if p.kind == "bead" else (8 if rot == ang else -8)  # clear of the cathode band
            px, py = cx - k * math.cos(u), cy - k * math.sin(u)
            g.text(px + off * math.sin(u), py - off * math.cos(u), p.ref, 16, look[1], weight=800, rot=rot, halo=look[0])
            g.text(px - off * math.sin(u), py + off * math.cos(u), p.value, 12 if p.kind == "do35" else 13.5, look[1], weight=700, rot=rot, halo=look[0])

    def tall(p):
        k, sh = p.kind, p.shapes(b)
        pts = [at(h) for h in p.holes()]
        if k == "pico":
            x0, y0, x1, y1 = box(P(sh[0][0]))
            g.add(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{x1 - x0:.1f}" height="{y1 - y0:.1f}" rx="10" fill="#0f7a4a" fill-opacity="0.93" stroke="#0b0c10" stroke-width="2"/>')
            mx = (x0 + x1) / 2
            g.add(f'<rect x="{mx - 47:.1f}" y="{y0 - 31:.1f}" width="94" height="66" rx="6" fill="#c9ccd6" stroke="#0b0c10" stroke-width="2"/>')
            g.text(mx, y0 + 4, "USB", 20, "#15172b", weight=800)
            g.add(f'<rect x="{mx - 70:.1f}" y="{y1 - 58:.1f}" width="140" height="50" rx="4" fill="#0a5c37"/>')
            g.text(mx, y1 - 33, "Wi-Fi antenna", 15, "#bff5d8")
            g.text(mx, (y0 + y1) / 2 - 90, "Raspberry Pi", 27, "#fff", weight=800)
            g.text(mx, (y0 + y1) / 2 - 56, "Pico 2 W", 27, "#fff", weight=800)
            for (n, _), (x, y) in zip(p.pins, pts):
                left = int(n) <= 20
                nm = PICO[int(n)]
                gnd = nm in ("GND", "AGND")
                g.add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="11" fill="#e3c97a"/><circle cx="{x:.1f}" cy="{y:.1f}" r="6.5" fill="#d9dce6"/>')
                g.text(x + (20 if left else -20), y, nm, 16, "#c8ccd8" if gnd else "#fff", "start" if left else "end", 700)
        elif k in CANS:
            cx, cy, r = X(sum(v[0] for v in sh[0][0]) / len(sh[0][0])), Y(sum(v[1] for v in sh[0][0]) / len(sh[0][0])), CANS[k] * S
            neg = pts[[n for n, _ in p.pins].index("-")]
            pos = pts[[n for n, _ in p.pins].index("+")]
            u = math.atan2(neg[1] - pos[1], neg[0] - pos[0])
            a1, a2 = u - 0.62, u + 0.62
            for (px, py) in pts:
                g.add(f'<path d="M{cx:.1f} {cy:.1f}L{px:.1f} {py:.1f}" stroke="#d9dce6" stroke-width="5"/>')
            g.add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="#3a4aa8" fill-opacity="0.95" stroke="#0b0c10" stroke-width="2"/>')
            g.add(f'<path d="M{cx + r * math.cos(a1):.1f} {cy + r * math.sin(a1):.1f}A{r:.1f} {r:.1f} 0 0 1 {cx + r * math.cos(a2):.1f} {cy + r * math.sin(a2):.1f}Z" fill="#e8eaf2"/>')
            m = r * 0.90
            g.text(cx + m * math.cos(u), cy + m * math.sin(u), "\u2212", 22, "#15172b", weight=800)
            g.text(cx - r * 0.74 * math.cos(u), cy - r * 0.74 * math.sin(u), "+", 22, "#fff", weight=800)
            big = r > 80
            g.text(cx, cy - (12 if big else 9), p.ref, 24 if big else 17, "#fff", weight=800, halo="#3a4aa8")
            g.text(cx, cy + (14 if big else 9), p.value, 19 if big else 12.5, "#fff", weight=700, halo="#3a4aa8")
        elif k in BOXES:
            body = P(sh[0][0])
            film = k == "mks2"
            g.poly(body, f'fill="{"#d8443c" if film else "#f0b43a"}" stroke="#0b0c10" stroke-width="2" stroke-linejoin="round"')
            for (px, py) in pts:
                g.add(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="7.5" fill="#d9dce6" stroke="#0b0c10" stroke-width="1.5"/>')
            x0, y0, x1, y1 = box(body)
            up = y1 - y0 > x1 - x0
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            ink = "#fff" if film else "#3d2600"
            if up:
                g.text(cx - 9, cy, p.ref, 16, ink, weight=800, rot=-90)
                g.text(cx + 9, cy, p.value, 14, ink, weight=700, rot=-90)
            else:
                g.text(cx, cy - 8, p.ref, 15, ink, weight=800)
                g.text(cx, cy + 9, p.value, 13, ink, weight=700)
        elif k in ("to92", "to220"):
            x0, y0, x1, y1 = box(P(sh[0][0]))
            left = p.face == "left"
            if k == "to92":
                r = (y1 - y0) / 2
                d = (f'M{x0:.1f} {y0:.1f}V{y1:.1f}H{x1 - r * .7:.1f}Q{x1:.1f} {y1:.1f} {x1:.1f} {(y0 + y1) / 2:.1f}Q{x1:.1f} {y0:.1f} {x1 - r * .7:.1f} {y0:.1f}Z' if left else
                     f'M{x1:.1f} {y0:.1f}V{y1:.1f}H{x0 + r * .7:.1f}Q{x0:.1f} {y1:.1f} {x0:.1f} {(y0 + y1) / 2:.1f}Q{x0:.1f} {y0:.1f} {x0 + r * .7:.1f} {y0:.1f}Z')
                g.add(f'<path d="{d}" fill="#4b4f66" fill-opacity="0.9" stroke="#fff" stroke-width="2.5" stroke-linejoin="round"/>')
            else:
                t = 32 * S
                g.add(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{x1 - x0:.1f}" height="{y1 - y0:.1f}" rx="4" fill="#4b4f66" fill-opacity="0.8" stroke="#fff" stroke-width="2.5"/>')
                g.add(f'<rect x="{(x1 - t) if left else x0:.1f}" y="{y0:.1f}" width="{t:.1f}" height="{y1 - y0:.1f}" fill="#d9dce6" stroke="#fff" stroke-width="2.5"/>')
            for (n, _), (px, py) in zip(p.pins, pts):
                g.add(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="12.5" fill="#fff" stroke="#15172b" stroke-width="2"/>')
                g.text(px, py, n[0] if n != "OUT" else "O", 15, "#15172b", weight=800)
            if k == "to92":
                m = (x0 + x1) / 2 + (17 if left else -17)
                tag(m + (6 if left else -6), (y0 + y1) / 2, p.ref, 17, "#ffe14d", rot=-90)
                g.text(m + (24 if left else -24), (y0 + y1) / 2, p.value.split("-")[0], 11, "#fff", rot=-90)
            else:
                tag(x1 - t - 13, (y0 + y1) / 2 - 62, p.ref, 20, "#ffe14d", rot=-90)
                g.text(x1 - t - 13, (y0 + y1) / 2 + 40, p.value, 15, "#fff", rot=-90, halo="#33374a")
        elif k == "soic8":
            x0, y0, x1, y1 = box(P(sh[0][0]))
            g.add(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{x1 - x0:.1f}" height="{y1 - y0:.1f}" rx="8" fill="#1d4fa8" fill-opacity="0.92" stroke="#fff" stroke-width="2.5"/>')
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            g.add(f'<rect x="{cx - 34:.1f}" y="{cy - 48:.1f}" width="68" height="96" rx="4" fill="#23252f"/><circle cx="{cx - 22:.1f}" cy="{cy - 36:.1f}" r="5" fill="#fff"/>')
            g.text(cx, cy - 8, "U1", 22, "#ffe14d", weight=800)
            g.text(cx, cy + 16, "OPA2365", 13, "#fff")
            for (n, _), (px, py) in zip(p.pins, pts):
                g.add(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="12.5" fill="#fff" stroke="#15172b" stroke-width="2"/>')
                g.text(px, py, n, 15, "#15172b", weight=800)
        elif k == "hair":
            (xa, ya), (xb, yb) = pts
            g.add(f'<path d="M{xa:.1f} {ya:.1f}L{xb:.1f} {yb:.1f}" stroke="#d9dce6" stroke-width="5.5"/>')
            g.add(f'<circle cx="{xa:.1f}" cy="{ya:.1f}" r="{36 * S:.1f}" fill="#8fd3ea" stroke="#0b0c10" stroke-width="2"/>'
                  f'<circle cx="{xb:.1f}" cy="{yb:.1f}" r="7.5" fill="#d9dce6" stroke="#0b0c10" stroke-width="1.5"/>')
            g.text(xa, ya - 7, p.ref, 14, "#103a49", weight=800)
            g.text(xa, ya + 7, p.value, 12, "#103a49", weight=700)
        elif k == "radar":
            y0, y1 = pts[0][1] - 30, pts[-1][1] + 30
            g.add(f'<rect x="{pts[0][0] - 24:.1f}" y="{y0:.1f}" width="48" height="{y1 - y0:.1f}" rx="8" fill="none" stroke="#5cf2a0" stroke-width="3.5"/>')
            for (n, _), (px, py) in zip(p.pins, pts):
                g.add(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="13" fill="#5cf2a0" stroke="#0b0c10" stroke-width="2"/>')
                g.text(px, py, {"VCC": "V", "IF": "S", "GND": "G"}[n], 15, "#08301b", weight=800)
        elif k == "ontop":
            (xa, ya), (xb, yb) = pts
            if xa < xb:
                (xa, ya), (xb, yb) = (xb, yb), (xa, ya)
            xa, xb = xa + 13, xb + 14  # stop beside the pin numbers
            g.add(f'<path d="M{xa:.1f} {ya:.1f}Q{X(1290):.1f} {(ya + yb) / 2:.1f} {xb:.1f} {yb:.1f}" fill="none" stroke="#0b0c10" stroke-width="9"/>'
                  f'<path d="M{xa:.1f} {ya:.1f}Q{X(1290):.1f} {(ya + yb) / 2:.1f} {xb:.1f} {yb:.1f}" fill="none" stroke="#f0b43a" stroke-width="5"/>')
            tag((xa + xb) / 2 + 8, Y(2070), f"{p.ref} {p.value}, on top", 13, "#f0b43a", "#3d2600")

    for poly in marks:  # e.g. where the radar module sits on the back
        g.poly(P(poly[0]), 'fill="#5cf2a0" fill-opacity="0.10" stroke="#5cf2a0" stroke-width="3" stroke-dasharray="12 9"')
        for i, t in enumerate(poly[2].split("|")):
            g.text(X(poly[1][0]), Y(poly[1][1]) + 22 * i, t, 17, "#5cf2a0", "middle", 700, halo="#15161b")
    low = [p for p in parts if p.kind in FLAT or p.kind == "bead"]
    for p in low:
        flat(p)
    for w in wires:
        path = [at(w.a), *[(X(x), Y(y)) for x, y in w.via], at(w.b)]
        d = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in path)
        c = color(w.net)
        dash = ' stroke-dasharray="14 9"' if w.side == "back" else ""
        g.add(f'<path d="{d}" fill="none" stroke="#fff" stroke-width="17" stroke-linecap="round" stroke-linejoin="round"/>'
              f'<path d="{d}" fill="none" stroke="{c}" stroke-width="11.5" stroke-linecap="round" stroke-linejoin="round"{dash}/>')
    for i in range(1, 31):  # row numbers: over the wires, under the tall parts
        for x in NUMBERS:
            g.text(X(x), at(f"{i}A")[1], str(i), 17, "#fff", weight=700, halo="#15161b")
    for p in sorted((p for p in parts if p not in low), key=lambda p: p.kind == "ontop"):
        tall(p)
    for p in low:
        flat_label(p)
    # wire numbers sit on top of everything
    for w in wires:
        path = [at(w.a), *[(X(x), Y(y)) for x, y in w.via], at(w.b)]
        seg = max(zip(path, path[1:]), key=lambda q: math.dist(*q))
        f = w.tag_at
        x, y = seg[0][0] + (seg[1][0] - seg[0][0]) * f, seg[0][1] + (seg[1][1] - seg[0][1]) * f
        for num, beside in zip(NUMBERS, (300, 1777)):  # keep clear of the row numbers
            if y == seg[0][1] == seg[1][1] and min(seg[0][0], seg[1][0]) < X(num) < max(seg[0][0], seg[1][0]):
                x = X(beside)
        tag(x, y, w.ref, 14, "#fff")

    # wires that leave the board run between the rows, with their names in the margin
    rows = {"left": [], "right": [], "bottom": []}
    for ld in leads:
        rows[ld.side or ("left" if b.pos[ld.hole][0] < b.w / 2 else "right")].append(ld)

    def lead(ld, d, x0, y0):
        c = color(ld.net, ld.group)
        g.add(f'<path d="{d}" fill="none" stroke="#fff" stroke-width="10" stroke-linejoin="round"/>'
              f'<path d="{d}" fill="none" stroke="{c}" stroke-width="6" stroke-linejoin="round"/>'
              f'<circle cx="{x0:.1f}" cy="{y0:.1f}" r="12" fill="{c}" stroke="#fff" stroke-width="3"/>')
        return c

    for sd in ("left", "right"):
        way, edge = (-1, X(0)) if sd == "left" else (1, X(b.w))
        for ld in rows[sd]:
            x0, y0 = at(ld.hole)
            y, xe = y0 + ld.lane * S, edge + way * 34
            c = lead(ld, f"M{x0:.1f} {y0:.1f}L{x0 + way * 45 * S:.1f} {y:.1f}H{xe:.1f}", x0, y0)
            g.add(f'<circle cx="{xe:.1f}" cy="{y:.1f}" r="6" fill="{c}"/>')
            a = "end" if sd == "left" else "start"
            g.text(xe + way * 12, y - 11, ld.ref, 21, "#15172b", a, 800)
            g.text(xe + way * 12, y + 13, f"hole {ld.hole.replace('-', chr(8722))}  \u2192  {ld.to}", 15, "#4a4f68", a, 500)
    ls = sorted(rows["bottom"], key=lambda q: b.pos[q.hole][0] + (0 if q.net == "GND" else 1))
    for i, ld in enumerate(ls):
        x0, y0 = at(ld.hole)
        xe, ye = X(ld.via[-1][0]), Y(b.h) + 40
        way = [(x0, y0), *[(X(x), Y(y)) for x, y in ld.via], (xe, ye)]
        d = f"M{x0:.1f} {y0:.1f}"
        for q, n in zip(way[1:], way[2:]):  # round the corners
            d += f"Q{q[0]:.1f} {q[1]:.1f} {(q[0] + n[0]) / 2:.1f} {(q[1] + n[1]) / 2:.1f}"
        d += f"L{xe:.1f} {ye:.1f}"
        c = lead(ld, d, x0, y0)
        g.add(f'<circle cx="{xe:.1f}" cy="{ye:.1f}" r="6" fill="{c}"/>')
        g.text(xe, ye + 25, ld.ref, 21, "#15172b", weight=800)
        g.text(xe, ye + 49, f"hole {ld.hole}  \u2192  {ld.to}", 15, "#4a4f68", weight=500)
    # margin notes, some with a line to the hole they are about
    for (tx, ty, a), hole, lines, c in notes:
        x, y = X(tx), Y(ty)
        if hole:
            x0, y0 = at(hole)
            e = x + (10 if a == "end" else -10)
            g.add(f'<path d="M{x0:.1f} {y0:.1f}L{e:.1f} {y:.1f}" stroke="#fff" stroke-width="7"/>'
                  f'<path d="M{x0:.1f} {y0:.1f}L{e:.1f} {y:.1f}" stroke="{c}" stroke-width="3.5"/>')
        for i, t in enumerate(lines):
            g.text(x, y + 24 * i, t, 19 if i == 0 else 15, "#15172b" if i == 0 else "#4a4f68", a, 800 if i == 0 else 500)
    # what the colours mean
    x, y = X(0), g.h - 40
    for c, t in key:
        g.add(f'<rect x="{x:.1f}" y="{y - 9:.1f}" width="30" height="18" rx="9" fill="{c}" stroke="#15172b" stroke-width="1.5"/>')
        g.text(x + 38, y, t, 16, "#15172b", "start", 600)
        x += 38 + len(t) * 8.6 + 26
    return g.done()


KEY_MAIN = (("#ff3b30", "battery"), ("#ff9500", "5 V"), ("#ffd60a", "3.3 V"), ("#8b93a7", "ground"), ("#32d74b", "signal"),
            ("#64d2ff", "button"), ("#ff6bcb", "button LED"), ("#a8a4ff", "screen"), ("#ffe14d", "slip insulation on this leg"))
KEY_RADAR = (("#ff3b30", "battery"), ("#ff9500", "quiet 5 V"), ("#8b93a7", "ground"), ("#32d74b", "signal"),
             ("#bf5af2", "2.5 V reference, wire on the back"), ("#ffe14d", "slip insulation on this leg"))
RADAR_MARK = [(rect(1021, 1199, 984, 984), (1379, 1235), "radar module|on the back")]
MAIN_NOTES = (((-55, 3010, "end"), None, ("Fit these before the Pico:", "R12 and R15. Their top legs (20D and", "20G) end up underneath it."), "#15172b"),
              ((-55, 3190, "end"), None, ("Fit D3 before Q1:", "Q1 stands over one end of it."), "#15172b"))
RADAR_NOTES = (((0, 3590, "start"), None, ("The green V, S and G are the 3-pin socket for the radar. It goes on the BACK of the board.",
                                           "V = VCC (hole 9B),  S = IF, the signal (hole 10B),  G = GND (hole 11B).",
                                           "Check that order against the names printed on your radar before you plug it in: the wrong way round would damage it."), "#0f9d58"),)

BOARDS = (  # maker, file name, title, extras for the drawing
    (main_board, "main-board", "Main board", dict(notes=MAIN_NOTES, key=KEY_MAIN)),
    (radar_board, "radar-board", "Radar board", dict(marks=RADAR_MARK, notes=RADAR_NOTES, key=KEY_RADAR)),
)
SUB = "Parts side. Holes are named row first: 21A is row 21, column A. In every row, A\u2013E are joined and F\u2013J are joined."


# ------------------------------------------------------------------------------ tables

NAMES = {  # plain names for the nets, for the "what each strip carries" lists
    "GND": "ground", "BAT+": "battery +", "VIN": "battery, after D3", "GATE1": "Q1's gate", "GP15": "GP15, power hold",
    "BASE3": "Q3's base", "MODE": "MODE button", "GP13": "GP13, reads MODE", "VSW": "switched battery", "GATE2": "Q2's gate",
    "GP16": "GP16, radar switch", "BASE4": "Q4's base", "RADAR+": "Radar +", "GP14": "GP14, MODE LED", "BASE6": "Q6's base",
    "LED_M-": "MODE LED \u2212", "GP17": "GP17, READ LED", "BASE5": "Q5's base", "LED_R-": "READ LED \u2212", "5V": "5 V",
    "VSYS": "Pico supply (VSYS)", "3V3": "3.3 V", "VBAT": "battery reading", "SIG": "signal to the Pico", "GP12": "GP12, READ button",
    "GP0": "GP0, screen MISO", "GP1": "GP1, screen TCS", "GP2": "GP2, screen SCK", "GP3": "GP3, screen MOSI",
    "GP4": "GP4, screen DC", "GP5": "GP5, screen RST", "GP6": "GP6, screen Lite", "GP7": "GP7, screen SDCS",
    "FILT1": "after FB1", "FILT2": "U3's input", "5VA": "quiet 5 V", "VRAD": "radar supply", "IF": "radar signal",
    "N1": "C3 to R4", "INV1": "stage 1 input", "OUT1": "stage 1 output", "N2": "C8 to R6", "INV2": "stage 2 input",
    "OUT2": "stage 2 output", "VREF": "2.5 V reference", "BIAS": "2.5 V divider",
}
MINUS = "\u2212"
KINDS = (("Lying flat", ("res", "do35", "do41", "bead")),
         ("Small transistors, chips and sockets", ("to92", "soic8", "ontop", "hair", "c315", "mks2")),
         ("Capacitors", ("k15", "fg24", "e5", "e8", "e10")), ("Tall ones last", ("to220",)))


def nice(hole):
    return hole.lstrip("^").replace("-", MINUS)


def table(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head), *("| " + " | ".join(x) + " |" for x in rows)])


def tables(b, parts, wires, leads, nets, sleeve):
    """The lists that go with a drawing, as markdown."""
    out = ["### Parts, in the order to fit them", ""]
    rows = []
    for title, kinds in KINDS:
        group = [p for p in parts if p.kind in kinds]
        if group:
            rows.append((f"**{title}**", "", "", ""))
        for p in group:
            names = [n for n, _ in p.pins]
            if p.kind == "ontop":
                where = "soldered on top of U1, from its pin 8 to its pin 4"
            elif p.kind == "soic8":
                where = "pins 1\u20134 in 15E\u201318E, pins 5\u20138 in 18F\u201315F (pin 1 and the dot at the top left)"
            elif names == ["1", "2"]:
                where = " and ".join(nice(h) for _, h in p.pins)
            else:
                word = {"A": "plain end", "K": "banded end"}
                where = ", ".join(f"{word.get(n, n.replace('-', MINUS))} {nice(h)}" for n, h in p.pins)
            if p.face:
                where += f"; {'printed face' if p.kind == 'to220' else 'flat side'} to the {p.face}"
            legs = sorted(sleeve.get(p.ref, ()))
            if legs:
                where += "; insulate both legs" if len(legs) == 2 else f"; insulate the leg in {legs[0]}"
            if p.socket:
                where += "; in a socket"
            rows.append((p.ref, p.value, where, p.what))
    out += [table(("Part", "Value", "Holes", "Job"), rows), "", "### Jumper wires", "",
            table(("Wire", "From", "To", "Job"),
                  [(w.ref, nice(w.a), nice(w.b), w.what + (" (**on the back**)" if w.side == "back" else "")) for w in wires]),
            "", "### Wires that leave the board", ""]
    rows = []
    for g in dict.fromkeys(ld.group for ld in leads):
        rows += [(ld.ref, nice(ld.hole), ld.to, NAMES[ld.net]) for ld in leads if ld.group == g]
    out += [table(("Wire", "Hole", "Goes to", "Carries"), rows), ""]
    # what each strip carries, straight from the copper
    group = connect(b, parts, wires)
    holes = {f"{p.ref}.{n}": h.lstrip("^") for p in parts for n, h in p.pins}
    net_of = {group(holes[pin]): net for net, pins in nets.items() for pin in pins.split()}
    used = [h.lstrip("^") for p in parts for _, h in p.pins] + [h for w in wires for h in (w.a, w.b)] + [ld.hole for ld in leads]
    busy = {b.node[h] for h in used}

    def carries(node, hole):
        return NAMES[net_of[group(hole)]] if node in busy and group(hole) in net_of else "\u2013"

    rows = [(str(i), carries(f"{i}L", f"{i}A"), carries(f"{i}R", f"{i}F")) for i in range(1, 31)]
    while rows and rows[-1][1:] == ("\u2013", "\u2013"):
        rows.pop()
    rails = ", ".join(f"{nice(x)} {carries(x, x + '1')}" for x in ("L+", "L-", "R+", "R-"))
    out += ["<details><summary>What every strip carries (handy with a multimeter)</summary>", "",
            f"Rails: {rails}.", "", table(("Row", "A\u2013E", "F\u2013J"), rows), "", "</details>"]
    return "\n".join(out)


CONFIG = ROOT / "firmware" / "squidchrony" / "config.h"
FIRMWARE = {  # pin in config.h -> something on the main board that must reach it
    "PIN_RADAR_ADC": "Signal", "PIN_BATT_ADC": "R19.2", "PIN_SPI_MISO": "Screen MISO", "PIN_TFT_CS": "Screen TCS",
    "PIN_SPI_SCK": "Screen SCK", "PIN_SPI_MOSI": "Screen MOSI", "PIN_TFT_DC": "Screen DC", "PIN_TFT_RST": "Screen RST",
    "PIN_TFT_BL": "Screen Lite", "PIN_SD_CS": "Screen SDCS", "PIN_BTN_READ": "READ switch", "PIN_BTN_MODE": "D2.A",
    "PIN_LED_READ": "R17.1", "PIN_LED_MODE": "R18.1", "PIN_POWER_HOLD": "R12.1", "PIN_RADAR_EN": "R15.1",
}


def firmware_pins(b, parts, wires, leads):
    """Does the firmware use the pins this board is wired to? Returns what doesn't match."""
    group = connect(b, parts, wires)
    at = {f"{p.ref}.{n}": h.lstrip("^") for p in parts for n, h in p.pins} | {ld.ref: ld.hole for ld in leads}
    pins = dict(re.findall(r"constexpr int (PIN_\w+) = (\d+);", CONFIG.read_text()))
    bad = []
    for name, thing in FIRMWARE.items():
        wired = [PICO[n] for n in PICO if group(at[f"PICO.{n}"]) == group(at[thing])]
        if wired != [f"GP{pins.get(name)}"]:
            bad.append(f"{thing} is wired to {' '.join(wired) or 'nothing'}, but {name} is {pins.get(name)} in config.h")
    return bad


def main():
    write = "--check" not in sys.argv[1:]
    failed = False
    doc = DOC.read_text()
    for make, name, title, extra in BOARDS:
        b, parts, wires, leads, nets = make()
        problems, sleeve = check(b, parts, wires, leads, nets)
        if make is main_board:
            problems += firmware_pins(b, parts, wires, leads)
        print(f"{title}: {len(parts)} parts, {len(wires)} jumpers, {len(leads)} wires off the board:",
              "OK" if not problems else "PROBLEMS")
        for t in sorted(set(problems)):
            print("   -", t)
            failed = True
        svg = draw(b, parts, wires, leads, title, SUB, sleeve=sleeve, **extra)
        begin, end = f"<!-- {name}:begin -->", f"<!-- {name}:end -->"
        if doc.count(begin) != 1 or doc.count(end) != 1:
            sys.exit(f"{DOC.relative_to(ROOT)} needs one {begin} ... {end} block")
        doc = f"{doc.split(begin)[0]}{begin}\n{tables(b, parts, wires, leads, nets, sleeve)}\n{end}{doc.split(end)[1]}"
        path = OUT / f"{name}.svg"
        if write:
            OUT.mkdir(parents=True, exist_ok=True)
            path.write_text(svg)
        elif not path.exists() or path.read_text() != svg:
            print(f"   - {path.relative_to(ROOT)} is out of date: run python3 tools/wiring_map.py")
            failed = True
    if write:
        DOC.write_text(doc)
    elif DOC.read_text() != doc:
        print(f"   - the tables in {DOC.relative_to(ROOT)} are out of date: run python3 tools/wiring_map.py")
        failed = True
    sys.exit(failed)


if __name__ == "__main__":
    main()

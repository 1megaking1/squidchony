"""
The chrono's two solderable breadboards: every hole, every part, every wire.

Both are ElectroCookie's half-size board (30 rows, four power rails). Hole positions come from
the published drawing of that board. Holes are written row first: 21A is row 21, column A, so
hole 1D can't be mistaken for diode D1. Rails are L+ L- R+ R- with the row they are next to,
e.g. R-28. Sizes are in mils (0.001 inch) unless they say mm.

To move a part, change its holes here and run tools/wiring_map.py.
"""
import math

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


# ------------------------------------------------------------------------------ the board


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


# ------------------------------------------------------------------------------ parts
#
# Body sizes from the datasheets, the largest they may be, seen from above.

MM = 1 / 0.0254
FLAT = {  # lying flat: length and width of the body
    "res": (130, 70),      # Stackpole RNMF14, 3.3 x 1.8 mm
    "do35": (167, 79),     # 1N4148
    "do41": (205, 107),    # 1N5817
    "bead": (175, 138),    # ferrite bead on a wire
}
CANS = {"e5": 5.5 * MM / 2, "e8": 8.5 * MM / 2, "e10": 10.5 * MM / 2}   # radius, with the sleeve
BOXES = {  # length along the legs, width
    "k15": (150, 100),     # Vishay K-series ceramic, 2.5 mm legs
    "c315": (150, 100),    # KEMET C315 ceramic
    "fg24": (217, 138),    # TDK 1 uF, 5 mm legs
    "mks2": (283, 98),     # WIMA 22 nF film, 5 mm legs
}
TO92 = ((-50, -95), (15, -95), (63, -86), (103, -44), (110, 0), (103, 44), (63, 86), (15, 95), (-50, 95))
TO220 = (78, 106, 406, 32)  # legs to the printed face, legs to the metal back, width, thickness of the metal


class Part:
    def __init__(self, ref, value, kind, pins, what, face=None, socket=False, lean=(0, 0), inside=(), slide=0):
        self.ref, self.value, self.kind, self.pins = ref, value, kind, pins
        self.what, self.face, self.socket = what, face, socket
        self.lean = lean      # how far the body leans away from the middle of its legs
        self.inside = inside  # pins joined inside the part (the Pico's grounds)
        self.slide = slide    # how far a flat part's body sits from the middle, toward its second hole

    def holes(self):
        """Holes, without the ^ that marks a leg soldered to the top of the pin already there."""
        return [h.lstrip("^") for _, h in self.pins]

    def body(self, b):
        """Outline of the body seen from above, or None if nothing stands on this side."""
        pts, k = [b.pos[h] for h in self.holes()], self.kind
        cx, cy = sum(p[0] for p in pts) / len(pts) + self.lean[0], sum(p[1] for p in pts) / len(pts) + self.lean[1]
        if k in FLAT or k in BOXES:
            (x1, y1), (x2, y2) = pts
            ang = math.atan2(y2 - y1, x2 - x1)
            cx, cy = cx + self.slide * math.cos(ang), cy + self.slide * math.sin(ang)
            return rect(cx, cy, *(FLAT.get(k) or BOXES[k]), ang)
        if k in CANS:
            return circle(cx, cy, CANS[k])
        if k == "to92":
            q = 1 if self.face == "left" else -1  # which way the flat side looks
            return [(pts[1][0] + q * x, pts[1][1] + y) for x, y in TO92]
        if k == "to220":
            front, back, width, _ = TO220
            return rect(pts[1][0] + (back - front) / 2 * (1 if self.face == "left" else -1), pts[1][1], front + back, width)
        if k == "pico":
            return rect(cx, cy, 827, 2008)
        if k == "soic8":  # the op-amp's adapter board
            return rect(cx, cy, 425, 550)
        if k == "hair":   # a resistor standing up over its first hole
            return circle(pts[0][0] + self.lean[0], pts[0][1] + self.lean[1], 35)
        if k in ("ontop", "radar"):  # lies on another part; plugs in on the back
            return None
        raise ValueError(k)


class Wire:
    def __init__(self, ref, a, b, net, what, side="top", via=(), tag_at=None):
        self.ref, self.a, self.b, self.net, self.what = ref, a, b, net, what
        self.side, self.via, self.tag_at = side, via, tag_at  # tag_at: where to print the number of one on the back

    def path(self, b):
        return [b.pos[self.a], *self.via, b.pos[self.b]]


class Lead:
    """A wire that leaves the board, straight to the edge unless it says otherwise."""

    def __init__(self, ref, hole, net, to, group, side=None, lane=0, via=()):
        self.ref, self.hole, self.net, self.to, self.group = ref, hole, net, to, group
        self.side, self.lane, self.via = side, lane, via  # lane: how far below its own row it runs

    def path(self, b):
        x, y = b.pos[self.hole]
        if self.via:
            return [(x, y), *self.via]
        way, edge = (-1, 0) if x < b.w / 2 else (1, b.w)
        return [(x, y), *([(x + way * 45, y + self.lane)] if self.lane else []), (edge, y + self.lane)]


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
        P("R12", "10k", "res", [("1", "22D"), ("2", "25D")], "GP15 to Q3's base: holds the power on"),
        P("R11", "100k", "res", [("1", "28C"), ("2", "30C")], "turns Q1 off when nothing holds it on"),
        P("R13", "100k", "res", [("1", "25A"), ("2", "L-25")], "keeps Q3 off until the Pico says so", slide=25),
        P("R17", "4.7k", "res", [("1", "19J"), ("2", "22J")], "GP17 to Q5's base"),
        P("R18", "4.7k", "res", [("1", "20I"), ("2", "25I")], "GP16 to Q6's base", slide=-100),
        P("R19", "470k", "res", [("1", "30H"), ("2", "27H")], "battery reading, top half"),
        P("R20", "100k", "res", [("1", "10I"), ("2", "13I")], "battery reading, bottom half", lean=(10, 0)),
        P("D1", "1N4148", "do35", [("A", "26E"), ("K", "23E")], "lets the MODE button switch Q1 on"),
        P("D2", "1N4148", "do35", [("A", "19A"), ("K", "23A")], "lets GP14 read the MODE button", slide=-50),
        P("D3", "1N5817", "do41", [("A", "27B"), ("K", "30B")], "protects against a battery put in backwards"),
        P("D4", "1N5817", "do41", [("A", "R+2"), ("K", "2I")], "stops USB feeding back into the battery"),
        P("Q3", "2N3904", "to92", [("E", "24B"), ("B", "25B"), ("C", "26B")], "holds Q1 on", face="left"),
        P("Q5", "2N3904", "to92", [("E", "21G"), ("B", "22G"), ("C", "23G")], "switches the READ LED", face="left"),
        P("Q6", "2N3904", "to92", [("E", "24G"), ("B", "25G"), ("C", "26G")], "switches the MODE LED", face="left"),
        P("C13", "100 nF", "k15", [("1", "27I"), ("2", "29I")], "smooths the battery reading"),
        P("C14", "1 nF", "k15", [("1", "9J"), ("2", "8J")], "last filter before the Pico's analog input"),
        P("C12", "100 \u00b5F", "e5", [("+", "R+19"), ("-", "R-19")], "steadies the 5 V"),
        P("C11", "470 \u00b5F", "e8", [("+", "L+13"), ("-", "L-13")], "steadies the battery power", lean=(25, 0)),
        P("PICO", "Pico 2 WH", "pico", pico_pins(), "the controller",
          inside=("3", "8", "13", "18", "23", "28", "33", "38")),
        P("Q1", "FQP27P06", "to220", [("G", "28E"), ("D", "29E"), ("S", "30E")], "main power switch", face="left"),
        P("U2", "MIC2940A-5.0", "to220", [("OUT", "28F"), ("GND", "29F"), ("IN", "30F")], "makes 5 V for the Pico, screen and button LEDs", face="right"),
    ]
    wires = [
        W("W1", "B1", "B2", "GND", "joins the two ground rails"),
        W("W2", "20B", "22B", "GP15", "power hold, down to R12"),
        W("W3", "24A", "L-24", "GND", "ground for Q3"),
        W("W4", "21C", "24C", "GND", "ground for Q5, first half"),
        W("W5", "21E", "21F", "GND", "ground for Q5, second half"),
        W("W6", "26C", "28D", "GATE1", "Q3 and D1 to Q1's gate", via=[(735, 2945)]),
        W("W7", "29A", "L+29", "VSW", "switched battery to the left + rail"),
        W("W8", "29D", "30I", "VSW", "switched battery to U2 and R19", via=[(752, 3125), (752, 3337), (1479, 3337)]),
        W("W9", "8A", "L-8", "GND", "Pico ground to the left rail"),
        W("W10", "13J", "R-13", "GND", "Pico and R20 ground to the right rail"),
        W("W11", "24J", "R-24", "GND", "ground for Q6"),
        W("W12", "28J", "R+28", "5V", "5 V to the right + rail"),
        W("W13", "29J", "R-29", "GND", "ground for U2"),
        W("W14", "27J", "10J", "VBAT", "battery reading to GP26", via=[(1700, 2899), (1700, 1199)]),
    ]
    leads = [
        L("BATTERY +", "27A", "BAT+", "BMS board, P+", "Battery"),
        L("BATTERY \u2212", "L-26", "GND", "BMS board, P\u2212", "Battery"),
        L("MODE switch", "23B", "MODE", "MODE button, NO contact", "MODE button", lane=50),
        L("MODE switch GND", "L-22", "GND", "MODE button, C contact", "MODE button"),
        L("MODE LED \u2212", "26J", "LED_M-", "MODE button, LED \u2212", "MODE button"),
        L("MODE LED +", "R+25", "5V", "MODE button, LED +", "MODE button"),
        L("READ switch", "16A", "GP12", "READ button, NO contact", "READ button"),
        L("READ switch GND", "L-15", "GND", "READ button, C contact", "READ button"),
        L("READ LED \u2212", "23J", "LED_R-", "READ button, LED \u2212", "READ button"),
        L("READ LED +", "R+22", "5V", "READ button, LED +", "READ button"),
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
        L("Radar on", "17A", "GP13", "radar board, 23J", "Radar board"),
        L("Radar +", "L+18", "VSW", "radar board, 29I", "Radar board"),
        L("Radar GND", "L-19", "GND", "radar board, R\u221224", "Radar board"),
        L("Signal", "9I", "SIG", "radar board, 19I", "Radar board", lane=50),
        L("Signal GND", "8I", "GND", "radar board, R\u221222", "Radar board", lane=-50),
    ]
    nets = {
        "GND": "Q3.E Q5.E Q6.E R13.2 R20.2 U2.GND C11.- C12.- C13.2 C14.2 "
               "PICO.3 PICO.8 PICO.13 PICO.18 PICO.23 PICO.28 PICO.33 PICO.38",
        "BAT+": "D3.A", "VIN": "D3.K Q1.S R11.2", "GATE1": "Q1.G R11.1 Q3.C D1.A",
        "GP15": f"{GP(15)} R12.1", "BASE3": "R12.2 Q3.B R13.1", "MODE": "D1.K D2.K", "GP14": f"{GP(14)} D2.A",
        "VSW": "Q1.D C11.+ U2.IN R19.1", "GP13": GP(13),
        "GP16": f"{GP(16)} R18.1", "BASE6": "R18.2 Q6.B", "LED_M-": "Q6.C",
        "GP17": f"{GP(17)} R17.1", "BASE5": "R17.2 Q5.B", "LED_R-": "Q5.C",
        "5V": "U2.OUT C12.+ D4.A", "VSYS": "D4.K PICO.39", "3V3": "PICO.36",
        "VBAT": f"R19.2 R20.1 C13.1 {GP(26)}", "SIG": f"{GP(27)} C14.1",
        "GP12": GP(12), **{f"GP{n}": GP(n) for n in range(8)},
    }
    return half_size("main"), parts, wires, leads, nets


# ------------------------------------------------------------------------------ radar board
#
# The radar module plugs into a socket on the BACK, pins in 9B 10B 11B, and covers rows 5-15 there.
# Rows 23-30 hold the radar's own power switch.


def radar_board():
    P, W, L = Part, Wire, Lead
    parts = [
        P("R22", "10 \u03a9", "res", [("1", "5C"), ("2", "9C")], "smooths the radar's 5 V, with C18"),
        P("R23", "10 \u03a9", "res", [("1", "5D"), ("2", "9D")], "side by side with R22"),
        P("R24", "10 \u03a9", "res", [("1", "9F"), ("2", "9E")], "side by side with R22 and R23"),
        P("R4", "4.7k", "res", [("1", "12B"), ("2", "16B")], "with R7, sets how much stage 1 amplifies", slide=50),
        P("R6", "4.7k", "res", [("1", "13H"), ("2", "17H")], "with R8, sets how much stage 2 amplifies", slide=50),
        P("R5", "4.7k", "res", [("1", "17B"), ("2", "20B")], "takes the 2.5 V reference to U1"),
        P("R2", "10k", "res", [("1", "20F"), ("2", "20E")], "makes the 2.5 V reference, top half"),
        P("R3", "10k", "res", [("1", "20A"), ("2", "L-20")], "makes the 2.5 V reference, bottom half", slide=25),
        P("R26", "10k", "res", [("1", "16J"), ("2", "19J")], "scales the signal for the Pico, top half"),
        P("R27", "15k", "res", [("1", "19H"), ("2", "21H")], "scales the signal for the Pico, bottom half"),
        P("R16", "100k", "res", [("1", "23F"), ("2", "25F")], "keeps the radar off while the Pico starts"),
        P("R15", "10k", "res", [("1", "23I"), ("2", "26I")], "GP13 to Q4's base: radar on"),
        P("R14", "100k", "res", [("1", "27H"), ("2", "29H")], "turns Q2 off when Q4 lets go"),
        P("R21", "10 \u03a9", "res", [("1", "28A"), ("2", "L+28")], "smooths the battery power, with C15", slide=65),
        P("FB1", "ferrite", "bead", [("1", "28F"), ("2", "28E")], "keeps the Pico's noise out of the radar"),
        P("U3", "MCP1702-5.0", "to92", [("GND", "3B"), ("IN", "4B"), ("OUT", "5B")], "makes quiet 5 V for the radar and U1", face="left"),
        P("Q4", "2N3904", "to92", [("E", "25G"), ("B", "26G"), ("C", "27G")], "switches Q2 on", face="left"),
        P("U1", "OPA2365", "soic8", [("1", "15E"), ("2", "16E"), ("3", "17E"), ("4", "18E"),
                                     ("5", "18F"), ("6", "17F"), ("7", "16F"), ("8", "15F")],
          "amplifies the radar's tiny signal, twice"),
        P("C20", "100 nF", "ontop", [("1", "^15F"), ("2", "^18E")], "steadies U1's power"),
        P("R7", "220k", "hair", [("1", "16D"), ("2", "15D")], "sets how much stage 1 amplifies", socket=True, lean=(-7, 0)),
        P("R8", "220k", "hair", [("1", "17G"), ("2", "16G")], "sets how much stage 2 amplifies", socket=True, lean=(7, 0)),
        P("C6", "27 pF", "c315", [("1", "16C"), ("2", "15C")], "cuts noise above the signal, stage 1", socket=True),
        P("C7", "27 pF", "c315", [("1", "17I"), ("2", "16I")], "cuts noise above the signal, stage 2", socket=True),
        P("C3", "22 nF", "mks2", [("1", "10D"), ("2", "12D")], "blocks slow things like hands, stage 1", socket=True),
        P("C8", "22 nF", "mks2", [("1", "15A"), ("2", "13A")], "blocks slow things like hands, stage 2", socket=True),
        P("RADAR", "CDM324", "radar", [("VCC", "9B"), ("IF", "10B"), ("GND", "11B")], "the radar plugs into it"),
        P("C21", "100 nF", "k15", [("1", "17C"), ("2", "18C")], "steadies the 2.5 V reference"),
        P("C16", "1 \u00b5F", "fg24", [("1", "4D"), ("2", "2D")], "steadies the power into U3"),
        P("C17", "1 \u00b5F", "fg24", [("1", "5H"), ("2", "7H")], "steadies the 5 V out of U3"),
        P("C4", "10 \u00b5F", "e5", [("+", "20C"), ("-", "21D")], "steadies the 2.5 V reference"),
        P("C19", "10 \u00b5F", "e5", [("+", "R+17"), ("-", "R-17")], "steadies U1's power"),
        P("C15", "470 \u00b5F", "e8", [("+", "L+6"), ("-", "L-6")], "smooths the battery power into U3", lean=(25, 0)),
        P("C18", "1000 \u00b5F", "e10", [("+", "9A"), ("-", "11A")], "smooths the radar's 5 V", lean=(-140, 0)),
        P("Q2", "FQP27P06", "to220", [("G", "27J"), ("D", "28J"), ("S", "29J")], "switches the radar board on and off", face="left"),
    ]
    wires = [
        W("W1", "B1", "B2", "GND", "joins the two ground rails"),
        W("W2", "2A", "L-2", "GND", "ground for C16"),
        W("W3", "3A", "L-3", "GND", "ground for U3"),
        W("W4", "4A", "L+4", "FILT2", "filtered battery to U3"),
        W("W5", "5E", "5F", "5VA", "quiet 5 V to the right half"),
        W("W6", "5J", "R+5", "5VA", "quiet 5 V to the right + rail"),
        W("W7", "7J", "R-7", "GND", "ground for C17"),
        W("W8", "9J", "R+9", "5VA", "5 V for R24"),
        W("W9", "11E", "11F", "GND", "radar ground, first half"),
        W("W10", "11J", "R-11", "GND", "radar ground, second half"),
        W("W11", "13E", "13F", "N2", "stage 1 to stage 2"),
        W("W12", "15J", "R+15", "5VA", "5 V for U1"),
        W("W13", "18A", "L-18", "GND", "ground for U1"),
        W("W14", "20J", "R+20", "5VA", "5 V for the reference"),
        W("W15", "21A", "L-21", "GND", "ground for C4"),
        W("W16", "21J", "R-21", "GND", "output ground"),
        W("W17", "25J", "R-25", "GND", "ground for Q4"),
        W("W18", "17D", "18G", "VREF", "reference to U1 pin 5", side="back", tag_at=(1398, 1999)),
    ]
    leads = [
        L("Signal", "19I", "SIG", "main board, 9I", "Main board", lane=50),
        L("Signal GND", "R-22", "GND", "main board, 8I", "Main board"),
        L("Radar on", "23J", "RADON", "main board, 17A", "Main board"),
        L("Radar GND", "R-24", "GND", "main board, L\u221219", "Main board"),
        L("Radar +", "29I", "VSW", "main board, L+18", "Main board", "bottom", via=((1479, 3500),)),
        L("Copper", "3E", "GND", "the copper plate", "Copper plate", via=((2050, 499),)),
    ]
    nets = {
        "GND": "U3.GND C15.- C16.2 C17.2 C18.- RADAR.GND U1.4 C21.2 C4.- R3.2 C19.- C20.2 R27.2 Q4.E R16.2",
        "RADON": "R15.1 R16.1", "BASE4": "R15.2 Q4.B", "GATE2": "Q4.C R14.1 Q2.G", "VSW": "Q2.S R14.2",
        "RADAR+": "Q2.D FB1.1", "FILT1": "FB1.2 R21.1", "FILT2": "R21.2 C15.+ C16.1 U3.IN",
        "5VA": "U3.OUT C17.1 R22.1 R23.1 R24.1 U1.8 C19.+ C20.1 R2.1",
        "VRAD": "R22.2 R23.2 R24.2 C18.+ RADAR.VCC",
        "IF": "RADAR.IF C3.1", "N1": "C3.2 R4.1", "INV1": "R4.2 U1.2 R7.1 C6.1",
        "OUT1": "U1.1 R7.2 C6.2 C8.1", "N2": "C8.2 R6.1", "INV2": "R6.2 U1.6 R8.1 C7.1",
        "OUT2": "U1.7 R8.2 C7.2 R26.1", "VREF": "U1.3 U1.5 R5.1 C21.1",
        "BIAS": "R5.2 R2.2 R3.1 C4.+", "SIG": "R26.2 R27.1",
    }
    return half_size("radar"), parts, wires, leads, nets

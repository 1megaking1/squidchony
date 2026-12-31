"""
The chrono's two solderable breadboards: every hole, every part, every wire.

Both are ElectroCookie's half-size board (30 rows, four power rails). Hole positions come from
the published drawing of that board. Holes are written row first: 21A is row 21, column A, so
hole 1D can't be mistaken for diode D1. Rails are L+ L- R+ R- with the row they are next to,
e.g. R-28. Sizes are in mils (0.001 inch) unless they say mm.

Everything tall lies on its side, so that the two boards fit in a case about as thick as an X-Radar.
The power transistors reach past the left edge of their board, into the space there. The radar plugs
in above its board, where the middle of the case is: only wires and flat parts fit underneath.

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
        self.low = []     # (first y, last y, mm): how high parts may be there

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
CANS = {"e5": 5.5 * MM / 2}   # standing up: radius, with the sleeve
LYING = {  # the same cans on their side: width, length, distance between the legs
    "f5": (5.5 * MM, 12.5 * MM, 2 * MM), "f8": (8.5 * MM, 12.5 * MM, 3.5 * MM), "f10": (10.5 * MM, 17 * MM, 5 * MM),
}
BEND = 85                # how far from a lying can its legs go down
UPRIGHT = {"hair": 35, "up35": 40, "up41": 54}  # a resistor or diode on one end, over its first hole: radius
BOXES = {  # length along the legs, width
    "k15": (150, 100),     # Vishay K-series ceramic, 2.5 mm legs
    "c315": (150, 100),    # KEMET C315 ceramic
    "fg24": (217, 138),    # TDK 1 uF, 5 mm legs
    "mks2": (283, 98),     # WIMA 22 nF film, 5 mm legs
}
TO92 = ((-50, -95), (15, -95), (63, -86), (103, -44), (110, 0), (103, 44), (63, 86), (15, 95), (-50, 95))
TO220 = (180, 650, 414)  # lying on its printed face: length of the legs, length and width of the body
RADAR = (984, 49)         # the module is square; its pins are this far from one edge
RADAR_CAN = (795, 75)     # so is the metal can on its back, this far from the opposite edge
RADAR_ROOM = (10.8, 5.4)  # mm between the breadboard and the module, and between the breadboard and that can
HIGH = {  # how far things stand off the board, in mm
    "res": 2, "do35": 2.2, "do41": 3, "bead": 3.7, "hair": 7, "up35": 7.5, "up41": 9, "k15": 5.5, "c315": 6, "fg24": 7, "mks2": 7,
    "to92": 8, "to220": 5.5, "soic8": 6, "ontop": 9, "pico": 6.5, "e5": 12.5, "f5": 5.8, "f8": 8.8, "f10": 10.8, "radar": 12,
}
SOCKET = 4                # what a socket adds to that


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
        way = {"left": (-1, 0), "right": (1, 0), "up": (0, -1), "down": (0, 1)}.get(self.face)
        if k in FLAT or k in BOXES:
            (x1, y1), (x2, y2) = pts
            ang = math.atan2(y2 - y1, x2 - x1)
            cx, cy = cx + self.slide * math.cos(ang), cy + self.slide * math.sin(ang)
            return rect(cx, cy, *(FLAT.get(k) or BOXES[k]), ang)
        if k in CANS:
            return circle(cx, cy, CANS[k])
        if k == "to92":
            q = 1 if self.face == "left" else -1  # which way the flat side looks
            return [(pts[1][0] + self.lean[0] + q * x, pts[1][1] + self.lean[1] + y) for x, y in TO92]
        if k in LYING:
            wide, long, _ = LYING[k]
            cx, cy = cx + way[0] * (BEND + long / 2), cy + way[1] * (BEND + long / 2)
            return rect(cx, cy, *((long, wide) if way[0] else (wide, long)))
        if k == "to220":
            legs, long, wide = TO220
            return rect(pts[1][0] + way[0] * (legs + long / 2), pts[1][1], long, wide)
        if k == "radar":  # the module itself; its socket and its can are below
            size, rim = RADAR
            return rect(pts[1][0] + way[0] * (size / 2 - rim), pts[1][1], size, size)
        if k == "pico":
            return rect(cx, cy, 827, 2008)
        if k == "soic8":  # the op-amp's adapter board
            return rect(cx, cy, 425, 550)
        if k in UPRIGHT:
            return circle(pts[0][0] + self.lean[0], pts[0][1] + self.lean[1], UPRIGHT[k])
        if k == "ontop":  # lies on another part
            return None
        raise ValueError(k)

    def socket_body(self, b):
        """The radar's 3-pin socket."""
        return rect(*b.pos[self.holes()[1]], 100, 300)

    def can_body(self, b):
        """The metal can on the back of the radar, the lowest part of it."""
        (size, gap_), x = RADAR_CAN, box(self.body(b))
        return rect(x[0] + gap_ + size / 2 if self.face == "left" else x[2] - gap_ - size / 2, (x[1] + x[3]) / 2, size, size)

    def legs(self, b):
        """[(from, to)] for the bare legs that show beside the body."""
        pts, k, shape = [b.pos[h] for h in self.holes()], self.kind, self.body(b)
        way = {"left": (-1, 0), "right": (1, 0), "up": (0, -1), "down": (0, 1)}.get(self.face)
        if k == "to220":
            return [(q, (q[0] + way[0] * TO220[0], q[1])) for q in pts]
        if k in LYING:
            cx, cy = sum(p[0] for p in pts) / 2, sum(p[1] for p in pts) / 2
            half, out = LYING[k][2] / 2, []
            for x, y in pts:
                if way[0]:
                    out.append(((x, y), (cx + way[0] * BEND, cy + self.lean[1] + math.copysign(half, y - cy))))
                else:
                    out.append(((x, y), (cx + self.lean[0] + math.copysign(half, x - cx), cy + way[1] * BEND)))
            return out
        if len(pts) != 2 or not shape:
            return []
        c, out = (sum(v[0] for v in shape) / len(shape), sum(v[1] for v in shape) / len(shape)), []
        for q in pts:
            d = math.dist(q, c)
            on = lambda i: (q[0] + (c[0] - q[0]) * i / d, q[1] + (c[1] - q[1]) * i / d)  # noqa: B023,E731
            n = next((i for i in range(int(d)) if inside(on(i), shape)), 0)
            if n > 4:
                out.append((q, on(n)))
        return out

    def high(self):
        return HIGH[self.kind] + SOCKET * (self.socket and self.kind != "radar")


class Wire:
    def __init__(self, ref, a, b, net, what, side="top", via=(), tag_at=None):
        self.ref, self.a, self.b, self.net, self.what = ref, a, b, net, what
        self.side, self.via, self.tag_at = side, via, tag_at  # tag_at: where to print the number of one on the back

    def path(self, b):
        return [b.pos[self.a], *self.via, b.pos[self.b]]


class Lead:
    """A wire that leaves the board, straight to the edge unless it says otherwise."""

    def __init__(self, ref, hole, net, to, group, side=None, lane=0, via=(), instead=None, dye=None):
        self.ref, self.hole, self.net, self.to, self.group = ref, hole, net, to, group
        self.side, self.lane, self.via = side, lane, via  # lane: how far below its own row it runs
        self.instead = instead  # (hole, net) for buttons whose lights are wired the other way round
        self.dye = dye          # the color of the wire itself, if it comes with one

    def holes(self):
        return [self.hole, self.instead[0]] if self.instead else [self.hole]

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


PLUG = ("green", "green", "blue", "green", "red", "black")  # a button's six wires, in the order they sit in its plug


def button_leads(name, net, switch, colors, pins, shared):
    """Wires 1 and 2 are the switch, 3 to 5 the blue, green and red lights, and 6 is shared by the lights."""
    ends = [(f"{name} switch", switch[0], net), (f"{name} switch GND", switch[1], "GND"),
            *((f"{name} {dye}", hole, f"GP{pin}") for dye, hole, pin in zip(PLUG[2:5], colors, pins)),
            (f"{name} shared", shared[0], "5V")]
    return [Lead(ref, hole, net, f"{name} button, wire {i} ({PLUG[i - 1]})", f"{name} button", dye=PLUG[i - 1],
                 instead=(shared[1], "GND") if i == 6 else None) for i, (ref, hole, net) in enumerate(ends, 1)]


def main_board():
    P, W, L = Part, Wire, Lead
    parts = [
        P("R12", "10k", "hair", [("1", "20B"), ("2", "21B")], "GP15 to Q3's base: holds the power on", lean=(-7, 0)),
        P("R11", "100k", "res", [("1", "27C"), ("2", "29C")], "turns Q1 off when nothing holds it on"),
        P("R13", "100k", "res", [("1", "21E"), ("2", "23D")], "keeps Q3 off until the Pico says so"),
        P("R19", "470k", "res", [("1", "28E"), ("2", "30F")], "battery reading, top half"),
        P("R20", "100k", "res", [("1", "30J"), ("2", "R-30")], "battery reading, bottom half", lean=(0, -20), slide=42),
        P("D1", "1N4148", "do35", [("A", "27E"), ("K", "28F")], "lets the MODE button switch Q1 on"),
        P("D2", "1N4148", "up35", [("A", "29H"), ("K", "28H")], "lets GP28 read the MODE button"),
        P("D3", "1N5817", "up41", [("A", "30D"), ("K", "29D")], "protects against a battery put in backwards"),
        P("D4", "1N5817", "do41", [("A", "R+2"), ("K", "2I")], "stops USB feeding back into the battery"),
        P("Q3", "2N3904", "to92", [("E", "25B"), ("B", "26B"), ("C", "27B")], "holds Q1 on", face="left", lean=(20, 0)),
        P("C13", "100 nF", "k15", [("1", "10I"), ("2", "13I")], "smooths the battery reading", lean=(22, 0)),
        P("C14", "1 nF", "k15", [("1", "9J"), ("2", "8J")], "last filter before the Pico's analog input"),
        P("C12", "100 \u00b5F", "f5", [("+", "24E"), ("-", "23E")], "steadies the 5 V, right at U2", face="right"),
        P("C11", "470 \u00b5F", "f8", [("+", "L+18"), ("-", "L-18")], "steadies the battery power", face="up", lean=(20, 0)),
        P("PICO", "Pico 2 WH", "pico", pico_pins(), "the controller",
          inside=("3", "8", "13", "18", "23", "28", "33", "38")),
        P("Q1", "FQP27P06", "to220", [("G", "27A"), ("D", "28A"), ("S", "29A")], "main power switch", face="left"),
        P("U2", "MIC2940A-5.0", "to220", [("IN", "22A"), ("GND", "23A"), ("OUT", "24A")], "makes 5 V for the Pico and the button lights", face="left"),
    ]
    wires = [
        W("W1", "B1", "B2", "GND", "joins the two ground rails"),
        W("W2", "8A", "L-8", "GND", "Pico ground to the left rail"),
        W("W3", "13J", "R-13", "GND", "Pico ground to the right rail"),
        W("W4", "21D", "26D", "BASE3", "power hold, down to Q3", via=[(729, 2349), (729, 2749)]),
        W("W5", "23C", "25C", "GND", "ground for U2"),
        W("W6", "25E", "R-26", "GND", "U2 and Q3 to the right rail", via=[(960, 2800), (1000, 2849), (1880, 2849)]),
        W("W7", "28B", "22B", "VSW", "switched battery to U2", via=[(521, 2949), (521, 2449)]),
        W("W8", "22C", "L+20", "VSW", "switched battery to the left + rail", via=[(629, 2349), (529, 2349), (529, 2249), (150, 2249)]),
        W("W9", "24D", "R+25", "5V", "5 V to the right + rail", via=[(829, 2649), (920, 2649), (985, 2749), (1804, 2749)]),
        W("W10", "7J", "29J", "GP28", "MODE button, down to D2", via=[(1670, 949), (1670, 3049)]),
        W("W11", "10J", "30I", "VBAT", "battery reading to GP26", via=[(1745, 1249), (1745, 3050), (1660, 3149), (1529, 3149)]),
    ]
    leads = [
        L("BATTERY +", "30B", "BAT+", "BMS board, P+", "Battery", "bottom", via=((579, 3500),)),
        L("BATTERY \u2212", "R-29", "GND", "BMS board, P\u2212", "Battery"),
        *button_leads("READ", "GP22", ("12J", "R-11"), ("14J", "15J", "16J"), (21, 20, 19), ("R+10", "R-10")),
        *button_leads("MODE", "MODE", ("28J", "R-27"), ("17J", "19J", "20J"), (18, 17, 16), ("R+18", "R-18")),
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
        L("Radar on", "12A", "GP9", "radar board, 6A", "Radar board"),
        L("Radar +", "L+19", "VSW", "radar board, 5B", "Radar board"),
        L("Radar GND", "L-19", "GND", "radar board, L\u221215", "Radar board", lane=50),
        L("Signal", "9I", "SIG", "radar board, 16J", "Radar board", lane=50),
        L("Signal GND", "8I", "GND", "radar board, R\u221215", "Radar board", lane=-50),
    ]
    nets = {
        "GND": "Q3.E R13.2 R20.2 U2.GND C11.- C12.- C13.2 C14.2 "
               "PICO.3 PICO.8 PICO.13 PICO.18 PICO.23 PICO.28 PICO.33 PICO.38",
        "BAT+": "D3.A", "VIN": "D3.K Q1.S R11.2", "GATE1": "Q1.G R11.1 Q3.C D1.A",
        "GP15": f"{GP(15)} R12.1", "BASE3": "R12.2 Q3.B R13.1", "MODE": "D1.K D2.K", "GP28": f"{GP(28)} D2.A",
        "VSW": "Q1.D C11.+ U2.IN R19.1", "GP9": GP(9),
        "5V": "U2.OUT C12.+ D4.A", "VSYS": "D4.K PICO.39", "3V3": "PICO.36",
        "VBAT": f"R19.2 R20.1 C13.1 {GP(26)}", "SIG": f"{GP(27)} C14.1",
        **{f"GP{n}": GP(n) for n in (*range(8), *range(16, 23))},
    }
    b = half_size("main")
    b.low = [(0, 1420, 6.5), (0, b.h, 10)]  # the screen lies over the first 12 rows
    return b, parts, wires, leads, nets


# ------------------------------------------------------------------------------ radar board
#
# The radar module plugs into a socket at 27G 28G 29G and covers columns A to G of rows 23-30, which puts it in the
# middle of the case (the board itself sits a little to the right of the middle, because of Q2, Q1 and U2).
# Its metal can faces the board and its gold squares face out, toward the shot. Only wires run under it.
# Rows 1-16 hold the board's own power switch and regulator, rows 16-26 the amplifier; C3, C4 and R2 are beside the radar.


def radar_board():
    P, W, L = Part, Wire, Lead
    parts = [
        P("R22", "10 \u03a9", "res", [("1", "9H"), ("2", "14H")], "smooths the radar's 5 V, with C18"),
        P("R23", "10 \u03a9", "res", [("1", "9G"), ("2", "14G")], "side by side with R22"),
        P("R24", "10 \u03a9", "res", [("1", "9I"), ("2", "14I")], "side by side with R22 and R23"),
        P("R4", "4.7k", "res", [("1", "23B"), ("2", "20B")], "with R7, sets how much stage 1 amplifies"),
        P("R6", "4.7k", "res", [("1", "17H"), ("2", "21H")], "with R8, sets how much stage 2 amplifies"),
        P("R5", "4.7k", "res", [("1", "22H"), ("2", "25H")], "takes the 2.5 V reference to U1"),
        P("R2", "10k", "res", [("1", "R+30"), ("2", "30J")], "makes the 2.5 V reference, top half", lean=(0, -20)),
        P("R3", "10k", "res", [("1", "25I"), ("2", "23I")], "makes the 2.5 V reference, bottom half"),
        P("R26", "10k", "res", [("1", "20I"), ("2", "16I")], "scales the signal for the Pico, top half"),
        P("R27", "15k", "res", [("1", "16G"), ("2", "18G")], "scales the signal for the Pico, bottom half", lean=(8, 0)),
        P("R16", "100k", "hair", [("1", "6C"), ("2", "7D")], "keeps the radar off while the Pico starts", lean=(-7, 0)),
        P("R15", "10k", "res", [("1", "6D"), ("2", "2D")], "GP9 to Q4's base: radar on"),
        P("R14", "100k", "res", [("1", "3C"), ("2", "5C")], "turns Q2 off when Q4 lets go"),
        P("R21", "10 \u03a9", "res", [("1", "3I"), ("2", "7I")], "smooths the battery power, with C15"),
        P("FB1", "ferrite", "bead", [("1", "4E"), ("2", "3F")], "keeps the Pico's noise out of the radar"),
        P("U3", "MCP1702-5.0", "to92", [("GND", "7C"), ("IN", "8C"), ("OUT", "9C")], "makes quiet 5 V for the radar and U1", face="left"),
        P("Q4", "2N3904", "to92", [("E", "1E"), ("B", "2E"), ("C", "3E")], "switches Q2 on", face="left"),
        P("U1", "OPA2365", "soic8", [("1", "19E"), ("2", "20E"), ("3", "21E"), ("4", "22E"),
                                     ("5", "22F"), ("6", "21F"), ("7", "20F"), ("8", "19F")],
          "amplifies the radar's tiny signal, twice"),
        P("C20", "100 nF", "ontop", [("1", "^19F"), ("2", "^22E")], "steadies U1's power"),
        P("R7", "220k", "hair", [("1", "20D"), ("2", "19D")], "sets how much stage 1 amplifies", socket=True, lean=(-7, 0)),
        P("R8", "220k", "hair", [("1", "21G"), ("2", "20G")], "sets how much stage 2 amplifies", socket=True, lean=(7, 0)),
        P("C6", "27 pF", "c315", [("1", "20C"), ("2", "19C")], "cuts noise above the signal, stage 1", socket=True),
        P("C7", "27 pF", "c315", [("1", "21J"), ("2", "20J")], "cuts noise above the signal, stage 2", socket=True),
        P("C3", "22 nF", "mks2", [("1", "28I"), ("2", "26I")], "blocks slow things like hands, stage 1", socket=True),
        P("C8", "22 nF", "mks2", [("1", "19A"), ("2", "17A")], "blocks slow things like hands, stage 2", socket=True),
        P("RADAR", "CDM324", "radar", [("VCC", "27G"), ("IF", "28G"), ("GND", "29G")], "the radar plugs into it", face="left"),
        P("C21", "100 nF", "k15", [("1", "21C"), ("2", "22C")], "steadies the 2.5 V reference"),
        P("C16", "1 \u00b5F", "fg24", [("1", "7F"), ("2", "7E")], "steadies the power into U3"),
        P("C17", "1 \u00b5F", "fg24", [("1", "R+8"), ("2", "R-6")], "steadies the 5 V out of U3"),
        P("C4", "10 \u00b5F", "e5", [("+", "30I"), ("-", "29I")], "steadies the 2.5 V reference", lean=(-25, 10)),
        P("C19", "10 \u00b5F", "e5", [("+", "R+21"), ("-", "R-21")], "steadies U1's power"),
        P("C15", "470 \u00b5F", "f8", [("+", "L+9"), ("-", "L-9")], "smooths the battery power into U3", face="down", lean=(20, 0)),
        P("C18", "1000 \u00b5F", "f10", [("+", "14F"), ("-", "12F")], "smooths the radar's 5 V", face="left"),
        P("Q2", "FQP27P06", "to220", [("G", "3A"), ("D", "4A"), ("S", "5A")], "switches the radar board on and off", face="left"),
    ]
    wires = [
        W("W1", "B1", "B2", "GND", "joins the two ground rails"),
        W("W2", "1A", "L-1", "GND", "ground for Q4", via=[(330, 304)]),
        W("W3", "7A", "L-7", "GND", "ground for U3 and C16"),
        W("W4", "7G", "8E", "FILT2", "filtered battery to U3", via=[(1229, 949), (1129, 1049), (929, 1049)]),
        W("W5", "8A", "L+8", "FILT2", "filtered battery to C15"),
        W("W6", "9E", "9F", "5VA", "quiet 5 V to the right half"),
        W("W7", "9J", "R+9", "5VA", "quiet 5 V to the right + rail"),
        W("W8", "12J", "R-12", "GND", "ground for C18"),
        W("W9", "14J", "27J", "VRAD", "5 V for the radar, down to its socket", via=[(1692, 1649), (1692, 2849)]),
        W("W10", "26F", "23C", "N1", "radar signal, from C3 to R4", via=[(1029, 2799), (679, 2566)]),
        W("W11", "17E", "17F", "N2", "stage 1 to stage 2"),
        W("W12", "18J", "R-18", "GND", "output ground"),
        W("W13", "19J", "R+19", "5VA", "5 V for U1"),
        W("W14", "22D", "23G", "GND", "ground for U1, to the right half", via=[(779, 2552), (1279, 2552)]),
        W("W15", "23J", "R-23", "GND", "ground for U1 and R3, to the rail"),
        W("W16", "25F", "30F", "BIAS", "2.5 V reference, down to R2 and C4", via=[(1110, 2768), (1110, 3130)]),
        W("W17", "29J", "R-29", "GND", "ground for the radar and C4"),
        W("W18", "21D", "22G", "VREF", "reference to U1 pin 5", side="back", tag_at=(1398, 2400)),
    ]
    leads = [
        L("Signal", "16J", "SIG", "main board, 9I", "Main board"),
        L("Signal GND", "R-15", "GND", "main board, 8I", "Main board"),
        L("Radar on", "6A", "RADON", "main board, 12A", "Main board", lane=50),
        L("Radar GND", "L-15", "GND", "main board, L\u221219", "Main board"),
        L("Radar +", "5B", "VSW", "main board, L+19", "Main board", via=((529, 649), (529, 349), (0, 349))),
        L("Copper", "7B", "GND", "the copper plate", "Copper plate", lane=50),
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
    b = half_size("radar")
    b.low = [(0, b.h, 12.5)]  # the window is about 15 mm above the board
    return b, parts, wires, leads, nets

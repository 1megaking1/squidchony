"""The lists that go with a map: a picture of every part next to its number, and the same as markdown."""
import math
import re

from . import boards as bd
from . import checks
from . import drawing
from . import shapes as sh

GROUPS = (  # in the order to fit them; the heading says whether it matters which way round they go
    ("Resistors", "either way round", ("res", "hair")),
    ("Ferrite bead", "either way round", ("bead",)),
    ("Diodes", "the band must be at the marked end", ("do35", "do41", "up35", "up41")),
    ("Small transistors and chips", "the flat side, or the dot, matters", ("to92", "soic8")),
    ("Small capacitors", "either way round", ("k15", "c315", "fg24", "mks2", "ontop")),
    ("Big capacitors", "+ and \u2212 matter", ("e5", "f5", "f8", "f10")),
    ("Power parts", "lay them flat, metal side up, with tape over the metal", ("to220",)),
    ("Radar socket", "the radar itself plugs in after the meter checks", ("radar",)),
    ("Last", "after the meter checks", ("pico",)),
)
CODE = {"27 pF": "270 (or 27)", "1 nF": "102", "22 nF": ".022 or 22n", "100 nF": "104", "1 \u00b5F": "105"}
VOLTS = {"10 \u00b5F": "50 V", "100 \u00b5F": "25 V", "470 \u00b5F": "16 V", "1000 \u00b5F": "16 V"}
CHIPS = {
    "2N3904": ("2N3904 transistor", "printed 2N3904"),
    "MCP1702-5.0": ("MCP1702 regulator, 5 V", "printed 1702; looks like a 2N3904, so read it"),
    "FQP27P06": ("FQP27P06 MOSFET", "printed FQP27P06"),
    "MIC2940A-5.0": ("MIC2940A regulator, 5 V", "printed MIC2940A-5.0"),
}


LAID = {"up": "toward the top", "down": "toward the bottom", "left": "toward the left", "right": "toward the right"}
ENDS = {"B1": "bottom edge, left", "B2": "bottom edge, right"}  # not 1B and 2B


def nice(hole):
    return ENDS.get(hole) or hole.lstrip("^").replace("-", sh.MINUS)


def about(p):
    """What it is, and how to recognise it."""
    if p.kind in ("res", "hair"):
        return p.value.replace("k", " k\u03a9") + " resistor", "bands: " + sh.BANDS[p.value]
    if p.kind in ("k15", "c315", "fg24", "ontop"):
        return f"{p.value} capacitor", f"printed {CODE[p.value]}"
    if p.kind == "mks2":
        return f"{p.value} film capacitor", f"red box, printed {CODE[p.value]}"
    if p.kind in bd.CANS or p.kind in bd.LYING:
        return f"{p.value} capacitor, {VOLTS[p.value]}", "round can with its value printed on it"
    if p.value in CHIPS:
        return CHIPS[p.value]
    return {
        "do35": ("1N4148 diode", "small glass tube with a black band"),
        "up35": ("1N4148 diode", "small glass tube with a black band"),
        "do41": ("1N5817 diode", "black tube with a pale band"),
        "up41": ("1N5817 diode", "black tube with a pale band"),
        "bead": ("Ferrite bead", "gray bead on a wire"),
        "soic8": ("OPA2365 amplifier", "chip soldered to its blue adapter first"),
        "pico": ("Raspberry Pi Pico 2 WH", "USB socket at the top edge"),
        "radar": ("3-pin socket for the radar", "check your radar's printing against V S G"),
    }[p.kind]


def where(p, sleeve=()):
    """Which hole each leg goes in, and which way round, as short lines."""
    at = {n: nice(h) for n, h in p.pins}
    if p.kind == "ontop":
        return ["on top of U1,", "from its pin 8 to its pin 4"]
    if p.kind == "soic8":
        return [f"pins 1\u20134: {at['1']}\u2013{at['4']}", f"pins 5\u20138: {at['5']}\u2013{at['8']}", "dot at the top left"]
    if p.kind == "pico":
        return ["left pins: 1C\u201320C", "right pins: 1H\u201320H"]
    if p.kind == "radar":
        return [f"V = VCC, in {at['VCC']}", f"S = IF, the signal, in {at['IF']}", f"G = GND, in {at['GND']}", "gold squares face out"]
    if p.kind == "hair":
        return [f"{at['1']} and {at['2']}", f"stands up over {at['1']}"] + ["use a socket: you may swap it"] * p.socket
    if p.kind in bd.UPRIGHT:
        return [f"band end in {at['K']}", f"other end in {at['A']}", f"stands up over {at['A']}, band on top"]
    if "K" in at:
        out = [f"band end in {at['K']}", f"other end in {at['A']}"]
    elif "+" in at:
        out = [f"+ in {at['+']} (long leg)", f"{sh.MINUS} in {at['-']} (stripe side)"] + ["stands up"] * (p.kind not in bd.LYING)
        if p.kind in bd.LYING:
            out.append(f"lies on its side, {LAID[p.face]}")
    elif p.face:
        a, b, c = (f"{n} in {h}" for n, h in at.items())
        out = [*([f"{a}, {b}, {c}"] if len(a + b + c) <= 24 else [f"{a}, {b},", c]),
               "lies flat, past the left edge" if p.kind == "to220" else f"flat side to the {p.face}"]
    else:
        out = [f"{at['1']} and {at['2']}"]
    return out + [f"insulate the leg in {nice(h)}" for h in sorted(sleeve)] + ["use a socket: you may swap it"] * p.socket


def number(p):
    return {"PICO": "PICO", "RADAR": "V S G"}.get(p.ref, p.ref)


def grouped(parts):
    order = lambda p: (p.ref.rstrip("0123456789"), int("0" + "".join(c for c in p.ref if c.isdigit())))  # noqa: E731
    for title, hint, kinds in GROUPS:
        found = sorted((p for p in parts if p.kind in kinds), key=order)
        if found:
            yield title, hint, found


# ------------------------------------------------------------------------------ the picture

W, PAD_X, X_SHAPE, X_REF, X_WHAT, X_WHERE = 1320, 40, 165, 300, 430, 930


class Alone:
    """A part by itself, turned the way it sits on the board, with its legs shortened."""

    def __init__(self, p, b):
        holes, pts = p.holes(), [b.pos[h] for h in p.holes()]
        cx, cy = sum(x for x, _ in pts) / len(pts), sum(y for _, y in pts) / len(pts)
        self.part = p
        self.pos = {h: (x - cx, y - cy) for h, (x, y) in zip(holes, pts)}
        if p.kind in bd.FLAT:
            (x1, y1), (x2, y2) = pts
            u = 0 if p.kind in ("res", "bead") else math.atan2(y2 - y1, x2 - x1)
            half = bd.FLAT[p.kind][0] / 2 + 55
            self.pos = {h: (q * half * math.cos(u), q * half * math.sin(u)) for h, q in zip(holes, (-1, 1))}
            self.part = bd.Part(p.ref, p.value, p.kind, p.pins, p.what)
        shape = self.part.body(self) or [(-60, -130), (60, 130)]
        x0, y0, x1, y1 = bd.box(list(shape) + list(self.pos.values()))
        self.mid, self.high = ((x0 + x1) / 2, (y0 + y1) / 2), y1 - y0


def small_pico(g, x, y):
    g.rect(x - 38, y - 84, 76, 176, "#0f7a4a", 6, f'stroke="{sh.EDGE}" stroke-width="2"')
    g.rect(x - 16, y - 94, 32, 26, "#c9ccd6", 4, f'stroke="{sh.EDGE}" stroke-width="2"')
    for i in range(10):
        for q in (-1, 1):
            g.disc(x + q * 31, y - 70 + i * 16.5, 3.4, "#e3c97a")
    g.text(x, y + 4, "PICO", 20, "#fff", weight=800)


def picture(b, parts, wires, sleeve, title):
    g = sh.Svg(W, 0, f"{title}: every part and jumper wire by number")
    y = 64
    g.text(PAD_X, y, f"{title}: parts", 44, sh.INK, "start", 800)
    for t in ("Each part is turned the way it sits on the map. Shapes are right; colors may differ on yours.",):
        y += 48
        g.text(PAD_X, y, t, 23, "#4a4f68", "start", 500)
    y += 44
    for head, hint, found in grouped(parts):
        g.rect(0, y, W, 50, sh.INK)
        g.text(PAD_X, y + 26, head, 26, "#fff", "start", 800)
        if hint:
            g.text(PAD_X + 24 + len(head) * 13.6, y + 26, hint, 22, "#ffe14d", "start", 600)
        g.text(W - PAD_X, y + 26, title, 20, "#aab0c6", "end", 600)
        y += 50
        for i, p in enumerate(found):
            s = {"res": 0.8, "hair": 0.8, "to92": 0.62, "soic8": 0.44, "e5": 0.6, "f5": 0.4, "f8": 0.34, "f10": 0.28,
                 "to220": 0.27, "radar": 0.2, "up35": 0.8, "up41": 0.7}.get(p.kind, 0.58)
            alone = Alone(p, b)
            if p.kind == "ontop":
                alone = Alone(bd.Part(p.ref, p.value, "k15", [("1", "1A"), ("2", "2A")], p.what), type("", (), {"pos": {"1A": (-50, 0), "2A": (50, 0)}}))
            lines = where(p, sleeve.get(p.ref, ()))
            tall = max(98, 34 + 30 * len(lines), alone.high * s + (44 if p.kind == "to92" else 24) if p.kind != "pico" else 206)
            if i % 2:
                g.rect(0, y, W, tall, "#f2f4fa")
            mid = y + tall / 2
            if p.kind == "pico":
                small_pico(g, X_SHAPE, mid + 2)
            else:
                v = sh.View(g, X_SHAPE - alone.mid[0] * s, mid - alone.mid[1] * s, s)
                sh.part(v, alone.part, alone, (), painted=p.kind == "res")
            g.text(X_REF, mid, number(p), 38 if len(number(p)) < 4 else 30, sh.INK, "start", 800)
            what, spot = about(p)
            for j, (t, size, c, w) in enumerate(((what, 25, sh.INK, 700), (p.what, 21, "#4a4f68", 500), (spot, 20, "#7a5a00", 600))):
                g.text(X_WHAT, mid - 29 + 29 * j, t, size, c, "start", w)
            for j, t in enumerate(lines):
                g.text(X_WHERE, mid - 15 * (len(lines) - 1) + 30 * j, t, 23 if j == 0 or re.match(r"[A-Z+\u2212].* in ", t) else 21, sh.INK, "start", 700 if j == 0 else 600)
            y += tall
    g.rect(0, y, W, 50, sh.INK)
    g.text(PAD_X, y + 26, "Jumper wires", 26, "#fff", "start", 800)
    g.text(PAD_X + 200, y + 26, "both ends on this board", 22, "#ffe14d", "start", 600)
    g.text(W - PAD_X, y + 26, title, 20, "#aab0c6", "end", 600)
    y += 50
    for i, w in enumerate(wires):
        if i % 2:
            g.rect(0, y, W, 46, "#f2f4fa")
        g.rect(PAD_X, y + 14, 200, 18, drawing.color(w.net), 9, f'stroke="{sh.INK}" stroke-width="1.5"' + (' stroke-dasharray="9 6"' if w.side == "back" else ""))
        g.text(X_REF, y + 23, w.ref, 28, sh.INK, "start", 800)
        g.text(X_WHAT, y + 23, "bottom edge pair" if w.a in ENDS else f"{nice(w.a)} to {nice(w.b)}", 24, sh.INK, "start", 700)
        g.text(X_WHAT + 230, y + 23, w.what + (" (on the BACK)" if w.side == "back" else ""), 22, "#4a4f68", "start", 500)
        y += 46
    g.h = int(y + 24)
    g.out.insert(0, f'<rect width="{W}" height="{g.h}" fill="#fff"/>')
    return g.done()


# ------------------------------------------------------------------------------ the markdown

NAMES = {  # plain names for the nets, for the "what each strip carries" lists
    "GND": "ground", "BAT+": "battery +", "VIN": "battery, after D3", "GATE1": "Q1's gate", "GP15": "GP15, power hold",
    "BASE3": "Q3's base", "MODE": "MODE button", "GP28": "GP28, reads MODE", "VSW": "switched battery", "GATE2": "Q2's gate",
    "GP9": "GP9, radar on", "RADON": "radar on", "BASE4": "Q4's base", "RADAR+": "switched radar supply",
    "GP16": "GP16, MODE red", "GP17": "GP17, MODE green", "GP18": "GP18, MODE blue",
    "GP19": "GP19, READ red", "GP20": "GP20, READ green", "GP21": "GP21, READ blue", "5V": "5 V", "VSYS": "Pico supply (VSYS)", "3V3": "3.3 V", "VBAT": "battery reading",
    "SIG": "signal to the Pico", "GP22": "GP22, READ button",
    "GP0": "GP0, screen MISO", "GP1": "GP1, screen TCS", "GP2": "GP2, screen SCK", "GP3": "GP3, screen MOSI",
    "GP4": "GP4, screen DC", "GP5": "GP5, screen RST", "GP6": "GP6, screen Lite", "GP7": "GP7, screen SDCS",
    "FILT1": "after FB1", "FILT2": "U3's input", "5VA": "quiet 5 V", "VRAD": "radar supply", "IF": "radar signal",
    "N1": "C3 to R4", "INV1": "stage 1 input", "OUT1": "stage 1 output", "N2": "C8 to R6", "INV2": "stage 2 input",
    "OUT2": "stage 2 output", "VREF": "2.5 V reference", "BIAS": "2.5 V divider",
}


def table(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head), *("| " + " | ".join(x) + " |" for x in rows)])


def markdown(b, parts, wires, leads, nets, sleeve):
    rows = []
    for title, hint, found in grouped(parts):
        rows.append((f"**{title}**", f"*{hint}*" if hint else "", "", ""))
        for p in found:
            what, spot = about(p)
            rows.append((f"**{number(p)}**", f"{what}<br>{spot}", p.what, "<br>".join(where(p, sleeve.get(p.ref, ())))))
    out = ["<details><summary>The same lists as text</summary>", "", table(("Number", "What it is", "Job", "Holes"), rows), "",
           table(("Wire", "From", "To", "Job"),
                 [(w.ref, nice(w.a), nice(w.b), w.what + (" (**on the back**)" if w.side == "back" else "")) for w in wires]),
           "", "</details>", "", "### Wires that leave the board", ""]
    rows = []
    for x in dict.fromkeys(ld.group for ld in leads):
        rows += [(ld.ref, " or ".join(map(nice, ld.holes())), ld.to,
                  NAMES[ld.net] + (f" or {NAMES[ld.instead[1]]} ([which?](#the-black-wire))" if ld.instead else ""))
                 for ld in leads if ld.group == x]
    out += [table(("Wire", "Hole", "Goes to", "Carries"), rows), ""]
    # what each strip carries, straight from the copper
    group = checks.connect(b, parts, wires)
    holes = {f"{p.ref}.{n}": h.lstrip("^") for p in parts for n, h in p.pins}
    net_of = {group(holes[pin]): net for net, pins in nets.items() for pin in pins.split()}
    used = [h for p in parts for h in p.holes()] + [h for w in wires for h in (w.a, w.b)] + [h for ld in leads for h in ld.holes()]
    busy = {b.node[h] for h in used}

    def carries(node, hole):
        return NAMES[net_of[group(hole)]] if node in busy and group(hole) in net_of else "\u2013"

    rows = [(str(i), carries(f"{i}L", f"{i}A"), carries(f"{i}R", f"{i}F")) for i in range(1, 31)]
    rails = ", ".join(f"{nice(x)} {carries(x, x + '1')}" for x in ("L+", "L-", "R+", "R-"))
    out += ["<details><summary>What every strip carries (handy with a multimeter)</summary>", "",
            f"Rails: {rails}.", "", table(("Row", "A\u2013E", "F\u2013J"), rows), "", "</details>"]
    return "\n".join(out)

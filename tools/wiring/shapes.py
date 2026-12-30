"""Draws each part at its real size and shape, seen from above, with the marks that show which way round it goes."""
import math

from . import boards as bd

MINUS = "\u2212"
INK, EDGE, METAL = "#15172b", "#0b0c10", "#d9dce6"
LOOK = {  # body color, text color
    "res": ("#8fd3ea", "#0b3040"), "do35": ("#ff9d5c", "#4a1c00"), "do41": ("#33364a", "#fff"), "bead": ("#767b8f", "#fff"),
    "k15": ("#f0b43a", "#3d2600"), "c315": ("#f0b43a", "#3d2600"), "fg24": ("#f0b43a", "#3d2600"), "mks2": ("#d8443c", "#fff"),
}
CAN, BLACK, YELLOW = "#3a4aa8", "#4b4f66", "#ffe14d"
BAND = {"black": "#15172b", "brown": "#7a4a21", "red": "#e02b2b", "orange": "#ff8a1f", "yellow": "#ffd91a", "green": "#1f9d4d",
        "violet": "#8b45c9", "gold": "#c9a227"}
BANDS = {  # what a 1% resistor of this value is painted with
    "10 \u03a9": "brown black black gold brown", "4.7k": "yellow violet black brown brown", "10k": "brown black black red brown",
    "15k": "brown green black red brown", "100k": "brown black black orange brown", "220k": "red red black orange brown",
    "470k": "yellow violet black orange brown",
}


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;")


class Svg:
    def __init__(self, w, h, about):
        self.w, self.h, self.about, self.out = w, h, about, []

    def add(self, t):
        self.out.append(t)

    def text(self, x, y, t, size=15, fill="#fff", anchor="middle", weight=600, rot=0, halo=None):
        tr = f' transform="rotate({rot} {x:.1f} {y:.1f})"' if rot else ""
        ha = f' stroke="{halo}" stroke-width="{size * 0.26:.1f}" paint-order="stroke" stroke-linejoin="round"' if halo else ""
        self.add(f'<text x="{x:.1f}" y="{y + size * 0.35:.1f}" font-size="{size:g}" fill="{fill}" text-anchor="{anchor}" '
                 f'font-weight="{weight}"{ha}{tr}>{esc(t)}</text>')

    def poly(self, pts, extra):
        self.add(f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" {extra}/>')

    def rect(self, x, y, w, h, fill, r=0, extra=""):
        self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r:g}" fill="{fill}"{" " + extra if extra else ""}/>')

    def disc(self, x, y, r, fill, extra=""):
        self.add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{fill}"{" " + extra if extra else ""}/>')

    def line(self, pts, color, width, extra=""):
        d = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
        self.add(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width:g}" stroke-linejoin="round"{" " + extra if extra else ""}/>')

    def done(self):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" role="img" '
                f'font-family="-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif">\n<title>{esc(self.about)}</title>\n'
                + "\n".join(self.out) + "\n</svg>\n")


class View:
    """Where a board (or a single part) sits in a picture: s is pixels per mil."""

    def __init__(self, g, x, y, s):
        self.g, self.x, self.y, self.s, self.k = g, x, y, s, s / 0.8  # k scales text and lines

    def at(self, p):
        return self.x + p[0] * self.s, self.y + p[1] * self.s

    def pts(self, poly):
        return [self.at(p) for p in poly]


def names(v, x, y, ref, value, ink, size=24, small=16, halo=None, gap=1.0):
    """The part's number with its value underneath, always upright."""
    k = v.k
    v.g.text(x, y - 0.42 * size * k * gap, ref, size * k, ink, weight=800, halo=halo)
    v.g.text(x, y + 0.62 * size * k * gap, value, small * k, ink, weight=700, halo=halo)


def pin(v, xy, t, r=15, fill="#fff"):
    size = {1: 19, 2: 15}.get(len(t), 13.5) * r / 15
    r += 2 if len(t) > 2 else 0
    v.g.disc(*xy, r * v.k, fill, f'stroke="{INK}" stroke-width="{2 * v.k:.1f}"')
    v.g.text(*xy, t, size * v.k, INK, weight=800)


def dots(v, pts, r=8.5):
    for x, y in pts:
        v.g.disc(x, y, r * v.k, METAL, f'stroke="{EDGE}" stroke-width="{1.8 * v.k:.1f}"')


def flat(v, p, b, sleeve, painted):
    g, k = v.g, v.k
    pts, body = [v.at(b.pos[h]) for h in p.holes()], v.pts(p.body(b))
    (x1, y1), (x2, y2) = pts
    cx, cy = sum(q[0] for q in body) / 4, sum(q[1] for q in body) / 4
    u = math.atan2(y2 - y1, x2 - x1)
    ln, wd = (n * v.s for n in bd.FLAT[p.kind])
    g.line(pts, EDGE, 11 * k)
    g.line(pts, METAL, 7 * k)
    for end in sleeve:
        a = v.at(b.pos[end])
        d = math.dist(a, (cx, cy))
        a = (a[0] + (cx - a[0]) * 15 * k / d, a[1] + (cy - a[1]) * 15 * k / d)
        g.line([a, (cx, cy)], EDGE, 18 * k)
        g.line([a, (cx, cy)], YELLOW, 13.5 * k)
    fill, ink = LOOK[p.kind]
    g.add(f'<g transform="translate({cx:.1f} {cy:.1f}) rotate({math.degrees(u):.1f})">')
    line = f'stroke="{EDGE}" stroke-width="{2.4 * k:.1f}"'
    if p.kind == "res":  # two fat ends and a waist
        cap = 26 * k
        g.rect(-ln / 2 + 6 * k, -wd * 0.42, ln - 12 * k, wd * 0.84, fill, 4 * k, line)
        for x in (-ln / 2, ln / 2 - cap):
            g.rect(x, -wd / 2, cap, wd, fill, 10 * k, line)
        g.rect(-ln / 2 + 10 * k, -wd * 0.42 + 1.3 * k, ln - 20 * k, wd * 0.84 - 2.6 * k, fill)
        if painted:
            for x, c in zip((-0.36, -0.17, 0, 0.17, 0.36), BANDS[p.value].split()):
                h = wd * (0.96 if abs(x) > 0.3 else 0.8)
                g.rect(x * ln - 4.5 * k, -h / 2, 9 * k, h, BAND[c])
    else:
        g.rect(-ln / 2, -wd / 2, ln, wd, fill, {"do35": 20, "do41": 9, "bead": 22}[p.kind] * k, line)
        if p.kind != "bead":  # the band is at the cathode, the second hole
            w = {"do35": 13, "do41": 17}[p.kind] * k
            g.rect(ln / 2 - w - 15 * k, -wd / 2 + 1.2 * k, w, wd - 2.4 * k, INK if p.kind == "do35" else "#f2f4fa")
    g.add("</g>")
    dots(v, pts)
    if not painted:
        off = 0 if p.kind in ("res", "bead") else -15 * k  # clear of the band
        small = {"res": 17, "do35": 14, "do41": 17, "bead": 17}[p.kind]
        names(v, cx + off * math.cos(u), cy + off * math.sin(u), p.ref, p.value, ink, {"res": 21, "do41": 28}.get(p.kind, 24), small)


def can(v, p, b):
    g, k = v.g, v.k
    body = v.pts(p.body(b))
    cx, cy, r = sum(q[0] for q in body) / len(body), sum(q[1] for q in body) / len(body), bd.CANS[p.kind] * v.s
    hole = dict(zip([n for n, _ in p.pins], [v.at(b.pos[h]) for h in p.holes()]))
    (px, py), (nx, ny) = hole["+"], hole["-"]
    u = math.atan2(ny - py, nx - px)
    g.disc(cx, cy, r, CAN, f'stroke="{EDGE}" stroke-width="{2.4 * k:.1f}"')
    w = 0.60  # the pale stripe is on the minus side
    a, z = [(cx + r * math.cos(u + s * w), cy + r * math.sin(u + s * w)) for s in (-1, 1)]
    g.add(f'<path d="M{a[0]:.1f} {a[1]:.1f}A{r:.1f} {r:.1f} 0 0 1 {z[0]:.1f} {z[1]:.1f}Z" fill="#e8eaf2" stroke="{EDGE}" stroke-width="{1.5 * k:.1f}"/>')
    g.text(cx + r * 0.915 * math.cos(u), cy + r * 0.915 * math.sin(u), MINUS, r * 0.19 + 8 * k, INK, weight=800)
    pin(v, (px, py), "+", 13)
    pin(v, (nx, ny), MINUS, 13)
    if p.kind == "e5" and abs(math.sin(u)) < 0.9:  # small one: the number above the legs, the value below
        g.text(cx, cy - 37 * k, p.ref, 24 * k, "#fff", weight=800)
        g.text(cx, cy + 36 * k, p.value, 17 * k, "#fff", weight=700)
    else:  # beside or between the legs, whichever leaves more room
        side = abs(math.sin(u)) > 0.9
        x = cx - (28 * k if side and px > cx else 0)
        y = 0 if side else 62 * k
        g.text(x, cy - (y or 16 * k), p.ref, 32 * k, "#fff", weight=800)
        g.text(x, cy + (y or 18 * k), p.value, 21 * k, "#fff", weight=700)


def boxed(v, p, b):
    fill, ink = LOOK[p.kind]
    body = v.pts(p.body(b))
    pts = [v.at(b.pos[h]) for h in p.holes()]
    cx, cy = sum(q[0] for q in body) / 4, sum(q[1] for q in body) / 4
    u = math.degrees(math.atan2(pts[1][1] - pts[0][1], pts[1][0] - pts[0][0]))
    ln, wd = (n * v.s for n in bd.BOXES[p.kind])
    v.g.line(pts, EDGE, 10 * v.k)
    v.g.line(pts, METAL, 6 * v.k)
    v.g.add(f'<g transform="translate({cx:.1f} {cy:.1f}) rotate({u:.1f})">')
    v.g.rect(-ln / 2, -wd / 2, ln, wd, fill, (4 if p.kind == "mks2" else 26) * v.k, f'stroke="{EDGE}" stroke-width="{2.4 * v.k:.1f}"')
    v.g.add("</g>")
    dots(v, pts, 7)
    names(v, cx, cy, p.ref, p.value, ink, 24, 15 if p.kind in ("k15", "c315") else 18)


def to92(v, p, b):
    g, k = v.g, v.k
    pts = [v.at(b.pos[h]) for h in p.holes()]
    (cx, cy), q, s = pts[1], 1 if p.face == "left" else -1, v.s
    x0, h, r = cx - q * 50 * s, 95 * s, 95 * s
    g.add(f'<path d="M{x0:.1f} {cy - h:.1f}V{cy + h:.1f}H{cx + q * 15 * s:.1f}A{r:.1f} {r:.1f} 0 0 {0 if q > 0 else 1} {cx + q * 15 * s:.1f} {cy - h:.1f}Z" '
          f'fill="{BLACK}" stroke="#fff" stroke-width="{2.8 * k:.1f}" stroke-linejoin="round"/>')
    for (n, _), xy in zip(p.pins, pts):
        pin(v, xy, n)
    names(v, cx + q * 50 * k, cy, p.ref, p.value.split("-")[0], "#fff", 28, 13)


def to220(v, p, b):
    g, k, s = v.g, v.k, v.s
    pts = [v.at(b.pos[h]) for h in p.holes()]
    (cx, cy), q = pts[1], 1 if p.face == "left" else -1
    front, back, width, tab = (n * s for n in bd.TO220)
    x0, y0 = min(cx - q * front, cx + q * back), cy - width / 2
    line = f'stroke="#fff" stroke-width="{2.8 * k:.1f}"'
    g.rect(x0, y0, front + back, width, BLACK, 4 * k, line)
    tx = cx + q * back - (tab if q > 0 else 0)
    g.rect(tx, y0, tab, width, METAL, 0, line)
    g.text(tx + tab / 2, cy, "metal back", 17 * k, INK, weight=700, rot=-90)
    g.text(cx - q * (front - 13 * k), cy, "printed face", 15 * k, "#c8ccd8", weight=600, rot=-90)
    for (n, _), xy in zip(p.pins, pts):
        if len(n) == 1:
            pin(v, xy, n)
        else:  # the leg, with its name beside it
            g.disc(*xy, 11 * k, "#fff", f'stroke="{INK}" stroke-width="{2 * k:.1f}"')
            g.text(xy[0] + q * 36 * k, xy[1], n, 18 * k, "#fff", weight=800)
    mid = cx + q * (back - front - tab) / 2
    g.text(mid, y0 + 34 * k, p.ref, 38 * k, YELLOW, weight=800)
    for i, t in enumerate({"MIC2940A-5.0": ("MIC2940A", "5 V")}.get(p.value, (p.value,))):
        g.text(mid, y0 + width - 46 * k + 22 * i * k, t, 19 * k, "#fff", weight=700)


def pico(v, p, b):
    g, k = v.g, v.k
    body, pts = v.pts(p.body(b)), [v.at(b.pos[h]) for h in p.holes()]
    x0, y0, x1, y1 = bd.box(body)
    mx = (x0 + x1) / 2
    g.rect(x0, y0, x1 - x0, y1 - y0, "#0f7a4a", 12, f'stroke="{EDGE}" stroke-width="2.4"')
    g.rect(mx - 60, y0 - 40, 120, 84, "#c9ccd6", 8, f'stroke="{EDGE}" stroke-width="2.4"')
    g.text(mx, y0 + 4, "USB", 26, INK, weight=800)
    g.rect(mx - 95, y1 - 76, 190, 64, "#0a5c37", 5)
    g.text(mx, y1 - 44, "Wi-Fi antenna", 21, "#bff5d8")
    for i, (t, size) in enumerate((("PICO", 46), ("Raspberry Pi", 28), ("Pico 2 W", 28))):
        g.text(mx, (y0 + y1) / 2 - 120 + i * 44, t, size, "#fff", weight=800)
    for (n, _), (x, y) in zip(p.pins, pts):
        left, t = int(n) <= 20, bd.PICO[int(n)]
        g.disc(x, y, 14, "#e3c97a")
        g.disc(x, y, 8, METAL)
        g.text(x + (24 if left else -24), y, t, 20, "#b9d8c8" if t in ("GND", "AGND") else "#fff", "start" if left else "end", 700)


def adapter(v, p, b):
    """The op-amp's adapter board. Its chip and pins are drawn later, over the wire on the back."""
    x0, y0, x1, y1 = bd.box(v.pts(p.body(b)))
    v.g.rect(x0, y0, x1 - x0, y1 - y0, "#1d4fa8", 9 * v.k, f'stroke="#fff" stroke-width="{2.8 * v.k:.1f}"')


def chip(v, p, b):
    g, k = v.g, v.k
    x0, y0, x1, y1 = bd.box(v.pts(p.body(b)))
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    g.rect(cx - 62 * k, cy - 125 * k, 124 * k, 120 * k, "#23252f", 5 * k)
    g.disc(cx - 48 * k, cy - 111 * k, 6 * k, "#fff")
    names(v, cx, cy - 66 * k, p.ref, p.value, YELLOW, 36, 21)
    for (n, _), h in zip(p.pins, p.holes()):
        pin(v, v.at(b.pos[h]), n)


def soic8(v, p, b):
    adapter(v, p, b)
    chip(v, p, b)


def ontop(v, p, b):
    """C20 lies on U1's adapter, one leg to pin 8 and one to pin 4."""
    g, k = v.g, v.k
    (xa, ya), (xb, yb) = [v.at(b.pos[h]) for h in p.holes()]
    cx, cy = (xa + xb) / 2, (ya + yb) / 2 + 58 * k
    for path in ([(xa - 11 * k, ya + 11 * k), (cx + 86 * k, ya + 34 * k), (cx + 86 * k, cy - 14 * k), (cx + 40 * k, cy)],
                 [(xb + 14 * k, yb - 7 * k), (cx - 40 * k, cy)]):
        g.line(path, EDGE, 10 * k)
        g.line(path, METAL, 6 * k)
    ln, wd = 150 * v.s, 92 * v.s
    g.rect(cx - ln / 2, cy - wd / 2, ln, wd, LOOK["k15"][0], 24 * k, f'stroke="{EDGE}" stroke-width="{2.4 * k:.1f}"')
    names(v, cx, cy, p.ref, p.value, LOOK["k15"][1], 24, 16)


def hair(v, p, b):
    g, k = v.g, v.k
    a, z = [v.at(b.pos[h]) for h in p.holes()]
    c = v.at((b.pos[p.holes()[0]][0] + p.lean[0], b.pos[p.holes()[0]][1] + p.lean[1]))
    g.line([c, z], EDGE, 11 * k)
    g.line([c, z], METAL, 7 * k)
    dots(v, [z])
    g.disc(*c, 35 * v.s, LOOK["res"][0], f'stroke="{EDGE}" stroke-width="{2.4 * k:.1f}"')
    names(v, *c, p.ref, p.value, LOOK["res"][1], 20, 14)


def radar(v, p, b):
    pts, k = [v.at(b.pos[h]) for h in p.holes()], v.k
    x, y0, y1 = pts[0][0], pts[0][1] - 32 * k, pts[-1][1] + 32 * k
    v.g.rect(x - 22 * k, y0, 44 * k, y1 - y0, "#15161b", 9 * k, f'stroke="#5cf2a0" stroke-width="{3.5 * k:.1f}"')
    for (n, _), xy in zip(p.pins, pts):
        pin(v, xy, {"VCC": "V", "IF": "S", "GND": "G"}[n], 14, "#5cf2a0")


KIND = {"to92": to92, "to220": to220, "pico": pico, "soic8": soic8, "ontop": ontop, "hair": hair, "radar": radar}


def part(v, p, b, sleeve=(), painted=False):
    if p.kind in bd.FLAT:
        flat(v, p, b, sleeve, painted)
    elif p.kind in bd.CANS:
        can(v, p, b)
    elif p.kind in bd.BOXES:
        boxed(v, p, b)
    else:
        KIND[p.kind](v, p, b)

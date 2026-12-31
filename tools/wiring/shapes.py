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
        if size < 9:  # too small to read, in a picture that is scaled down
            return
        tr = f' transform="rotate({rot} {x:.1f} {y:.1f})"' if rot else ""
        ha = f' stroke="{halo}" stroke-width="{size * 0.26:.1f}" paint-order="stroke" stroke-linejoin="round"' if halo else ""
        self.add(f'<text x="{x:.1f}" y="{y + size * 0.35:.1f}" font-size="{size:g}" fill="{fill}" text-anchor="{anchor}" '
                 f'font-weight="{weight}"{ha}{tr}>{esc(t)}</text>')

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
    for end in sorted(sleeve):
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
        tilt = (math.degrees(u) + 90) % 180 - 90
        lean = tilt if 25 < abs(tilt) < 85 else 0  # on a steep one the words only fit along the body
        g.add(f'<g transform="translate({cx + off * math.cos(u):.1f} {cy + off * math.sin(u):.1f}) rotate({lean:.1f})">')
        names(v, 0, 0, p.ref, p.value, ink, {"res": 21, "do41": 28}.get(p.kind, 24), small)
        g.add("</g>")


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
    if abs(math.sin(u)) < 0.9:  # the number above the legs, the value below
        g.text(cx, cy - 37 * k, p.ref, 24 * k, "#fff", weight=800)
        g.text(cx, cy + 36 * k, p.value, 17 * k, "#fff", weight=700)
    else:  # one on each side of the legs
        g.text(cx - 45 * k, cy, p.ref, 25 * k, "#fff", weight=800)
        g.text(cx + 47 * k, cy, p.value, 16 * k, "#fff", weight=700)


def legs(v, p, b, wide=10):
    for a, z in p.legs(b):
        v.g.line([v.at(a), v.at(z)], EDGE, wide * v.k)
        v.g.line([v.at(a), v.at(z)], METAL, (wide - 4) * v.k)


def lying(v, p, b):
    """A can on its side: legs at one end, the pale stripe along the minus side."""
    g, k = v.g, v.k
    x0, y0, x1, y1 = bd.box(v.pts(p.body(b)))
    hole = dict(zip([n for n, _ in p.pins], [v.at(b.pos[h]) for h in p.holes()]))
    line = f'stroke="{EDGE}" stroke-width="{2.4 * k:.1f}"'
    legs(v, p, b)
    g.rect(x0, y0, x1 - x0, y1 - y0, CAN, 16 * k, line)
    across = p.face in ("left", "right")  # lies along the rows
    wide = 0.2 * min(x1 - x0, y1 - y0)
    after = hole["-"][across] > hole["+"][across]  # which side the stripe is on
    if across:
        sx, sy, sw, sh = x0 + 9 * k, y1 - wide - 5 * k if after else y0 + 5 * k, x1 - x0 - 18 * k, wide
    else:
        sx, sy, sw, sh = x1 - wide - 5 * k if after else x0 + 5 * k, y0 + 9 * k, wide, y1 - y0 - 18 * k
    g.rect(sx, sy, sw, sh, "#e8eaf2", 5 * k)
    for f in (0.2, 0.5, 0.8):
        g.text(sx + sw * (f if across else 0.5), sy + sh * (0.5 if across else f), MINUS, 26 * k, INK, weight=800)
    # the groove near the legs
    q = {"up": (x0, y1 - 34 * k, x1, y1 - 34 * k), "down": (x0, y0 + 34 * k, x1, y0 + 34 * k),
         "left": (x1 - 34 * k, y0, x1 - 34 * k, y1), "right": (x0 + 34 * k, y0, x0 + 34 * k, y1)}[p.face]
    g.line([q[:2], q[2:]], EDGE, 2.4 * k)
    cx = (x0 + x1) / 2 - (0 if across else (wide / 2 if after else -wide / 2))
    cy = (y0 + y1) / 2 - ((wide / 2 if after else -wide / 2) if across else 0)
    big = 30 if p.kind == "f5" else 38
    for dy, text, size, c in ((-44, p.ref, big, "#fff"), (-6, p.value, big * 0.68, "#fff"), (24, "lies on", 17, "#b9c6ff"), (45, "its side", 17, "#b9c6ff")):
        g.text(cx, cy + dy * k, text, size * k, c, weight=800 if dy < 0 else 600)
    pin(v, hole["+"], "+", 13)
    pin(v, hole["-"], MINUS, 13)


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
    (cx, cy), q, s = v.at((b.pos[p.holes()[1]][0] + p.lean[0], b.pos[p.holes()[1]][1] + p.lean[1])), 1 if p.face == "left" else -1, v.s
    x0, h, r = cx - q * 50 * s, 95 * s, 95 * s
    g.add(f'<path d="M{x0:.1f} {cy - h:.1f}V{cy + h:.1f}H{cx + q * 15 * s:.1f}A{r:.1f} {r:.1f} 0 0 {0 if q > 0 else 1} {cx + q * 15 * s:.1f} {cy - h:.1f}Z" '
          f'fill="{BLACK}" stroke="#fff" stroke-width="{2.8 * k:.1f}" stroke-linejoin="round"/>')
    for (n, _), xy in zip(p.pins, pts):
        pin(v, xy, n)
    names(v, cx + q * 50 * k, cy, p.ref, p.value.split("-")[0], "#fff", 28, 13)


def to220(v, p, b):
    """Lying on its printed face, so the metal side is up."""
    g, k = v.g, v.k
    pts = [v.at(b.pos[h]) for h in p.holes()]
    x0, y0, x1, y1 = bd.box(v.pts(p.body(b)))
    q = -1 if p.face == "left" else 1  # which way it lies
    legs(v, p, b, 26)
    line = f'stroke="{EDGE}" stroke-width="{2.4 * k:.1f}"'
    black = 0.57 * (x1 - x0)           # the plastic part, next to the legs
    bx = x1 - black if q < 0 else x0
    g.rect(bx, y0, black, y1 - y0, BLACK, 5 * k, line)
    ins, reach = 26 * k, x1 - x0 - 34 * k  # the metal shows through the plastic
    g.rect(x0 if q < 0 else x1 - reach, y0 + ins, reach, y1 - y0 - 2 * ins, METAL, 3 * k)
    tab = x1 - x0 - black
    g.rect(x0 if q < 0 else x1 - tab, y0, tab, y1 - y0, METAL, 5 * k, line)
    hx = (x0 + tab * 0.44) if q < 0 else (x1 - tab * 0.44)
    g.disc(hx, (y0 + y1) / 2, 71 * v.s, "#fff", line)
    mx = bx + black / 2 - q * -8 * k
    names_ = {"MIC2940A-5.0": ("MIC2940A", "5 V")}.get(p.value, (p.value,))
    g.text(mx, (y0 + y1) / 2 - 62 * k, p.ref, 46 * k, INK, weight=800)
    for i, w in enumerate(names_):
        g.text(mx, (y0 + y1) / 2 - 18 * k + 26 * i * k, w, 23 * k, INK, weight=700)
    for i, w in enumerate(("metal side", "up")):
        g.text(mx, (y0 + y1) / 2 + (50 + 24 * i) * k, w, 20 * k, "#4a4f68", weight=600)
    for (n, _), xy in zip(p.pins, pts):
        if len(n) == 1:
            pin(v, xy, n)
        else:  # the leg, with its name on it
            g.disc(*xy, 11 * k, "#fff", f'stroke="{INK}" stroke-width="{2 * k:.1f}"')
            g.text(xy[0] + q * 62 * k, xy[1], n, 18 * k, INK, weight=800)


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


def upright(v, p, b):
    """A diode standing on one end, over its first hole: the band is at the top."""
    g, k = v.g, v.k
    c, z = [v.at(b.pos[h]) for h in p.holes()]
    c = (c[0] + p.lean[0] * v.s, c[1] + p.lean[1] * v.s)
    r, glass = bd.UPRIGHT[p.kind] * v.s, p.kind == "up35"
    fill, ink = LOOK["do35" if glass else "do41"]
    g.line([c, z], EDGE, (11 if glass else 14) * k)
    g.line([c, z], METAL, (7 if glass else 10) * k)
    dots(v, [z])
    g.disc(*c, r, INK if glass else "#f2f4fa", f'stroke="{EDGE}" stroke-width="{2.4 * k:.1f}"')
    g.disc(*c, r - 5 * k, fill)
    names(v, *c, p.ref, p.value.replace("1N", ""), ink, 20 if glass else 27, 13 if glass else 17)


def radar(v, p, b):
    """The module from its front: two strips of four gold squares. Its metal can is underneath."""
    g, k, s = v.g, v.k, v.s
    x0, y0, x1, y1 = bd.box(v.pts(p.body(b)))
    pts = [v.at(b.pos[h]) for h in p.holes()]
    g.rect(x0, y0, x1 - x0, y1 - y0, "#12864f", 8 * k, f'stroke="#fff" stroke-width="{3 * k:.1f}"')
    size, mid = 122 * s, (y0 + y1) / 2
    for q in (-1, 1):
        cy = mid + q * 262 * s
        g.rect(x0 + 45 * s, cy - 120 * s, 800 * s, 240 * s, "#eef0ea", 4 * k)
        for i in range(4):
            g.rect(x0 + (92 + 196 * i) * s, cy + q * 24 * s - size / 2, size, size, "#e0a93a", 2 * k, f'stroke="#8a6412" stroke-width="{2 * k:.1f}"')
    cx = x0 + 440 * s
    g.text(cx, mid - 36 * k, "RADAR", 44 * k, "#fff", weight=800)
    g.text(cx, mid + 6 * k, "gold squares face out,", 23 * k, "#d6ffe9", weight=600)
    g.text(cx, mid + 34 * k, "metal can faces the board", 23 * k, "#d6ffe9", weight=600)
    for (n, _), xy in zip(p.pins, pts):
        pin(v, xy, {"VCC": "V", "IF": "S", "GND": "G"}[n], 14)


def radar_place(v, p, b):
    """On the map: the socket, and a see-through square where the radar goes, so that everything under it stays visible.
    Returns the space its label takes, in mils."""
    g, k = v.g, v.k
    x0, y0, x1, y1 = bd.box(v.pts(p.body(b)))
    g.rect(x0, y0, x1 - x0, y1 - y0, "#2ce59a", 8 * k, f'fill-opacity="0.13" stroke="#5cf2a0" stroke-width="{4 * k:.1f}" stroke-dasharray="{15 * k:.0f} {9 * k:.0f}"')
    a0, b0, a1, b1 = bd.box(v.pts(p.socket_body(b)))
    g.rect(a0, b0, a1 - a0, b1 - b0, BLACK, 5 * k, f'stroke="#fff" stroke-width="{2.8 * k:.1f}"')
    for (n, _), h in zip(p.pins, p.holes()):
        pin(v, v.at(b.pos[h]), {"VCC": "V", "IF": "S", "GND": "G"}[n], 14)
    left, _, _, bottom = bd.box(p.body(b))
    box = bd.rect(left + 317, bottom - 245, 570, 370)  # over holes that nothing uses
    q0, r0, q1, r1 = bd.box(v.pts(box))
    g.rect(q0, r0, q1 - q0, r1 - r0, "#0f5f3a", 14 * k, f'stroke="#5cf2a0" stroke-width="{2.4 * k:.1f}"')
    cx, cy = (q0 + q1) / 2, (r0 + r1) / 2
    g.text(cx, cy - 92 * k, "RADAR", 44 * k, "#fff", weight=800)
    for dy, t in ((-44, "plugs in here, last of all,"), (-14, "above the wires"), (34, "gold squares face out,"), (64, "metal can faces the board"),):
        g.text(cx, cy + dy * k, t, 25 * k, "#fff" if dy < 0 else "#bff5d8", weight=700 if dy < 0 else 600)
    return box


KIND = {"to92": to92, "to220": to220, "pico": pico, "soic8": soic8, "ontop": ontop, "hair": hair, "up35": upright, "up41": upright,
        "radar": radar, "f5": lying, "f8": lying, "f10": lying}


def part(v, p, b, sleeve=(), painted=False):
    if p.kind in bd.FLAT:
        flat(v, p, b, sleeve, painted)
    elif p.kind in bd.CANS:
        can(v, p, b)
    elif p.kind in bd.BOXES:
        boxed(v, p, b)
    else:
        KIND[p.kind](v, p, b)

"""Draws how everything fits in the case, to scale: from the side, standing on a barrel, then from the front and the back."""
import math

from . import boards as bd
from . import drawing
from . import shapes as sh

MM = 25.4 / 1000           # mm per mil
COPPER, MINT, WALL = "#d9822b", "#7bdcb5", "#2b2f45"
TALL, WIDE, SKIN = 150, 68, 2   # the case, in mm
BOARDS = TALL - SKIN - 1 - 3500 * MM  # from the top of the case to the top of the boards
CHANNEL = 12.7             # from the side of the case to the boards' left edge: puts the radar in the middle
FOOT, BARREL, AHEAD = 3, 25.4, 25  # rubber foot, barrel, how far behind the muzzle it stands
DEPTH = {  # how far each layer is from the front, in mm
    "radar": 3.6, "socket": 7.1, "radar board": 15.6, "copper": 19.2, "main board": 22.2, "screen": 30.6, "back": 36.2,
}
DEEP = 37.4
READY, PHONE = "#2ce56a", "#2f8bff"  # what the buttons light up in: ready to shoot, phone connected
RADAR_ROW, RADAR_X = 28, 836    # the middle of the antenna on the radar board: row, mils from the left edge
WINDOW = 29, 27                 # the thin part of the wall in front of it: wide, tall
LINE = f'stroke="{sh.EDGE}" stroke-width="2"'


def from_side(g, main, radar, x0, y0, s):
    """Seen from the side where the radar and the power parts reach past the boards."""
    X = lambda d: x0 - d * s      # noqa: E731  depth from the front
    Y = lambda mm: y0 + mm * s    # noqa: E731  height from the top of the case

    def box(d0, d1, y1, y2, fill, r=3, extra=LINE):
        g.rect(X(d1), Y(y1), (d1 - d0) * s, (y2 - y1) * s, fill, r, extra)

    low = BOARDS + 3500 * MM
    here = {"radar board": lambda y: BOARDS + y * MM, "main board": lambda y: low - y * MM}  # the main board is turned
    # barrel, foot, case
    top = TALL + FOOT
    g.rect(X(66), Y(top), (66 + AHEAD) * s, BARREL * s, "#8d93a8", 4, LINE)
    g.rect(X(66) + 1, Y(top + (BARREL - 17.6) / 2), (66 + AHEAD) * s - 2, 17.6 * s, "#5d6379")
    box(6, 31, TALL, top, "#23252f", 4)
    box(0, DEEP, 0, TALL, "#f7f8fc", 14, f'stroke="{WALL}" stroke-width="{SKIN * s:.0f}"')
    box(SKIN, DEPTH["copper"], BOARDS - 1, low + 0.6, "#fff4e8", 0, "")
    box(DEPTH["copper"] + 1, DEEP - SKIN, BOARDS - 1, low + 0.6, "#eef3ff", 0, "")
    mid = BOARDS + (299 + 100 * (RADAR_ROW - 1)) * MM
    box(-0.2, SKIN + 0.2, mid - WINDOW[1] / 2, mid + WINDOW[1] / 2, "#fff", 0, "")
    box(0, 0.8, mid - WINDOW[1] / 2 - 0.5, mid + WINDOW[1] / 2 + 0.5, MINT, 1)
    # copper: the plate, and the foil on the walls of the front half
    for y in (BOARDS - 1.8, low + 0.2):
        box(6, DEPTH["copper"], y, y + 0.8, COPPER, 1, "")
    box(DEPTH["copper"], DEPTH["copper"] + 1, BOARDS - 1.8, low + 1, COPPER, 1)
    # parts, farthest first
    for (b, parts, *_), name, way in ((radar, "radar board", -1), (main, "main board", 1)):
        face = DEPTH[name] + (1.6 if way > 0 else 0)
        for p in sorted((p for p in parts if p.body(b)), key=lambda p: -bd.box(p.body(b))[2]):
            _, a, _, z = bd.box(p.body(b))
            a, z = sorted((here[name](a), here[name](z)))
            fill = {"to220": sh.BLACK, "to92": sh.BLACK, "pico": "#0f7a4a", "soic8": "#1d4fa8"}.get(p.kind) or sh.LOOK.get(p.kind, (sh.CAN,))[0]
            if p.kind in bd.UPRIGHT:
                fill = sh.LOOK[{"hair": "res", "up35": "do35", "up41": "do41"}[p.kind]][0]
            if p.kind == "radar":
                continue
            d = sorted((face, face + way * p.high()))
            if p.kind == "pico":  # a board standing on its pins, with the Wi-Fi chip's can on it
                for q in range(10):
                    box(face, face + 2.6, a + 4 + q * 5, a + 4.7 + q * 5, "#c9a227", 0, "")
                box(face + 2.5, face + 3.9, a, z, fill, 2)
                box(face + 3.9, face + 6.5, a + 10, a + 24, "#c9ccd6", 2)
                box(face + 3.9, face + 6.5, z - 6, z + 1.3, "#c9ccd6", 2)
                continue
            box(d[0], d[1], a, z, fill, 4)
            if p.kind == "to220":  # the metal side is up, away from the board
                box(*((d[1] - 1.3, d[1]) if way > 0 else (d[0], d[0] + 1.3)), a, z, sh.METAL, 1)
            if p.kind in ("to220", "f8", "f10"):
                g.text((X(d[0]) + X(d[1])) / 2 + way * (4 if p.kind == "to220" else 0), Y((a + z) / 2), p.ref, 23, "#fff", weight=800, rot=-90)
        box(DEPTH[name], DEPTH[name] + 1.6, BOARDS, low, "#15161b", 2)
    # radar on its socket
    box(DEPTH["socket"], DEPTH["radar board"], mid - 4, mid + 4, "#23252f", 2)
    box(DEPTH["radar"] + 1.2, DEPTH["radar"] + 6.6, mid - 10.1, mid + 10.1, "#c9ccd6", 3)
    box(DEPTH["radar"], DEPTH["radar"] + 1.2, mid - 12.5, mid + 12.5, "#0f7a4a", 1)
    for q in (-9.5, -3.2, 3.2, 9.5):
        box(DEPTH["radar"] - 0.5, DEPTH["radar"], mid + q - 1.6, mid + q + 1.6, "#e0a93a", 0, "")
    # screen, spacers, wires, buttons
    box(DEPTH["screen"], DEPTH["screen"] + 3.7, low - 35.5, low, "#2b2e3f", 2)
    box(DEPTH["screen"] + 3.7, DEEP, low - 33, low - 2.4, "#64d2ff", 1)
    for y in (200, 3300):
        box(DEPTH["radar board"] - 1.5, DEPTH["main board"] + 3.1, BOARDS + y * MM - 0.9, BOARDS + y * MM + 0.9, "#f2f4fa", 1)
        for d in (17.2, 20.2):
            box(d, d + 2, BOARDS + y * MM - 2, BOARDS + y * MM + 2, "#dfe3ee", 1)
    hole = lambda b, ref: next(b[0].pos[ld.hole][1] for ld in b[3] if ld.ref == ref)  # noqa: E731
    for ref, c in (("Radar GND", "#8b93a7"), ("Radar on", "#64d2ff"), ("Radar +", "#ff3b30")):
        a, z = here["radar board"](hole(radar, ref)), here["main board"](hole(main, ref))
        path = [(X(DEPTH["radar board"]), Y(a)), (X(DEPTH["radar board"] - 2), Y(a)), (X(DEPTH["main board"] + 3.6), Y(z)), (X(DEPTH["main board"] + 1.6), Y(z))]
        g.line(path, "#fff", 9, 'stroke-linecap="round"')
        g.line(path, c, 5.5, 'stroke-linecap="round"')
    box(4, 25, 4, BOARDS - 5, "#ffe9b8", 6, f'stroke="{sh.EDGE}" stroke-width="2" stroke-dasharray="8 6"')
    g.text(X(9.7), Y(BOARDS / 2), "battery", 25, "#7a5a00", weight=800, rot=-90)
    for y, c in ((16, READY), (40, PHONE)):
        box(DEEP - 22, DEEP, y - 6.5, y + 6.5, "#4b4f66", 3)
        box(DEEP - 0.5, DEEP + 2.2, y - 8.5, y + 8.5, "#c9ccd6", 5)
        box(DEEP + 2, DEEP + 3.4, y - 5.5, y + 5.5, c, 4)
    return X, Y, mid, low


def downrange(g, y):
    """A sketch of the other way to use it: standing a few feet in front of the muzzle. Returns where it ends."""
    g.rect(0, y, g.w, 56, sh.INK)
    g.text(70, y + 29, "Downrange: stand it on its head", 28, "#fff", "start", 800)
    g.text(g.w - 70, y + 29, "a sketch, not to scale", 20, "#aab0c6", "end", 600)
    line, x, top, w, h = y + 112, 960, y + 176, 60, 236  # the shot's height, then the case
    g.rect(70, line - 24, 190, 48, "#8d93a8", 4, LINE)
    g.text(165, line, "barrel", 23, "#fff", weight=700)
    g.line([(270, line), (1250, line)], "#ffb3dc", 5, 'stroke-dasharray="4 14" stroke-linecap="round"')
    g.disc(400, line, 23, "#ff4fb0", LINE)
    g.disc(392, line - 9, 5, "#ffd3ea")
    g.rect(x, top, w, h, "#f7f8fc", 9, f'stroke="{WALL}" stroke-width="8"')
    g.rect(x - 3, top + 20, 6, 56, MINT, 1, LINE)
    g.rect(x + 12, top + 24, 7, 48, "#0f7a4a", 1, LINE)
    for q in (30, 44, 58):
        g.rect(x + 8, top + q, 4, 9, "#e0a93a")
    g.rect(x + w - 6, top + 18, 9, 62, "#64d2ff", 2, LINE)
    for q in (160, 198):
        g.rect(x + w + 3, top + q, 8, 22, "#c9ccd6", 3, LINE)
    for r in (40, 66, 92):
        a, z = [(x - 4 - r * math.cos(math.radians(q)), top + 48 + r * math.sin(math.radians(q))) for q in (-40, 40)]
        g.add(f'<path d="M{a[0]:.1f} {a[1]:.1f}A{r} {r} 0 0 0 {z[0]:.1f} {z[1]:.1f}" fill="none" stroke="#1fae74" stroke-width="6" stroke-linecap="round"/>')
    g.line([(x + 30, line + 8), (x + 30, top + 46)], sh.INK, 3)
    g.text(x + 48, line + 30, "3 to 4 in above the radar", 22, sh.INK, "start", 700)
    g.line([(262, y + 158), (x - 4, y + 158)], sh.INK, 3)
    for q in (262, x - 4):
        g.line([(q, y + 149), (q, y + 167)], sh.INK, 3)
    g.rect(530, y + 142, 170, 32, "#fff")
    g.text(615, y + 159, "3 to 6 ft", 24, sh.INK, weight=800)
    for i, (t, size, c, b) in enumerate((("Radar end up, gold squares toward the muzzle.", 25, sh.INK, 800),
                                         ("The shot passes just over it instead of hitting it.", 22, "#4a4f68", 500),
                                         ("The screen faces away from you, so read the shots on your phone.", 22, "#4a4f68", 500))):
        g.text(70, y + 262 + 36 * i, t, size, c, "start", b)
    return top + h + 52


def picture(main, radar):
    g = sh.Svg(1320, 0, "How everything fits in the case, seen from the side, the front and the back")
    g.text(70, 58, "How it fits together", 50, sh.INK, "start", 800)
    g.text(70, 108, "Drawn to scale. On the barrel it stands upright: radar at the bottom toward the shot, screen toward you.",
           24, "#4a4f68", "start", 500)
    s, x0, y0 = 7, 800, 226
    X, Y, mid, low = from_side(g, main, radar, x0, y0, s)

    def label(d, mm, head, *lines, at=None):
        """A name beside the picture: in front of it (right) or behind it (left)."""
        right = d < 18
        tx, ay = (860, Y(at if at is not None else mm)) if right else (470, Y(at if at is not None else mm))
        way, a = (1, "start") if right else (-1, "end")
        g.line([(X(d), Y(mm)), (tx - way * 26, ay), (tx - way * 10, ay)], "#9aa0b5", 2.5, 'stroke-dasharray="3 6"')
        g.disc(X(d), Y(mm), 5, sh.INK, 'stroke="#fff" stroke-width="2"')
        g.text(tx, ay, head, 27, sh.INK, a, 800)
        for i, t in enumerate(lines):
            g.text(tx, ay + 30 + 27 * i, t, 22, "#4a4f68", a, 500)

    label(DEEP + 3, 16, "READ", "hold it, then shoot")
    label(DEEP + 3, 40, "MODE", "on, off and the menu")
    label(DEPTH["main board"] + 0.8, 82, "Main board", "turned upside down,", "so its USB end is at the bottom", at=76)
    label(DEEP, low - 18, "Screen", "faces you,", "right above the barrel")
    label(9.7, 14, "Battery, BMS, charger", "above the boards,", "beside the buttons")
    label(DEPTH["radar board"] + 0.8, 62, "Radar board", "amplifier, quiet 5 V and Q2", at=61)
    label(DEPTH["copper"] - 1.5, 91, "Grounded copper plate", "foil on thin plastic between the boards,", "and foil on the front half's walls", at=84)
    label(0.4, mid - 14, "Window", "plain plastic, 0.6 mm thin", at=104)
    for r in (95, 135, 175):  # the beam, 80 degrees wide this way
        cx, cy = X(DEPTH["radar"]), Y(mid)
        a, z = [(cx + r * math.cos(math.radians(q)), cy + r * math.sin(math.radians(q))) for q in (-38, 38)]
        g.add(f'<path d="M{a[0]:.1f} {a[1]:.1f}A{r} {r} 0 0 1 {z[0]:.1f} {z[1]:.1f}" fill="none" stroke="#1fae74" stroke-width="6" stroke-linecap="round"/>')
    g.text(985, Y(mid) - 28, "Radar", 27, sh.INK, "start", 800)
    for i, t in enumerate(("gold squares toward the shot,", "metal can toward the board")):
        g.text(985, Y(mid) + 2 + 27 * i, t, 22, "#4a4f68", "start", 500)
    # the shot
    by = Y(TALL + FOOT + BARREL / 2)
    for i, (n, w) in enumerate(((40, 90), (0, 120), (-40, 90))):
        g.line([(1062 - w, by + n), (1062, by + n)], "#ffb3dc", 8, 'stroke-linecap="round"')
    g.disc(1130, by, 8.65 * s, "#ff4fb0", LINE)
    g.disc(1108, by - 24, 12, "#ffd3ea")
    g.text(1130, by + 92, "the shot \u2192", 25, sh.INK, weight=800)
    g.text(X(50), by, "barrel", 26, "#fff", weight=700)

    def size(a, z, t, off=-22, rot=0):
        g.line([a, z], sh.INK, 3)
        for q in (a, z):
            g.line([(q[0] - (0 if rot == 0 else 9), q[1] - (9 if rot == 0 else 0)), (q[0] + (0 if rot == 0 else 9), q[1] + (9 if rot == 0 else 0))], sh.INK, 3)
        mx, my = (a[0] + z[0]) / 2, (a[1] + z[1]) / 2
        g.text(mx + (off if rot else 0), my + (0 if rot else off), t, 24, sh.INK, weight=800, rot=rot)

    size((X(DEEP), Y(-5)), (X(0), Y(-5)), "about 37 mm (1\u00bd in)")
    size((84, Y(0)), (84, Y(TALL)), f"about {TALL} mm (6 in)", rot=-90)
    size((X(0), Y(TALL + FOOT + BARREL + 4)), (X(-AHEAD), Y(TALL + FOOT + BARREL + 4)), "about 1 in", 26)

    # front, back and an X-Radar
    y = Y(TALL + FOOT + BARREL + 4) + 100
    g.rect(0, y - 6, 1320, 56, sh.INK)
    g.text(70, y + 23, "Front, back, and next to an X-Radar", 28, "#fff", "start", 800)
    y += 124
    q = 4.0
    foot = y + TALL * q

    def case(x, w, h, fill):
        g.rect(x, foot - h * q, w * q, h * q, fill, 22, f'stroke="{WALL}" stroke-width="5"')

    # front: see through the wall
    x = 90
    case(x, WIDE, TALL, "#eafbf4")
    v = sh.View(g, x + CHANNEL * q, foot - (TALL - BOARDS) * q, q * MM)
    drawing.small(g, radar, v.x, v.y, v.s)
    rx, ry = v.at((RADAR_X, 299 + 100 * (RADAR_ROW - 1)))
    wide, tall = WINDOW[0] * q, WINDOW[1] * q
    g.rect(rx - wide / 2, ry - tall / 2, wide, tall, "none", 8, 'stroke="#5cf2a0" stroke-width="4" stroke-dasharray="10 7"')
    g.line([(rx + wide / 2, ry + 9 * q), (rx + wide / 2 + 5 * q, foot + 30), (rx + wide / 2 + 7 * q, foot + 30)], "#1fae74", 3)
    g.text(rx + wide / 2 + 8.5 * q, foot + 30, "window", 24, sh.INK, "start", 800)
    top, half, edge = foot - TALL * q, WIDE * q / 2, bd.RADAR[0] / 2 * v.s
    for dy, t in ((95, "battery, BMS,"), (123, "charger, buttons")):
        g.text(x + half, top + dy, t, 22, "#4a4f68", weight=600)
    for side in (0, 1):
        size((x + side * half, top - 18), (x + (side + 1) * half, top - 18), f"{WIDE // 2} mm")

    def center(*spans):
        for a, z in spans:
            g.line([(x + half, a), (x + half, z)], "#ff4fb0", 3, 'stroke-dasharray="9 6"')

    center((top - 26, top + 74), (top + 146, ry - edge - 4))
    ends = [(x + rx - x, "front, seen through")]
    # back
    x2 = 520
    case(x2, WIDE, TALL, WALL)
    sx, sy = x2 + (WIDE - 59.2) / 2 * q, foot - (TALL - low + 35.5) * q
    g.rect(sx, sy, 59.2 * q, 35.5 * q, "#15161b", 6, 'stroke="#565d7c" stroke-width="2"')
    g.rect(sx + 9.2 * q, sy + 2.4 * q, 40.8 * q, 30.6 * q, "#1b0f3a", 4)
    g.text(sx + 29.6 * q, sy + 14.6 * q, "284", 66, "#5cf2a0", weight=800)
    g.text(sx + 29.6 * q, sy + 27 * q, "fps", 26, "#ff6bcb", weight=800)
    for by_, t, c in ((22, "READ", READY), (46, "MODE", PHONE)):
        cx, cy = x2 + 50 * q, foot - (TALL - by_) * q
        g.disc(cx, cy, 9 * q, "#c9ccd6", LINE)
        g.disc(cx, cy, 6.6 * q, "#15161b", f'stroke="{c}" stroke-width="5"')
        g.text(cx - 11 * q, cy, t, 22, "#fff", "end", 800)
    ends.append((x2 + (WIDE * q - (rx - 90)), "back, the side you see"))
    # where the barrel goes, right under it
    for cx, _ in ends:
        g.disc(cx, foot + (FOOT + BARREL / 2) * q, BARREL / 2 * q, "#8d93a8", LINE)
        g.disc(cx, foot + (FOOT + BARREL / 2) * q, 8.8 * q, "#3a3f52")
        g.rect(cx - 9 * q, foot, 18 * q, FOOT * q, "#23252f", 3)
    center((ry + edge + 2, foot + (FOOT + BARREL) * q + 12))
    x3 = 950
    case(x3, 70, 140, "#d5d8e2")
    g.rect(x3 + 20 * q, foot - 122 * q, 30 * q, 24 * q, "#aab0c0", 8, 'stroke="#7c839a" stroke-width="3"')
    g.rect(x3 + 17 * q, foot - 88 * q, 36 * q, 20 * q, "#8f96aa", 5, 'stroke="#7c839a" stroke-width="3"')
    y = foot + (FOOT + BARREL) * q + 34
    for x_, a, c in ((90, "Front, seen through", f"{WIDE} \u00d7 {TALL} \u00d7 37 mm"), (x2, "Back, the side you see", "battery to the left of the buttons"),
                     (x3, "X-Radar", "140 \u00d7 70 \u00d7 36 mm (shop listing)")):
        g.text(x_, y, a, 26, sh.INK, "start", 800)
        g.text(x_, y + 30, c, 21, "#4a4f68", "start", 500)
    y = downrange(g, y + 74)
    for head, *text in (
            ("Everything is on one center line:", "the case, the radar, the screen and the barrel. The rubber foot goes in the middle of the bottom end."),
            ("The boards go back to back", "with a 2 mm spacer on each side of the 1 mm plate, held by four M2 \u00d7 12 nylon screws. Trim every leg,",
             "the Pico's pins too, to under 2 mm, and put tape over both sides of the plate."),
            ("Five wires join the boards", "round the edges of the plate: three on Q2's side, and Signal with its ground on the other."),
            ("The battery sets the height.", "150 mm fits a flat pack up to about 50 \u00d7 34 \u00d7 20 mm. Two 18650s in a holder need about 175 mm (7 in).")):
        g.disc(80, y, 6, COPPER)
        g.text(100, y, head, 23, sh.INK, "start", 800)
        for t in text:
            y += 29
            g.text(100, y, t, 21, "#4a4f68", "start", 500)
        y += 41
    g.h = int(y - 4)
    g.out.insert(0, f'<rect width="{g.w}" height="{g.h}" fill="#fff"/>')
    return g.done()

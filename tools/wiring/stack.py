"""Draws how the two boards stack in the case, from the side and to scale."""
from . import boards as bd
from . import shapes as sh

S, X0, Y0 = 9.0, 70, 190      # pixels per mm; the boards' top left corner
MM = 25.4 / 1000              # mm per mil
COPPER = "#d9822b"
HIGH = {  # how far parts stand off the board, in mm, from their datasheets
    "e5": 11, "e8": 11.5, "e10": 16, "to220": 19.5, "to92": 7, "soic8": 6, "pico": 6.5,
}
LAYERS = (  # name, depth in mm from the outside of the window
    ("window", 0), ("radar", 4.6), ("socket", 11.6), ("radar board", 20.1), ("copper", 43.7), ("main board", 51.7), ("screen", 65.3), ("back", 74),
)
END = 76


def side(b):
    """Every part that stands up, farthest first: the part, its first and last mm along the board, its height.
    With row 1 on the left and the parts facing down, we look at the board from its right rails."""
    board, parts, *_ = b
    for p in sorted(parts, key=lambda p: bd.box(p.body(board) or [(0, 0)])[2]):
        if p.kind in HIGH:
            _, y0, _, y1 = bd.box(p.body(board))
            yield p, y0 * MM, y1 * MM, HIGH[p.kind]


def picture(main, radar):
    at = dict(LAYERS)
    long = main[0].h * MM
    g = sh.Svg(1320, int(Y0 + END * S + 330), "How the boards stack in the case, seen from the side")
    g.rect(0, 0, g.w, g.h, "#fff")
    g.text(X0, 58, "How it stacks up", 50, sh.INK, "start", 800)
    g.text(X0, 108, "Seen from the side, to scale. The top is the front, the side the radar looks out of.", 24, "#4a4f68", "start", 500)
    x = lambda mm: X0 + 30 + mm * S  # noqa: E731
    y = lambda mm: Y0 + 30 + mm * S  # noqa: E731
    tag = X0 + 30 + long * S + 70

    def label(mm, head, *lines, to=None, at_mm=None, c="#4a4f68"):
        at_y = y(at_mm if at_mm is not None else mm)
        g.line([(to or x(long) + 12, y(mm)), (x(long + 4.5), y(mm)), (tag - 14, at_y)], "#9aa0b5", 2.5, 'stroke-dasharray="3 6"')
        g.text(tag, at_y, head, 26, sh.INK, "start", 800)
        for i, t in enumerate(lines):
            g.text(tag, at_y + 30 + 27 * i, t, 21, c, "start", 500)

    def slab(name, thick, fill, x0=0.0, x1=None, extra=""):
        g.rect(x(x0), y(at[name]), ((x1 or long) - x0) * S, thick * S, fill, 3, extra)

    # the two rooms
    g.rect(x(-3.4), y(0), (long + 6.8) * S, 43.7 * S, "#fff4e8", 6)
    g.rect(x(-3.4), y(45.2), (long + 6.8) * S, (74 - 45.2) * S, "#eef3ff", 6)
    # case, window, copper
    line = f'stroke="{sh.EDGE}" stroke-width="2"'
    g.rect(x(-3.4), y(-0.2), (long + 6.8) * S, 0.9 * S, "#7bdcb5", 3, line)
    g.rect(x(-3.4), y(74), (long + 6.8) * S, 2 * S, "#c9ccd6", 4, line)
    for q in (-3.4, long + 2.2):
        g.rect(x(q), y(8), 1.2 * S, 36.2 * S, COPPER, 3)
    g.rect(x(-3.4), y(43.7), (long + 6.8) * S, 1.5 * S, COPPER, 3, line)
    # radar, socket, boards
    r = next(p for p in radar[1] if p.kind == "radar")
    pins = [radar[0].pos[h][1] * MM for h in r.holes()]
    mid = sum(pins) / 3
    g.rect(x(mid - 12.5), y(4.6), 25 * S, 7 * S, "#0f7a4a", 5, line)
    for i in range(4):
        g.rect(x(mid - 10.5 + i * 5.6), y(4.6) - 5, 4.2 * S, 7, "#e3a34b", 2)
    g.text(x(mid), y(8.4), "RADAR", 28, "#fff", weight=800)
    g.rect(x(mid - 4), y(11.6), 8 * S, 8.5 * S, "#23252f", 3, line)
    g.text(x(mid), y(15.9), "socket", 20, "#fff", weight=700)
    for board, name in ((radar, "radar board"), (main, "main board")):
        for p, a, z, high in side(board):
            top, fill = y(at[name] + 1.6), {"to220": sh.BLACK, "to92": sh.BLACK, "pico": "#0f7a4a", "soic8": "#1d4fa8"}.get(p.kind, sh.CAN)
            if p.kind in ("pico", "soic8"):  # a small board standing on its pins
                for q in range(int(a * 10) + 16, int(z * 10), 26):
                    g.rect(x(q / 10), top, 0.6 * S, 2.6 * S, "#c9a227")
                g.rect(x(a), top + 2.5 * S, (z - a) * S, 1.4 * S, fill, 2, line)
                g.rect(x(a) if p.kind == "pico" else x((a + z) / 2 - 2.5), top + 3.9 * S, (7 if p.kind == "pico" else 5) * S, 2.6 * S,
                       "#c9ccd6" if p.kind == "pico" else sh.EDGE, 3, line)
                g.text(x(22 if p.kind == "pico" else (a + z) / 2 - 4.6), top + 5.6 * S, "PICO" if p.kind == "pico" else p.ref, 22, sh.INK, weight=800)
                continue
            for q in (-0.5, 0.5):
                g.line([(x((a + z) / 2 + q * 2.6), top), (x((a + z) / 2 + q * 2.6), top + 4 * S)], "#9aa0b5", 5)
            up = 3.6 if p.kind == "to220" else 2 if p.kind == "to92" else 0.4
            g.rect(x(a), top + up * S, (z - a) * S, (high - up) * S, fill, 5, line)
            if p.kind == "to220":
                g.rect(x(a), top + 13 * S, (z - a) * S, (high - 13) * S, sh.METAL, 3, line)
            if high > 9:
                g.text(x((a + z) / 2), top + 8.6 * S, "Q1 U2" if p.ref == "U2" else p.ref, 25 if p.kind != "e5" else 20, "#fff", weight=800)
        slab(name, 1.6, "#15161b", extra=line)
    # screen, over the Pico
    g.rect(x(1), y(65.3), 59 * S, 5.6 * S, "#2b2e3f", 5, line)
    g.rect(x(8), y(69.4), 42 * S, 1.5 * S, "#64d2ff", 2, line)
    g.text(x(30), y(67.2), "SCREEN", 24, "#fff", weight=800)
    # spacers
    for q in (200 * MM, 3300 * MM):
        g.rect(x(q) - 14, y(21.7), 28, 30 * S, "#f2f4fa", 4, line)
    # the wires and the copper's one ground
    a, z = 66.5, 62.5
    for i, c in enumerate(("#8b93a7", "#64d2ff", "#32d74b", "#8b93a7", "#ff3b30")):
        o = (i - 2) * 0.85
        g.line([(x(a + o), y(21.7)), (x(a + o), y(41)), (x(z + o + 2), y(43)), (x(z + o + 2), y(47)), (x(z + o), y(49)), (x(z + o), y(51.7))], "#fff", 8)
        g.line([(x(a + o), y(21.7)), (x(a + o), y(41)), (x(z + o + 2), y(43)), (x(z + o + 2), y(47)), (x(z + o), y(49)), (x(z + o), y(51.7))], c, 5)
    gy = radar[0].pos["3E"][1] * MM
    g.line([(x(gy), y(21.7)), (x(gy), y(43.7))], "#fff", 9)
    g.line([(x(gy), y(21.7)), (x(gy), y(43.7))], "#15172b", 5.5)
    g.disc(x(gy), y(43.7), 8, "#15172b")
    # what is what
    label(0.3, "Window", "plain plastic, no metal", "0.6 mm thin or 3.8 mm thick", at_mm=-1.5)
    label(10.6, "Radar module", "plugs into the BACK of", "the radar board", to=x(mid + 12.5) + 6)
    label(20.9, "Radar board", "amplifier, quiet 5 V and Q2")
    label(31, "30 mm nylon spacers", "in the corner holes (M2)", to=x(3300 * MM) + 18)
    label(44.4, "Grounded copper plate", "foil on plastic, up the sides too", "ground it at ONE point:", "hole 3E on the radar board", at_mm=41, c="#8a4b0a")
    label(52.5, "Main board", "the controller, its parts", "facing the back", at_mm=55)
    label(67, "Screen", "on wires, so it can go on", "whichever side you look at", at_mm=66, to=x(61))
    label(75, "Back of the case", at_mm=76.5)
    for q, t in ((-3.6, "\u2191 front: the radar looks this way"), (END + 3.6, "\u2193 back")):
        g.text(x(long / 2), y(q), t, 25, "#0f7a4a" if q < 0 else "#4a4f68", weight=800)
    # total depth
    tx = X0 - 26
    g.line([(tx, y(0)), (tx, y(END))], sh.INK, 3)
    for q in (0, END):
        g.line([(tx - 10, y(q)), (tx + 10, y(q))], sh.INK, 3)
    g.text(tx - 18, y(END / 2), f"about {END} mm (3 in)", 24, sh.INK, weight=800, rot=-90)
    ny = y(END) + 84
    for head, *text in (("Where the screen goes", "Strapped beside the barrel, the back faces you, so the screen goes there, as drawn.",
                         "Standing downrange, the front faces you: put it beside the window instead, outside the copper."),
                       ("Five wires", "go through one small hole in the copper. Twist Signal with Signal GND, and Radar + with Radar GND."),
                       ("Battery, charger and BMS", "go on the main board's side of the copper, wherever they fit."),
                       ("The Pico's Wi-Fi antenna", "is at its row 20 end. Keep foil and the battery away from it."),
                       ("Too thick?", "Put the boards side by side instead, with copper between them. The wiring stays the same.")):
        g.disc(X0 + 10, ny, 6, COPPER)
        g.text(X0 + 30, ny, head, 23, sh.INK, "start", 800)
        for t in text:
            ny += 28
            g.text(X0 + 30, ny, t, 21, "#4a4f68", "start", 500)
        ny += 40
    g.h = int(ny - 4)
    g.out[0] = f'<rect width="{g.w}" height="{g.h}" fill="#fff"/>'
    return g.done()

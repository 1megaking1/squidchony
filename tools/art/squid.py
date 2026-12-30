"""
Chrony the squid, drawn in code: every pose and growth stage, as small pixel grids.

A frame is a list of rows of one-letter colours. The device and the phone page both draw
these same frames, scaled up into chunky pixels, and swap in the current ink colours:
  . nothing     o outline     a body (ink 1)    h body, lit      s body, shaded
  t tentacle tips and freckles (ink 2)          T the same, shaded
  c third ink   C third ink, shaded             p cheeks         k eyes and mouth
  w white       r inside of the mouth           g gold           G gold, shaded
  e egg shell   E egg shell, shaded
"""
import math

W, H = 34, 36        # every frame has this size
AXIS = 16.5          # the squid's middle


def blank():
    return [["."] * W for _ in range(H)]


def put(g, x, y, c):
    if 0 <= x < W and 0 <= y < H:
        g[y][x] = c


def stamp(g, rows, x, y, flip=False):
    """Draw a small picture with its top left corner at x, y."""
    for j, row in enumerate(rows):
        for i, c in enumerate(row[::-1] if flip else row):
            if c != ".":
                put(g, x + i, y + j, c)


def layer(g, cells, open_below=False):
    """Draw cells {(x, y): colour} with a one-pixel outline round them. With open_below, what
    is already drawn underneath joins on without a line (the head and its legs)."""
    for (x, y) in cells:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + dx, y + dy) not in cells:
                if open_below and dy and 0 <= y + dy < H and 0 <= x < W and g[y + dy][x + dx] in "astT":
                    continue
                put(g, x + dx, y + dy, "o")
    for (x, y), c in cells.items():
        put(g, x, y, c)


def tube(points, r0, r1, color, tip=None, tip_from=0.7):
    """Pixels of a tapering arm along a line of points."""
    cells = {}
    n = 40
    segs = [math.dist(a, b) for a, b in zip(points, points[1:])]
    total = sum(segs) or 1
    for i in range(n + 1):
        t = i / n
        d, k = t * total, 0
        while k < len(segs) - 1 and d > segs[k]:
            d -= segs[k]
            k += 1
        f = min(1, d / (segs[k] or 1))
        cx = points[k][0] + (points[k + 1][0] - points[k][0]) * f
        cy = points[k][1] + (points[k + 1][1] - points[k][1]) * f
        r = r0 + (r1 - r0) * t
        for y in range(int(cy - r) - 1, int(cy + r) + 2):
            for x in range(int(cx - r) - 1, int(cx + r) + 2):
                if (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                    cells[(x, y)] = tip if tip and t >= tip_from else cells.get((x, y), color)
    return cells


# Half the width of the head, row by row: a plump drop with a soft tip.
HEAD = [1.1, 2.1, 3.1, 4.1, 5.1, 6.0, 6.9, 7.7, 8.4, 9.0, 9.6, 10.1, 10.5, 10.8, 11.0, 11.1, 11.1, 11.0, 10.8, 10.4, 9.8, 9.0]


def lean_at(y, lean):
    """The tip bends over: the higher the row, the further it shifts."""
    return lean * max(0, 7 - y) / 3.5


def head(top, lean, widths=HEAD, freckles=True):
    cells = {}
    n = len(widths)
    for j, hw in enumerate(widths):
        mid = AXIS + lean_at(j, lean)
        for x in range(W):
            d = x - mid
            if abs(d) <= hw:
                c = "a"
                if d > hw - 2.2 and j > 3 or j >= n - 1 and d > -4:
                    c = "s"
                if -hw + 0.8 < d < -hw + 3.0 and 2 < j < n * 0.62:
                    c = "h"
                cells[(x, top + j)] = c
    if freckles:
        for x, y in ((3, 5), (4, 5), (3, 6), (4, 6), (5, 6), (4, 7), (1, 3), (7, 9), (-6, 17)):
            p = (round(AXIS + lean_at(y, lean) + x - 0.5), top + y)
            if cells.get(p) in ("a", "s"):
                cells[p] = "t"
    return cells


def fin(side, top, lift):
    cells = {}
    cx, cy = AXIS + side * 10.2, top + 8.2 - lift
    ang = side * (-0.62 + 0.12 * lift)
    for y in range(H):
        for x in range(W):
            u = (x - cx) * math.cos(ang) + (y - cy) * math.sin(ang)
            v = -(x - cx) * math.sin(ang) + (y - cy) * math.cos(ang)
            if (u / 5.2) ** 2 + (v / 3.1) ** 2 <= 1:
                cells[(x, y)] = "s" if side > 0 and v > 0.5 else "h" if side < 0 and v < -1.0 else "a"
    return cells


def tentacles(g, top, sway, squash, spread=1.0):
    """Five stubby legs under the head, their tips dipped in the second ink."""
    legs = ((0.0, 11.4, 0.0, 0.5), (-4.6, 10.6, -0.7, 0.0), (4.6, 10.6, 0.7, 1.6), (-8.3, 9.0, -2.4, 0.9), (8.3, 9.0, 2.4, 2.2))
    for x, ln, out, phase in legs:
        ln -= squash
        pts = []
        for i in range(7):
            t = i / 6
            curl = 0.95 * math.sin(3.4 * t + phase + sway) * t
            pts.append((AXIS + x * (0.93 + 0.07 * t) + out * spread * t * t + sway * 0.55 * t + curl, top + ln * t))
        layer(g, tube(pts, 2.45, 1.9, "a", "t", 0.7))


ARMS = {  # hand positions (from the middle, from the top of the head) for the right arm; the left is mirrored
    "down": [(10.4, 16.5), (13.0, 19.5), (13.6, 23.0)],
    "out": [(10.2, 16.0), (12.6, 16.4), (13.8, 14.4)],
    "up": [(10.2, 15.0), (13.0, 12.0), (13.5, 7.0)],
    "wave": [(10.2, 15.0), (14.0, 12.6), (12.9, 7.6)],
    "ear": [(10.4, 16.0), (14.6, 14.6), (12.6, 10.4)],
    "hip": [(10.4, 16.0), (14.6, 18.0), (11.6, 21.0)],
}


def arm(g, side, pose, top):
    pts = [(AXIS + side * x, top + y) for x, y in ARMS[pose]]
    cells = tube(pts, 1.25, 1.25, "a" if side < 0 else "s")
    hx, hy = round(pts[-1][0]), round(pts[-1][1])
    for y in range(H):
        for x in range(W):
            if (x - hx) ** 2 + (y - hy) ** 2 <= 2.3 ** 2:
                cells[(x, y)] = "t"
    layer(g, cells)


EYES = {
    "open": [".kkk.", "kwwkk", "kwwkk", "kkkkk", "kkkwk", ".kkk."],
    "look": [".kkk.", "kkwwk", "kkwwk", "kkkkk", "kwkkk", ".kkk."],
    "blink": [".....", ".....", ".....", "k...k", ".kkk.", "....."],
    "happy": [".....", ".kkk.", "kk.kk", "k...k", ".....", "....."],
    "sleep": [".....", ".....", ".....", "kkkkk", ".kkk.", "....."],
    "tired": [".....", "kkkkk", "kwwkk", "kkkkk", ".kkk.", "....."],
    "wide": [".kkk.", "kwwwk", "kwkwk", "kwwwk", "kkkkk", ".kkk."],
    "dizzy": ["k...k", "kk.kk", ".kkk.", "kk.kk", "k...k", "....."],
    "star": ["..g..", "ggggg", ".ggg.", "gg.gg", "g...g", "....."],
}
MOUTHS = {
    "smile": ["k...k", ".kkk."],
    "open": ["kkkkk", "krrrk", ".krk."],
    "oh": [".kk.", "kkkk", ".kk."],
    "wavy": [".k.k.", "k.k.k"],
    "flat": ["kkk"],
    "cat": ["k.k.k", ".k.k."],
}


def face(g, eyes, mouth, top, dx=0, cheeks=True):
    ey = top + 11
    for x in (round(AXIS - 8.0) + dx, round(AXIS + 3.0) + dx):
        if eyes == "star":
            layer(g, {(x + i, ey + j): c for j, row in enumerate(EYES[eyes]) for i, c in enumerate(row) if c != "."})
        else:
            stamp(g, EYES[eyes], x, ey)
    m = MOUTHS[mouth]
    stamp(g, m, round(AXIS - len(m[0]) / 2 + 0.01) + dx, ey + 5)
    if cheeks:
        for x in (-10, 7):
            stamp(g, ["ppp", "ppp"], round(AXIS + x) + dx, ey + 6)


GOGGLES = [".ooooooooooooooo.", "occcccccccccccCCo", "ocwwccccwwccccCCo", "ocwccccwwcccccCCo", "oCcccccooocccccCo", ".ooooooo.ooooooo."]
CROWN = ["g...g...g", "gg.ggg.gg", "ggggggggg", "gtgGcGgtg", "GGGGGGGGG"]


def goggles(g, top, lean):
    y0, x0 = top + 4, round(AXIS - 8)
    for i in range(W):  # strap
        for y in (y0 + 2, y0 + 3):
            if g[y][i] in "ahst" and abs(i - AXIS) < 11:
                put(g, i, y, "o")
    stamp(g, GOGGLES, x0, y0)


def crown(g, top, lean):
    x = round(AXIS + lean_at(1, lean) - 4.4)
    cells = {(x + i, top - 2 + j): c for j, row in enumerate(CROWN) for i, c in enumerate(row) if c != "."}
    layer(g, cells)


def squid(stage="squirt", eyes="open", mouth="smile", arms=("down", "down"), lean=1.0, sway=0.0, squash=0, lift=0.0, dx=0):
    """One frame. squash lowers the head by that many rows, lift raises the fins."""
    g = blank()
    if stage == "hatchling":
        return hatchling(eyes, mouth, arms, lean, sway, squash)
    top = 3 + squash
    base = top + len(HEAD) - 2
    for side in (-1, 1):
        layer(g, fin(side, top, lift))
    for side, pose in zip((-1, 1), arms):
        if pose in ("down", "up", "wave", "out"):
            arm(g, side, pose, top)
    tentacles(g, base, sway, squash)
    layer(g, head(top, lean), open_below=True)
    for side, pose in zip((-1, 1), arms):
        if pose in ("hip", "ear"):
            arm(g, side, pose, top)
    face(g, eyes, mouth, top, dx)
    if stage == "sharpshooter":
        goggles(g, top, lean)
    if stage == "royalty":
        crown(g, top, lean)
    return g


SMALL_HEAD = [1.1, 2.4, 3.7, 4.9, 6.0, 6.9, 7.6, 8.1, 8.4, 8.6, 8.6, 8.4, 8.0, 7.2]


def hatchling(eyes, mouth, arms, lean, sway, squash):
    g = blank()
    top = 13 + squash
    base = top + len(SMALL_HEAD) - 2
    for side in (-1, 1):
        f = {(x - side * 3, y - 2) if y > 0 else (x, y): c for (x, y), c in fin(side, top - 1, 0.6).items()}
        keep = {p: c for p, c in f.items() if abs(p[0] - AXIS) <= 11.2}
        layer(g, keep)
    for x, ln, out in ((-5.4, 6.2, -1.6), (5.4, 6.2, 1.6), (-1.9, 7.6, -0.2), (1.9, 7.6, 0.2)):
        ln -= squash
        pts = [(AXIS + x, base), (AXIS + x + out + sway * 0.7, base + ln)]
        layer(g, tube(pts, 2.0, 1.6, "a", "t", 0.66))
    layer(g, head(top, lean * 0.7, SMALL_HEAD, freckles=False), open_below=True)
    ey = top + 5
    stamp(g, EYES[eyes], round(AXIS - 6.6), ey)
    stamp(g, EYES[eyes], round(AXIS + 1.6), ey)
    m = MOUTHS[mouth]
    stamp(g, m, round(AXIS - len(m[0]) / 2 + 0.01), ey + 5)
    for x in (-8, 6):
        stamp(g, ["pp", "pp"], round(AXIS + x), ey + 5)
    for side, pose in zip((-1, 1), arms):
        if pose not in ("up", "wave"):
            continue
        # Stubby arms, with paint-dipped mittens held clear of the fins.
        hx, hy = AXIS + side * 13, top + (4.5 if pose == "wave" else 3.5)
        cells = tube([(AXIS + side * 7.5, top + 10), (AXIS + side * 11.5, top + 7), (hx, hy)], 1.2, 1.2, "a" if side < 0 else "s")
        cells.update({(x, y): "t" for y in range(H) for x in range(W) if (x - hx) ** 2 + (y - hy) ** 2 <= 1.9 ** 2})
        layer(g, cells)
    return g


def egg(lean=0.0, crack=0, peek=False):
    g = blank()
    cells = {}
    cy, ry, rx = 22.0, 12.2, 9.8
    for y in range(H):
        for x in range(W):
            mid = AXIS + lean * (30 - y) / 9
            t = (y - cy) / ry
            r = rx * (1 + 0.16 * t)
            if abs(t) <= 1 and ((x - mid) / r) ** 2 + t * t <= 1:
                d = (x - mid) / r
                cells[(x, y)] = "E" if d > 0.52 or t > 0.72 else "w" if d < -0.45 and t < -0.2 and d > -0.72 else "e"
    for (sx, sy, r, c) in ((-4, 17, 2.4, "a"), (4.5, 21, 3.0, "t"), (-3, 27, 2.6, "c"), (5, 13.5, 1.5, "a"), (-7, 23, 1.3, "t"), (2.5, 30.5, 1.6, "a"), (0.5, 24.2, 0.8, "c")):
        for (x, y), old in list(cells.items()):
            mid = AXIS + lean * (30 - y) / 9
            if (x - mid - sx) ** 2 + (y - sy) ** 2 <= r * r:
                cells[(x, y)] = c
    layer(g, cells)
    if crack:
        zig = [0, 1, 2, 1, 0, 1, 2, 3, 2, 1, 0, 1, 2, 1, 0, 1, 2, 1, 0, 1]
        lo = 0 if crack > 1 else 6
        for i in range(lo, 20 - lo):
            x = round(AXIS - 9.5 + i)
            y = 19 + zig[i]
            if (x, y) in cells:
                put(g, x, y, "o")
    return g


def mirror(g):
    return [row[::-1] for row in g]

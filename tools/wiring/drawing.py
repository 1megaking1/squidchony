"""Draws the map of a board: the parts side, to scale, with every wire."""
import math

from . import boards as bd
from . import checks
from . import shapes as sh

S = 0.8                  # pixels per mil
MX, MT = 450, 190        # margins at the sides and the top
NUMBERS = ((45,), (415, 358), (1643, 1802), (2013,))  # where the row numbers may go: at the edges and next to columns A and J
NET_COLOR = {
    "GND": "#8b93a7", "BAT+": "#ff3b30", "VSW": "#ff3b30", "RADAR+": "#ff3b30", "FILT2": "#ff3b30", "GATE1": "#64d2ff",
    "5V": "#ff9500", "5VA": "#ff9500", "VRAD": "#ff9500", "3V3": "#ffd60a", "VBAT": "#32d74b", "SIG": "#32d74b", "N1": "#32d74b", "N2": "#32d74b",
    "VREF": "#bf5af2", "BIAS": "#bf5af2", **{f"GP{n}": "#ff6bcb" for n in range(16, 22)},  # the button lights
}
SCREEN, CONTROL = "#a8a4ff", "#64d2ff"
DYE = {"green": "#17a05a", "blue": "#2f6bff", "red": "#e5352b", "black": "#15161b"}  # the buttons' own wires
BOARD = "#15161b"


def color(net, group=""):
    return NET_COLOR.get(net, SCREEN if group == "Screen" else CONTROL)


def bare_board(v, b, used):
    g = v.g
    x0, y0 = v.at((0, 0))
    g.rect(x0, y0, b.w * v.s, b.h * v.s, BOARD, 30)
    for x, y, r, ring in b.mounts:
        spare = r > 50  # the big ones in the middle aren't used
        g.disc(*v.at((x, y)), ring * v.s, "#2c2b26" if spare else "#6b6440")
        g.disc(*v.at((x, y)), r * v.s, "#23252f" if spare else "#fff")
    for r in range(1, 31):  # the copper that joins the holes
        for a, z in (("A", "E"), ("F", "J")):
            g.line([v.at(b.pos[f"{r}{a}"]), v.at(b.pos[f"{r}{z}"])], "#2a2d3c", 15, 'stroke-linecap="round"')
    for rail in ("L+", "L-", "R+", "R-"):
        plus = rail[1] == "+"
        ends = [v.at(b.pos[f"{rail}{r}"]) for r in (1, 30)]
        g.line(ends, "#5a2330" if plus else "#23365a", 15, 'stroke-linecap="round"')
        for (x, y), dy in zip(ends, (-62, 62)):
            g.text(x, y + dy, "+" if plus else sh.MINUS, 36, "#ff6b6b" if plus else "#6ea8ff", weight=800)
    g.text(*v.at((1230, 99)), "leave these two holes empty", 21, "#ff9d9d", "start", 700)
    for hole, xy in b.pos.items():
        g.disc(*v.at(xy), 14 if hole in used else 11, "#b7a878" if hole in used else "#8d8464")
        g.disc(*v.at(xy), 7, "#0b0c10")


def rows_and_columns(v, b, busy):
    """Row numbers and column letters, wherever nothing hides them. Returns the space they take."""
    out = []
    for i in range(1, 31):
        big = i % 5 == 0
        for places in NUMBERS:
            for x in places:
                here = bd.rect(x, 299 + 100 * (i - 1), 36, 26)
                if any(not bd.apart(bd.box(here), bd.box(q), 4) and bd.gap(here, q) < 3 for q in busy):
                    continue
                v.g.text(*v.at((x, 299 + 100 * (i - 1))), str(i), 22 if big else 20, "#fff" if big else "#c3c8d8",
                         weight=800 if big else 600, halo=BOARD)
                out.append(here)
                break
    for c in "ABCDEFGHIJ":
        for y in (222, 3428):
            here = bd.rect(b.pos[f"1{c}"][0], y, 30, 30)
            if not any(bd.gap(here, q) < 3 for q in busy):
                v.g.text(*v.at((b.pos[f"1{c}"][0], y)), c, 25, "#fff", weight=800, halo=BOARD)
    return out


def spread(ys, room):
    """Moves labels up or down just enough that none are closer together than room."""
    groups = []
    for y in ys:
        groups.append([y, 1])
        while len(groups) > 1 and groups[-1][0] - groups[-2][0] < room * (groups[-1][1] + groups[-2][1]) / 2:
            (y2, n2), (y1, n1) = groups.pop(), groups.pop()
            groups.append([(y1 * n1 + y2 * n2) / (n1 + n2), n1 + n2])
    return [y + room * (i - (n - 1) / 2) for y, n in groups for i in range(n)]


def spot(b, path, taken, w, h):
    """The place along a wire where its number is in nobody's way (all in mils)."""
    best = None
    whole = sum(math.dist(*q) for q in zip(path, path[1:]))
    done = 0
    for s, e in zip(path, path[1:]):
        n = max(1, int(math.dist(s, e) / 10))
        for i in range(n + 1):
            x, y = s[0] + (e[0] - s[0]) * i / n, s[1] + (e[1] - s[1]) * i / n
            tag = bd.rect(x, y, w, h)
            room = min([60.0] + [bd.gap(tag, t) for t in taken if not bd.apart(bd.box(tag), bd.box(t), 60)])
            off = abs((done + math.dist(s, (x, y))) / whole - 0.5)
            score = min(room, 14) * 10 - off * 60
            if best is None or score > best[0]:
                best = (score, x, y, tag)
        done += math.dist(s, e)
    return best[1:]


def small(g, board, x, y, s):
    """The finished board in small, everything in its place."""
    b, parts, wires = board[:3]
    v = sh.View(g, x, y, s)
    g.rect(x, y, b.w * s, b.h * s, BOARD, 30 * v.k)
    for w in wires:
        g.line(v.pts(w.path(b)), "#5a607a", max(3, 14 * v.k))
    for p in sorted(parts, key=lambda p: (p.kind == "radar", p.kind == "ontop")):
        if p.kind != "ontop" or s > 0.15:
            sh.part(v, p, b)
    return v


def goes(ld):
    """Where a wire that leaves the board starts and ends, in words."""
    return f"hole {' or '.join(ld.holes()).replace('-', sh.MINUS)}  \u2192  {ld.to}"


def board_map(b, parts, wires, leads, sleeve, title, sub, notes=(), key=()):
    low = any(ld.side == "bottom" for ld in leads)
    under = 110 if low else 50                       # room for the names of wires that leave at the bottom
    ny = MT + b.h * S + under
    right = max([MX] + [int(70 + 9.6 * len(goes(ld))) for ld in leads if ld.path(b)[-1][0] > b.w / 2])  # room for the names there
    g = sh.Svg(int(b.w * S + MX + right), int(ny + sum(38 + 30 * len(n[1:]) for n in notes) + 80), f"{title}: wiring map, parts side")
    v = sh.View(g, MX, MT, S)
    g.rect(0, 0, g.w, g.h, "#fff")
    g.text(MX, 58, title, 50, sh.INK, "start", 800)
    for i, t in enumerate(sub):
        g.text(MX, 108 + 32 * i, t, 24, "#4a4f68", "start", 500)
    used = {h for p in parts for h in p.holes()} | {h for w in wires for h in (w.a, w.b)} | {h for ld in leads for h in ld.holes()}
    bare_board(v, b, used)

    def cable(path, c, width, dash=""):
        pts = v.pts(path)
        g.line(pts, "#fff", width + 6, 'stroke-linecap="round"')
        g.line(pts, c, width, f'stroke-linecap="round"{dash}')

    front = [w for w in wires if w.side != "back"]
    for w in sorted(front, key=lambda w: -sum(math.dist(*q) for q in zip(w.path(b), w.path(b)[1:]))):  # short ones hop over long ones
        cable(w.path(b), color(w.net), 14)
    for ld in leads:
        cable(ld.path(b), color(ld.net, ld.group), 9)
        g.disc(*v.at(b.pos[ld.hole]), 14, color(ld.net, ld.group), 'stroke="#fff" stroke-width="3"')
        if ld.instead:  # the other hole it may go in: a ring
            g.disc(*v.at(b.pos[ld.instead[0]]), 13, BOARD, f'stroke="{color(ld.instead[1])}" stroke-width="5"')
    for p in parts:
        if p.kind not in ("soic8", "ontop", "radar"):
            sh.part(v, p, b, sleeve.get(p.ref, ()))
    for p in parts:
        if p.kind == "soic8":
            sh.adapter(v, p, b)
    for w in wires:
        if w.side == "back":
            cable(w.path(b), color(w.net), 10, ' stroke-dasharray="13 9"')
    for p in parts:
        if p.kind == "soic8":
            sh.chip(v, p, b)
    for p in parts:
        if p.kind == "ontop":
            sh.part(v, p, b)
    label = [sh.radar_place(v, p, b) for p in parts if p.kind == "radar"]
    if label:  # and what it looks like in the end, in the free space at the side
        s, x, y = 0.166, MX + b.w * S + 80, MT + 2160 * S
        g.text(x, y - 56, "With the radar", 27, sh.INK, "start", 800)
        g.text(x, y - 24, "plugged in", 27, sh.INK, "start", 800)
        small(g, (b, parts, wires), x, y, s)

    things = checks.footprint(b, parts, wires, leads) + [("the radar's label", "body", q) for q in label]
    numbers = rows_and_columns(v, b, [t[2] for t in things])

    # the wires' numbers, where there is room
    taken = [t[2] for t in things if t[1] in ("body", "pad", "leg", "lead")] + numbers
    for w in sorted(front, key=lambda w: math.dist(b.pos[w.a], b.pos[w.b])):
        path = w.path(b)
        wide = 20 + 14 * len(w.ref)
        others = [bar for x in front if x is not w for bar in (checks.bar(s, e, 9) for s, e in zip(x.path(b), x.path(b)[1:]))]
        x, y, tag = spot(b, path, taken + others, wide, 34)
        taken.append(tag)
        px, py = v.at((x, y))
        g.rect(px - wide * S / 2, py - 14, wide * S, 28, "#fff", 7, f'stroke="{color(w.net)}" stroke-width="2.5"')
        g.text(px, py, w.ref, 19, sh.INK, weight=800)
    for w in wires:
        if w.side == "back":
            px, py = v.at(w.tag_at)
            g.rect(px - 74, py - 15, 148, 30, "#fff", 7, f'stroke="{color(w.net)}" stroke-width="2.5"')
            g.text(px, py, f"{w.ref} on back", 19, sh.INK, weight=800)

    # the names of the wires that leave the board
    sides = {-1: [], 0: [], 1: []}
    for ld in leads:
        x, y = v.at(ld.path(b)[-1])
        sides[0 if ld.side == "bottom" else -1 if x < g.w / 2 else 1].append((y, x, ld))
    for way, found in sides.items():
        found.sort(key=lambda q: q[0])
        ys = spread([y for y, *_ in found], 58) if way else [y for y, *_ in found]
        for at, (y, x, ld) in zip(ys, found):
            c, name = color(ld.net, ld.group), goes(ld)
            if not way:
                g.line([(x, y), (x, y + 32)], "#fff", 15)
                g.line([(x, y), (x, y + 32)], c, 9)
                g.disc(x, y + 32, 9, c)
                g.text(x, y + 58, ld.ref, 27, sh.INK, weight=800)
                g.text(x, y + 88, name, 20, "#4a4f68", weight=500)
                continue
            a = "end" if way < 0 else "start"
            g.line([(x, y), (x + way * 34, at)], c, 9)
            if ld.dye:  # the end that comes out of the button, in its own color
                g.disc(x + way * 34, at, 12, DYE[ld.dye], f'stroke="{sh.INK}" stroke-width="2"')
            else:
                g.disc(x + way * 34, at, 9, c)
            g.text(x + way * 52, at - 14, ld.ref, 27, sh.INK, a, 800)
            g.text(x + way * 52, at + 16, name, 20, "#4a4f68", a, 500)
    # notes, then what the colors mean
    y = ny + 20
    for head, *lines in notes:
        g.text(MX, y, head, 26, sh.INK, "start", 800)
        for t in lines:
            y += 30
            g.text(MX, y, t, 22, "#4a4f68", "start", 500)
        y += 38
    x = MX
    for c, t in key:
        g.rect(x, g.h - 52, 36, 20, c, 10, f'stroke="{sh.INK}" stroke-width="1.5"')
        g.text(x + 44, g.h - 42, t, 21, sh.INK, "start", 600)
        x += 44 + len(t) * 11 + 30
    return g.done()

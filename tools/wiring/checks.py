"""
Checks a board two ways: the wiring against the schematic, and the space things take up.

The wiring check follows the copper: it joins the holes the board connects, adds the jumpers, and
then makes sure every schematic net is one piece, no two nets touch and no hole is used twice.

The space check looks straight down on the board. No part may lie over another part, its legs, a
solder joint or a wire, whatever their heights, so that everything can be seen and reached. Only
insulated wires may cross each other. The radar is the exception: it plugs in last, above the board,
so whatever is under it has to be low enough.
"""
import math
import re

from . import boards as bd

# ------------------------------------------------------------------------------ the wiring

SOLID_GROUND = ("U1.4 U2.GND U3.GND Q3.E Q4.E C4.- C11.- C12.- C13.2 C15.- C18.- "
                "R3.2 R13.2 R16.2 R20.2 R27.2 RADAR.GND PICO.8 PICO.28").split()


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


def wiring(b, parts, wires, leads, nets):
    """Returns (problems, {part: legs that cross other live holes and need insulation})."""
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
    ends = [(ld.ref, *at) for ld in leads for at in ((ld.hole, ld.net), ld.instead) if at]
    for ref, hole, _ in ends:
        take(hole, ref)
    if bad:
        return bad, sleeve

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
    for _, hole, net in ends:
        group_net.setdefault(group(hole), set()).add(net)
    for pin in want:
        if pin not in pin_hole:
            bad.append(f"schematic pin {pin} is not on the board")
    for net, gs in net_groups.items():
        if len(gs) > 1:
            bad.append(f"net {net} is in {len(gs)} separate pieces")
    for ref, hole, net in [(w.ref, h, w.net) for w in wires for h in (w.a, w.b)] + ends:
        if group(hole) not in net_groups.get(net, ()):
            bad.append(f"{ref} in {hole} doesn't reach {net}")
    for g, ns in group_net.items():
        if len(ns) > 1:
            bad.append(f"these nets touch: {', '.join(sorted(ns))}")
    # The ground has to be whole without the Pico: the meter checks come before it goes in.
    own = connect(b, parts, wires, through=False)
    if len({own(pin_hole[pin]) for pin in SOLID_GROUND if pin in pin_hole}) > 1:
        bad.append("part of the ground only connects through the Pico")

    # bare legs lying across other holes
    def net_of(hole):
        return next(iter(group_net.get(group(hole), {None})))

    for p in parts:
        if p.kind not in bd.FLAT:
            continue
        shape, (h1, h2) = p.body(b), p.holes()
        a, c = b.pos[h1], b.pos[h2]
        for hole, xy in b.pos.items():
            if hole in (h1, h2) or bd.seg_point(xy, a, c) > 44 or bd.inside(xy, shape):
                continue
            end = h1 if math.dist(xy, a) < math.dist(xy, c) else h2
            if group(hole) in group_net and net_of(hole) != net_of(end):
                sleeve.setdefault(p.ref, set()).add(end)
    return bad, sleeve


def firmware_pins(b, parts, wires, leads, config, pairs):
    """Does the firmware use the pins this board is wired to? Returns what doesn't match."""
    group = connect(b, parts, wires)
    at = {f"{p.ref}.{n}": h.lstrip("^") for p in parts for n, h in p.pins} | {ld.ref: ld.hole for ld in leads}
    pins = dict(re.findall(r"constexpr int (PIN_\w+) = (\d+);", config))
    bad = []
    for name, thing in pairs.items():
        wired = [bd.PICO[n] for n in bd.PICO if group(at[f"PICO.{n}"]) == group(at[thing])]
        if wired != [f"GP{pins.get(name)}"]:
            bad.append(f"{thing} is wired to {' '.join(wired) or 'nothing'}, but {name} is {pins.get(name)} in config.h")
    return bad


def between(main, radar):
    """Each wire between the boards must be on both maps, and name the right hole on the other one."""
    bad = []
    same = {"RADON": "GP9"}  # one wire, named after what it does on each side
    ends = [{ld.ref: ld for ld in board[3] if ld.to.startswith(("main board", "radar board"))} for board in (main, radar)]
    for ref in sorted(set(ends[0]) | set(ends[1])):
        a, z = ends[0].get(ref), ends[1].get(ref)
        if not (a and z):
            bad.append(f"{ref} is only on one of the two maps")
            continue
        for x, other, name in ((a, z, "radar board"), (z, a, "main board")):
            if x.to != f"{name}, {other.hole.replace('-', chr(0x2212))}":
                bad.append(f"{ref} in {x.hole} says it goes to {x.to}, but the other end is in {other.hole}")
        if same.get(z.net, z.net) != a.net:
            bad.append(f"{ref} carries {a.net} on one board and {z.net} on the other")
    return bad


# ------------------------------------------------------------------------------ the space

HALF_WIRE, HALF_LEAD, HALF_LEG, PAD, SCREW = 22, 16, 12, 18, 75
SIDE = 420  # the space beside the boards' left edge, 10.7 mm
ROOM = {  # the smallest gap between two things, in mils; None: they may cross
    ("body", "body"): 8, ("body", "leg"): 6, ("body", "pad"): 2, ("body", "wire"): 4, ("body", "lead"): 4,
    ("leg", "leg"): 10, ("leg", "pad"): 8, ("leg", "wire"): 4, ("lead", "leg"): 4,
    ("pad", "pad"): 1, ("pad", "wire"): 2, ("lead", "pad"): 2,
    ("wire", "wire"): None, ("lead", "wire"): None, ("lead", "lead"): 4,
}


def bar(a, b, half):
    return bd.rect((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, math.dist(a, b), 2 * half, math.atan2(b[1] - a[1], b[0] - a[0]))


def footprint(b, parts, wires, leads):
    """[(owner, kind, outline)] for everything on the parts side."""
    out = []
    for p in parts:
        if p.kind == "ontop":  # C20 is meant to lie on top of U1
            continue
        shape, pts = p.socket_body(b) if p.kind == "radar" else p.body(b), [b.pos[h] for h in p.holes()]
        out += [(p.ref, "pad", bd.circle(*q, PAD, 12)) for q in pts]
        if not shape:
            continue
        out.append((p.ref, "body", shape))
        half = {"do41": 17, "up41": 17, "to220": 18}.get(p.kind, HALF_LEG)
        out += [(p.ref, "leg", bar(q, z, half)) for q, z in p.legs(b)]
    for x, kind, half in [(w, "wire", HALF_WIRE) for w in wires] + [(ld, "lead", HALF_LEAD) for ld in leads]:
        path = x.path(b)
        out += [(x.ref, "pad", bd.circle(*b.pos[h], PAD, 12)) for h in ((x.a, x.b) if kind == "wire" else x.holes())]
        if getattr(x, "side", None) != "back":
            out += [(x.ref, kind, bar(s, e, half)) for s, e in zip(path, path[1:])]
    out += [(f"the corner screw at {x},{y}", "body", bd.circle(x, y, SCREW)) for x, y, r, _ in b.mounts if r < 50]
    return out


def under(b, radar, parts):
    """What is too tall for its place under the radar (half a millimeter has to stay free)."""
    bad = []
    if any(not (0 <= x <= b.w and 0 <= y <= b.h) for x, y in radar.body(b)):
        bad.append("the radar hangs over the edge of the board")
    for p in parts:
        shape = p.body(b)
        if p is radar or not shape:
            continue
        for roof, room, name in zip((radar.body(b), radar.can_body(b)), bd.RADAR_ROOM, ("the radar", "the radar's metal can")):
            if bd.gap(shape, roof) < ROOM["body", "body"] and p.high() > room - 0.5:
                bad.append(f"{p.ref} is {p.high()} mm high, but {name} is only {room} mm above the board there")
    return bad


def space(b, parts, wires, leads):
    """Returns (problems, pairs of insulated wires that cross)."""
    things = footprint(b, parts, wires, leads)
    boxes = [bd.box(t[2]) for t in things]
    bad, cross = [], set()
    left = {p.ref: -SIDE for p in parts if p.kind == "to220" and p.face == "left"}  # only these may reach out
    for i, (r1, k1, p1) in enumerate(things):
        for j in range(i + 1, len(things)):
            r2, k2, p2 = things[j]
            if r1 == r2 or bd.apart(boxes[i], boxes[j], 12):
                continue
            need, g = ROOM[tuple(sorted((k1, k2)))], bd.gap(p1, p2)
            if need is None:
                if g == 0:
                    cross.add(tuple(sorted((r1, r2))))
            elif g < need:
                how = "overlap" if g == 0 else f"are only {g:.0f} mil apart"
                bad.append(f"{r1} ({k1}) and {r2} ({k2}) {how}")
        if k1 in ("body", "wire") and any(not (left.get(r1, 0) <= x <= b.w and 0 <= y <= b.h) for x, y in p1):
            bad.append(f"{r1} hangs over the edge of the board")
    for p in parts:
        size = bd.FLAT.get(p.kind, (0,))[0]
        if size and math.dist(*(b.pos[h] for h in p.holes())) < size + 60:
            bad.append(f"{p.ref}: its holes are too close together for it to lie flat")
        for y0, y1, mm in b.low:
            shape = p.body(b)
            if shape and max(y for _, y in shape) > y0 and min(y for _, y in shape) < y1 and p.high() > mm:
                bad.append(f"{p.ref} is {p.high()} mm high, but there is only room for {mm} mm")
        if p.kind == "radar":
            bad += under(b, p, parts)
    return bad, sorted(cross)

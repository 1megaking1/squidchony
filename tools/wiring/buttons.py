"""Draws the plug on the back of a button, and which hole each of its six wires goes in."""
from . import boards as bd
from . import drawing
from . import shapes as sh

W, PAD, COLUMN = 1320, 40, 206
X = [PAD + COLUMN * (i + 0.5) + 2 for i in range(6)]   # the middle of each wire's column
JOBS = (("switch", ""), ("switch,", "ground side"), ("blue light", ""), ("green light", ""), ("red light", ""), ("shared by", "the lights"))
GRAY, EDGE = "#4a4f68", f'stroke="{sh.INK}" stroke-width="3"'


def cord(g, path, dye, width=15):
    for c, w in ((sh.INK, width + 5), (drawing.DYE[dye], width)):
        g.add(f'<path d="{path}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linecap="round"/>')


def back(g, cx, cy, down):
    """The button from behind, notch at the top, with its wires fanning out to their columns."""
    six = [(cx - 172, cy), (cx - 86, cy - 149), (cx + 86, cy - 149), (cx + 172, cy), (cx + 86, cy + 149), (cx - 86, cy + 149)]
    g.add(f'<path d="M{" L".join(f"{x} {y}" for x, y in six)}Z" fill="#d9dce6" {EDGE} stroke-linejoin="round"/>')
    g.disc(cx, cy, 138, "#c3c8d8", EDGE)
    g.disc(cx, cy, 118, "#f2f4fa", EDGE)
    g.add(f'<path d="M{cx - 13} {cy - 117}A13 13 0 0 0 {cx + 13} {cy - 117}Z" fill="{sh.INK}"/>')
    g.text(cx + 200, cy - 122, "notch at the top", 22, GRAY, "start")
    g.line([(cx + 192, cy - 122), (cx + 20, cy - 112)], GRAY, 2.5)
    pins = [cx + 23 * (i - 2.5) for i in range(6)]
    for i, dye in enumerate(bd.PLUG):
        turn = cy + 118 + 34 * min(i, 5 - i)  # the outer wires turn first, so that none cross
        cord(g, f"M{pins[i]} {cy + 20}V{cy + 60}C{pins[i]} {turn} {X[i]:.0f} {turn - 20} {X[i]:.0f} {down}", dye)
    g.rect(cx - 84, cy - 42, 168, 72, "#fff", 10, EDGE)
    for x in pins:
        g.rect(x - 7, cy - 14, 14, 44, "#e3c97a", 2, f'stroke="{sh.INK}" stroke-width="2"')


def probe(g, x, y, c):
    """A meter's probe, pointing down at a wire."""
    g.line([(x, y - 40), (x, y)], sh.INK, 7)
    g.rect(x - 13, y - 138, 26, 102, c, 9, EDGE)


def card(g, x, y, probes, see, means, holes):
    g.rect(x, y, 602, 210, "#fff", 18, EDGE)
    for px, c, i in zip((x + 70, x + 150), probes, (4, 5)):
        dye = bd.PLUG[i]
        cord(g, f"M{px} {y + 158}V{y + 186}", dye, 17)
        g.text(px + 24, y + 176, str(i + 1), 24, sh.INK, weight=800)
        probe(g, px, y + 154, c)
    for i, (t, size, c, weight) in enumerate(((see, 23, GRAY, 600), (means, 30, sh.INK, 800), (holes, 25, sh.INK, 700))):
        g.text(x + 208, y + (50, 104, 154)[i], t, size, c, "start", weight)


def picture(leads):
    g = sh.Svg(W, 1292, "The six wires of each button: what they are and which hole on the main board they go in")
    g.rect(0, 0, W, g.h, "#fff")
    g.text(PAD, 64, "Both buttons: which wire goes where", 44, sh.INK, "start", 800)
    g.text(PAD, 112, "Look at the back of a button. The wires count from the left.", 24, GRAY, "start", 500)
    back(g, W / 2, 312, 566)
    for i, (dye, job) in enumerate(zip(bd.PLUG, JOBS)):
        g.disc(X[i], 566, 29, drawing.DYE[dye], EDGE)
        g.text(X[i], 566, str(i + 1), 30, weight=800)
        g.text(X[i], 618, dye, 24, sh.INK, weight=800)
        for j, t in enumerate(job):
            g.text(X[i], 650 + 27 * j, t, 21, GRAY, weight=600)
    y = 708
    for name, tint in (("READ", "#eafbe9"), ("MODE", "#e9f1ff")):
        g.rect(0, y, W, 44, sh.INK)
        g.text(PAD, y + 23, f"{name} button", 25, "#fff", "start", 800)
        g.text(PAD + 200, y + 23, "holes on the main board", 21, "#ffe14d", "start")
        g.rect(0, y + 44, W, 66, tint)
        for x, ld in zip(X, (ld for ld in leads if ld.group == f"{name} button")):
            t = " or ".join(ld.holes()).replace("-", sh.MINUS)
            g.text(x, y + 78, t, 34 if len(t) < 6 else 24, sh.INK, weight=800)
        y += 118
    y += 30
    g.text(PAD, y, "Is your black wire + or \u2212? Find out before you solder it.", 32, sh.INK, "start", 800)
    g.text(PAD, y + 40, "Set the meter to diode. Touch wires 5 and 6 with the probes. A 3 V coin cell works too: its + side is the red probe.", 22, GRAY, "start", 500)
    shared = [[ld.holes()[i].replace("-", sh.MINUS) for ld in leads if len(ld.holes()) == 2] for i in (0, 1)]
    red, black = "#e5352b", "#33364a"
    card(g, PAD, y + 72, (red, black), "Red glows, or the meter reads:", "black is \u2212", f"Solder it in {' and '.join(shared[1])}")
    card(g, W - PAD - 602, y + 72, (black, red), "Only with the probes swapped:", "black is +", f"Solder it in {' and '.join(shared[0])}")
    return g.done()

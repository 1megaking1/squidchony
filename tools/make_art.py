#!/usr/bin/env python3
"""
Draw all the chrono's artwork and pack it for the screen and the phone page.

    python3 tools/make_art.py            rewrite firmware/squidchrony/art.{h,cpp}, the art and
                                         fonts inside web/chrono-remote.html, and web/icon.png
    python3 tools/make_art.py --page     only the page

The squid, its moods and its growth stages are in tools/art/squid.py, the paint in splat.py and
the little icons in icons.py. The ink colours are below. Needs Pillow and numpy; the results are
committed, so nothing else does. After changing the page, run tools/make_web_header.py too.

Fonts (SIL Open Font License, licences in tools/art/fonts): Titan One and Fredoka.
"""
import base64
import io
import json
import pathlib
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "art"))
import splat  # noqa: E402
import squid  # noqa: E402
from icons import ICONS  # noqa: E402

FIRMWARE = ROOT / "firmware" / "squidchrony"
PAGE = ROOT / "web" / "chrono-remote.html"
ICON = ROOT / "web" / "icon.png"
MARK = ("<!-- art:begin (made by tools/make_art.py) -->", "<!-- art:end -->")
FONTS = ROOT / "tools" / "art" / "fonts"
TITAN = FONTS / "titan-one-latin-400-normal.woff2"
FREDOKA = FONTS / "fredoka-latin-600-normal.woff2"

# ---- ink colours: key, name, body, tentacle tips, third
INKS = [
    ("bubblegum", "Bubblegum", "#ff4fb6", "#c4ff2e", "#2fe6ff"),
    ("fizz", "Orange Fizz", "#ff8a1f", "#4d8bff", "#ffe62e"),
    ("grape", "Grape Soda", "#a866ff", "#ffe12e", "#3dffb0"),
    ("razz", "Blue Razz", "#25b6ff", "#ff4fb6", "#c4ff2e"),
    ("melon", "Melon", "#24e39a", "#ff6f91", "#ffe62e"),
]
DEEP = {  # the first ink, dark enough to draw and write with on white (phone page, light version)
    "bubblegum": "#c4127f", "fizz": "#b84a00", "grape": "#7b2fe0", "razz": "#0070b0", "melon": "#007f55"}
UI = {"BG": "#1b0f45", "SPECK": "#2a1b66", "CARD": "#35257c", "CARD_LIT": "#4a37a3", "LINE": "#120833",
      "TEXT": "#ffffff", "DIM": "#c3b5f2", "RED": "#ff4d5e", "GOLD": "#ffd640", "DARK": "#1a0a3a"}
LETTERS = ".oahstcCpkwrgGeE"  # colour numbers in a frame, 0 to 15

GROWTH = {  # stage: what it is called, and how many shots it has to hear to get there
    "egg": ("Egg", 0), "hatchling": ("Hatchling", 1), "squirt": ("Squirt", 25),
    "sharpshooter": ("Sharpshooter", 100), "royalty": ("Squid Royalty", 500)}
STAGES = list(GROWTH)
POSES = {  # how each pose is drawn; the egg has its own version of every one
    "IDLE_A": dict(), "IDLE_B": dict(squash=1, lean=0.4, sway=0.9),
    "BLINK": dict(eyes="blink"), "LOOK": dict(eyes="look", lean=1.8),
    "WAVE_A": dict(eyes="happy", mouth="open", arms=("down", "wave")), "WAVE_B": dict(eyes="happy", mouth="open", arms=("down", "up"), lean=1.6),
    "LISTEN": dict(eyes="look", mouth="flat", arms=("down", "ear"), lean=1.8), "LISTEN_BLINK": dict(eyes="blink", mouth="flat", arms=("down", "ear"), lean=1.8),
    "HAPPY_A": dict(eyes="happy", mouth="open", arms=("up", "up"), lift=1.5), "HAPPY_B": dict(eyes="happy", mouth="open", arms=("out", "out"), squash=2, sway=1),
    "DANCE_L": dict(eyes="happy", mouth="cat", arms=("up", "hip"), lean=-2.2, sway=-2), "DANCE_R": dict(eyes="happy", mouth="cat", arms=("hip", "up"), lean=2.2, sway=2),
    "DIZZY_A": dict(eyes="dizzy", mouth="wavy", arms=("out", "out"), lean=-1.8), "DIZZY_B": dict(eyes="dizzy", mouth="wavy", arms=("out", "out"), lean=1.8, sway=1.2),
    "CONFUSED": dict(eyes="wide", mouth="oh", arms=("down", "hip"), lean=-1.4),
    "SLEEP_A": dict(eyes="sleep", mouth="flat", squash=2, lean=2), "SLEEP_B": dict(eyes="sleep", mouth="oh", squash=1, lean=1.6),
    "TIRED_A": dict(eyes="tired", mouth="wavy", squash=2, lean=2.4), "TIRED_B": dict(eyes="tired", mouth="flat", squash=1, lean=2.2, sway=0.6),
    "STAR": dict(eyes="star", mouth="open", arms=("up", "up"), lift=1.5),
}
EGG_POSES = {
    "BLINK": dict(lean=0.4), "LOOK": dict(lean=-0.4), "WAVE_A": dict(lean=0.8), "WAVE_B": dict(lean=-0.8), "HAPPY_A": dict(lean=1.1, crack=1),
    "HAPPY_B": dict(lean=-1.1, crack=1), "DANCE_L": dict(lean=-1.4, crack=2), "DANCE_R": dict(lean=1.4, crack=2),
    "DIZZY_A": dict(lean=-1.2), "DIZZY_B": dict(lean=1.2), "CONFUSED": dict(lean=0.8), "STAR": dict(crack=2),
}


def frames():
    out = {}
    for st in STAGES:
        for name, kw in POSES.items():
            g = squid.egg(**EGG_POSES.get(name, {})) if st == "egg" else squid.squid(st, **kw)
            out[st, name] = ["".join(r) for r in g]
    return out


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def c565(c):
    r, g, b = rgb(c) if isinstance(c, str) else c
    return f"0x{(r >> 3) << 11 | (g >> 2) << 5 | b >> 3:04X}"


def palette(ink):
    """The 16 colours a frame uses, for one ink pack."""
    a, b, c = map(rgb, ink[2:5])
    dark, white = rgb("#1b0e42"), (255, 255, 255)
    pinkish = a[0] > 200 and a[2] > 120
    look = {".": (0, 0, 0), "o": rgb("#1a0b3e"), "a": a, "h": mix(a, white, 0.5), "s": mix(a, dark, 0.27), "t": b, "c": c,
            "C": mix(c, dark, 0.3), "p": rgb("#ffb08a") if pinkish else rgb("#ff7fa8"), "k": rgb("#1a0a3a"), "w": white,
            "r": rgb("#ff5a78"), "g": rgb("#ffd640"), "G": rgb("#e8a01e"), "e": rgb("#fff6e2"), "E": rgb("#e0cfd8")}
    return [look[k] for k in LETTERS]


# ---- packing masks: 00-3F skip n+1 pixels, 40-7F fill n+1 pixels, 80-FF one pixel, 7-bit opacity
def pack(m):
    out = bytearray()
    for row in np.rint(np.asarray(m) * 127).astype(int):
        i, w = 0, len(row)
        while i < w:
            v, j = row[i], i
            if v in (0, 127):
                while j < w and row[j] == v and j - i < 64:
                    j += 1
                out.append((0x40 if v else 0) | (j - i - 1))
                i = j
            else:
                out.append(0x80 | v)
                i += 1
    return bytes(out)


def make_font(path, size, chars, edge=0, tighten=0):
    """(glyphs, data, edge glyphs, edge data, height of a capital). y is measured from the top of a capital;
    the letters move `tighten` pixels closer together."""
    font = ImageFont.truetype(str(path), size)
    cap_top, cap_bottom = font.getbbox("H")[1], font.getbbox("H")[3]

    def draw(ch, stroke):
        x0, y0, x1, y1 = font.getbbox(ch, stroke_width=stroke)
        if x1 <= x0 or y1 <= y0:
            return None
        im = Image.new("L", (x1 - x0, y1 - y0))
        ImageDraw.Draw(im).text((-x0, -y0), ch, fill=255, font=font, stroke_width=stroke)
        a = np.asarray(im) / 255
        return a, x0, y0 - cap_top

    def build(stroke):
        glyphs, data = [], bytearray()
        for ch in chars:
            got = draw(ch, stroke)
            adv = round(font.getlength(ch)) - tighten
            if got is None:
                glyphs.append((len(data), 0, 0, 0, 0, adv))
                continue
            a, x, y = got
            glyphs.append((len(data), a.shape[1], a.shape[0], x, y, adv))
            data += pack(a)
        assert len(data) < 65536, (path.name, size, len(data))
        return glyphs, bytes(data)

    return build(0), build(edge) if edge else None, cap_bottom - cap_top


ASCII = [chr(c) for c in range(32, 127)]
FONT_LIST = {  # name: font, pixels, characters, outline, tighten
    "BIG": (TITAN, 80, list("0123456789"), 5, 1),
    "WORD": (TITAN, 43, [chr(c) for c in range(32, 91)], 4),
    "MID": (TITAN, 24, ASCII, 0),
    "TXT": (FREDOKA, 18, ASCII, 0),
    "TINY": (FREDOKA, 14, ASCII, 0),
}


def masks():
    """Paint shapes for the 320 x 240 screen."""
    return {
        "SPLATS": [splat.mask(splat.splat, 216, 106, s, core=0.68) for s in (5, 6, 11, 13, 1)],
        "CARDS": [splat.mask(splat.puddle, 104, 40, s, r=12) for s in (0, 1, 2)],
        "PANEL": [splat.mask(splat.puddle, 316, 80, 4, r=16, wobble=1.4)],
        "DRIPS": [splat.mask(splat.drips, 320, 30, 3, 19, 12)],
        "FLOOR": [splat.mask(splat.splat, 100, 26, 8, arms=9, core=0.8, margin=1)],
        "POPS": [splat.mask(splat.splat, 60, 60, s, arms=9, core=0.5) for s in (21, 24, 27)],
        "BURST": [splat.mask(splat.splat, 104, 112, s, arms=13, core=0.62) for s in (31, 33, 36)],
        "SPECKS": [splat.mask(splat.speckles, 320, 240, 9, 46, ss=3)],
        "TANK": [splat.mask(splat.puddle, 34, 16, 0, r=5, wobble=0.0)],
        "TANK_IN": [splat.mask(splat.puddle, 28, 10, 0, r=3, wobble=0.0)],
        "PILL": [splat.mask(splat.puddle, 24, 24, 0, r=11.2, wobble=0.0)],
    }


def write_firmware():
    h, c = [], []
    size = 0

    def array(name, data):
        nonlocal size
        size += len(data)
        rows = [",".join(map(str, data[i:i + 40])) for i in range(0, len(data), 40)]
        c.append(f"static const uint8_t {name}[] = {{\n" + ",\n".join(rows) + "};")

    icon = home_icon()
    size += len(icon)
    ink_rows = []
    for ink in INKS:
        pal = ", ".join(c565(v) for v in palette(ink))
        ink_rows.append(f'    {{"{ink[0]}", "{ink[1]}", {{{", ".join(c565(v) for v in ink[2:5])}}}, {{{pal}}}}},')
    fr = frames()
    seen, table = {}, []
    for st in STAGES:
        row = []
        for pose in POSES:
            rows = fr[st, pose]
            data = bytes(LETTERS.index(r[i]) << 4 | LETTERS.index(r[i + 1]) for r in rows for i in range(0, squid.W, 2))
            if data not in seen:
                seen[data] = f"frame{len(seen)}"
                array(seen[data], data)
            row.append(seen[data])
        table.append("    {" + ", ".join(row) + "},")
    icon_rows = []
    for name, rows in ICONS.items():
        w = max(map(len, rows))
        array(f"icon_{name}", bytes(LETTERS.index(ch) for r in rows for ch in r.ljust(w, ".")))
        icon_rows.append(f"    {{{w}, {len(rows)}, icon_{name}}},")
    mask_lines = []
    for name, group in masks().items():
        for i, m in enumerate(group):
            array(f"{name.lower()}{i}", pack(m))
        items = ", ".join(f"{{{m.shape[1]}, {m.shape[0]}, {name.lower()}{i}}}" for i, m in enumerate(group))
        mask_lines.append(f"const Mask {name}[{len(group)}] = {{{items}}};")
        h.append(f"extern const Mask {name}[{len(group)}];")
    font_lines = []
    for name, (path, px, chars, edge, *tighten) in FONT_LIST.items():
        plain, outlined, cap = make_font(path, px, chars, edge, *tighten)
        for tag, part in (("", plain), ("_edge", outlined)):
            if part:
                array(f"{name.lower()}{tag}_data", part[1])
                c.append(f"static const Glyph {name.lower()}{tag}_glyphs[] = {{" + ", ".join("{%d,%d,%d,%d,%d,%d}" % g for g in part[0]) + "};")
        low = name.lower()
        rest = f"{low}_edge_glyphs, {low}_edge_data" if outlined else "nullptr, nullptr"
        font_lines.append(f"const Font {name} = {{{ord(chars[0])}, {ord(chars[-1])}, {cap}, {low}_glyphs, {low}_data, {rest}}};")
        h.append(f"extern const Font {name};  // capitals {cap} px tall")
    head = "// Generated by tools/make_art.py. Do not edit by hand.\n"
    (FIRMWARE / "art.h").write_text(head + f"""// The squid, the paint, the fonts and the ink colours for the screen.
#pragma once
#include <stdint.h>

namespace art {{

// A soft-edged shape. Bytes: 00-3F skip n+1 pixels, 40-7F fill n+1 pixels, 80-FF one pixel with
// 7-bit opacity. Rows follow each other without gaps.
struct Mask {{
  int16_t w, h;
  const uint8_t* data;
}};
struct Glyph {{
  uint16_t data;  // where its mask starts in the font's data
  uint8_t w, h;
  int8_t x, y;  // from the pen and from the top of a capital letter
  uint8_t adv;
}};
struct Font {{
  uint8_t first, last;  // characters
  int8_t cap;           // height of a capital
  const Glyph* glyphs;
  const uint8_t* data;
  const Glyph* edge_glyphs;  // the same letters grown outwards, for outlines (or null)
  const uint8_t* edge_data;
}};
struct Icon {{
  uint8_t w, h;
  const uint8_t* px;  // one colour number per pixel
}};
struct Ink {{
  const char *key, *name;
  uint16_t ink[3];
  uint16_t pal[16];  // colour numbers used by frames and icons; 0 is see-through
}};

constexpr int FRAME_W = {squid.W}, FRAME_H = {squid.H};  // two pixels per byte
enum Stage : uint8_t {{ {", ".join(s.upper() for s in STAGES)}, STAGE_N }};
enum Pose : uint8_t {{ {", ".join(POSES)}, POSE_N }};
enum IconId : uint8_t {{ {", ".join("I_" + n.upper() for n in ICONS)}, ICON_N }};
constexpr int INK_N = {len(INKS)};

{chr(10).join(f"constexpr uint16_t {k} = {c565(v)};" for k, v in UI.items())}

extern const uint8_t* const FRAMES[STAGE_N][POSE_N];
extern const char* const STAGE_NAME[STAGE_N];
extern const uint32_t STAGE_START[STAGE_N];  // shots it has to hear to get there
extern const Icon ICONS[ICON_N];
extern const Ink INKS[INK_N];
{chr(10).join(h)}
extern const uint8_t HOME_ICON_PNG[];  // 180 x 180, for the phone's home screen
extern const unsigned HOME_ICON_PNG_LEN;

}}  // namespace art
""")
    (FIRMWARE / "art.cpp").write_text(head + '#include "art.h"\n\nnamespace art {\n\n' + "\n".join(c) + f"""

const uint8_t* const FRAMES[STAGE_N][POSE_N] = {{
{chr(10).join(table)}
}};
const char* const STAGE_NAME[STAGE_N] = {{{", ".join(f'"{GROWTH[k][0]}"' for k in STAGES)}}};
const uint32_t STAGE_START[STAGE_N] = {{{", ".join(str(GROWTH[k][1]) for k in STAGES)}}};
const Icon ICONS[ICON_N] = {{
{chr(10).join(icon_rows)}
}};
const Ink INKS[INK_N] = {{
{chr(10).join(ink_rows)}
}};
{chr(10).join(mask_lines)}
{chr(10).join(font_lines)}
const uint8_t HOME_ICON_PNG[] = {{
{(","+chr(10)).join(",".join(map(str, icon[i:i + 40])) for i in range(0, len(icon), 40))}
}};
const unsigned HOME_ICON_PNG_LEN = sizeof HOME_ICON_PNG;

}}  // namespace art
""")
    print(f"art.cpp: {len(seen)} squid frames, {size / 1024:.0f} KB in flash, {(FIRMWARE / 'art.cpp').stat().st_size / 1024:.0f} KB of source")


def home_icon(size=180):
    """The squid on a splat, for the phone's home screen (/apple-touch-icon.png)."""
    ink = INKS[0]
    im = Image.new("RGB", (size, size), UI["BG"])
    for colour, seed, scale, x, y in ((ink[3], 31, 1.06, -0.03, -0.03), (ink[4], 21, 0.4, 0.66, 0.02)):
        n = round(size * scale)
        shape = splat.mask(splat.splat, n, n, seed, arms=12, core=0.66)
        im.paste(Image.new("RGB", (n, n), colour), (round(size * x), round(size * y)), Image.fromarray(np.uint8(np.asarray(shape) * 255)))
    pal, k = palette(ink), 4
    x0, y0 = (size - squid.W * k) // 2, (size - squid.H * k) // 2 + 6
    draw = ImageDraw.Draw(im)
    for j, row in enumerate(frames()["squirt", "HAPPY_A"]):
        for i, ch in enumerate(row):
            if ch != ".":
                draw.rectangle((x0 + i * k, y0 + j * k, x0 + i * k + k - 1, y0 + j * k + k - 1), fill=pal[LETTERS.index(ch)])
    out = io.BytesIO()
    im.quantize(64).save(out, "PNG", optimize=True)
    return out.getvalue()


def write_page():
    """Put the same squid, inks, paint and fonts into the phone page, between its two art markers."""
    fr = frames()
    seen, table = {}, []
    for st in STAGES:
        table.append([seen.setdefault("".join(fr[st, pose]), len(seen)) for pose in POSES])
    art = {
        "w": squid.W, "h": squid.H, "letters": LETTERS, "names": [GROWTH[k][0] for k in STAGES],
        "starts": [GROWTH[k][1] for k in STAGES], "poses": list(POSES), "table": table,
        "icons": {k: v for k, v in ICONS.items()},
        "inks": [{"key": i[0], "name": i[1], "ink": i[2:5], "deep": DEEP[i[0]], "pal": ["#%02x%02x%02x" % tuple(c) for c in palette(i)]} for i in INKS],
        "splats": [splat.path(splat.splat, 216, 106, n, step=1.6, core=0.68) for n in (5, 6, 11, 13, 1)],
        "burst": splat.path(splat.splat, 104, 112, 31, step=1.6, arms=13, core=0.62),
        "drips": splat.path(splat.drips, 320, 30, 3, 19, 12, step=1.2, digits=1),
        "frames": list(seen),
    }
    fonts = "".join(
        f"@font-face {{ font-family: '{name}'; font-weight: {weight}; font-display: block; "
        f"src: url(data:font/woff2;base64,{base64.b64encode(path.read_bytes()).decode()}) format('woff2'); }}\n"
        for name, weight, path in (("Titan One", 400, TITAN), ("Fredoka", 600, FREDOKA)))
    block = (f"{MARK[0]}\n<style>\n{fonts}</style>\n<script>\nconst ART = {json.dumps(art, separators=(',', ':'))};\n</script>\n{MARK[1]}")
    html = PAGE.read_text(encoding="utf-8")
    a, z = html.index(MARK[0]), html.index(MARK[1]) + len(MARK[1])
    PAGE.write_text(html[:a] + block + html[z:], encoding="utf-8")
    ICON.write_bytes(home_icon())
    print(f"{PAGE.name}: {len(seen)} squid frames and 2 fonts, {len(block) / 1024:.0f} KB")


if __name__ == "__main__":
    if "--page" not in sys.argv[1:]:
        write_firmware()
    write_page()

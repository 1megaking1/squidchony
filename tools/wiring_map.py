"""
Draws the wiring maps for the chrono's two solderable breadboards, and checks them first.

    python3 tools/wiring_map.py            check both boards, then write docs/wiring/*.svg and the tables in docs/wiring.md
    python3 tools/wiring_map.py --check    the same checks, and fail if anything written is out of date (CI runs this)

wiring/boards.py holds the two boards: every part, the holes it sits in, every wire. To move something, change it there.
wiring/checks.py follows the copper to compare it with the schematic, and makes sure nothing overlaps.
wiring/drawing.py, tables.py, buttons.py and stack.py make the pictures; wiring/shapes.py draws the parts.
"""
import pathlib
import sys

from wiring import boards, buttons, checks, drawing, stack, tables

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "wiring"
DOC = ROOT / "docs" / "wiring.md"
CONFIG = ROOT / "firmware" / "squidchrony" / "config.h"

FIRMWARE = {  # pin in config.h -> something on the main board that must reach it
    "PIN_RADAR_ADC": "Signal", "PIN_BATT_ADC": "R19.2", "PIN_SPI_MISO": "Screen MISO", "PIN_TFT_CS": "Screen TCS",
    "PIN_SPI_SCK": "Screen SCK", "PIN_SPI_MOSI": "Screen MOSI", "PIN_TFT_DC": "Screen DC", "PIN_TFT_RST": "Screen RST",
    "PIN_TFT_BL": "Screen Lite", "PIN_SD_CS": "Screen SDCS", "PIN_BTN_READ": "READ switch", "PIN_BTN_MODE": "D2.A",
    "PIN_READ_BLUE": "READ blue", "PIN_READ_GREEN": "READ green", "PIN_READ_RED": "READ red",
    "PIN_MODE_BLUE": "MODE blue", "PIN_MODE_GREEN": "MODE green", "PIN_MODE_RED": "MODE red",
    "PIN_POWER_HOLD": "R12.1", "PIN_RADAR_EN": "Radar on",
}

SUB = ("Parts side. Every part is drawn at its real size and shape, turned the way it goes in.",
       "Holes are row, then letter: 23A is row 23, column A. In each row, A\u2013E are joined and F\u2013J are joined.")
BATTERY, FIVE, GROUND, SIGNAL = ("#ff3b30", "battery"), ("#ff9500", "5 V"), ("#8b93a7", "ground"), ("#32d74b", "signal")
SLEEVE = ("#ffe14d", "slip insulation on this leg")
KEY_MAIN = (BATTERY, FIVE, ("#ffd60a", "3.3 V"), GROUND, SIGNAL, ("#64d2ff", "switches, on/off control"), ("#ff6bcb", "button lights"),
            ("#a8a4ff", "screen"))
KEY_RADAR = (BATTERY, ("#ff9500", "quiet 5 V"), GROUND, SIGNAL, ("#64d2ff", "on/off control"), ("#bf5af2", "2.5 V reference"), SLEEVE)
NOTES_MAIN = (
    ("Q1 and U2 lie flat, past the left edge, metal side up.", "Q1's metal carries the battery. Cover both with tape."),
    ("C11 and C12 lie on their sides.", "Bend the legs before you solder. A dab of hot glue underneath stops them rattling."),
    ("R12, D2 and D3 stand on one end,", "with the other leg bent over. On D2 and D3 the band is at the top."),
    ("Each button's black wire (6) goes in the + rail or the \u2212 rail,", "depending on how the button is made. The guide has a one-minute test. Until then, leave it loose."),
    ("The Pico goes in last,", "after the meter checks. Nothing sits underneath it."),
)
NOTES_RADAR = (
    ("The radar plugs in last, in the dashed square.", "That's the middle of the case, right over the barrel. Only four wires run under it: W1, W10, W14 and W16.",
     "Put a bit of foam between its metal can and the board to hold it level."),
    ("V, S and G are the radar's 3-pin socket.", "V = VCC (27G), S = IF, the signal (28G), G = GND (29G). Check these against the names printed on your radar",
     "before you plug it in: the wrong way round would damage it. Its gold squares face out, away from the board."),
    ("Q2 lies flat, past the left edge, metal side up.", "Its metal carries battery power too. Cover it with tape and keep the copper foil away from it."),
    ("C15 and C18 lie on their sides; C4 and C19 stand up.", "R7, R8 and R16 stand on one end, with the other leg bent over."),
    ("C20 lies on top of U1:", "one leg to pin 8, the other to pin 4."),
    ("W18 is the only wire on the back,", "from 21D to 22G, because U1 is in the way on this side."),
)
BOARDS = (  # maker, file name, title, extras for the drawing
    (boards.main_board, "main-board", "Main board", dict(notes=NOTES_MAIN, key=KEY_MAIN)),
    (boards.radar_board, "radar-board", "Radar board", dict(notes=NOTES_RADAR, key=KEY_RADAR)),
)


def main():
    write = "--check" not in sys.argv[1:]
    failed = False
    doc = DOC.read_text()
    both = boards.main_board(), boards.radar_board()
    pictures = {"stack": stack.picture(*both), "buttons": buttons.picture(both[0][3])}
    for t in checks.between(*both):
        print("Between the boards:", t)
        failed = True
    for make, name, title, extra in BOARDS:
        b, parts, wires, leads, nets = make()
        problems, sleeve = checks.wiring(b, parts, wires, leads, nets)
        if not problems:
            problems = checks.space(b, parts, wires, leads)[0]
            if make is boards.main_board:
                problems += checks.firmware_pins(b, parts, wires, leads, CONFIG.read_text(), FIRMWARE)
        print(f"{title}: {len(parts)} parts, {len(wires)} jumpers, {len(leads)} wires off the board:",
              "OK" if not problems else "PROBLEMS")
        for t in problems:
            print("   -", t)
            failed = True
        pictures[name] = drawing.board_map(b, parts, wires, leads, sleeve, title, SUB, **extra)
        pictures[f"{name}-parts"] = tables.picture(b, parts, wires, sleeve, title)
        begin, end = f"<!-- {name}:begin -->", f"<!-- {name}:end -->"
        if doc.count(begin) != 1 or doc.count(end) != 1:
            sys.exit(f"{DOC.relative_to(ROOT)} needs one {begin} ... {end} block")
        doc = f"{doc.split(begin)[0]}{begin}\n{tables.markdown(b, parts, wires, leads, nets, sleeve)}\n{end}{doc.split(end)[1]}"
    for name, svg in pictures.items():
        path = OUT / f"{name}.svg"
        if write:
            OUT.mkdir(parents=True, exist_ok=True)
            path.write_text(svg)
        elif not path.exists() or path.read_text() != svg:
            print(f"   - {path.relative_to(ROOT)} is out of date: run python3 tools/wiring_map.py")
            failed = True
    if write:
        DOC.write_text(doc)
    elif DOC.read_text() != doc:
        print(f"   - the tables in {DOC.relative_to(ROOT)} are out of date: run python3 tools/wiring_map.py")
        failed = True
    sys.exit(failed)


if __name__ == "__main__":
    main()

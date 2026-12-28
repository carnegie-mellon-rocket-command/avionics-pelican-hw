#!/usr/bin/env python3
"""Refresh positions and rotations in jlcpcb/CPL.csv from the board.

Run with KiCad's Python. Keeps the CPL's list of designators, so add or remove
rows by hand when parts change. Then run check_cpl.py.
"""
import csv
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent.parent
# Degrees to add to KiCad's rotation where JLC's zero orientation differs.
OFFSETS = {
    "C74715": -90,   # NDS7002A
    "C144153": 180,  # DMG2305UX
    "C919459": 180,  # TPS61023
    "C570857": -90,  # EA3036C
    "C141836": 180,  # TLV62569
    "C3235557": -90, # TPS2116
    "C434449": 180,  # SZYY0402YG LED (bottom side)
}

with (ROOT / "jlcpcb/BOM.csv").open() as f:
    lcsc = {d: r["LCSC Part #"] for r in csv.DictReader(f) for d in r["Designator"].split(",")}
with (ROOT / "jlcpcb/CPL.csv").open() as f:
    refs = [r["Designator"] for r in csv.DictReader(f)]
board = pcbnew.LoadBoard(str(ROOT / "pelican.kicad_pcb"))
footprints = {f.GetReference(): f for f in board.GetFootprints()}

with (ROOT / "jlcpcb/CPL.csv").open("w", newline="") as f:
    out = csv.writer(f)
    out.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
    for ref in refs:
        fp = footprints[ref]
        pos = fp.GetPosition()
        rotation = (fp.GetOrientationDegrees() + OFFSETS.get(lcsc[ref], 0)) % 360
        out.writerow([ref, round(pos.x / 1e6, 4), round(-pos.y / 1e6, 4),
                      "Bottom" if fp.IsFlipped() else "Top", float(rotation)])

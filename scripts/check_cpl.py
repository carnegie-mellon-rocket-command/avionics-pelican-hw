#!/usr/bin/env python3
"""Check jlcpcb/CPL.csv rotations against JLC (EasyEDA) library footprints.

Run from anywhere with KiCad's Python:
  /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 scripts/check_cpl.py

Read-only: it reports mismatches and never edits the CPL. Reference footprints
are cached per LCSC number, so each one is downloaded once. JLC's assembly
preview is still the final word.
"""
import argparse
import csv
import json
import math
import subprocess
import sys
import time
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent.parent
URL = "https://easyeda.com/api/products/{}/components?version=6.4.19.5"
# Pads named by function -> datasheet pin number (SOT-23 MOSFETs).
ALIASES = {"G": "1", "S": "2", "D": "3"}
FIT_MM = 0.6      # worst mean pad error still counted as a match
MARGIN_MM = 0.15  # the runner-up angle must be this much worse


class Blocked(Exception):
    pass


def polarity_numbers(shapes):
    """Map a diode's JLC pin numbers to KiCad's (1 = cathode, 2 = anode).

    Some JLC parts number the anode as 1, so go by pin name.
    """
    kicad = {"K": "1", "-": "1", "A": "2", "+": "2"}
    found = {}
    for shape in shapes:
        if shape.startswith("P~"):
            parts = shape.split("^^")
            found[parts[0].split("~")[3]] = kicad.get(parts[3].split("~")[4])
    return found if sorted(map(str, found.values())) == ["1", "2"] else {}


def reference_pads(lcsc, cache, offline, delay):
    """Return [(pad, x, y)] in mm, y up, at JLC's zero rotation, or None."""
    path = cache / f"{lcsc}.json"
    if not path.exists():
        if offline:
            return None
        time.sleep(delay)
        # curl, because KiCad's Python has no CA certificates.
        r = subprocess.run(["curl", "-sS", "--fail", "--max-time", "30", URL.format(lcsc)],
                           capture_output=True)
        if r.returncode:
            raise Blocked(r.stderr.decode().strip())
        path.write_bytes(r.stdout)
    result = json.loads(path.read_text())["result"]
    data = result["packageDetail"]["dataStr"]
    numbers = polarity_numbers(result.get("dataStr", {}).get("shape", []))
    pads = []
    for shape in data["shape"]:
        if shape.startswith("PAD~"):
            f = shape.split("~")
            # EasyEDA units are 10 mil, y down.
            pads.append((numbers.get(f[8], f[8]), float(f[2]) * 0.254, -float(f[3]) * 0.254))
    return pads


def center(pads):
    xs = [p[1] for p in pads]
    ys = [p[2] for p in pads]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    return [(n, x - cx, y - cy) for n, x, y in pads]


def fit(ref, board, bottom):
    """Return (angle or None, errors by angle, matched_by_name).

    angle is the CCW rotation seen from the top. Bottom parts are mirrored in x
    before rotating.
    """
    ref, board = center(ref), center(board)
    names = {n for n, _, _ in board}
    by_name = sum(n in names for n, _, _ in ref) >= 0.6 * len(ref)
    errors = {}
    for angle in (0, 90, 180, 270):
        c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        total, count = 0.0, 0
        for name, x, y in ref:
            if bottom:
                x = -x
            p = (x * c - y * s, x * s + y * c)
            targets = [(u, v) for n, u, v in board if n == name or not by_name]
            if targets:
                total += min(math.dist(p, t) for t in targets)
                count += 1
        errors[angle] = total / count if count else math.inf
    first, second = sorted(errors, key=errors.get)[:2]
    ok = errors[first] <= FIT_MM and errors[second] - errors[first] >= MARGIN_MM
    return (first if ok else None), errors, by_name


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pcb", type=Path, default=ROOT / "pelican.kicad_pcb")
    ap.add_argument("--cpl", type=Path, default=ROOT / "jlcpcb/CPL.csv")
    ap.add_argument("--bom", type=Path, default=ROOT / "jlcpcb/BOM.csv")
    ap.add_argument("--cache", type=Path, default=Path.home() / ".cache/check_cpl")
    ap.add_argument("--offline", action="store_true", help="use cached footprints only")
    ap.add_argument("--delay", type=float, default=30, help="seconds between downloads")
    args = ap.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)

    with args.bom.open() as f:
        lcsc = {d: r["LCSC Part #"] for r in csv.DictReader(f) for d in r["Designator"].split(",")}
    with args.cpl.open() as f:
        rows = list(csv.DictReader(f))
    board = pcbnew.LoadBoard(str(args.pcb))
    footprints = {f.GetReference(): f for f in board.GetFootprints()}

    offline = args.offline
    results = {k: [] for k in ("WRONG", "CHECK BY EYE", "NOT CHECKED", "OK")}
    for row in rows:
        ref_des, rot = row["Designator"], float(row["Rotation"]) % 360
        fp, part = footprints.get(ref_des), lcsc.get(ref_des)
        if fp is None or part is None:
            results["NOT CHECKED"].append(f"{ref_des}: missing from board or BOM")
            continue
        try:
            pads = reference_pads(part, args.cache, offline, args.delay)
        except Blocked as e:
            print(f"Download refused, using cache only from here: {e}", file=sys.stderr)
            offline, pads = True, None
        except (ValueError, KeyError, TypeError):
            pads = None
        if not pads:
            results["NOT CHECKED"].append(f"{ref_des} ({part}): no reference footprint")
            continue
        mine = [(ALIASES.get(p.GetNumber(), p.GetNumber()), p.GetPosition().x / 1e6, -p.GetPosition().y / 1e6)
                for p in fp.Pads() if p.GetNumber()]
        bottom = fp.IsFlipped()
        angle, errors, by_name = fit(pads, mine, bottom)
        if angle is None:
            # Two equal best angles on a two-pad or symmetric part, or no fit.
            results["CHECK BY EYE"].append(
                f"{ref_des} ({part}): no single best angle, errors mm "
                + " ".join(f"{a}={e:.2f}" for a, e in errors.items()))
        elif bottom:
            # JLC's bottom-side sign convention is not confirmed yet.
            results["CHECK BY EYE"].append(
                f"{ref_des} ({part}): bottom side, CPL={rot:.0f}, "
                f"fit={angle} seen from top / {-angle % 360} seen from bottom")
        elif angle != rot:
            results["WRONG"].append(f"{ref_des} ({part}): CPL={rot:.0f}, should be {angle}")
        elif not by_name:
            results["CHECK BY EYE"].append(f"{ref_des} ({part}): shape matches, pin names do not")
        else:
            results["OK"].append(ref_des)

    for title, lines in results.items():
        print(f"\n{title} ({len(lines)})")
        if title == "OK":
            print("  " + " ".join(lines))
        else:
            print("\n".join("  " + line for line in lines))
    return 1 if results["WRONG"] or results["NOT CHECKED"] else 0


if __name__ == "__main__":
    sys.exit(main())

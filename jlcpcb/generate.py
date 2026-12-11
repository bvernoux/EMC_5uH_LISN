#!/usr/bin/env python3
"""Generate JLCPCB assembly files from the unmodified KiCad project.

Reads 5uH_LISN.kicad_sch, 5uH_LISN.kicad_pcb and jlcpcb/parts.csv and writes
jlcpcb/out/:
  jlc_bom.csv     parts assembled by JLCPCB (assembly = jlc)
  jlc_cpl.csv     placement of those parts
  hand_bom.csv    parts soldered by hand (assembly = hand)
  order_bom.csv   the same parts for a distributor BOM import, for 1 and 10 LISNs
  gerbers.zip     the upstream Gerber/drill files, zipped for upload

Every reference in the schematic and on the PCB must appear exactly once in
parts.csv, otherwise nothing is written. Output is deterministic.

Variants: variant_<name>.csv has the columns of parts.csv and replaces the
parts.csv lines of the references it lists. Each variant is written to
out/<name>/ (BOMs and placement only; the Gerber files are the same).

  python3 jlcpcb/generate.py          write out/ and all variants
  python3 jlcpcb/generate.py --check  fail if any file is stale

Only the Python standard library is used.
"""

import csv
import io
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCH = ROOT / "5uH_LISN.kicad_sch"
PCB = ROOT / "5uH_LISN.kicad_pcb"
GERBER_DIR = ROOT / "Gerber_IPC356_BOM_camset"
HERE = Path(__file__).resolve().parent
PARTS = HERE / "parts.csv"
OUT = HERE / "out"

ASSEMBLY = ("jlc", "jlc_tht", "hand", "dnp")
JLC = ("jlc", "jlc_tht")  # in the JLCPCB BOM and placement; jlc = SMD pads only, jlc_tht = THT pads only
PADS = {"jlc": {"smd"}, "jlc_tht": {"thru_hole"}}
GERBER_EXT = (".gtl", ".gbl", ".gto", ".gbo", ".gts", ".gbs", ".gtp", ".gbp", ".gm1", ".drl")


def search(pattern, text, what):
    m = re.search(pattern, text)
    if m is None:
        sys.exit(f"cannot parse {what}")
    return m


def natural_key(ref):
    m = search(r"([A-Za-z_]+)(\d*)", ref, f"reference '{ref}'")
    return (m.group(1), int(m.group(2) or 0), ref)


def read_schematic(path):
    """Return {ref: (value, footprint)} from the symbol_instances section."""
    text = path.read_text(encoding="utf-8")
    start = text.find("(symbol_instances")
    if start < 0:
        sys.exit(f"{path.name}: no symbol_instances section")
    refs = {}
    pattern = r'\(reference "([^"]+)"\) \(unit \d+\) \(value "([^"]*)"\) \(footprint "([^"]*)"\)'
    for ref, value, footprint in re.findall(pattern, text[start:]):
        if not ref.startswith("#"):
            refs[ref] = (value, footprint)
    return refs


def read_pcb(path):
    """Return {ref: dict(layer, x, y, rot, attrs, footprint)}."""
    text = path.read_text(encoding="utf-8")
    fps = {}
    for block in re.split(r"\n  \(footprint ", text)[1:]:
        ref = search(r'\(fp_text reference "([^"]+)"', block, "footprint reference").group(1)
        at = search(r"\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)", block, f"{ref} position")
        attr = re.search(r"\(attr ([^)]*)\)", block)
        fps[ref] = {
            "footprint": block.split('"')[1],
            "layer": search(r'\(layer "([^"]+)"\)', block, f"{ref} layer").group(1),
            "x": float(at.group(1)),
            "y": float(at.group(2)),
            "rot": float(at.group(3) or 0),
            "attrs": attr.group(1).split() if attr else [],
            "pad_types": set(re.findall(r'\n    \(pad "?[^" ]*"? (\w+)', block)),
        }
    return fps


def read_parts(path):
    with path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    for i, row in enumerate(rows, start=2):
        row["refs"] = row["refs"].split()
        row["src"] = f"{path.name}:{i}"
    return rows


def apply_variant(parts, variant):
    """Replace the parts.csv lines of every reference the variant lists."""
    errors = []
    replaced = set()
    for vrow in variant:
        i = vrow["src"]
        for ref in vrow["refs"]:
            line = next((r for r in parts if ref in r["refs"]), None)
            if line is None:
                errors.append(f"{i}: {ref} not in parts.csv")
            elif set(line["refs"]) - set(vrow["refs"]):
                errors.append(f"{i}: {ref} shares a parts.csv line with refs the variant does not list")
            else:
                replaced.add(id(line))
    return [r for r in parts if id(r) not in replaced] + variant, errors


def validate(sch, pcb, parts):
    errors = []
    seen = {}
    for row in parts:
        i = row["src"]
        if row["assembly"] not in ASSEMBLY:
            errors.append(f"{i}: assembly '{row['assembly']}' not in {ASSEMBLY}")
        if row["assembly"] in JLC and not re.fullmatch(r"C\d+", row["lcsc"]):
            errors.append(f"{i}: {row['assembly']} part needs an LCSC number")
        if row["assembly"] not in JLC and row["lcsc"]:
            errors.append(f"{i}: LCSC number only for assembly = {' or '.join(JLC)}")
        for ref in row["refs"]:
            if ref in seen:
                errors.append(f"{i}: {ref} already listed in {seen[ref]}")
            seen[ref] = i
            if ref not in sch:
                errors.append(f"{i}: {ref} not in schematic")
            elif sch[ref][0] != row["value"]:
                errors.append(f"{i}: {ref} value '{row['value']}' != schematic '{sch[ref][0]}'")
            if row["assembly"] in JLC:
                fp = pcb.get(ref)
                if fp is None:
                    errors.append(f"{i}: {ref} is a {row['assembly']} part but not on the PCB")
                elif fp["pad_types"] != PADS[row["assembly"]]:
                    # The upstream inductor footprints carry 'through_hole exclude_from_pos_files'
                    # although all their pads are SMD; the pads decide what JLCPCB can place.
                    errors.append(f"{i}: {ref} is a {row['assembly']} part but has pads {sorted(fp['pad_types'])}")
    for ref in sorted(set(sch) | set(pcb), key=natural_key):
        if ref not in seen:
            errors.append(f"{ref} (schematic/PCB) missing in parts.csv")
    for ref in sorted(set(pcb) - set(sch), key=natural_key):
        errors.append(f"{ref} on PCB but not in schematic")
    return errors


def csv_text(header, rows):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(header)
    w.writerows(rows)
    return buf.getvalue()


def build_bom(parts, pcb):
    rows = []
    for row in parts:
        if row["assembly"] not in JLC:
            continue
        refs = sorted(row["refs"], key=natural_key)
        footprint = pcb[refs[0]]["footprint"].split(":")[-1]
        rows.append([row["comment"], ",".join(refs), footprint, row["lcsc"]])
    return csv_text(["Comment", "Designator", "Footprint", "LCSC Part #"], rows)


def build_cpl(parts, pcb):
    rows = []
    for row in parts:
        if row["assembly"] not in JLC:
            continue
        for ref in row["refs"]:
            fp = pcb[ref]
            layer = "Bottom" if fp["layer"] == "B.Cu" else "Top"
            rot = (fp["rot"] + float(row["rot_offset"] or 0)) % 360
            # Gerber coordinates: same origin as the PCB file, Y axis pointing up.
            rows.append([ref, f"{fp['x']:.4f}mm", f"{-fp['y']:.4f}mm", layer, f"{rot:g}"])
    rows.sort(key=lambda r: natural_key(r[0]))
    return csv_text(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"], rows)


def build_hand_bom(parts, pcb):
    rows = []
    for row in parts:
        if row["assembly"] != "hand":
            continue
        refs = sorted(row["refs"], key=natural_key)
        sides = {pcb[r]["layer"] for r in refs if r in pcb}
        side = {"B.Cu": "bottom", "F.Cu": "top"}.get(sides.pop(), "?") if len(sides) == 1 else "-"
        rows.append([len(refs), " ".join(refs), row["comment"], row["mfr"], row["mpn"], side, row["note"]])
    return csv_text(["Qty", "Designator", "Description", "Manufacturer", "MPN", "Side", "Note"], rows)


def ref_ranges(refs):
    """['L1', 'L2', 'L3', 'L7'] -> 'L1-L3,L7'"""
    out, run = [], []
    for ref in sorted(refs, key=natural_key):
        prefix, num, _ = natural_key(ref)
        if run and (prefix, num) == (run[-1][0], run[-1][1] + 1):
            run.append((prefix, num, ref))
            continue
        if run:
            out.append(run[0][2] if len(run) == 1 else f"{run[0][2]}-{run[-1][2]}")
        run = [(prefix, num, ref)]
    if run:
        out.append(run[0][2] if len(run) == 1 else f"{run[0][2]}-{run[-1][2]}")
    return ",".join(out)


def build_order_bom(parts, batch):
    """Hand parts in the column names of Mouser's BOM import: Quantity 1 = one LISN, Quantity 2 = a batch."""
    rows = []
    for row in parts:
        if row["assembly"] != "hand":
            continue
        qty = len(row["refs"])
        rows.append([row["mpn"], row["mfr"], qty, qty * batch, f"LISN {ref_ranges(row['refs'])}", row["comment"]])
    header = ["Manufacturer Part Number", "Manufacturer Name", "Quantity 1", "Quantity 2",
              "Customer Part Number", "Description"]
    return csv_text(header, rows)


def build_gerber_zip():
    files = sorted(p for p in GERBER_DIR.iterdir() if p.suffix.lower() in GERBER_EXT)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for p in files:
            info = zipfile.ZipInfo(p.name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, p.read_bytes())
    return buf.getvalue()


def assembly_files(parts, pcb):
    return {
        "jlc_bom.csv": build_bom(parts, pcb).encode(),
        "jlc_cpl.csv": build_cpl(parts, pcb).encode(),
        "hand_bom.csv": build_hand_bom(parts, pcb).encode(),
        "order_bom.csv": build_order_bom(parts, 10).encode(),
    }


def summary(parts):
    counts = {a: sum(len(r["refs"]) for r in parts if r["assembly"] == a) for a in ASSEMBLY}
    tht = f" + {counts['jlc_tht']} THT" if counts["jlc_tht"] else ""
    return (f"jlc {counts['jlc']}{tht} parts / {sum(r['assembly'] in JLC for r in parts)} LCSC numbers, "
            f"hand {counts['hand']}, dnp {counts['dnp']}")


def main(argv):
    check = "--check" in argv
    sch, pcb, parts = read_schematic(SCH), read_pcb(PCB), read_parts(PARTS)
    builds = [(OUT, parts)]
    errors = validate(sch, pcb, parts)
    for path in sorted(HERE.glob("variant_*.csv")):
        vparts, verrors = apply_variant(parts, read_parts(path))
        errors += verrors or validate(sch, pcb, vparts)
        builds.append((OUT / path.stem.removeprefix("variant_"), vparts))
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 2

    outputs = {}
    for out, bparts in builds:
        outputs.update({out / n: data for n, data in assembly_files(bparts, pcb).items()})
    outputs[OUT / "gerbers.zip"] = build_gerber_zip()

    if check:
        stale = [str(p.relative_to(HERE)) for p, data in outputs.items() if not p.exists() or p.read_bytes() != data]
        if stale:
            print("stale: " + ", ".join(stale) + " (run jlcpcb/generate.py)", file=sys.stderr)
            return 1
        print("jlcpcb/out is up to date")
        return 0

    for path, data in outputs.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    for out, bparts in builds:
        print(f"{summary(bparts)} -> {out.relative_to(ROOT)}/")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

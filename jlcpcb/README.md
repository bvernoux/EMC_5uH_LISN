# Ordering the 5µH LISN at JLCPCB

This folder makes the V1 R0 design orderable at JLCPCB (PCB + assembly)
without touching any of the original design files. Everything here is
generated from the unmodified `5uH_LISN.kicad_sch`, `5uH_LISN.kicad_pcb` and
`Gerber_IPC356_BOM_camset/`.

## Builds: who fits what

Three builds from the same Gerbers. Only the default build has been built and
measured; `lcsc` and `full` are **completely untested** (see
[Options](#options-lcsc-and-full)).

| Parts | Default | `lcsc` (untested) | `full` (untested) |
|---|---|---|---|
| R, C, BAV99, GDT (SMD, bottom) | JLCPCB | JLCPCB | JLCPCB |
| L1–L5, L7–L11 (SMD, bottom) | hand: Würth 744314110 | JLCPCB: Vishay IHLP2525CZER1R0M01 (C845018) | JLCPCB: as `lcsc` |
| L6, L12 (SMD, bottom) | hand: Coilcraft 1008PS-105KRC | JLCPCB: MYX MWI1008PS102MST-HF (C48946652) | JLCPCB: as `lcsc` |
| J1, J2 SMA (THT, top) | hand: TE 5-1814832-2 | hand: TE 5-1814832-2 | JLCPCB: BAT WIRELESS BWSMA-KE-Z001 (C496549) |
| J3–J8 banana (THT, top) | hand: Keystone 575-8 | hand: Keystone 575-8 | JLCPCB: Keystone 575-8 (C4994335) |
| Case | hand: Hammond 1590B | hand | hand |
| Assembly side | bottom | bottom | both |
| Files | `out/` | `out/lcsc/` | `out/full/` |
| Price, JLCPCB only (see [Prices](#prices)) | €117.14 for 10, ordered 2026-11-18, OSP | €128.77 for 5, quote 2026-12-05, ENIG, not ordered | €209.40 for 5, quote 2026-12-05, ENIG, not ordered, + possible review fee |
| Status | built and [measured](measurements/) | preview and BOM checked | BOM checked, preview not loaded |

H1–H4 are mounting holes (`dnp`). The default build keeps the inductors and
jacks as hand parts because they were not stocked at LCSC or are
through-hole; the upstream layout also marks the inductor footprints
`exclude_from_pos_files`.

## Files

| File | Use |
|---|---|
| `parts.csv` | Default build, single source: every reference, who fits it (`jlc`, `jlc_tht`, `hand`, `dnp`), LCSC number, MPN, original MPN, notes |
| `variant_lcsc.csv`, `variant_full.csv` | The lines of `parts.csv` that the options replace |
| `generate.py` | Builds `out/` from the KiCad files and the CSVs (Python 3, standard library only) |
| `out/gerbers.zip` | Upstream Gerber and drill files, zipped for upload (all builds) |
| `out/<build>/jlc_bom.csv` | BOM for JLCPCB assembly |
| `out/<build>/jlc_cpl.csv` | Placement file for those parts |
| `out/<build>/hand_bom.csv` | Parts you solder yourself |
| `out/<build>/order_bom.csv` | The hand parts in the column names of Mouser's BOM import: `Quantity 1` = 1 LISN, `Quantity 2` = 10 LISNs |
| `addons.csv` | Accessories for measuring with the LISN (Mouser BOM import format), not part of the board |
| `3d/5uH_LISN_pcb.step` | 3D model of the board for case work (see [Case](#case)) |
| [`measurements/`](measurements/) | How the default build performs: impedance, voltage division factor, crosstalk (NanoVNA, Touchstone files) |

`<build>` is nothing for the default build, `lcsc` or `full`.

`generate.py` refuses to write anything unless every reference in the
schematic and on the PCB appears exactly once per build, the values match the
schematic, `jlc` parts have SMD pads only and `jlc_tht` parts THT pads only.
`generate.py --check` reports stale files in `out/`.

## Ordering

1. **PCB:** upload `out/gerbers.zip`. 2 layers, 112.4 × 60.5 mm, 1.6 mm FR-4,
   1 oz copper. Any surface finish; the exposed copper along the bottom edge
   is the ground contact to the case.
2. **Assembly:** enable PCB Assembly, choose **Bottom side** (default, `lcsc`)
   or **Both sides** (`full`), upload `jlc_bom.csv` and `jlc_cpl.csv` of the
   build.
3. **Check the placement preview.** D1–D4 (BAV99) are orientation critical:
   pins 1 and 2 are both GND, so pin 3 (the common node) must sit on the single
   pad. Their `rot_offset` of 270° was taken from the JLCPCB preview on
   2026-10-22. All other parts are unpolarised, but an inductor turned by 90°
   misses its pads (checked for `lcsc` on 2026-12-05). If a rotation is wrong,
   put the correction into `rot_offset` in the CSV and regenerate.
4. **Hand parts:** import `order_bom.csv` of the build with Mouser's BOM tool.
   The column names follow Mouser's export format, so the mapping should be
   detected automatically. Other distributors: map the columns by hand.
   Default build: the Coilcraft 1008PS-105KRC (L6/L12) was not in stock at
   Mouser on 2026-10-22 (lead time 9 weeks); plan the order around it.
   Coilcraft samples are free on request.

## Options `lcsc` and `full`

> **Completely untested.** Never ordered, never built, never measured. Worked
> out on 2026-12-05 up to quotes and BOM matching, then not ordered because no
> further units were needed. The quotes are for information only.

**Why they exist:** the default build leaves 12 inductors to hand soldering,
and the Coilcraft 1008PS had 9 weeks lead time. When this folder was first
written (2026-10-22), the inductors were taken as hand parts because the
upstream footprints are marked `exclude_from_pos_files`, the Würth part was
out of stock at LCSC and the 1008PS footprint was assumed to fit Coilcraft
only. Neither LCSC substitutes nor JLCPCB Global Sourcing were looked at. The
options are the result of looking. Same PCB, no footprint change: the inductor
pads are SMD, and `generate.py` writes the placement itself.

**Inductors (`lcsc` and `full`):**

- **Not measured.** The IHLP is a 1.0 µH powder-core part (Vishay specifies it
  up to 5 MHz for power conversion), so a line has 5 × 1.0 = 5.0 µH instead of
  5 × 1.1 = 5.5 µH. Above a few MHz the LISN impedance is set by the 50 Ω, but
  self resonance and parasitic capacitance differ from the ferrite Würth part.
  Measure the first unit before relying on it.
- **Fit:** IHLP-2525CZ body 6.86 × 6.47 mm, terminals 3.18 × 1.27 mm (Vishay
  datasheet) lie inside the 3 × 3 mm WE-HCI pads. The MYX part has the same
  rating as the Coilcraft 1008PS-105 (1 mH, 110 mA, 29 Ω) but was not checked
  against a drawing.
- **Rotation:** checked in the JLCPCB preview on 2026-12-05: all twelve sit
  with their terminals on the pads (L6/L12 need `rot_offset` 90 because the
  upstream 1008PS footprint has its pads along Y).

**Jacks (`full` only):**

- **J1/J2:** BAT WIRELESS BWSMA-KE-Z001 instead of the TE 5-1814832-2
  (C482015 was 4 pieces short on 2026-12-05). Vertical, ground posts 0.9 mm
  square on 5.08 mm, datasheet holes 1.4 mm; the footprint has 1.5/1.7 mm.
  Wave soldered.
- **J3–J8:** Keystone 575-8 in stock (about $0.92 each), but flagged
  "processing of this component is difficult": JLCPCB reviews the order and
  may charge for the PCBA advanced option. It is a swage-mount jack. No other
  4 mm jack was checked against the 5.2 mm hole.
- The placement preview did not load, so the jack positions are not checked.

## Prices

JLCPCB charges only, without shipping, customs, case and the parts fitted by
hand.

| | Default | `lcsc` | `full` |
|---|---|---|---|
| Kind | **ordered** 2026-11-18 | quote 2026-12-05, not ordered | quote 2026-12-05, not ordered |
| Boards made / assembled | 10 / 10 | 5 / 5 | 5 / 5 |
| Surface finish | OSP | ENIG | ENIG |
| PCB | €10.64 | €23.95 | €23.95 |
| Assembly | €106.50 | €104.82 | €185.45 |
| of which components | €47.81 | €43.01 | €71.39 |
| of which extended components fee | €25.36 | in assembly | in assembly |
| of which setup fee + stencil | €31.02 | €31.38 | €62.75 (both sides) |
| of which hand soldering, manual assembly, fixture | – | – | €19.35 |
| **Total** | **€117.14** | **€128.77** | **€209.40** |
| per assembled board | €11.71 | €25.75 | €41.88 |

Notes:

- **Not directly comparable.** The default order has 10 boards with OSP; the
  quotes have 5 boards with ENIG (the ENIG finish alone was €16.14 there).
  The default price also leaves out the 12 inductors and the jacks, which are
  bought separately; `lcsc`
  includes the inductors, `full` also the jacks.
- **Default order line items:** PCB = engineering fee €3.64 + board €7.00.
  Assembly = setup fee €23.40, stencil €7.62, components €47.81, extended
  components fee €25.36, SMT assembly €2.13, packaging €0.47. These add up to
  €106.79; JLCPCB charged €106.50 (difference not itemised).
- The possible advanced option fee for the banana jacks in `full` is not
  included.

## Accessories (`addons.csv`)

Not part of the board, but needed or useful for a measurement:

- **50 Ω SMA termination (required):** each LISN line is only 50 Ω/5 µH when
  its RF port is terminated. Terminate the port that is not connected to the
  analyzer.
- **Extra 10 dB SMA attenuator (optional):** in addition to the on-board
  10 dB attenuator and limiter, for the first power-ups.
- **SMA cable, banana plugs, DC cable:** LISN to analyzer and LISN to DUT.
  Keep the DUT cable identical for all compared measurements.

Part numbers were taken from distributor listings on 2026-10-22 and not
checked for stock.

## Case

The PCB **replaces the lid** of a Hammond 1590B: it is screwed onto the box
with the four lid screws (H1–H4), components facing inside, jacks outside.
The 1590BBK named in the schematic is powder coated, which insulates the rim.
Either remove the coating where the PCB touches it or use the unpainted 1590B.

`3d/5uH_LISN_pcb.step` is the board with all holes and the SMD parts that have
a model in the KiCad library (resistors, capacitors, BAV99), exported from the
unmodified `5uH_LISN.kicad_pcb` with KiCad 9.0.2:

```bash
kicad-cli pcb export step --subst-models -D KISYS3DMOD=<kicad-packages3D> \
  -o jlcpcb/3d/5uH_LISN_pcb.step 5uH_LISN.kicad_pcb
```

Not modelled: the SMA jacks J1/J2 (no model in the KiCad library for this
footprint), C1/C2, the inductors, the GDTs and the banana jacks. Their holes
are in the board, which is what the cut-outs in the case need. For the case
itself and the jacks, use the STEP models from Hammond (1590B) and TE
(5-1814832-2) and place them on the holes. The KiCad models are CC-BY-SA 4.0
with an exception for generated files (KiCad library license).

## Deviations from the original BOM

LCSC stock checked on 2026-10-22. Stock changes; check the BOM matching step at
JLCPCB before ordering.

- **0.1 % thin-film resistors → 1 % thick film.** None of the original 0.1 %
  parts were in stock. 1 % changes the attenuation by well below 0.1 dB.
- **R7/R8, R27/R28: 0.25 W instead of 0.4 W** (R17/R18 are 0.5 W). The
  "1 W / 30 dBm" rating of the attenuator in the upstream README has not been
  re-checked with these parts.
- **R3/R4: 0.5 W 5 % instead of 1 W 1 %.** Damping resistor of the 22 µF
  supply capacitor, no DC current.
- **C1/C2:** standard 22 µF 100 V X7R 2220 instead of the stacked TDK CKG57N.
- **C15/C16:** Murata instead of TDK, same rating.

## Regenerating

```bash
python3 jlcpcb/generate.py          # writes out/ and out/<variant>/
python3 jlcpcb/generate.py --check  # exit 1 if anything in out/ is stale
```

Placement coordinates are in the Gerber coordinate system (PCB file origin,
Y up), rotation as stored in the PCB file plus `rot_offset`.

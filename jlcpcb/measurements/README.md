# How the JLCPCB build performs

Measurements of one LISN built from this folder (JLCPCB PCB + SMD assembly, hand-fitted
inductors and jacks), taken on 2026-12-11 with the unit fully built, including L6/L12
(Coilcraft 1008PS-105KRC, 1 mH).

## Build notes

- **Case:** unpainted Hammond 1590B (die-cast). Contact areas cleaned with fine abrasive and
  isopropanol just before assembly; no coating to remove.
- **Surface finish:** the board was ordered with OSP. The film is too thin to matter under the
  screw and washer pressure; the ground pads were tinned anyway for a durable contact.
- **Lid screws:** the four Hammond lid screws are countersunk. A cone head on the PCB only bears
  on the hole edge and can crack the FR-4, so each screw got a flat metal washer under the head.
- **Ground check:** SMA shell ↔ case 0.01 Ω, the resolution limit of the multimeter (same reading
  as the shorted leads).

## Setup

NanoVNA-H4 (firmware 1.2.44) with NanoVNA Saver 0.7.3, 10 kHz – 400 MHz, logarithmic sweep,
20 segments of 101 points, averaging 3/0. Calibrated in NanoVNA Saver (device calibration reset),
with the same sweep for calibration and measurement. LISN unpowered, supply terminals open (the
supply-side capacitors are an RF short). Every RF port not connected to the VNA was terminated in 50 Ω.

| File | Measurement | Calibration |
|---|---|---|
| [`lisn_Zp.s1p`](lisn_Zp.s1p), [`lisn_Zn.s1p`](lisn_Zn.s1p) | S11 at the DUT port (+ resp. − to GND), RF port terminated in 50 Ω | SOL at the banana jacks (shorting plug, 50 Ω resistor) |
| [`lisn_Tp.s2p`](lisn_Tp.s2p), [`lisn_Tn.s2p`](lisn_Tn.s2p) | port 1 at the DUT port, port 2 at the RF port of the same line | SOLT incl. isolation at the SMA cable ends |
| [`lisn_Xpm.s2p`](lisn_Xpm.s2p) | port 1 at DUT port +, port 2 at RF port − | as above |

All files are Touchstone, `# HZ S RI R 50`, exactly as NanoVNA Saver wrote them. In a logarithmic
sweep Saver writes the frequency at each segment boundary twice (end of one segment, start of the
next); average or drop the duplicate when reading the files.

For the S2P files the banana-to-SMA adapter on port 1 is outside the calibration. Below 30 MHz this
does not matter; towards 400 MHz it adds to the result.

Calibration check after calibrating: load 50.0 ± 0.1 Ω, through 0.0 dB flat with a return loss
better than 30 dB, isolation around −90 dB (−55 to −60 dB at the 10 kHz and 400 MHz ends).

> A first impedance run (2026-12-04) showed |Γ| > 1 (negative resistance) below 0.5 MHz. Cause: a
> poor calibration. Check the short after calibrating: it must read ≈ 0 Ω with no negative R before
> you trust low-impedance readings.

## Results

### Impedance

![LISN impedance](lisn_impedance.png)

From 150 kHz to 30 MHz both lines stay within **−6 … 0 % of 5.5 µH ∥ 50 Ω**. The 5.5 µH follow
from the 5 × 1.1 µH Würth 744314110 in series. Against the nominal 5 µH the impedance is up to 9 %
high below 1 MHz, well inside ±20 %. The two lines differ by less than 0.8 Ω. From 30 to 400 MHz
|Z| stays between 44 and 55 Ω but turns increasingly capacitive (adapter included). Below about
30 kHz |Z| is under 1 Ω and the reading is noisy.

| f | + measured | − measured | Model 5.5 µH ∥ 50 Ω |
|---|---|---|---|
| 159 kHz | 0.8 + j5.2 Ω | 0.6 + j5.2 Ω | 0.6 + j5.4 Ω |
| 1 MHz | 16.3 + j23.0 Ω | 15.9 + j22.8 Ω | 16.2 + j23.4 Ω |
| 3 MHz | 40.4 + j18.9 Ω | 40.0 + j18.9 Ω | 40.6 + j19.6 Ω |
| 10 MHz | 49.1 + j5.0 Ω | 48.6 + j4.7 Ω | 49.0 + j7.1 Ω |
| 30 MHz | 49.3 − j5.3 Ω | 48.5 − j6.0 Ω | 49.9 + j2.4 Ω |
| 110 MHz | 42.7 − j18.7 Ω | 41.3 − j19.4 Ω | 50.0 + j0.7 Ω |

### Voltage division factor

![Voltage division factor](lisn_transfer.png)

`k = 20·log|1 + S11| − 20·log|S21|` is the ratio of the voltage at the DUT port to the voltage at
the RF port. Add it to the analyzer reading to get the voltage at the DUT port.

| f | k line + | k line − |
|---|---|---|
| 50 kHz | 11.0 dB | 10.6 dB |
| 150 – 300 kHz | 8.9 dB | 8.9 dB |
| 1 MHz | 9.5 dB | 9.5 dB |
| 2 MHz | 9.8 dB | 9.8 dB |
| 3 – 30 MHz | 9.9 – 10.0 dB | 9.9 – 10.0 dB |
| 110 MHz | 10.3 dB | 10.3 dB |
| 150 MHz | 11.6 dB | 11.5 dB |
| 200 MHz | 12.6 dB | 12.3 dB |
| 300 MHz | 13.0 dB | 12.9 dB |
| 400 MHz | 16.0 dB | 16.1 dB |

- **3 – 110 MHz:** k is the nominal 10 dB of the attenuator to within 0.35 dB, both lines alike.
- **150 kHz – 1 MHz:** k is up to 1.1 dB *below* 10 dB.
- **Above 110 MHz** k rises: +1.6 dB at 150 MHz, +2.6 dB at 200 MHz, +6 dB at 400 MHz. The
  upstream README gives 110 MHz (or up to 150 MHz or more) as the working range and calls the
  attenuator and limiter "flat up to >200 MHz" from simulation. This measurement covers the whole
  LISN plus the uncalibrated banana adapter, so it does not isolate the attenuator; but for the
  LISN as a whole, use the measured k above 110 MHz, not 10 dB.
- **Below about 50 kHz** k is noisy: the DUT port is below 1 Ω there, so little voltage reaches it.

S21 alone drops to about −23 dB at 150 kHz. That is not a fault: the LISN is low-impedance there,
so little voltage reaches the DUT port in the first place.

> **Correction:** an earlier version of this page (measured 2026-12-04, without L6/L12) gave
> k ≈ 11.7 dB. That S21 measurement was off by 1.7 dB and 180° in phase against the current one,
> with |1 + S11| unchanged. L6/L12 cannot cause that at 10 MHz (> 60 kΩ); the pattern points to a
> faulty through calibration. The current calibration was checked (through 0.0 dB), and the phase
> of S21 is ≈ 0° at 10 MHz, as expected for the resistive attenuator.

### Crosstalk between the lines

![Crosstalk](lisn_isolation.png)

Feeding line + and reading the RF port of line − gives only the NanoVNA noise: median −89 dB from
150 kHz to 30 MHz (−77 dB at most), −86 dB up to 200 MHz. At the ends of the range (below 50 kHz,
above 200 MHz) the noise floor of the VNA rises to about −57 dB. Each RF port sees only its own line.

## Notes

- Test labs may use 50 µH (CISPR 16-1-2) at DC ports. A 5 µH LISN reads lower below about
  1 MHz; use this build for relative comparisons, not against lab limits.

# Analog V2 Barker-13 preamble phase span under five frequency shifts

> **2026-12-24 RF confirmation:** All excitation is 400 MHz; both the original serial wired and circulator OTA +10 MHz captures receive at 410 MHz. Other shifted per-run RX/sideband details remain unarchived. See [configuration correction](../RF_CONFIGURATION_CORRECTION_20261224.md). No statistics or IQ changed.

The five `receivedImage/V2_IQ_shift*` directories were captured by
`pm_rx_analog_v2_iq_gui.grc` at 5 MSps IQ and 500 kpixel/s. Four used the
circulator (`ring`); `V2_IQ_shift10Mraw` used the serial switch path. According
to the project lead, the circulator reception was over the air and the serial
reception was wired. RX gain, excitation power, bias range, and switch
model/shift-clock settings were matched, while external attenuation differed.
These setup details were supplied by the project lead rather than recorded in
the frame JSON. Specific per-run RF center frequency, sideband, gain, and
attenuation values were not available in these CSVs. This mixed wired/OTA
comparison is not a single-factor topology experiment. The
measurement covers all 295 saved IQ/JSON frame pairs, each of which already
passed receiver frame decoding. It characterizes the **received preamble's
settled 0/255 phase separation**, not the full unwrapped IQ phase excursion or
the phase range of arbitrary image pixels.

| Capture directory | Method | Frames | Median span (rad) | Median span (degrees) | P10–P90 (rad) | Observed min–max (rad) | Decoder calibration median (rad) |
|---|---|---:|---:|---:|---:|---:|---:|
| `V2_IQ_shift1Mring` | circulator, 1 MHz | 76 | 0.7890 | 45.21 | 0.7556–0.8193 | 0.7208–0.8464 | 0.7927 |
| `V2_IQ_shift5Mring` | circulator, 5 MHz | 45 | 0.7952 | 45.56 | 0.7853–0.8048 | 0.7605–0.8096 | 0.8019 |
| `V2_IQ_shift_10Mring` | circulator, 10 MHz | 68 | 0.7877 | 45.13 | 0.7763–0.8009 | 0.7621–0.8124 | 0.7946 |
| `V2_IQ_shift20Mring` | circulator, 20 MHz | 66 | 0.7816 | 44.78 | 0.7674–0.7919 | 0.7616–0.7987 | 0.7872 |
| `V2_IQ_shift10Mraw` | internal switch, 10 MHz | 40 | 0.2313 | 13.25 | 0.2301–0.2322 | 0.2290–0.2326 | 0.2305 |

At the same nominal 10 MHz shift, the circulator's median preamble phase span
is **3.40 times** the internal-switch span (0.7877 versus 0.2313 rad), a
0.5564 rad or 31.88° difference. Among the four circulator settings, the
median spans differ by at most 0.0136 rad (0.78°). The 1 MHz circulator set
has the widest observed frame-to-frame spread; this table does not establish
the cause. The decoder's independently stored nine-level calibration ramp
shows nearly the same 0/255 spans, supporting the Barker-IQ measurements.
The difference is a received phase contrast under these setups; it does not
measure insertion loss, RF power efficiency, or packet error rate.

## Measurement

`analysis/v2_barker_phase_span.py` reads each `.json` and paired little-endian
complex64 `.fc32`. It removes the receiver's nominal 250 kHz IF, then averages
the 65–90% settled portion of each 800-IQ-sample Barker chip. It searches a
bounded −650 to −110 IQ-sample offset around the JSON header estimate because
that estimate comes from the delayed filtered-phase branch. The selected
offset maximizes Barker contrast divided by the 13-chip fit residual; the
observed median offset is −305 to −340 IQ samples across the five sets. For
each candidate, ordinary least squares fits 13 unwrapped chip phases to an
intercept, linear drift, and the known Barker signs
`+++++--++-+-+`. Twice the Barker coefficient is the signed high–low phase
difference; the table reports its absolute value. A linear term removes
residual carrier frequency drift over the 2.08 ms header. The full phase
trajectory, transition overshoot, and receiver noise are therefore outside
the stated span. The 200-sample complex average rejects the strong −750 kHz
component seen in the 1 MHz ring IQ while retaining the 250 kHz tone.

Recompute from the repository root with NumPy:

```bash
python3 analysis/v2_barker_phase_span.py \
  --output analysis/results/v2_barker_phase_span_20261223.csv
```

The CSV contains every frame's span, alignment, fit residual and decoder
calibration span. The measurement is conditional on saved, successfully
decoded frames, so it is not a frame detection rate or a population estimate
for unsuccessful transmissions. Shift settings also differ in capture count;
the comparison above describes these captures only. Raw IQ, BMPs and JSONs
remain in the local `receivedImage/` directories.

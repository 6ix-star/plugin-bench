# SSA Saturator · SIXSTARAUDIO

Measured by [plugin-bench](https://github.com/6ix-star/plugin-bench), after the bench passed its own calibration.

## Summary

| | |
|---|---|
| latency | reports 51, measured 51 samples ✓ |
| distortion at 1 kHz, 0 dBFS | THD 19.719%, even/odd 0.95 |
| gain change -30 → -6 dBFS | -1.1 dB; attack < 1 ms, release < 1 ms |
| controls with no measurable effect | 0 of 6 |
| response spread across 44.1/48/96 kHz (30 Hz–16 kHz) | 0.33 dB |
| NaN / inf / subnormal samples | 0 / 0 |
| output after 3 s of silence | -181.0 dBFS |
| speed | 38× realtime, 2.61% of one core |

## Frequency response

![frequency response](response.png)

![sample rates](sample_rates.png)

## Distortion

| tone | in | gain | THD | even / odd |
|---|---|---|---|---|
| 100 Hz | -18 dBFS | +5.49 dB | 3.951% | 12.52 |
| 100 Hz | -6 dBFS | +4.35 dB | 12.761% | 2.52 |
| 100 Hz | 0 dBFS | +1.67 dB | 19.740% | 0.95 |
| 1000 Hz | -18 dBFS | +5.49 dB | 3.947% | 12.52 |
| 1000 Hz | -6 dBFS | +4.35 dB | 12.749% | 2.52 |
| 1000 Hz | 0 dBFS | +1.67 dB | 19.719% | 0.95 |

![harmonics](harmonics.png)

Even harmonics dominate in asymmetric (tube-like) clipping, odd ones in symmetric (tape, transistor) clipping.

## Controls

How far each control moves the output from the default sound, at its minimum, middle and maximum.

| control | default | at 0 | at ½ | at 1 |
|---|---|---|---|---|
| MODE | 0.00 | -240.0 dB | -16.1 dB | -16.6 dB |
| DRIVE | 0.10 | -7.0 dB | 0.7 dB | 4.0 dB |
| TONE | 0.50 | -0.5 dB | -240.0 dB | -4.9 dB |
| AIR | 0.00 | -240.0 dB | -20.2 dB | -12.9 dB |
| OUTPUT | 0.50 | -0.6 dB | -240.0 dB | 23.4 dB |
| MIX | 1.00 | -7.0 dB | -13.0 dB | -240.0 dB |

Below −80 dB a control changed nothing this probe could hear. That is a question, not a verdict: some controls only act together with another (a mix knob at zero drive, a sidechain with no key).

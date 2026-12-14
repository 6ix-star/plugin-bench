# plugin-bench

**Measure what a VST3 plugin actually does.** Latency against what it reports, frequency response, harmonic
distortion and its character, attack and release, whether every control changes the sound, whether it behaves the
same at 44.1, 48 and 96 kHz, NaNs, subnormals, noise in silence, and CPU cost. One command, a Markdown report with
plots, about ten seconds a plugin.

```sh
python -m plugin_bench "C:/Program Files/Common Files/VST3/Some Plugin.vst3"
```

It is the bench that audited the 35 plugins of the [PULSTAR](https://sixstaraudio.com/pulstar) DAW, opened up to
any VST3. [An example report](docs/example) (SSA Saturator):

| | |
|---|---|
| latency | reports 51, measured 51 samples ✓ |
| distortion at 1 kHz, 0 dBFS | THD 19.7%, even/odd 0.95 |
| controls with no measurable effect | 0 of 6 |
| response spread across 44.1/48/96 kHz | 0.33 dB |
| NaN / inf / subnormal samples | 0 / 0 |
| speed | 40× realtime |

<img src="docs/example/sample_rates.png" width="640" alt="The same plugin at three sample rates">

## The bench is checked before the plugin

When this bench first swept every control of PULSTAR's plugins, it reported 92 of them dead. Not one was a plugin
fault: every one was a blind spot in the bench. The stereo imager's width controls did nothing because the bench fed
the same signal to both channels, so there was no side signal to widen. EQ modes were never entered because the sweep
walked the wrong selector. Since then the rule is: **the instrument is calibrated before it is believed.**

So every run starts with a calibration on signals whose answers are known by construction, and stops if any of it fails:

```
  ok    a pure sine has no distortion (THD, dB)               -127.7    (want < -100)
  ok    between bins it still reads -6 dBFS                     -6.009  (want -6.0 ± 0.02)
  ok    a square has its 3rd harmonic at 1/3                     0.3333 (want 0.3333 ± 0.002)
  ok    a square has no even harmonics                           0.0000 (want 0.0 ± 0.001)
  ok    a known delay of 137 samples                           137      (want 137 ± 0)
  ok    a one-pole low-pass at 1 kHz is -3 dB there             -3.005  (want -3.0 ± 0.3)
  ok    a 5 ms gain change reads 5 ms                            5.000  (want 5.0 ± 0.1)
```

And the signals are built so a plugin has something to act on: decorrelated stereo noise, a bass tone, a chord,
transients and a quiet passage in one probe; squares summed from their harmonics so the bench adds no aliasing of its
own; amplitudes read through a flat-top window, accurate to 0.01 dB wherever a tone falls between bins.

## What it measures

| check | how |
|---|---|
| latency | cross-correlation of noise in and out, against the latency the plugin reports to the host |
| frequency response | cross-spectrum of 8 s of noise, Welch-averaged, aligned by the measured latency |
| distortion | 100 Hz and 1 kHz at −18, −6 and 0 dBFS: gain, THD, and even against odd harmonics |
| dynamics | a tone stepping −30 → −6 → −30 dBFS: gain change, attack and release as 63% time constants |
| controls | every parameter at 0, ½ and 1 against the defaults, on the probe signal |
| sample rates | the response at 44.1, 48 and 96 kHz, and the largest difference between them |
| hygiene | NaN, inf and subnormal output; what comes out after three seconds of silence |
| speed | a 20-second render: times realtime, and share of one core |

## Setup

The host that loads plugins is a small [JUCE](https://juce.com) program; the measurements are Python.

```sh
cmake -S . -B build             # fetches JUCE 8, or -DFETCHCONTENT_SOURCE_DIR_JUCE=/path/to/JUCE
cmake --build build --config Release
pip install -e .
plugin-bench "path/to/plugin.vst3" --out reports/my-plugin
```

The bench finds the host in `build/`, on `PATH`, or in `$PLUGIN_HOST`. `python -m plugin_bench.calibrate` runs the
calibration alone.

Plugins are rendered offline in 256-sample blocks with no MIDI, so instruments and MIDI effects are out of scope.

## License

MIT © 2026 Timur Maisuradze, SIA SixStarAudio, for this code ([LICENSE](LICENSE)); the host is built with JUCE under JUCE's own licence (AGPLv3 or commercial).

Made by [SixStarAudio](https://sixstaraudio.com) — the home of the [PULSTAR](https://sixstaraudio.com/pulstar) DAW,
[free VST3 plugins](https://sixstaraudio.com/free-vst-plugins) and [free online audio tools](https://sixstaraudio.com/tools).

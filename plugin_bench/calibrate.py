# Copyright (c) 2026 Timur Maisuradze, SIA SixStarAudio
# SPDX-License-Identifier: MIT
"""The instrument is checked before it is believed.

Every measurement runs on signals whose answer is known by construction. If one of
these fails, a plugin's numbers would be the bench's error, not the plugin's.
"""
import numpy as np

from . import measure, signals

RATE = 48000


def checks():
    out = []

    def check(name, got, want, tol):
        out.append((name, got, f'{want} ± {tol}', abs(got - want) <= tol))

    def below(name, got, limit):
        out.append((name, got, f'< {limit}', got < limit))

    tone = signals.sine(1000, -6, 2, RATE)[:, 0]
    h = measure.harmonics(tone, 1000, RATE)
    below('a pure sine has no distortion (THD, dB)', float(measure.db(h['thd'])), -100)
    check('a -6 dBFS sine reads -6 dBFS', float(measure.db(h['h'][0])), -6.0, 0.02)
    off = signals.sine(1234.5, -6, 2, RATE)[:, 0]
    check('between bins it still reads -6 dBFS', float(measure.db(measure.harmonics(off, 1234.5, RATE)['h'][0])), -6.0, 0.02)

    sq = measure.harmonics(signals.square(500, -12, 2, RATE)[:, 0], 500, RATE)
    check('a square has its 3rd harmonic at 1/3', float(sq['h'][2] / sq['h'][0]), 1 / 3, 0.002)
    check('a square has its 5th harmonic at 1/5', float(sq['h'][4] / sq['h'][0]), 1 / 5, 0.002)
    check('a square has no even harmonics', float(sq['even_odd']), 0.0, 0.001)

    n = signals.noise(-20, 4, RATE)[:, 0]
    shifted = np.concatenate([np.zeros(137), n])[:len(n)]
    check('a known delay of 137 samples', measure.delay(n, shifted, 4800), 137, 0)

    f, r = measure.response(n, n, RATE)
    band = (f > 20) & (f < 20000)
    check('a wire has a flat response (max deviation, dB)', float(np.max(np.abs(r[band]))), 0.0, 0.05)
    a = np.exp(-2 * np.pi * 1000 / RATE)          # one-pole low-pass, -3 dB near 1 kHz
    lp = np.zeros_like(n)
    acc = 0.0
    for i, v in enumerate(n):
        acc = (1 - a) * v + a * acc
        lp[i] = acc
    f, r = measure.response(n, lp, RATE)
    check('a one-pole low-pass at 1 kHz is -3 dB there', float(np.interp(1000, f, r)), -3.0, 0.3)

    gain = np.concatenate([np.zeros(RATE), -10 * (1 - np.exp(-np.arange(RATE) / (0.005 * RATE)))])
    g = measure.time_constant(gain, RATE, RATE)
    check('a 5 ms gain change reads 5 ms', g if g is not None else -1, 5.0, 0.1)
    return out


def run(verbose=True):
    results = checks()
    if verbose:
        for name, got, want, ok in results:
            print(f"  {'ok  ' if ok else 'FAIL'}  {name:52} {got:10.4f}  (want {want})")
    return all(r[-1] for r in results), results


if __name__ == '__main__':
    ok, _ = run()
    raise SystemExit(0 if ok else 1)

# Copyright (c) 2026 Timur Maisuradze, SIA SixStarAudio
# SPDX-License-Identifier: MIT
"""Test signals, all stereo float32 arrays shaped (frames, 2)."""
import numpy as np


def _stereo(mono):
    return np.stack([mono, mono], axis=1).astype(np.float32)


def db_to_amp(db):
    return 10 ** (db / 20)


def sine(freq, dbfs, seconds, rate, phase=0.0):
    t = np.arange(int(seconds * rate)) / rate
    return _stereo(db_to_amp(dbfs) * np.sin(2 * np.pi * freq * t + phase))


def square(freq, dbfs, seconds, rate):
    """Summed from its odd harmonics up to Nyquist: a naive square aliases exactly where
    the harmonics being measured are, and the bench would report distortion it made itself."""
    t = np.arange(int(seconds * rate)) / rate
    x = np.zeros_like(t)
    k = 1
    while k * freq < rate * 0.49:
        x += 4 / (np.pi * k) * np.sin(2 * np.pi * freq * k * t)
        k += 2
    return _stereo(db_to_amp(dbfs) * x)


def noise(dbfs, seconds, rate, seed=1):
    """Decorrelated white noise on each channel, so stereo and width controls have a side signal to act on."""
    rng = np.random.default_rng(seed)
    x = rng.standard_normal((int(seconds * rate), 2))
    x *= db_to_amp(dbfs) / np.sqrt(np.mean(x ** 2))
    return x.astype(np.float32)


def silence(seconds, rate):
    return np.zeros((int(seconds * rate), 2), np.float32)


def tone_steps(freq, levels_db, step_seconds, rate):
    """A tone that jumps between levels: the input for attack and release."""
    return np.concatenate([sine(freq, db, step_seconds, rate) for db in levels_db])


def probe(rate, seconds=4.0, seed=2):
    """Everything at once for the parameter sweep: decorrelated noise, a bass tone, a chord,
    transients and a quiet passage, so a control has something to act on whatever it does."""
    n = int(seconds * rate)
    t = np.arange(n) / rate
    rng = np.random.default_rng(seed)
    x = 0.05 * rng.standard_normal((n, 2))
    x += (0.25 * np.sin(2 * np.pi * 55 * t))[:, None]
    for f in (220, 277.2, 329.6):
        x += (0.08 * np.sin(2 * np.pi * f * t))[:, None]
    hit = np.exp(-np.arange(int(0.08 * rate)) / (0.01 * rate)) * rng.standard_normal(int(0.08 * rate))
    for at in np.arange(0.25, seconds - 0.2, 0.5):
        i = int(at * rate)
        x[i:i + len(hit)] += 0.6 * hit[:, None]
    x[int(0.75 * n):] *= 0.1
    return x.astype(np.float32)

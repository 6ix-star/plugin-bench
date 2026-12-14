# Copyright (c) 2026 Timur Maisuradze, SIA SixStarAudio
# SPDX-License-Identifier: MIT
"""Measurements. Each is checked against known answers in calibrate.py before a plugin is measured."""
import numpy as np


def db(x, floor=1e-12):
    return 20 * np.log10(np.maximum(np.abs(x), floor))


def rms(x):
    return float(np.sqrt(np.mean(np.square(x, dtype=np.float64))))


def flattop(n):
    # Reads a tone's amplitude to within 0.01 dB wherever it falls between bins;
    # a Hann window would read up to 1.4 dB low.
    t = np.arange(n) / (n - 1)
    return (0.21557895 - 0.41663158 * np.cos(2 * np.pi * t) + 0.277263158 * np.cos(4 * np.pi * t)
            - 0.083578947 * np.cos(6 * np.pi * t) + 0.006947368 * np.cos(8 * np.pi * t))


def harmonics(x, f0, rate, count=10):
    """Amplitudes of the fundamental and its harmonics in a signal known to be a tone at f0."""
    n = 1 << int(np.log2(min(len(x), 1 << 16)))
    seg = np.asarray(x[-n:], np.float64)
    w = flattop(n)
    mag = np.abs(np.fft.rfft(seg * w)) * 2 / np.sum(w)
    bin_hz = rate / n
    h = []
    for k in range(1, count + 1):
        f = f0 * k
        if f >= rate / 2:
            h.append(0.0)
            continue
        c = int(round(f / bin_hz))
        h.append(float(mag[max(0, c - 5):c + 6].max()))
    h = np.array(h)
    thd = float(np.sqrt(np.sum(h[1:] ** 2)) / h[0]) if h[0] > 0 else 0.0
    even = np.sqrt(np.sum(h[1::2] ** 2))
    odd = np.sqrt(np.sum(h[2::2] ** 2))
    return {'h': h, 'thd': thd, 'even_odd': float(even / odd) if odd > 0 else float('inf')}


def delay(inp, out, max_lag):
    """Delay of `out` behind `inp` in samples, from the peak of their cross-correlation."""
    a, b = np.asarray(inp, np.float64), np.asarray(out, np.float64)
    n = 1 << int(np.ceil(np.log2(len(a) + len(b))))
    xc = np.fft.irfft(np.conj(np.fft.rfft(a, n)) * np.fft.rfft(b, n), n)
    lags = np.concatenate([xc[:max_lag + 1], xc[-max_lag:]])
    idx = int(np.argmax(np.abs(lags)))
    return idx if idx <= max_lag else idx - len(lags)


def response(inp, out, rate, lag=0, nfft=8192):
    """Magnitude response |H| = |Sxy| / Sxx from noise in and out, Welch-averaged, with the
    output shifted back by `lag` so the plugin's latency does not smear the estimate."""
    x = np.asarray(inp, np.float64)
    y = np.asarray(out, np.float64)
    if lag > 0:
        x, y = x[:-lag], y[lag:]
    elif lag < 0:
        x, y = x[-lag:], y[:lag]
    w = np.hanning(nfft)
    sxx = np.zeros(nfft // 2 + 1)
    sxy = np.zeros(nfft // 2 + 1, complex)
    for i in range(0, len(x) - nfft, nfft // 2):
        X = np.fft.rfft(x[i:i + nfft] * w)
        Y = np.fft.rfft(y[i:i + nfft] * w)
        sxx += np.abs(X) ** 2
        sxy += np.conj(X) * Y
    freqs = np.fft.rfftfreq(nfft, 1 / rate)
    return freqs, db(np.abs(sxy) / np.maximum(sxx, 1e-30))


def envelope_db(x, rate, window_ms=1.0):
    w = max(1, int(rate * window_ms / 1000))
    p = np.convolve(np.square(np.asarray(x, np.float64)), np.ones(w) / w, mode='same')
    return 10 * np.log10(np.maximum(p, 1e-24))


def time_constant(gain_db, start, rate, end=None, min_move_db=0.5):
    """Time from `start` until the gain has covered 63% of its move before `end`: a time constant,
    as a datasheet quotes. None if the gain moves less than `min_move_db`."""
    g = gain_db[start:end]
    settled = np.median(g[-max(1, len(g) // 5):])
    before = np.median(gain_db[max(0, start - int(0.05 * rate)):start - int(0.002 * rate)])
    move = settled - before
    if abs(move) < min_move_db:
        return None
    target = before + 0.632 * move
    hit = np.nonzero((g >= target) if move > 0 else (g <= target))[0]
    return float(hit[0] / rate * 1000) if len(hit) else None


def subnormals(x):
    a = np.abs(np.asarray(x, np.float32))
    return int(np.count_nonzero((a > 0) & (a < np.finfo(np.float32).tiny)))

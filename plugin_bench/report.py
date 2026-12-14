# Copyright (c) 2026 Timur Maisuradze, SIA SixStarAudio
# SPDX-License-Identifier: MIT
"""A Markdown report with plots."""
from pathlib import Path

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

BG, INK, MUTED, GRID, ACCENT = '#0f1218', '#e8ebf1', '#8d96a8', '#232836', '#7c9cff'
plt.rcParams.update({'text.color': INK, 'axes.labelcolor': MUTED, 'xtick.color': MUTED, 'ytick.color': MUTED,
                     'axes.edgecolor': GRID, 'font.size': 10})


def _axes(title, w=8, h=3.2):
    fig, ax = plt.subplots(figsize=(w, h), dpi=110)
    fig.patch.set_facecolor(BG)
    ax.set_facecolor(BG)
    ax.grid(color=GRID, linewidth=0.7)
    ax.set_title(title, loc='left', color=INK, fontweight='bold')
    for s in ax.spines.values():
        s.set_color(GRID)
    return fig, ax


def _smooth(f, r, fraction=12):
    """1/12-octave smoothing, for the eye only: the numbers in the tables are unsmoothed."""
    centers = 20 * 2 ** (np.arange(0, 10 * fraction + 1) / fraction)
    centers = centers[centers < f[-1]]
    out = []
    for c in centers:
        band = (f >= c * 2 ** (-0.5 / fraction)) & (f < c * 2 ** (0.5 / fraction))
        out.append(10 * np.log10(np.mean(10 ** (r[band] / 10))) if band.any() else np.interp(c, f, r))
    return centers, np.array(out)


def _response_plot(path, curves, title):
    fig, ax = _axes(title)
    for label, (f, r), color in curves:
        f, r = _smooth(f, r)
        keep = (f > 20) & (f < 20000)
        ax.semilogx(f[keep], r[keep], color=color, linewidth=1.6, label=label)
    ax.set_xlim(20, 20000)
    ax.set_xlabel('Hz')
    ax.set_ylabel('dB')
    if len(curves) > 1:
        ax.legend(facecolor=BG, edgecolor=GRID, labelcolor=INK)
    fig.tight_layout()
    fig.savefig(path, facecolor=BG)
    plt.close(fig)


def _harmonics_plot(path, row):
    fig, ax = _axes(f"Harmonics of {row['freq']} Hz at {row['level']} dBFS")
    h = np.array(row['h'])
    rel = 20 * np.log10(np.maximum(h / max(h[0], 1e-12), 1e-9))
    ax.bar(range(1, len(h) + 1), rel + 160, bottom=-160, color=[ACCENT] + [MUTED] * (len(h) - 1))
    ax.set_ylim(-160, 5)
    ax.set_xticks(range(1, len(h) + 1))
    ax.set_xlabel('harmonic')
    ax.set_ylabel('dB below the fundamental')
    fig.tight_layout()
    fig.savefig(path, facecolor=BG)
    plt.close(fig)


def _fmt(v, unit='', digits=1):
    return '—' if v is None else f'{v:.{digits}f}{unit}'


def _ms(v):
    # The envelope reads in 1 ms steps; anything faster is below its resolution.
    return '—' if v is None else ('< 1 ms' if v < 1 else f'{v:.0f} ms')


def write(r, out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    _response_plot(out / 'response.png', [('48 kHz', (r['response']['freqs'], r['response']['db']), ACCENT)],
                   'Frequency response at the default settings')
    colors = {44100: '#f2a65a', 48000: ACCENT, 96000: '#6fd3a8'}
    _response_plot(out / 'sample_rates.png',
                   [(f'{k / 1000:g} kHz', v, colors[k]) for k, v in r['sample_rates']['curves'].items()],
                   'The same settings at three sample rates')
    loudest = max(r['distortion'], key=lambda d: (d['freq'] == 1000, d['level']))
    _harmonics_plot(out / 'harmonics.png', loudest)

    lat, bal, hyg, spd = r['latency'], r['ballistics'], r['hygiene'], r['speed']
    dead = [c for c in r['controls'] if c['effect_db'] < -80]
    lines = [
        f"# {r['name']}" + (f" · {r['vendor']}" if r['vendor'] else ''),
        '',
        'Measured by [plugin-bench](https://github.com/6ix-star/plugin-bench), after the bench passed its own calibration.',
        '',
        '## Summary',
        '',
        '| | |',
        '|---|---|',
        f"| latency | reports {lat['reported']}, measured {lat['measured']} samples {'✓' if lat['match'] else '✗ mismatch'} |",
        f"| distortion at 1 kHz, 0 dBFS | THD {loudest['thd_pct']:.3f}%, even/odd {loudest['even_odd']:.2f} |",
        f"| gain change -30 → -6 dBFS | {bal['gain_change_db']:+.1f} dB; attack {_ms(bal['attack_ms'])}, release {_ms(bal['release_ms'])} |",
        f"| controls with no measurable effect | {len(dead)} of {len(r['controls'])}" + (f": {', '.join(c['name'] for c in dead)}" if dead else '') + ' |',
        f"| response spread across 44.1/48/96 kHz (30 Hz–16 kHz) | {r['sample_rates']['max_spread_db']:.2f} dB |",
        f"| NaN / inf / subnormal samples | {hyg['nan_or_inf']} / {hyg['subnormals']} |",
        f"| output after 3 s of silence | {_fmt(hyg['tail_peak_db'], ' dBFS')} |",
        f"| speed | {spd['realtime_factor']:.0f}× realtime, {spd['cpu_pct_at_48k']:.2f}% of one core |",
        '',
        '## Frequency response',
        '',
        '![frequency response](response.png)',
        '',
        '![sample rates](sample_rates.png)',
        '',
        '## Distortion',
        '',
        '| tone | in | gain | THD | even / odd |',
        '|---|---|---|---|---|',
    ]
    for d in r['distortion']:
        lines.append(f"| {d['freq']} Hz | {d['level']} dBFS | {d['gain']:+.2f} dB | {d['thd_pct']:.3f}% | {d['even_odd']:.2f} |")
    lines += ['', '![harmonics](harmonics.png)', '',
              'Even harmonics dominate in asymmetric (tube-like) clipping, odd ones in symmetric (tape, transistor) clipping.',
              '', '## Controls', '',
              'How far each control moves the output from the default sound, at its minimum, middle and maximum.', '',
              '| control | default | at 0 | at ½ | at 1 |', '|---|---|---|---|---|']
    for c in r['controls']:
        lines.append(f"| {c['name']} | {c['default']:.2f} | " + ' | '.join(f'{v:.1f} dB' for v in c['at']) + ' |')
    lines += ['', 'Below −80 dB a control changed nothing this probe could hear. That is a question, not a verdict: '
              'some controls only act together with another (a mix knob at zero drive, a sidechain with no key).', '']
    (out / 'README.md').write_text('\n'.join(lines), encoding='utf-8')
    return out / 'README.md'

# Copyright (c) 2026 Timur Maisuradze, SIA SixStarAudio
# SPDX-License-Identifier: MIT
"""What the bench asks a plugin. Each check returns plain data; report.py turns it into a page."""
import numpy as np

from . import measure, signals

RATE = 48000
BLOCK = 256


def _skip(p):
    # The host's own bypass and program parameters are not the plugin's controls.
    return p['name'].lower() in ('bypass', 'program') or not p.get('automatable', True)


def latency(plugin):
    x = signals.noise(-20, 3, RATE)
    y, reported, _ = plugin.one(x)
    measured = measure.delay(x[:, 0], y[:, 0], RATE // 2)
    return {'reported': reported, 'measured': measured, 'match': reported == measured}


def response(plugin, lag):
    x = signals.noise(-24, 8, RATE)
    y, _, _ = plugin.one(x)
    f, r = measure.response(x[:, 0], y[:, 0], RATE, lag)
    return {'freqs': f, 'db': r}


def distortion(plugin):
    rows = []
    jobs = [(signals.sine(f, lvl, 2, RATE), RATE, BLOCK, None) for f in (100, 1000) for lvl in (-18, -6, 0)]
    for (x, *_), (y, _, _) in zip(jobs, plugin.render(jobs)):
        f0 = 100 if len(rows) < 3 else 1000
        h = measure.harmonics(y[RATE // 2:, 0], f0, RATE)
        level_in = measure.db(measure.harmonics(x[:, 0], f0, RATE)['h'][0])
        rows.append({'freq': f0, 'level': round(float(level_in)), 'gain': float(measure.db(h['h'][0]) - level_in),
                     'thd_pct': 100 * h['thd'], 'even_odd': h['even_odd'], 'h': h['h']})
    return rows


def ballistics(plugin):
    x = signals.tone_steps(1000, (-30, -6, -30), 1.0, RATE)
    y, reported, _ = plugin.one(x)
    lag = max(0, reported)
    gain = measure.envelope_db(y[lag:, 0], RATE) - measure.envelope_db(x[:len(x) - lag, 0], RATE)
    return {'attack_ms': measure.time_constant(gain, RATE, RATE, 2 * RATE),
            'release_ms': measure.time_constant(gain, 2 * RATE, RATE, 3 * RATE - lag),
            'gain_change_db': float(np.median(gain[int(1.5 * RATE):2 * RATE]) - np.median(gain[int(0.5 * RATE):RATE]))}


def controls(plugin):
    """Does every control change the sound? Each one at 0, ½ and 1 against the defaults, on a probe
    signal with stereo noise, bass, a chord, transients and a quiet passage."""
    x = signals.probe(RATE)
    params = [p for p in plugin.params if not _skip(p)]
    jobs = [(x, RATE, BLOCK, None)]
    for p in params:
        jobs += [(x, RATE, BLOCK, {p['index']: v}) for v in (0.0, 0.5, 1.0)]
    outs = plugin.render(jobs)
    ref = outs[0][0]
    rows = []
    for i, p in enumerate(params):
        effects = []
        for y, lat, _ in outs[1 + 3 * i:4 + 3 * i]:
            n = min(len(y), len(ref))
            diff = measure.rms(y[:n] - ref[:n]) / max(measure.rms(ref[:n]), 1e-12)
            effects.append(float(measure.db(diff)))
        rows.append({'name': p['name'], 'default': p['default'], 'effect_db': max(effects), 'at': effects})
    return rows


def sample_rates(plugin):
    """The same plugin at 44.1, 48 and 96 kHz: the response should not move with the rate."""
    curves = {}
    for rate in (44100, 48000, 96000):
        x = signals.noise(-24, 6, rate)
        y, lag, _ = plugin.one(x, rate=rate)
        lag = measure.delay(x[:, 0], y[:, 0], rate // 2)
        curves[rate] = measure.response(x[:, 0], y[:, 0], rate, lag)
    f48, r48 = curves[48000]
    band = (f48 > 30) & (f48 < 16000)
    spread = 0.0
    for rate in (44100, 96000):
        f, r = curves[rate]
        spread = max(spread, float(np.max(np.abs(np.interp(f48[band], f, r) - r48[band]))))
    return {'curves': curves, 'max_spread_db': spread}


def hygiene(plugin):
    """Silence in must stay silence; nothing may come out as NaN, infinite or subnormal."""
    x = np.concatenate([signals.noise(-12, 1, RATE), signals.silence(4, RATE)])
    y, _, _ = plugin.one(x)
    tail = y[-RATE:]
    return {'nan_or_inf': int(np.count_nonzero(~np.isfinite(y))), 'subnormals': measure.subnormals(y),
            'tail_peak_db': float(measure.db(np.max(np.abs(tail))) if np.any(tail) else -np.inf)}


def speed(plugin):
    x = signals.probe(RATE, seconds=20)
    _, _, seconds = plugin.one(x)
    return {'realtime_factor': 20 / max(seconds, 1e-9), 'cpu_pct_at_48k': 100 * seconds / 20}


def run_all(plugin, log=print):
    out = {'name': plugin.name, 'vendor': plugin.info.get('vendor', ''), 'parameters': len(plugin.params)}
    for name, fn in (('latency', latency), ('distortion', distortion), ('ballistics', ballistics),
                     ('controls', controls), ('sample_rates', sample_rates), ('hygiene', hygiene), ('speed', speed)):
        log(f'  {name}')
        out[name] = fn(plugin)
        if name == 'latency':
            log('  response')
            out['response'] = response(plugin, out['latency']['measured'])
    return out

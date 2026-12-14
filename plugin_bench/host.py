# Copyright (c) 2026 Timur Maisuradze, SIA SixStarAudio
# SPDX-License-Identifier: MIT
"""Drives plugin-host: one process per batch of renders, so a sweep of hundreds stays fast."""
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent


def find_host():
    if os.getenv('PLUGIN_HOST'):
        return os.environ['PLUGIN_HOST']
    for name in ('plugin-host', 'plugin_host'):
        found = shutil.which(name)
        if found:
            return found
    for p in (HERE.parent / 'build').rglob('plugin*host*'):
        if p.is_file() and p.suffix in ('', '.exe'):
            return str(p)
    raise SystemExit('plugin-host not found: build it (see README) or set PLUGIN_HOST')


class Plugin:
    def __init__(self, path, host=None):
        self.path = str(path)
        self.host = host or find_host()
        out = subprocess.run([self.host, 'info', self.path], capture_output=True, text=True, timeout=120)
        if out.returncode:
            raise SystemExit(out.stderr.strip() or f'could not load {self.path}')
        self.info = json.loads(out.stdout)
        self.name = self.info['name']
        self.latency = self.info['latency']
        self.params = self.info['parameters']
        self._tmp = Path(tempfile.mkdtemp(prefix='plugin-bench-'))
        self.renders = 0

    def render(self, jobs):
        """jobs: [(audio, rate, block, {param index: normalised value})] -> [(output, latency, seconds)]"""
        listing = []
        for i, (audio, rate, block, params) in enumerate(jobs):
            src, dst = self._tmp / f'{self.renders}-{i}.in', self._tmp / f'{self.renders}-{i}.out'
            np.ascontiguousarray(audio, np.float32).tofile(src)
            listing.append({'in': str(src), 'out': str(dst), 'rate': rate, 'block': block,
                            'params': {str(k): float(v) for k, v in (params or {}).items()}})
        spec = self._tmp / f'{self.renders}.json'
        spec.write_text(json.dumps({'jobs': listing}), encoding='utf-8')
        self.renders += 1
        out = subprocess.run([self.host, 'render', self.path, str(spec)], capture_output=True, text=True, timeout=3600)
        if out.returncode:
            raise RuntimeError(out.stderr.strip())
        results = []
        for line, job in zip(out.stdout.strip().splitlines(), listing):
            meta = json.loads(line)
            audio = np.fromfile(job['out'], np.float32).reshape(-1, 2)
            results.append((audio, meta['latency'], meta['seconds']))
            os.remove(job['in'])
            os.remove(job['out'])
        os.remove(spec)
        return results

    def one(self, audio, rate=48000, block=256, params=None):
        return self.render([(audio, rate, block, params)])[0]

    def close(self):
        shutil.rmtree(self._tmp, ignore_errors=True)

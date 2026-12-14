# Copyright (c) 2026 Timur Maisuradze, SIA SixStarAudio
# SPDX-License-Identifier: MIT
"""plugin-bench <plugin.vst3> [--out folder]: calibrate the bench, measure the plugin, write a report."""
import argparse
import sys
from pathlib import Path

from . import calibrate, checks, report
from .host import Plugin


def main():
    ap = argparse.ArgumentParser(prog='plugin-bench', description=__doc__)
    ap.add_argument('plugin', help='path to a .vst3')
    ap.add_argument('--out', help='report folder (default: ./reports/<plugin name>)')
    ap.add_argument('--host', help='path to plugin-host (default: $PLUGIN_HOST, PATH, ./build)')
    args = ap.parse_args()

    print('calibrating the bench')
    ok, _ = calibrate.run()
    if not ok:
        sys.exit('the bench failed its own calibration: no plugin numbers would mean anything')

    plugin = Plugin(args.plugin, args.host)
    print(f'measuring {plugin.name}')
    try:
        results = checks.run_all(plugin)
    finally:
        plugin.close()
    out = Path(args.out or Path('reports') / plugin.name)
    print(f'report: {report.write(results, out)}')


if __name__ == '__main__':
    main()

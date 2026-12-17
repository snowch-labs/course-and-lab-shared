# SPDX-License-Identifier: MIT
"""Separate diagnostic, keeping verbose console overhead out of reported trials."""
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
study = runpy.run_path(str(HERE/'run.py'))


def trace(site, name, replacements):
    once = study['stage'].once
    text = study['loader'](site, name, replacements).decode()
    text = once(text, 'loglevel=5', 'loglevel=7 earlycon=uart8250,io,0x3f8,115200n8')
    text = once(text, '    return vm;', r'''
    let line = '';
    const marks = {};
    const needles = {linux:'Linux version ', memory:'Memory: ', clock:'clocksource: ',
      tty:'ttyS0 at I/O', init:'Run /init as init process', root:'v64-init: loading',
      switchRoot:'v64-init: handing off'};
    vm.phaseStats = () => marks;
    vm.add_listener('serial0-output-byte', byte => {
      if (byte !== 10) {
        line = (line + String.fromCharCode(byte)).slice(-600);
        return;
      }
      for (const [label, needle] of Object.entries(needles)) {
        if (!(label in marks) && line.includes(needle)) {
          const v = vm.measureTier();
          marks[label] = [Math.round(performance.now()), v.at(-1), v[0], v[7], v[13]];
        }
      }
      line = '';
    });
    return vm;''')
    return text.encode()


if __name__ == '__main__':
    os.umask(0o077)
    bench = study['bench']
    bench.HERE = HERE
    bench.loader = trace
    bench.bench(Path(os.environ['SITE']).resolve(), sys.argv[1], 'screen')

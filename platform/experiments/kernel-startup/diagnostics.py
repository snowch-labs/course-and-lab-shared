# SPDX-License-Identifier: MIT
"""Export numeric timing observations only. Keep incomplete probes visible."""
import csv
from pathlib import Path
import re
import sys

FIELDS = ('ms compiled retired steps invalidated failed recompiled instructions '
          'evicted ready activations misses walks hot fills conflicts').split()


def collect(files, out):
    tier = csv.writer(out, lineterminator='\n')
    tier.writerow(['trial','phase', *FIELDS])
    for log in files:
        seen = set()
        for line in log.read_text().splitlines():
            if not line.startswith('TIER '):
                continue
            _, phase, *values = line.split()
            if (phase not in ('setup','kernel','init','handoff','prompt','program')
                    or phase in seen or len(values) != len(FIELDS)
                    or not all(re.fullmatch('[0-9]+', v) for v in values)):
                raise ValueError('Invalid counters')
            seen.add(phase)
            tier.writerow([log.stem,phase,*values])


def brackets(lines):
    windows = {}
    for line in lines:
        if not line.startswith('OUTPUT '):
            continue
        if line.strip() == 'OUTPUT incomplete':
            raise ValueError('Sampling failed')
        _, key, lo, hi = line.split()
        if key in windows or not 0 < int(lo) < int(hi):
            raise ValueError('Unbounded or duplicate sample')
        windows[key] = (int(lo), int(hi))
    if set(windows) != set('0123456'):
        raise ValueError('Missing output sample')
    return windows


if __name__ == '__main__':
    root = Path(sys.argv[1])
    collect(sorted(root.glob('[0-9][0-9].log')), sys.stdout)
    for file in sorted(root.glob('[0-9][0-9].log')):
        lines = file.read_text().splitlines()
        if any(s.startswith('OUTPUT ') for s in lines):
            try:
                print(file.stem, brackets(lines), file=sys.stderr)
            except ValueError as e:
                print(file.stem, e, file=sys.stderr)

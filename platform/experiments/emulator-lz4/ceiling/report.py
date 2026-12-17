# SPDX-License-Identifier: MIT
"""Export allowlisted scalar observations only. Never copy console or session data."""
import csv
import json
from pathlib import Path
import sys

BATCHES = {
    'ceiling': 'ram-full-0 demand-full-0 demand-full-0 ram-full-0 ram-full-0 demand-full-0',
    'pilot': 'pack-full-0',
    'latency': 'demand-full-290 pack-full-290 pack-full-290 demand-full-290',
    'cpu': 'fast-screen-0 stock-full-0 no32-screen-0 sync-screen-0 diagnostic-screen-0 firmware-screen-0',
    'interp': 'interp-screen-0',
    'jit': 'profile-full-0',
    'hot': 'pack-reload-0',
    'recovery': 'fallback-full-0',
    'shell': 'boot-screen-290',
}
EVENTS = 'loader ready vm serial linux init handoff shell interactive agent ping source first repeat'.split()


def write(path, rows):
    with path.open('w', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        for row in rows:
            for name, value in row.items():
                if value is not None and name != 'trial' and type(value) is not int:
                    raise ValueError(name)
            writer.writerow(row)


def local(key, t):
    e, m, v = t['events'], t['marks'], t['stats']['shell']
    ready_only = key.startswith(('cpu/', 'jit/', 'interp/')) or '-ram-' in key
    if ready_only and (t['after'] or m['misses'] or m['loaded'] != 244629504):
        raise ValueError('Invalid memory run')
    if 'pack-' in key or 'boot-' in key:
        if m['misses'] or m['unavailable'] or m['bootCount'] != 27:
            raise ValueError('Incomplete boot set')
        if 'first' in e and m['compilerCount'] != 113:
            raise ValueError('Incomplete compiler set')
    if 'fallback-' in key and (m['unavailable'] != 5 or not m['misses']):
        raise ValueError('Demand recovery missing')
    first = e.get('first')
    if ('-full-' in key or '-reload-' in key) and not first:
        raise ValueError('Missing result')
    jit = {phase+'_'+label: value
           for phase in ('shell', 'first')
           for label, value in zip(('calls','pending','sum_ms','overlap_union_ms','max_ms'),
                                   t['stats'].get(phase+'Jit', [None]*5), strict=True)}
    return dict(trial=key, **{k+'_ms':e.get(k) for k in EVENTS},
                resident_prompt_ms=e['shell']-e['ready'],
                resident_first_ms=first-e['ready'] if first else None,
                gcc_pack_ms=m.get('compilerMs'),
                source_to_result_ms=first-e['source'] if first else None,
                rebuild_ms=e['repeat']-first if first else None,
                shell_body=t['bytes'][0], first_body=t['bytes'][1] if first else None,
                transferred=t['transferred'], hits=t['cacheHits'], peak_KiB=t.get('peakKiB'),
                individual=len(t['blocks']), misses=len(m['misses']), after_ready=t['after'],
                shell_guest=v[-1], shell_translated=v[11], shell_steps=v[12],
                shell_jit=v[0], shell_wasm_bytes=v[13],
                init_guest=t['stats']['init'][-1], wasm_compile_ms=round(t['module'][1]),
                instantiate_ms=round(t['module'][2]), **jit)


def private(root):
    for group, batch in BATCHES.items():
        for i, spec in enumerate(batch.split(), 1):
            key = f'{i:02}-{spec}'
            t = json.loads((root/group/(key+'.json')).read_text())
            if not t['ok'] or [t['name'],t['profile']] != spec.split('-')[:2]:
                raise ValueError(key)
            yield local(group+'/'+key, t)
            if group == 'hot':
                yield local(group+'/'+key+'-warm', t['warm'])


def reference(root):
    for i in range(1,6):
        lines = (root/f'reference{i}.jsonl').read_text().splitlines()
        for name, line in zip(('new','reload'), lines, strict=True):
            t = json.loads(line)
            if not t['ok'] or name != t['kind']:
                raise ValueError(name)
            first = t.get('first')
            if bool(first) != (i == 1 or name == 'reload'):
                raise ValueError('Missing or unexpected compilation')
            if i >= 4 and first and ('gapBytes' not in t or t['submit']-t['prompt'] < 13450):
                raise ValueError('Missing tablet pause')
            yield dict(trial=str(i)+'-'+name, prompt_ms=t['prompt'], prompt_bytes=t['promptBytes'],
                       gap_bytes=t.get('gapBytes'), submit_ms=t.get('submit'), listing_ms=t.get('listing'), first_ms=first,
                       submit_to_result_ms=first-t['submit'] if first else None,
                       listing_to_result_ms=first-t['listing'] if first else None,
                       repeat_ms=t.get('repeat'), first_bytes=t.get('firstBytes'),
                       completed_requests=t.get('requests'))


if __name__ == '__main__':
    root, output = map(Path, sys.argv[1:])
    write(output/'local.csv', list(private(root)))
    write(output/'public.csv', list(reference(root)))

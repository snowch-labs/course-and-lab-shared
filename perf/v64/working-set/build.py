"""Generate a release-specific private loader from two independent cold traces."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

PIN = '096b47806949684bf87c0d9589738a8fdf05c945f2cc224a8aa34e391b26463a'
LOADER = '12f3edd4b9c69b257cae0da8b5628cf8e14a46c49833d498d445f45ec249ed63'


def plan(rows, stage):
    ranks = []
    for row in rows:
        parts = [(t, path) for path, t, *_ in row['files']
                 if t < row['marks'][stage]['t'] and re.fullmatch(r'(base|c-dev)/[0-9]+\.bin', path)]
        ranks.append({path: i for i, (_, path) in enumerate(sorted(parts))})
    if len(ranks) != 2:
        raise ValueError('Expected two training runs')
    ordered = sorted(ranks[0].keys() & ranks[1].keys(),
                     key=lambda p: (sum(r[p] for r in ranks), p))
    return [[p.split('/')[0], int(Path(p).stem)] for p in ordered]


def build(root):
    loader = root/'course/linux/runtime.mjs'
    manifest = root/'v64-0.1.0-rc.2/manifest.json'
    if sha256(loader.read_bytes()).hexdigest() != LOADER or sha256(manifest.read_bytes()).hexdigest() != PIN:
        raise ValueError('Unexpected rc.2 inputs')
    source = loader.read_text()
    traces = Path(__file__).resolve().parents[1]/'evidence/runs.jsonl'
    rows = [r for r in map(json.loads, traces.read_text().splitlines())
            if r['variant']=='minimal' and r['cache']=='cold']
    boot = plan(rows, 'shell')
    build = [x for x in plan(rows, 'first') if x not in boot]
    meta = json.loads(manifest.read_bytes())
    if (len(boot), len(build)) != (37,102) or any(
            i >= len(meta[name]['parts']) for name, i in boot+build):
        raise ValueError('Unexpected working set')
    source = source.replace('  return {\n    byteLength: size,','  return {\n    part, byteLength: size,')
    source = source.replace('    vm = new V86({', '''
    const devices = {
      base: disk(url, 'base', manifest.base, manifest.chunk, fail),
      'c-dev': disk(url, 'c-dev', manifest['c-dev'], manifest.chunk, fail),
    };
    function ahead(queue) {
      async function reader() {
        while (!failed && queue.length) {
          const [name, index] = queue.shift();
          await devices[name].part(index);
        }
      }
      for (let i=0; i<4; i++) reader().catch(fail);
    }
    vm = new V86({''')
    source = source.replace("hda: disk(url, 'base', manifest.base, manifest.chunk, fail)", 'hda: devices.base')
    source = source.replace("hdb: disk(url, 'c-dev', manifest['c-dev'], manifest.chunk, fail)", "hdb: devices['c-dev']")
    source = source.replace('    return vm;', f'''    ahead({json.dumps(boot)});
    vm.prepareGcc = () => ahead({json.dumps(build)});
    return vm;''')
    return source


if __name__ == '__main__':
    root = Path(sys.argv[1])
    result = build(root)
    (root/'course/linux/planned.mjs').write_text(result)
    print(sha256(result.encode()).hexdigest())

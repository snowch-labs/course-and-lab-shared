"""Make isolated experimental loaders from the reviewed source outside Git."""
import hashlib
import json
from pathlib import Path
import sys

root = Path(sys.argv[1])
source = (root / 'course/linux/runtime.mjs').read_bytes()
if hashlib.sha256(source).hexdigest() != '12f3edd4b9c69b257cae0da8b5628cf8e14a46c49833d498d445f45ec249ed63':
    raise ValueError('Unexpected loader')
text = source.decode()


def replace_once(body, key, value):
    if body.count(key) != 1:
        raise ValueError(key)
    return body.replace(key, value)


def variant(name, body):
    path = root / 'course/linux' / (name + '.mjs')
    path.write_text(body)
    print(name, hashlib.sha256(path.read_bytes()).hexdigest())


variant('sync', replace_once(text, 'cpu_cores: 1,', 'cpu_cores: 1, ir_sync_publication: true,'))
variant('base', replace_once(text, "      hdb: disk(url, 'c-dev', manifest['c-dev'], manifest.chunk, fail),", ''))
variant('trace', replace_once(text, 'loglevel=5', 'loglevel=7 earlyprintk=serial,ttyS0,115200'))
# A trusted, one-use host capture. Do not read state from external URLs.
restore = replace_once(text, 'boot(manifestURL, sha256, onError)', 'boot(manifestURL, sha256, onError, state)')
restore = replace_once(restore, ', linux, initrd]', ']')
restore = replace_once(restore, ", 'linux.bin', 'boot.cpio'", '')
restore = replace_once(restore, 'bzimage: {buffer: linux}, initrd: {buffer: initrd},',
                       'initial_state: {buffer: state},')
variant('restore', restore)

if len(sys.argv) > 2:
    first = json.loads(Path(sys.argv[2]).read_text().splitlines()[0])
    cutoff = first['marks']['agent']['t']
    sets = {'base': [], 'c-dev': []}
    for name, start, *_ in first['files']:
        disk, file = name.split('/')
        if disk in sets and start < cutoff:
            sets[disk].append(int(file.split('.')[0]))
    for disk in sets:
        sets[disk] = sorted(set(sets[disk]))
    print(sets)
    # Populate the same verified promise cache. Bound speculation to four readers per disk.
    variant('prefetch', replace_once(text, '  return {\n    byteLength: size,',
        '  const queue = ' + json.dumps(sets) + '''[name].slice();
  async function ahead() {
    while (queue.length) await part(queue.shift());
  }
  for (let i=0; i<4; i++) ahead().catch(fail);
  return {
    byteLength: size,'''))

# Experiment only. Preserve the zero-fill contract, including on a reused VM.
for name, body in [('sparse', text), ('sparseRestore', restore)]:
    variant(name, replace_once(body,
        'wasm_fn: async imports => (await WebAssembly.instantiate(wasm, imports)).instance.exports,',
        '''wasm_fn: async imports => {
        const raw = (await WebAssembly.instantiate(wasm, imports)).instance.exports;
        return {...raw, zero_memory(addr, length) {
          if (addr !== 0 || length !== 768 * 1024 * 1024) return raw.zero_memory(addr, length);
          let cleared = 0;
          for (let p = 0; p < length; p += 65536) {
            if (!raw.is_memory_zeroed(p, 65536)) {
              raw.zero_memory(p, 65536);
              cleared += 65536;
            }
          }
          if (!raw.is_memory_zeroed(0, length)) throw Error('RAM clear failed');
          globalThis.clearedBytes = cleared;
        }};
      },'''))

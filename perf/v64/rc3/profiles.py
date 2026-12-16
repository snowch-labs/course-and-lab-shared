"""Generate a measured, selectable loader. No disk or emulator changes."""
from hashlib import sha256
from pathlib import Path
import sys
from prepare import candidate, change


def profiles(root):
    source = candidate(root)
    source = change(source, 'chunk, fail) {\n  const cache = new Map();', '''chunk, fail, cache = new Map()) {
  const used = new Set(), ahead = new Map();
  function stats() {
    let unused = 0, scheduled = 0, hits = 0;
    for (const [i, length] of ahead) {
      scheduled += length;
      if (!used.has(i)) unused += length;
      else hits++;
    }
    return {scheduled, unused, count:ahead.size, hits, used:used.size};
  }''')
    source = change(source, '    if (!cache.has(i)) {', '''    if (!speculative) used.add(i);
    if (!cache.has(i)) {''')
    source = change(source, '      const result = read(', '''      if (speculative) ahead.set(i, length);
      const result = read(''')
    source = change(source, '    part, byteLength:', '    stats, part, byteLength:')
    source = change(source, 'export async function boot(manifestURL, sha256, onError) {', '''
// A pool is a capability valid for one manifest URL and digest in this realm.
// Its backing maps are private. Never pass a pool between trust domains.
const pools = new WeakMap();
export function newPool() {
  const token = Object.freeze({});
  pools.set(token, {base:new Map(), dev:new Map(), files:new Map()});
  return token;
}

export async function boot(manifestURL, sha256, onError, profile='boot', token) {''')
    source = change(source, '  const manifest = JSON.parse', '''  const pool = pools.get(token);
  if (pool) {
    const key = JSON.stringify([url.href,sha256]);
    pool.key ??= key;
    if (pool.key !== key) throw Error('Pool release mismatch');
  }
  const manifest = JSON.parse''')
    source = change(source, '  const file = name => read(new URL(name, url), manifest.files[name]);',
                    '''  const file = async name => {
    const load = () => read(new URL(name,url),manifest.files[name]);
    if (!pool) return load();
    if (!pool.files.has(name)) pool.files.set(name,load());
    const bytes = await pool.files.get(name);
    // Mutable boot inputs get private buffers. The script becomes an immutable Blob.
    return name === 'libv86.mjs' || name === 'v86.wasm' ? bytes : bytes.slice(0);
  };''')
    source = change(source, 'manifest.base, manifest.chunk, fail)', 'manifest.base, manifest.chunk, fail, pool?.base)')
    source = change(source, "manifest['c-dev'], manifest.chunk, fail)", "manifest['c-dev'], manifest.chunk, fail, pool?.dev)")
    source = change(source, 'wasm_fn: async imports => (await WebAssembly.instantiate(wasm, imports)).instance.exports,',
                    '''wasm_fn: async imports => {
        if (!pool) return (await WebAssembly.instantiate(wasm,imports)).instance.exports;
        pool.module ??= WebAssembly.compile(wasm);
        return (await WebAssembly.instantiate(await pool.module,imports)).exports;
      },''')
    source = change(source, '    ahead([[', "    if (profile === 'boot' || profile === 'combined') ahead([[")
    source = change(source, '    vm.prepareGcc = () => ahead(gcc);', '''    vm.prepareGcc = () => {
      if (profile === 'gcc' || profile === 'combined') ahead(gcc);
    };
    vm.readStats = () => [devices.base.stats(),devices['c-dev'].stats()];''')
    return source


if __name__ == '__main__':
    root = Path(sys.argv[1])
    folder = root/'course/linux'
    text = profiles(root)
    (folder/'profiles.mjs').write_text(text)
    print(sha256(text.encode()).hexdigest())
    if (folder/'machine.mjs').exists():
        adapter = (folder/'machine.mjs').read_text()
        if sha256(adapter.encode()).hexdigest() != '0c4a091849c69ae5a2866343a947f1cf3149982ee5bdac7e49fe07a4b44879f8':
            raise ValueError('Unexpected private adapter')
        adapter = change(adapter, "'./runtime.mjs'", "'./profiles.mjs'")
        (folder/'courseCandidate.mjs').write_text(change(adapter, ', fatal);', ", fatal, 'combined');"))

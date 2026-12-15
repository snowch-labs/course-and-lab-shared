"""Generate private per-page caches around the verified rc.2 restore adapter."""
from hashlib import sha256
from pathlib import Path
import sys

folder = Path(sys.argv[1]) / 'course/linux'
src = (folder / 'sparseRestore.mjs').read_bytes()
if sha256(src).hexdigest() != '95a57d9a37ea650742eee9a2e08fbfca2d24db92dc5ee8e5a2a442278c0f6f41':
    raise ValueError('Unexpected restore adapter')
code = src.decode().replace('async function read(', 'async function verified(')
code = '''const inputs = new Map();
let compiled;
export const counts = {reads:0, hits:0, compiles:0};
async function read(url, expected, size) {
  const key = JSON.stringify([String(url), expected, size]);
  if (!inputs.has(key)) {
    counts.reads++;
    inputs.set(key, verified(url,expected,size).catch(error => {
      inputs.delete(key);
      throw error;
    }));
  } else counts.hits++;
  // Each device receives its own buffer. Only the verified master is cached.
  return (await inputs.get(key)).slice(0);
}
''' + code
old = 'const raw = (await WebAssembly.instantiate(wasm, imports)).instance.exports;'
if code.count(old) != 1:
    raise ValueError('Unexpected Wasm imports')
code = code.replace(old, '''if (!compiled) {
          counts.compiles++;
          compiled = WebAssembly.compile(wasm).catch(error => { compiled=undefined; throw error; });
        }
        const raw = (await WebAssembly.instantiate(await compiled, imports)).exports;''')
(folder / 'shared.mjs').write_text(code)

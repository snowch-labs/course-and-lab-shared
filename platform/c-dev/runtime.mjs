// Import this module from the lab's trusted build. Pin the manifest hash separately.
async function read(url, expected, size) {
  const response = await fetch(url, {redirect: 'error', credentials: 'same-origin'});
  if (response.status !== 200) throw Error('HTTP ' + response.status + ' for ' + url);
  const bytes = await response.arrayBuffer();
  if (size !== undefined && bytes.byteLength !== size) throw Error('Wrong size for ' + url);
  const hash = new Uint8Array(await crypto.subtle.digest('SHA-256', bytes));
  const hex = Array.from(hash, x => x.toString(16).padStart(2, '0')).join('');
  if (hex !== expected) throw Error('SHA-256 mismatch for ' + url);
  return bytes;
}

// The two SquashFS devices are immutable. Linux puts workspace writes in RAM.
export function disk(root, name, {size, parts}, chunk, fail) {
  const cache = new Map();
  let header;
  function part(i) {
    if (!cache.has(i)) {
      const url = new URL(name + '/' + i + '.bin', root);
      const length = Math.min(chunk, size - i * chunk);
      cache.set(i, read(url, parts[i], length).then(bytes => new Uint8Array(bytes)));
    }
    return cache.get(i);
  }
  return {
    byteLength: size,
    load() { this.onload(); },
    get_and_cache(offset, length, done) {
      this.get(offset, length, bytes => {
        if (offset === 0) header = bytes.slice(0, 512);
        done(bytes);
      });
    },
    get_from_cache(offset, length) {
      if (header && offset === 0 && length <= header.length) return header.slice(0, length);
    },
    get(offset, length, done) {
      (async () => {
        if (!Number.isSafeInteger(offset) || offset < 0 || !Number.isSafeInteger(length) ||
            length < 0 || offset + length > size) throw Error('Invalid disk read');
        const result = new Uint8Array(length);
        for (let n = 0; n < length;) {
          const start = (offset + n) % chunk;
          const bytes = await part(Math.floor((offset + n) / chunk));
          const count = Math.min(bytes.length - start, length - n);
          result.set(bytes.subarray(start, start + count), n);
          n += count;
        }
        done(result);
      })().catch(fail);
    },
    set() { fail(Error('Read-only disk ' + name)); },
    get_state() { return []; },
    set_state(state) { if (state.length) throw Error('Unexpected writable state'); },
  };
}

export async function boot(manifestURL, sha256, onError) {
  if (typeof onError !== 'function') throw Error('Provide a fatal error handler');
  const url = new URL(manifestURL, document.baseURI);
  const manifest = JSON.parse(new TextDecoder().decode(await read(url, sha256)));
  if (manifest.version !== '0.1.0-rc.2') throw Error('Unsupported runtime');
  const file = name => read(new URL(name, url), manifest.files[name]);
  const [js, wasm, bios, vga, linux, initrd] = await Promise.all(
    ['libv86.mjs', 'v86.wasm', 'seabios.bin', 'vgabios.bin', 'linux.bin', 'boot.cpio'].map(file));
  const script = URL.createObjectURL(new Blob([js], {type: 'text/javascript'}));
  let vm, failed = false;
  function fail(error) {
    if (failed) return;
    failed = true;
    vm?.destroy();
    onError(error);
  }
  try {
    const {V86} = await import(script);
    vm = new V86({
      wasm_fn: async imports => (await WebAssembly.instantiate(wasm, imports)).instance.exports,
      bios: {buffer: bios}, vga_bios: {buffer: vga},
      bzimage: {buffer: linux}, initrd: {buffer: initrd},
      cmdline: 'console=ttyS0 rdinit=/init tsc=reliable mitigations=off random.trust_cpu=on loglevel=5',
      hda: disk(url, 'base', manifest.base, manifest.chunk, fail),
      hdb: disk(url, 'c-dev', manifest['c-dev'], manifest.chunk, fail),
      memory_size: 768 * 1024 * 1024, filesystem: {},
      machine_type: 'q35', cpu_type: 'x86_64', cpu_cores: 1, acpi: true,
      net_device: {type: 'none'}, graphics_adapter: 'none', audio_device: 'none', uart1: true,
      disable_keyboard: true, disable_mouse: true, disable_speaker: true, autostart: true,
    });
    vm.add_listener('emulator-error', fail);
    return vm;
  } finally {
    URL.revokeObjectURL(script);
  }
}

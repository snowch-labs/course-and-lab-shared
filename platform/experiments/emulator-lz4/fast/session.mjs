// SPDX-License-Identifier: MIT
// Private Fast loader template. session.py supplies only pinned project sections.
/* INPUTS */

// Bound the decoded body, including responses without a trustworthy Content-Length.
async function receive(url, size, signal, optional = false) {
  const response = await fetch(url, {
    signal, redirect:'manual', credentials:'same-origin', cache:'no-store',
  });
  if (response.redirected || response.status !== 200) {
    await response.body?.cancel().catch(() => {});
    if (optional && !response.redirected && [404,408,429,502,503,504].includes(response.status)) {
      return null;
    }
    throw Error('Unexpected runtime response ' + response.status);
  }
  if (!response.body) throw Error('Missing runtime response');
  const reader = response.body.getReader();
  const bytes = new Uint8Array(size);
  let offset = 0;
  try {
    while (true) {
      const {value, done} = await reader.read();
      if (done) break;
      if (value.length > size - offset) throw Error('Oversized runtime response');
      bytes.set(value, offset);
      offset += value.length;
    }
  } finally {
    await reader.cancel().catch(() => {});
    reader.releaseLock();
  }
  if (offset !== size) throw Error('Truncated runtime response');
  return bytes.buffer;
}

export async function bootProfile(name, root, onError, {signal: owner} = {}) {
  if (!['base','c-dev'].includes(name) || typeof onError !== 'function') throw Error('Invalid boot request');
  const directory = new URL(root, document.baseURI);
  if (!directory.pathname.endsWith('/') || directory.search || directory.hash ||
      directory.username || directory.password) throw Error('Expected runtime directory');
  const url = new URL(name + '.json', directory);
  const controller = new AbortController();
  const {signal} = controller;
  const held = new Map();
  let vm, destroy, disposed, compiler;
  function stop() {
    if (signal.aborted) return disposed;
    owner?.removeEventListener('abort', stop);
    controller.abort();
    held.clear();
    // Abort listeners cannot await asynchronous emulator cleanup.
    disposed = Promise.resolve(destroy?.());
    disposed.catch(() => {});
    return disposed;
  }
  function fail(error) {
    if (signal.aborted) return;
    try { stop(); } finally { onError(error); }
  }
  async function read(path, pin, size) {
    const data = await receive(path, size, signal);
    await check(data, pin);
    signal.throwIfAborted();
    return data;
  }
  async function loadPart(diskName, i, path, pin, size) {
    signal.throwIfAborted();
    return held.get(diskName + '/' + i) ?? read(path, pin, size);
  }
  /* DISK */

  owner?.throwIfAborted();
  owner?.addEventListener('abort', stop, {once:true});
  try {
    const entry = inventory['/' + name + '.json'];
    const bytes = await read(url, entry.sha256, entry.bytes);
    const manifest = JSON.parse(new TextDecoder().decode(bytes));
    if (manifest.version !== '0.1.0-rc.3' || Boolean(manifest['c-dev']) !== (name === 'c-dev')) {
      throw Error('Unexpected runtime profile');
    }
    async function install(spec) {
      if (typeof DecompressionStream === 'undefined') return;
      const body = await receive(new URL(spec.path, url), spec.bytes, signal, true);
      if (body === null) return; // Missing optional bundle uses verified demand reads.
      const blocks = await unpack(body, spec, manifest);
      signal.throwIfAborted();
      for (const [key, block] of blocks) held.set(key, block);
    }
    const file = path => read(new URL(path, url), manifest.files[path], inventory['/' + path].bytes);
    const [js, wasm, bios, vga, linux, initrd] = await Promise.all([
      ...['libv86.mjs','v86.wasm','seabios.bin','vgabios.bin','linux.bin','boot.cpio'].map(file),
      ...(name === 'c-dev' ? packs.boot.map(install) : []),
    ]);
    signal.throwIfAborted();
    const script = URL.createObjectURL(new Blob([js], {type:'text/javascript'}));
    try {
      const {V86} = await import(script);
      signal.throwIfAborted();
      let core;
      /* MACHINE */
      destroy = vm.destroy.bind(vm);
      vm.destroy = stop;
      if (name === 'c-dev') {
        vm.prepareCompiler = async () => {
          signal.throwIfAborted();
          compiler ??= Promise.all(packs.gcc.map(install)).catch(error => {
            fail(error);
            throw error;
          });
          await compiler;
          signal.throwIfAborted();
        };
      }
      return vm;
    } finally {
      URL.revokeObjectURL(script);
    }
  } catch (error) {
    stop();
    throw error;
  }
}

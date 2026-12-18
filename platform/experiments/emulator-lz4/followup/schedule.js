// SPDX-License-Identifier: MIT
// One bounded queue per boot. The original read() verifies every response.
function scheduler(keys, read, fail, concurrency = 4, immediate = keys.length) {
  const pending = new Map(), used = new Set(), completed = new Map();
  const jobs = new Map();
  let index = 0, stopped = false, fatal, retries = 0;
  let release;
  const intent = new Promise(resolve => { release = resolve; });
  const controllers = new Set();
  function stop() {
    stopped = true;
    release();
    for (const c of controllers) c.abort();
  }
  async function worker() {
    while (!stopped && index < keys.length) {
      if (index >= immediate) {
        await intent;
        if (stopped || index >= keys.length) return;
      }
      const key = keys[index++];
      if (used.has(key) || pending.has(key)) continue;
      const controller = new AbortController();
      controllers.add(controller);
      const timeout = setTimeout(() => controller.abort(), 6000);
      const request = read(...jobs.get(key), controller.signal).then(bytes => {
        completed.set(key, bytes.byteLength);
        return bytes;
      }).catch(error => {
        if (/^(SHA-256 mismatch|Wrong size)/.test(error.message)) {
          fatal = error;
          fail(error);
        }
        stop();
        return null;
      }).finally(() => {
        clearTimeout(timeout);
        controllers.delete(controller);
      });
      pending.set(key, request);
      await request;
    }
  }
  return {
    register(name, root, {parts, size}, chunk) {
      parts.forEach((digest, i) => {
        const key = name+'/'+i;
        jobs.set(key, [new URL(key+'.bin', root), digest, Math.min(chunk, size-i*chunk)]);
      });
    },
    start() {
      if (!keys.every(key => jobs.has(key)) || new Set(keys).size !== keys.length)
        throw Error('Invalid plan');
      for (let i = 0; i < concurrency; i++) void worker();
    },
    async demand(key, fallback) {
      used.add(key);
      const request = pending.get(key);
      const data = request && await request;
      pending.delete(key);
      if (fatal) throw fatal;
      if (data) return data;
      if (request) retries++;
      return fallback();
    },
    stop,
    activate: release,
    stats() {
      let unused = 0;
      for (const [key, n] of completed) if (!used.has(key)) unused += n;
      return {completed:completed.size, unused, retries, demanded:used.size};
    },
  };
}

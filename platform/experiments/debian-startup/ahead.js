// SPDX-License-Identifier: MIT
// Insert inside disk() only for the pinned direct image. Reads are private to one VM.
  const eligible = chunk === 262144 && (
    (name === "base" && size === 35450880 && parts[0] === "7d967e7c18523b1b5922867e012cb4aa3cedff22b132b2c122ab3a548956a1dd") ||
    (name === "c-dev" && size === 215617536 && parts[0] === "6ba33526dd1bf5a07038c7cee1033419ddc47b3f1050768480ca8750f65b90a5"));
  const queue = eligible ? STARTUP_PARTS[name].slice() : [];
  async function worker() {
    while (queue.length) {
      const i = queue.shift();
      if (cache.has(i)) continue;
      const length = Math.min(chunk, size - i * chunk);
      const url = new URL(name + '/' + i + '.bin', root);
      try {
        const bytes = await read(url, parts[i], length);
        // A racing demand has priority. Leave its cache entry alone.
        if (!cache.has(i)) cache.set(i, Promise.resolve(new Uint8Array(bytes)));
      } catch (error) {
        queue.length = 0;
        if (/^(SHA-256 mismatch|Wrong size)/.test(error.message)) fail(error);
        // For an unavailable speculative response, ordinary verified demand remains.
        return;
      }
    }
  }
  for (let n = 0; n < 3; n++) void worker();

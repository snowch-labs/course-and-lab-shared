// SPDX-License-Identifier: MIT
// Only immutable, separately authenticated bytes ever enter this store.
export function createStore(scope) {
  if (!/^[a-f0-9]{64}$/.test(scope)) throw Error('Unpinned cache scope');
  const name = 'v64-fast-v1-' + scope;
  let cache;
  const stats = {hits:0, reused:0, writes:0, stored:0, rejected:0, errors:0};
  async function enable() {
    try { cache = await globalThis.caches.open(name); }
    catch { stats.errors++; }
    return !!cache;
  }
  async function clear() {
    cache = undefined;
    await globalThis.caches.delete(name);
  }
  async function verified(pin, length, load, validate) {
    if (!/^[a-f0-9]{64}$/.test(pin) || !Number.isSafeInteger(length) || length<=0)
      throw Error('Unpinned cache input');
    const key = '/.v64-fast/' + scope + '/' + pin;
    const use = async body => {
      if (body.byteLength!==length) throw Error('Wrong cached or received length');
      return validate(body);
    };
    const store = cache;
    if (store) {
      let response;
      try { response = await store.match(key); }
      catch { stats.errors++; }
      if (response) {
        try {
          if (response.status!==200 || response.headers.get('Content-Length')!==String(length))
            throw Error('Invalid cache metadata');
          const result = await use(await response.arrayBuffer());
          stats.hits++; stats.reused+=length;
          return result;
        } catch {
          stats.rejected++;
          try { await store.delete(key); } catch { stats.errors++; }
        }
      }
    }
    const body = await load();
    if (body===null) return null; // original demand fallback for unavailable packs
    const result = await use(body); // network corruption always fails closed
    if (store && store===cache) {
      try {
        await store.put(key,new Response(body,{headers:{'Content-Length':String(length)}}));
        stats.writes++; stats.stored+=length;
      } catch { stats.errors++; }
    }
    return result;
  }
  return {enable,clear,verified,stats,name};
}

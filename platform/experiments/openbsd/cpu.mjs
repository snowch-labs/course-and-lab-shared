// Private, single-core v64 diagnostic. Keep instruction addresses in scratch.
export function start(cpu) {
  const api = cpu.wm.exports;
  const fields = {compiles: 0, retired: 1, retries: 2, steps: 4, invalidated: 5,
    failed: 7, recompiles: 8, evicted: 11, activations: 13, misses: 16,
    firstCallMs: 23, bytes: 24};
  const counters = () => Object.fromEntries(Object.entries(fields)
    .map(([key, id]) => [key, api.jit_stat(0, id)]));
  const begin = counters();
  const count = () => new DataView(cpu.wasm_memory.buffer).getUint32(api.x64_fault_log_location(1), true);
  let cursor = count();
  const faults = {lost: 0, other: 0, page: 0, protection: 0, write: 0, user: 0, fetch: 0};
  function poll() {
    const end = count();
    const n = (end - cursor) >>> 0;
    cursor = end;
    // Only the most recent 16 fault records are available.
    faults.lost += Math.max(n - 16, 0);
    for (let i = 0; i < Math.min(16, n); i++) {
      if (api.x64_fault_log(i, 0, false) !== 14) {
        faults.other++;
        continue;
      }
      faults.page++;
      const error = api.x64_fault_log(i, 1, false);
      for (const [name, mask] of [['protection', 1], ['write', 2], ['user', 4], ['fetch', 16]])
        if (error & mask) faults[name]++;
    }
  }
  const timer = setInterval(poll, 4);
  const period = 997;
  api.x64_profile_start(period);
  return () => {
    clearInterval(timer);
    poll();
    api.x64_profile_start(0);
    const jit = counters();
    for (const key of Object.keys(jit)) jit[key] -= begin[key];
    const samples = api.x64_profile_count();
    if (samples >= 2 ** 20) throw Error('CPU profile truncated');
    const pcs = {};
    for (let i = 0; i < samples; i++) {
      const half = field => BigInt(api.x64_profile_sample(i, field) >>> 0);
      const pc = ((half(1) << 32n) | half(0)).toString(16);
      pcs[pc] = (pcs[pc] || 0) + 1;
    }
    return {jit, faults, period, samples, pcs};
  };
}

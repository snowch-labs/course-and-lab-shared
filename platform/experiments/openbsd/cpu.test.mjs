import test from 'node:test';
import assert from 'node:assert/strict';
import {start} from './cpu.mjs';

test('overwritten records stay unknown and page fault properties can overlap', () => {
  const buffer = new ArrayBuffer(8);
  const cpu = {wasm_memory: {buffer}, wm: {exports: {
    jit_stat: () => 0,
    x64_fault_log_location: () => 4,
    x64_profile_start() {},
    x64_profile_count: () => 1,
    x64_profile_sample: (i, high) => high ? -1 : 42,
    x64_fault_log: (i, field) => field === 0 ? (i === 0 ? 6 : 14) : 7,
  }}};
  const finish = start(cpu);
  new DataView(buffer).setUint32(4, 19, true);
  const {faults, pcs} = finish();
  assert.deepEqual(faults, {lost: 3, other: 1, page: 15, protection: 15,
    write: 15, user: 15, fetch: 0});
  assert.deepEqual(pcs, {ffffffff0000002a: 1});
});

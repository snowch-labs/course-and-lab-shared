// SPDX-License-Identifier: MIT
const {test} = require('node:test');
const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const {join} = require('node:path');
const {runInNewContext} = require('node:vm');

const source = readFileSync(join(__dirname, 'probe.js'), 'utf8');

function load(names, applied) {
  const table = new TextEncoder().encode(names);
  const core = {
    memory: table,
    jit_switch_text: () => 0,
    jit_switch_text_length: () => table.length,
    jit_switch_explicit: id => applied[id],
    jit_stat: (client, id) => id,
  };
  const vm = {};
  runInNewContext(source, {core, vm, TextDecoder, EXPECTED_SETTINGS: {x64_first_heat:16000}});
  return vm.measureTier;
}

test('unavailable or silently ignored switch fails the measurement', () => {
  assert.throws(load('other 0\n', [16000]), /Inactive switch/);
  assert.throws(load('x64_first_heat 2000\n', [2000]), /Inactive switch/);
});

test('use switch names and numeric counters only', () => {
  const sample = load('other 0\nx64_first_heat 2000\n', [0,16000]);
  assert.deepEqual([...sample()], [0,5,7,8,9,11,16,30,33,34,35]);
});

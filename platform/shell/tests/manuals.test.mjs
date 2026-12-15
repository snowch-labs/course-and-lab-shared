// Tests for the NEW Manuals component's reference model and validation.
import test from 'node:test';
import assert from 'node:assert/strict';
import {referenceEntry, referencesFor} from '../src/manuals.mjs';
import {defineShell} from '../src/config.mjs';

const real = {tool: 'lscpu', command: 'man lscpu', docs: 'https://man7.org/linux/man-pages/man1/lscpu.1.html', version: 'util-linux 2.39'};

test('a complete entry is normalised and frozen', () => {
  const entry = referenceEntry(real);
  assert.deepEqual({...entry}, {...real, lab: null});
  assert.ok(Object.isFrozen(entry));
});

test('an entry needs a command or a documentation link, not necessarily both', () => {
  assert.throws(() => referenceEntry({tool: 'lscpu', version: '2.39'}), /needs a command or a documentation link/);
  assert.equal(referenceEntry({tool: 'lspci', command: 'lspci --help', version: '3.10'}).docs, null);
  assert.equal(referenceEntry({tool: 'lspci', docs: 'https://example.org/lspci', version: '3.10'}).command, null);
});

test('tool and version are required; unknown fields are rejected', () => {
  assert.throws(() => referenceEntry({command: 'x --help', version: '1'}), /needs a tool name/);
  assert.throws(() => referenceEntry({tool: 'x', command: 'x --help'}), /needs the version/);
  assert.throws(() => referenceEntry({...real, url: 'https://example.org'}), /unknown field "url"/);
  assert.throws(() => referenceEntry(null), /must be an object/);
});

test('commands are one line and links are absolute http(s) URLs', () => {
  assert.throws(() => referenceEntry({...real, command: 'man lscpu\nrm -rf /'}), /one non-empty line/);
  assert.throws(() => referenceEntry({...real, command: '  '}), /one non-empty line/);
  assert.throws(() => referenceEntry({...real, docs: '/manual'}), /absolute URL/);
  assert.throws(() => referenceEntry({...real, docs: 'javascript:alert(1)'}), /http or https/);
});

test('a lab implementation lists unimplemented options explicitly; an empty list is allowed', () => {
  const lab = {tool: 'nvidia-smi', command: 'nvidia-smi --help', version: 'lab 0.3'};
  assert.deepEqual(referenceEntry({...lab, lab: {unimplemented: ['--query-gpu', '-l']}}).lab.unimplemented, ['--query-gpu', '-l']);
  assert.deepEqual(referenceEntry({...lab, lab: {unimplemented: []}}).lab.unimplemented, []);
  assert.throws(() => referenceEntry({...lab, lab: {}}), /unimplemented/);
  assert.throws(() => referenceEntry({...lab, lab: true}), /unimplemented/);
  assert.throws(() => referenceEntry({...lab, lab: {unimplemented: '--json'}}), /unimplemented/);
  assert.throws(() => referenceEntry({...lab, lab: {unimplemented: ['']}}), /option names/);
  assert.throws(() => referenceEntry({...lab, lab: {unimplemented: [], partial: true}}), /unimplemented/);
});

test('references come from a map or a function of the route', () => {
  const map = {cpu: [real]};
  assert.equal(referencesFor(map, 'cpu')[0].tool, 'lscpu');
  assert.deepEqual(referencesFor(map, 'memory'), []);
  assert.deepEqual(referencesFor(map, 'toString'), [], 'only own keys are routes');
  const fn = route => route === 'cpu' ? [real] : null;
  assert.equal(referencesFor(fn, 'cpu').length, 1);
  assert.deepEqual(referencesFor(fn, 'other'), []);
  assert.throws(() => referencesFor(() => real, 'cpu'), /must be a list/);
  assert.throws(() => referencesFor({cpu: [{tool: 'lscpu', version: '1'}]}, 'cpu'), /command or a documentation link/);
});

test('defineShell carries an optional manuals section and validates a map early', () => {
  assert.equal(defineShell({appId: 'a', appName: 'A'}).manuals, null);
  const config = defineShell({appId: 'a', appName: 'A', manuals: {references: {cpu: [real]}}});
  assert.equal(config.manuals.appId, 'a');
  assert.throws(() => defineShell({appId: 'a', appName: 'A', manuals: {references: {cpu: [{tool: 'x', version: '1'}]}}}), /command or a documentation link/);
  assert.throws(() => defineShell({appId: 'a', appName: 'A', manuals: {}}), /needs references/);
  const lazy = defineShell({appId: 'a', appName: 'A', manuals: {references: () => [{tool: 'x', version: '1'}]}});
  assert.equal(typeof lazy.manuals.references, 'function');
});

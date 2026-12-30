// Tests for the NEW Manuals component's reference model and validation.
import test from 'node:test';
import assert from 'node:assert/strict';
import {callReference, findCalls, referenceEntry, referencesFor} from '../src/manuals.mjs';
import {defineShell} from '../src/config.mjs';

const real = {tool: 'lscpu', command: 'man lscpu', docs: 'https://man7.org/linux/man-pages/man1/lscpu.1.html', version: 'util-linux 2.39'};

test('a complete entry is normalised and frozen', () => {
  const entry = referenceEntry(real);
  assert.deepEqual({...entry}, {...real, lab: null, page: null, anchor: null, note: null});
  assert.ok(Object.isFrozen(entry));
});

test('an entry needs a command or a documentation link, not necessarily both', () => {
  assert.throws(() => referenceEntry({tool: 'lscpu', version: '2.39'}), /needs a command or a documentation link/);
  assert.equal(referenceEntry({tool: 'lspci', command: 'lspci --help', version: '3.10'}).docs, null);
  assert.equal(referenceEntry({tool: 'lspci', docs: 'https://example.org/lspci', version: '3.10'}).command, null);
});

test('an entry can say in the course\'s words what the lesson uses it for', () => {
  assert.equal(referenceEntry({...real, note: 'lscpu shows the CPUs of the guest.'}).note, 'lscpu shows the CPUs of the guest.');
  assert.throws(() => referenceEntry({...real, note: '  '}), /note must be text/);
  assert.throws(() => referenceEntry({...real, note: 3}), /note must be text/);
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

const call = {id: 'grid', group: 'Kernels', name: 'cuda.grid(1)', what: 'Gives a thread its own number.', example: 'i = cuda.grid(1)', first: 'lesson 1.2', manual: 'Numba', docs: 'https://example.org/grid'};
const book = {calls: [call], manuals: [{name: 'Numba', version: '1.0', docs: 'https://example.org/'}], lessons: {two: ['grid']}};
test('a short reference checks its calls, its manuals and its lessons', () => {
  assert.equal(callReference(book).calls.length, 1);
  const wrong = (change, message) => assert.throws(() => callReference({...book, ...change}), message);
  wrong({calls: []}, /needs calls and manuals/);
  wrong({manuals: [{name: 'Numba', docs: 'https://example.org/'}]}, /needs a name and the version/);
  wrong({calls: [{...call, what: ''}]}, /needs what as text/);
  wrong({calls: [{...call, url: 'x'}]}, /unknown field "url"/);
  wrong({calls: [{...call, docs: 'javascript:alert(1)'}]}, /http or https/);
  wrong({calls: [{...call, manual: 'NumPy'}]}, /not one of the manuals/);
  wrong({calls: [call, call]}, /is there twice/);
  wrong({lessons: {two: ['gird']}}, /Lesson two: there is no call "gird"/);
  wrong({limits: {title: 'Limits'}}, /title and a list/);
  wrong({limits: {title: 'Limits', items: []}}, /title and a list/);
  wrong({lesson: {two: ['grid']}}, /unknown field "lesson"/);
  wrong({lessons: {two: 'grid'}}, /Lesson two: needs a list/);
  wrong({manuals: [book.manuals[0], book.manuals[0]]}, /same name/);
  assert.throws(() => defineShell({appId: 'a', appName: 'A', manuals: {reference: book, references: {}}}), /not both/);
  assert.doesNotThrow(() => defineShell({appId: 'a', appName: 'A', manuals: {reference: book}}));
  assert.throws(() => defineShell({appId: 'a', appName: 'A', manuals: {reference: {...book, calls: []}}}), /needs calls/);
});
test('calls of one group stand together', () => {
  const calls = [call, {...call, id: 'zeros', group: 'Arrays'}, {...call, id: 'jit'}];
  assert.deepEqual(callReference({...book, calls}).calls.map(({id}) => id), ['grid', 'jit', 'zeros']);
});
test('a search looks at the name, the description and the other words, and needs every word', () => {
  const calls = [call, {...call, id: 'copy', name: 'copy_to_host()', what: 'Copies an array back.', words: 'print result'}];
  const found = query => findCalls(calls, query).map(({id}) => id);
  assert.deepEqual([found('GRID'), found('number thread'), found('print'), found('copy grid'), found(' ')], [['grid'], ['grid'], ['copy'], [], ['grid', 'copy']]);
});

test('an entry or a call can name its page in the manual set, and a part of it', () => {
  assert.deepEqual([referenceEntry({...real, page: 'lscpu.1', anchor: 'e'}).page, referenceEntry({...real, page: 'lscpu.1', anchor: 'e'}).anchor], ['lscpu.1', 'e']);
  assert.throws(() => referenceEntry({...real, page: ''}), /page must name a page/);
  assert.throws(() => referenceEntry({...real, anchor: 'e'}), /anchor needs a page/);
  assert.equal(callReference({...book, calls: [{...call, page: 'grid.1', anchor: 'x'}]}).calls[0].page, 'grid.1');
  assert.throws(() => callReference({...book, calls: [{...call, anchor: 'x'}]}), /anchor needs a page/);
});
test('a course may have a manual set alone, and its options are checked', () => {
  assert.doesNotThrow(() => defineShell({appId: 'a', appName: 'A', manuals: {set: 'manuals/'}}));
  assert.doesNotThrow(() => defineShell({appId: 'a', appName: 'A', manuals: {references: {}, set: {url: 'manuals/', pageUrl: 'manuals/', keepAll: true}}}));
  assert.throws(() => defineShell({appId: 'a', appName: 'A', manuals: {set: {pageUrl: 'manuals/'}}}), /address of the manual set/);
  assert.throws(() => defineShell({appId: 'a', appName: 'A', manuals: {set: {url: 'manuals/', cache: 'x'}}}), /unknown field "cache"/);
  assert.throws(() => defineShell({appId: 'a', appName: 'A', manuals: {set: {url: 'manuals/', notices: null}}}), /set.notices: .* is needed/, 'the link to the list of licences cannot be left out');
  assert.throws(() => defineShell({appId: 'a', appName: 'A', manuals: {}}), /or a manual set/);
});
test('an entry with a page may leave out docs; without a page it needs what it did before', () => {
  const bare = referenceEntry({tool: 'lscpu', version: '2.39', page: 'lscpu.1'});
  assert.deepEqual([bare.page, bare.docs, bare.command], ['lscpu.1', null, null]);
  assert.equal(referenceEntry({tool: 'fclose(3)', version: '6.03', docs: real.docs}).docs, real.docs);
  assert.equal(referenceEntry({...real, page: 'lscpu.1'}).docs, real.docs);
  assert.throws(() => referenceEntry({tool: 'x', version: '1'}), /command or a documentation link/);
  assert.throws(() => referenceEntry({tool: 'x', version: '1', page: 'x.1', docs: '/manual'}), /absolute URL/);
});
test('a call with a page may leave out docs; without a page it needs docs', () => {
  const {docs, ...bare} = call;
  assert.equal(callReference({...book, calls: [{...bare, page: 'grid.1'}]}).calls[0].docs, undefined);
  assert.equal(callReference({...book, calls: [call]}).calls[0].docs, docs);
  assert.equal(callReference({...book, calls: [{...call, page: 'grid.1'}]}).calls[0].docs, docs);
  assert.throws(() => callReference({...book, calls: [bare]}), /needs docs or a page/);
  assert.throws(() => callReference({...book, calls: [{...call, page: 'grid.1', docs: ''}]}), /needs docs as text/);
  assert.throws(() => callReference({...book, calls: [{...call, page: 'grid.1', docs: 'javascript:alert(1)'}]}), /http or https/);
  assert.throws(() => callReference({...book, manuals: [{name: 'Numba', version: '1.0'}]}), /docs must be an http or https URL/);
});

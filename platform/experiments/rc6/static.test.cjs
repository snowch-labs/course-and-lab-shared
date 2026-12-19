// SPDX-License-Identifier: MIT
const test = require('node:test');
const assert = require('node:assert/strict');
const { gzipSync } = require('node:zlib');
const { createHash } = require('node:crypto');
const { stage } = require('./static.cjs');

test('private staging binds the machine, helper, state and every block before writing', () => {
  const sha = bytes => createHash('sha256').update(bytes).digest('hex');
  const disk = { size: 1, parts: [sha('a')] };
  const manifest = JSON.stringify({chunk:1, base:disk, 'c-dev':disk});
  const files = new Map(Object.entries({
    'c-dev.json':manifest, 'base/0.bin':Buffer.from('a'), 'c-dev/0.bin':Buffer.from('a'),
    'loader.mjs':'loader', session:'helper',
  }));
  const body = gzipSync('state');
  const spec = {
    machine:'v64-c-dev-q35-256-uart2-v1:'+sha(manifest)+':'+sha('loader'),
    helper:sha('helper'), bytes:body.length, raw:5, sha256:sha(body),
  };
  for (const patch of [{machine:'other'}, {helper:'wrong'}, {bytes:2}, {raw:4}, {raw:6}, {sha256:'x'}]) {
    assert.throws(() => stage(files,'',{body,spec:{...spec,...patch}}));
    assert.equal(files.has('prepared.gz'),false);
  }
  const prefix = '/lab/linux/';
  const hosted = new Map([...files].map(([name, value]) => [prefix + name, value]));
  hosted.set(prefix + 'profile-data.mjs', Buffer.from('export const inventory={};'));
  for (const url of ['http://lab.test/lab/linux/', 'https://lab.test/other/',
                     'https://lab.test/lab/linux/?v=1', 'https://u@lab.test/lab/linux/']) {
    assert.throws(() => stage(hosted, prefix, {body,spec}, url));
    assert.equal(hosted.has(prefix + 'prepared.gz'), false);
  }
  const url = 'https://lab.test/lab/linux/';
  const sealed = stage(hosted, prefix, {body,spec}, url);
  const binding = JSON.stringify([url, sealed.descriptor]);
  assert.ok(hosted.get(prefix + 'profile-data.mjs').includes(JSON.stringify(binding)));
  const result = stage(files,'',{body,spec});
  assert.equal(result.disks.count,2);
  assert.equal(result.descriptor.staged,true);
  assert.equal(files.has('session'),false);
  assert.equal(files.get('prepared.gz'),body);
});

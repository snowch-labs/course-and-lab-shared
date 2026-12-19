// SPDX-License-Identifier: MIT
const test = require('node:test');
const assert = require('node:assert/strict');
const { createHash } = require('node:crypto');
const { auditDisks } = require('./fixture.cjs');

test('require all disk blocks even if the lesson never requested them', () => {
  const digest = data => createHash('sha256').update(data).digest('hex');
  const manifest = {
    chunk: 2,
    base: { size: 2, parts: [digest('ab')] },
    'c-dev': { size: 3, parts: [digest('cd'), digest('e')] },
  };
  const files = new Map([['/base/0.bin', Buffer.from('ab')], ['/c-dev/0.bin', Buffer.from('cd')]]);
  const audit = () => auditDisks(files, '/', manifest);
  assert.throws(audit, /Missing c-dev/);
  for (const bad of ['f', 'ee', '']) {
    files.set('/c-dev/1.bin', Buffer.from(bad));
    assert.throws(audit, /c-dev/);
  }
  files.set('/c-dev/1.bin', Buffer.from('e'));
  const result = audit();
  assert.equal(result.count, 3);
  assert.deepEqual(result, audit());
  manifest.base.parts.push(digest(''));
  assert.throws(audit, /part count/);
});

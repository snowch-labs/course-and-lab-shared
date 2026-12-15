const {test} = require('node:test');
const assert = require('node:assert/strict');
const {diskPart} = require('./parts.cjs');

const data = Buffer.from('0123456789');

test('v64 parts reassemble exactly, including a short final part', () => {
  const parts = [0, 4, 8].map(start =>
    diskPart(data, `/c-dev-${start}-${start + 4}.sqfs`, 4));
  assert.deepEqual(parts.map(part => part.length), [4, 4, 2]);
  assert.deepEqual(Buffer.concat(parts), data);
});

test('reject whole disks, malformed, unaligned and out-of-bounds reads', () => {
  for (const path of ['/c-dev.sqfs', '/c-dev-0-4.sqfs.bak', '/c-dev-00-4.sqfs',
                      '/c-dev-1-5.sqfs', '/c-dev-4-7.sqfs', '/c-dev-12-16.sqfs'])
    assert.throws(() => diskPart(data, path, 4));
});

test('keep base and C disk reads separate', () => {
  assert.equal(diskPart(data, '/base-4-8.sqfs', 4, 'base').toString(), '4567');
  assert.throws(() => diskPart(data, '/base-0-4.sqfs', 4));
  assert.throws(() => diskPart(data, '/c-dev-0-4.sqfs', 4, 'base'));
  assert.throws(() => diskPart(data, '/base.sqfs', 4, 'base'));
});

import assert from 'node:assert/strict';
import { test } from 'node:test';
import { sectorReader } from './sector-cache.mjs';

test('synchronous hits are isolated from consumer writes and other guests', () => {
  let fetches = 0;
  const get = (i, n, done) => {
    fetches++;
    queueMicrotask(() => done(new Uint8Array(n).fill(42)));
  };
  const read = sectorReader(get, 17, 8);
  return new Promise(resolve => read(0, 3, resolve)).then(data => {
    data[0] = 10;
    let hit;
    read(0, 1, b => { hit = b[0]; });
    assert.equal(hit, 42);
    assert.equal(fetches, 1);
    sectorReader(get, 17, 8)(0, 1, () => {});
    assert.equal(fetches, 2);
  });
});

test('final partial part, crossing and invalid reads', () => {
  const calls = [];
  const read = sectorReader((i, n, done) => {
    calls.push([i, n]);
    if (i < 0 || i + n > 17) throw Error('bounds');
    done(new Uint8Array(n));
  }, 17, 8);
  read(16, 1, b => assert.equal(b.length, 1));
  read(7, 3, b => assert.equal(b.length, 3));
  assert.throws(() => read(-1, 1, () => {}), /bounds/);
  assert.throws(() => read(16, 2, () => {}), /bounds/);
  assert.deepEqual(calls, [[16, 1], [7, 3], [-1, 1], [16, 2]]);
});

test('a failed part cannot populate the cache and the oldest part is evicted', () => {
  const chunk = 262144;
  let attempts = 0;
  const read = sectorReader((i, n, done) => {
    if (++attempts === 1) throw Error('hash mismatch');
    done(new Uint8Array(n));
  }, 17 * chunk, chunk);
  assert.throws(() => read(0, 1, () => {}), /hash mismatch/);
  for (let i = 0; i < 17; i++) read(i * chunk, 1, () => {});
  read(0, 1, () => {});
  assert.equal(attempts, 19);
});

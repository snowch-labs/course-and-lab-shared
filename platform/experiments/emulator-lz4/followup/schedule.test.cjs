// SPDX-License-Identifier: MIT
const {test} = require('node:test');
const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const {join} = require('node:path');
const {runInNewContext} = require('node:vm');
const scheduler = runInNewContext(readFileSync(join(__dirname, 'schedule.js'), 'utf8') + '\nscheduler',
  {URL, AbortController, setTimeout, clearTimeout});

function make(read, fail = assert.fail, keys = ['base/0']) {
  const q = scheduler(keys, read, fail);
  q.register('base', 'https://example.invalid/test/', {parts:['A','B'], size:7}, 4);
  return q;
}

test('demand joins a verified in-flight part, including the short tail', async () => {
  let calls = 0;
  const q = make(async (url, digest, size) => {
    calls++;
    assert.equal(url.pathname, '/test/base/1.bin');
    assert.equal(digest, 'B');
    assert.equal(size, 3);
    return new ArrayBuffer(3);
  }, assert.fail, ['base/1']);
  q.start();
  assert.equal((await q.demand('base/1',assert.fail)).byteLength,3);
  assert.equal(calls,1);
  assert.equal(q.stats().unused,0);
});

test('transient error leaves verified demand available', async () => {
  const q = make(async () => {throw Error('HTTP 503');});
  q.start();
  assert.equal(await q.demand('base/0', () => 42), 42);
  assert.equal(q.stats().retries,1);
});

test('integrity failures cannot be downgraded to fallback', async () => {
  for (const reason of ['Wrong size','SHA-256 mismatch']) {
    let fatal;
    const q = make(async () => {throw Error(reason);}, err => {fatal=err;});
    q.start();
    await assert.rejects(q.demand('base/0',assert.fail), new RegExp(reason));
    assert.equal(fatal.message, reason);
  }
});

test('reject out-of-range and duplicate plans before fetching', () => {
  for (const keys of [['base/0','base/0'],['base/2']])
    assert.throws(() => make(assert.fail,assert.fail,keys).start(), /Invalid plan/);
});

test('a stopped queue cancels outstanding reads', async () => {
  let cancelled = false;
  const q = make((url, pin, length, signal) => new Promise((_,reject) =>
    signal.addEventListener('abort', () => {cancelled=true; reject(Error('aborted'));})));
  q.start();
  q.stop();
  assert(cancelled);
});

test('C chunks stay idle until a learner requests compilation', async () => {
  const fetched = [];
  const q = scheduler(['base/0','base/1'], async url => {
    fetched.push(url.pathname);
    return new ArrayBuffer(4);
  }, assert.fail, 4, 1);
  q.register('base','https://example.invalid/',{parts:['a','b'],size:8},4);
  q.start();
  await new Promise(resolve=>setImmediate(resolve));
  assert.deepEqual(fetched,['/base/0.bin']);
  q.activate();
  await new Promise(resolve=>setImmediate(resolve));
  assert.deepEqual(fetched,['/base/0.bin','/base/1.bin']);
});

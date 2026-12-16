import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { multiboot } from './multiboot.mjs';

test('reject an unrecognised kernel before interpreting its bytes', async () => {
  await assert.rejects(multiboot(new Uint8Array(64)), /Unexpected OpenBSD kernel/);
});

test('pinned kernel, layout and per-boot randomness', {skip: !process.env.OPENBSD_KERNEL}, async () => {
  const kernel = readFileSync(process.env.OPENBSD_KERNEL);
  const a = Buffer.from(await multiboot(kernel));
  const b = Buffer.from(await multiboot(kernel));
  const base = 0xfff000, metadata = 0x2c5c000 - base;
  const word = pos => a.readUInt32LE(pos);
  assert.equal(word(0), 0x1badb002);
  assert.equal((word(0) + word(4) + word(8)) >>> 0, 0);
  assert.equal(word(16), base);
  assert.equal(word(20), base + a.length);
  assert.equal(word(28), base + 32);
  assert.equal(word(40), 0x1001000);
  assert.equal(word(128), 2);
  assert.equal(word(140), word(20));
  assert.ok(a.subarray(4096, 8192).equals(kernel.subarray(0, 4096)));
  assert.ok(a.subarray(4096 + 0x1a9d000 + 0x6ddb0, metadata).every(x => x === 0));
  assert.equal(a.length - metadata, 4917936);
  assert.equal(word(metadata), 0x464c457f);
  assert.equal(word(metadata + 40), 64);
  const start = 4096 + 0x1a92000, end = start + 0xa418;
  assert.notEqual(a.buffer, b.buffer);
  assert.ok(!a.subarray(start, end).equals(b.subarray(start, end)));
  assert.ok(a.subarray(0, start).equals(b.subarray(0, start)));
  assert.ok(a.subarray(end).equals(b.subarray(end)));
  assert.ok(kernel.equals(readFileSync(process.env.OPENBSD_KERNEL)));
  kernel[4096] ^= 1;
  await assert.rejects(multiboot(kernel), /Unexpected OpenBSD kernel/);
});

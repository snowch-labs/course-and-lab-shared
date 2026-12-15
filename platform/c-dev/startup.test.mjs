import {test} from 'node:test';
import assert from 'node:assert/strict';
import {webcrypto, createHash} from 'node:crypto';
import {gzipSync} from 'node:zlib';
import {bootInputs} from './startup.mjs';

globalThis.crypto ??= webcrypto;
test('cold boot reads the kernel and initramfs only', async () => {
  const inputs = await bootInputs(async path => path);
  assert.equal(inputs.bzimage, '/linux.bin');
  assert.equal(inputs.initrd, '/boot.cpio');
  assert.equal(inputs.initial_state, undefined);
});

test('prepared boot skips both cold assets and checks integrity before decoding', async () => {
  const payload = gzipSync('sample');
  const digest = createHash('sha256').update(payload).digest('hex');
  const read = async path => {
    assert.equal(path, '/boot.gz');
    return {buffer: Uint8Array.from(payload).buffer};
  };
  const inputs = await bootInputs(read, digest);
  assert.equal(Buffer.from(inputs.initial_state.buffer).toString(), 'sample');
  assert.equal(inputs.bzimage, undefined);
  await assert.rejects(bootInputs(read, ''), /Invalid boot digest/);
  payload[0] ^= 1;
  await assert.rejects(bootInputs(read, digest), /changed in transit/);
});

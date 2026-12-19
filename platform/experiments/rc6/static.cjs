// SPDX-License-Identifier: MIT
// Only accepts the trusted, in-process seal from a clean local capture.
const { createHash } = require('node:crypto');
const { gunzipSync } = require('node:zlib');
const assert = require('node:assert/strict');
const { auditDisks } = require('./fixture.cjs');
const sha = (bytes) => createHash('sha256').update(bytes).digest('hex');

function stage(files, prefix, image, hostedDirectory) {
  const get = (name) => files.get(prefix + name);
  const { spec, body } = image;
  const expected =
    'v64-c-dev-q35-256-uart2-v1:' + sha(get('c-dev.json')) + ':' + sha(get('loader.mjs'));
  assert.equal(spec.machine, expected);
  assert.equal(spec.helper, sha(get('session')));
  assert.equal(body.length, spec.bytes);
  assert.ok(body.length > 0 && body.length <= 32 * 1024 ** 2);
  assert.equal(sha(body), spec.sha256);
  assert.ok(Number.isSafeInteger(spec.raw) && spec.raw > 0 && spec.raw <= 64 * 1024 ** 2);
  assert.equal(gunzipSync(body, { maxOutputLength: spec.raw }).length, spec.raw);
  const disks = auditDisks(files, prefix, JSON.parse(get('c-dev.json')));
  const descriptor = { ...spec, encoding: 'gzip', staged: true, parallel: true, ping: true };
  if (hostedDirectory !== undefined) {
    const url = new URL(hostedDirectory);
    assert.equal(url.protocol, 'https:');
    assert.equal(url.href, hostedDirectory);
    assert.equal(url.origin + prefix, hostedDirectory);
    assert.match(prefix, /^\/(?:[a-zA-Z0-9_.-]+\/)+$/);
    const config = get('profile-data.mjs');
    assert.ok(Buffer.isBuffer(config));
    const binding = JSON.stringify([hostedDirectory, descriptor]);
    files.set(prefix + 'profile-data.mjs', Buffer.concat([
      config, Buffer.from('\nexport const hosted=' + JSON.stringify(binding) + ';\n'),
    ]));
  }
  files.set(prefix + 'prepared.gz', body);
  // Keep capture-only helper delivery out of the static overlay.
  files.delete(prefix + 'session');
  return { disks, descriptor };
}
module.exports = { stage };

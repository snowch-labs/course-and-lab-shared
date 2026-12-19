// SPDX-License-Identifier: MIT
const fs = require('node:fs');
const path = require('node:path');
const { createHash } = require('node:crypto');
const assert = require('node:assert/strict');
const { gzipSync } = require('node:zlib');
const sha = (bytes) => createHash('sha256').update(bytes).digest('hex');
function fixture(profiles, helper) {
  assert.equal(sha(profiles), '8518756772e01c48e669c0fa56d15e987de8b570ea97b3bbb46a56993429a34d');
  assert.equal(sha(helper), '891e7740366a7127d85744a5bf4fcbbb9d15d0db637e841e39b6dd6e24b2b0d9');
  const modules = new Map([
    ['session', helper],
    ['runtime.mjs', fs.readFileSync(path.join(__dirname, 'runtime.mjs'))],
    ['ping.mjs', fs.readFileSync(path.join(__dirname, 'ping.mjs'))],
  ]);
  for (const name of ['loader.mjs', 'session.mjs'])
    modules.set(name, fs.readFileSync(path.join(__dirname, '../rc5-profile', name)));
  const config = (key) =>
    JSON.parse(
      profiles
        .toString()
        .split('\n')
        .find((line) => line.startsWith('const ' + key + ' = '))
        .split(' = ')[1]
        .slice(0, -1),
    );
  const inventory = config('inventory');
  inventory['/loader.mjs'] = { sha256: sha(modules.get('loader.mjs')) };
  modules.set(
    'profile-data.mjs',
    Buffer.from(
      'export const inventory=' +
        JSON.stringify(inventory) +
        ',packs=' +
        JSON.stringify(config('packs')) +
        ';',
    ),
  );
  return {
    modules,
    seal({ machine, encoded }) {
      const raw = Buffer.from(encoded, 'base64');
      const body = gzipSync(raw, { level: 1 });
      return {
        raw,
        body,
        spec: { machine, bytes: body.length, raw: raw.length, sha256: sha(body), helper: sha(helper) },
      };
    },
  };
}
module.exports = { fixture };

// Reconstruct missing demand reads from verified packs without changing the Pages build.
function complete(files, prefix) {
  const profiles = files.get(prefix + 'profiles.mjs');
  const packs = JSON.parse(
    profiles
      .toString()
      .split('\n')
      .find((s) => s.startsWith('const packs = '))
      .slice(14, -1),
  );
  const manifest = JSON.parse(files.get(prefix + 'c-dev.json'));
  for (const spec of [...packs.boot, ...packs.gcc]) {
    const compressed = files.get(prefix + spec.path);
    assert.equal(sha(compressed), spec.sha256);
    const raw = require('node:zlib').gunzipSync(compressed, { maxOutputLength: spec.raw });
    let offset = 0;
    for (const key of spec.keys) {
      const [disk, i] = key.split('/');
      const size = Math.min(manifest.chunk, manifest[disk].size - i * manifest.chunk);
      const part = raw.subarray(offset, offset + size);
      assert.equal(sha(part), manifest[disk].parts[i]);
      files.set(prefix + key + '.bin', part);
      offset += size;
    }
    assert.equal(offset, spec.raw);
  }
}
module.exports.complete = complete;

// Check the full read surface, including parts untouched by the smoke lesson.
// The caller authenticates the profile and manifest before this local audit.
function auditDisks(files, prefix, manifest) {
  const inventory = createHash('sha256');
  let count = 0;
  for (const disk of ['base', 'c-dev']) {
    const { size, parts } = manifest[disk];
    assert.equal(parts.length, Math.ceil(size / manifest.chunk), disk + ' part count');
    for (const [i, digest] of parts.entries()) {
      const name = disk + '/' + i + '.bin';
      const bytes = files.get(prefix + name);
      assert.ok(bytes, 'Missing ' + name);
      assert.equal(bytes.length, Math.min(manifest.chunk, size - i * manifest.chunk), name);
      assert.equal(sha(bytes), digest, name);
      inventory.update(digest + '  ' + name + '\n');
      count++;
    }
  }
  return { count, sha256: inventory.digest('hex') };
}
module.exports.auditDisks = auditDisks;

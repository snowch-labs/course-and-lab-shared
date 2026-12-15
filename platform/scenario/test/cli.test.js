import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { existsSync, mkdtempSync, writeFileSync, mkdirSync, readFileSync, statSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { ROOT, exampleFile } from './helpers.js';

const cli = (...args) => spawnSync('node', [join(ROOT, 'bin', 'scenario.js'), ...args], { encoding: 'utf8' });

test('validate: ok exits 0', () => {
  const r = cli('validate', exampleFile('routed-lan'));
  assert.equal(r.status, 0);
  assert.match(r.stderr, /: ok/);
});

test('validate: bad scenario exits 1 and lists every problem with its path', () => {
  const r = cli('validate', join(ROOT, 'test', 'bad', 'broken-network.yaml'));
  assert.equal(r.status, 1);
  assert.match(r.stderr, /error: hosts\.a\.networks\.wan: unknown network 'wan'/);
  assert.match(r.stderr, /error: hosts\.b\.networks\.lan: address 10\.0\.2\.9 is outside network 'lan' \(10\.0\.1\.0\/24\)/);
  assert.match(r.stderr, /error: faults\.f\.host: unknown host 'nobody'/);
});

test('validate --json is machine readable', () => {
  const r = cli('validate', join(ROOT, 'test', 'bad', 'broken-network.yaml'), '--json');
  const out = JSON.parse(r.stdout);
  assert.equal(out.ok, false);
  assert.ok(out.errors.every((e) => typeof e.path === 'string' && typeof e.message === 'string'));
});

test('build writes the output directory; rebuilding replaces it; foreign directories are protected', () => {
  const tmp = mkdtempSync(join(tmpdir(), 'cli-'));
  const out = join(tmp, 'out');
  let r = cli('build', exampleFile('routed-lan'), '-o', out);
  assert.equal(r.status, 0, r.stderr);
  for (const f of ['up.sh', 'down.sh', 'manifest.json', 'faults/slow-link.apply.sh', 'checks/reaches-pc-b.sh']) assert.ok(existsSync(join(out, f)), f);
  assert.ok(statSync(join(out, 'up.sh')).mode & 0o100, 'up.sh is executable');
  writeFileSync(join(out, 'stale.txt'), 'x');
  r = cli('build', exampleFile('routed-lan'), '-o', out);
  assert.equal(r.status, 0);
  assert.ok(!existsSync(join(out, 'stale.txt')));
  const foreign = join(tmp, 'foreign');
  mkdirSync(foreign);
  writeFileSync(join(foreign, 'precious.txt'), 'keep');
  r = cli('build', exampleFile('routed-lan'), '-o', foreign);
  assert.equal(r.status, 1);
  assert.equal(readFileSync(join(foreign, 'precious.txt'), 'utf8'), 'keep');
});

test('build refuses an invalid scenario and writes nothing', () => {
  const tmp = mkdtempSync(join(tmpdir(), 'cli-'));
  const r = cli('build', join(ROOT, 'test', 'bad', 'broken-network.yaml'), '-o', join(tmp, 'out'));
  assert.equal(r.status, 1);
  assert.ok(!existsSync(join(tmp, 'out')));
});

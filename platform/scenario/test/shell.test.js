// Syntax and lint checks on every generated script.
import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { join } from 'node:path';
import { EXAMPLES, buildExample, writeBuild } from './helpers.js';

const has = (cmd) => spawnSync('sh', ['-c', `command -v ${cmd}`]).status === 0;
const scripts = (files) => [...files.keys()].filter((k) => k.endsWith('.sh'));

for (const ex of EXAMPLES) {
  test(`sh -n accepts every generated script: ${ex}`, () => {
    const files = buildExample(ex);
    const dir = writeBuild(files, `sh-${ex}-`);
    for (const s of scripts(files)) {
      const r = spawnSync('sh', ['-n', join(dir, s)], { encoding: 'utf8' });
      assert.equal(r.status, 0, `${s}: ${r.stderr}`);
    }
  });

  test(`shellcheck is clean for every generated script: ${ex}`, { skip: has('shellcheck') ? false : 'shellcheck not installed' }, () => {
    const files = buildExample(ex);
    const dir = writeBuild(files, `sc-${ex}-`);
    for (const s of scripts(files)) {
      const r = spawnSync('shellcheck', ['-s', 'sh', '-S', 'style', join(dir, s)], { encoding: 'utf8' });
      assert.equal(r.status, 0, `${s}:\n${r.stdout}`);
    }
  });

  test(`generated scripts use only POSIX sh (dash -n): ${ex}`, { skip: has('dash') ? false : 'dash not installed' }, () => {
    const files = buildExample(ex);
    const dir = writeBuild(files, `dash-${ex}-`);
    for (const s of scripts(files)) {
      const r = spawnSync('dash', ['-n', join(dir, s)], { encoding: 'utf8' });
      assert.equal(r.status, 0, `${s}: ${r.stderr}`);
    }
  });
}

test('manifest.json parses for every example', () => {
  for (const ex of EXAMPLES) JSON.parse(buildExample(ex).get('manifest.json').content);
});

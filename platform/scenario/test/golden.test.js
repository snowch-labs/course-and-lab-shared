// Golden-file tests: the compiler's complete output for each example is checked in under
// test/golden/<example>/. After an intentional change run `npm run update-golden`, then review the diff.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync, statSync, rmSync, mkdirSync, writeFileSync, existsSync } from 'node:fs';
import { join, dirname, relative } from 'node:path';
import { EXAMPLES, ROOT, buildExample } from './helpers.js';

const GOLDEN = join(ROOT, 'test', 'golden');

function walk(dir, base = dir) {
  const out = [];
  for (const e of readdirSync(dir)) {
    const p = join(dir, e);
    if (statSync(p).isDirectory()) out.push(...walk(p, base));
    else out.push(relative(base, p));
  }
  return out.sort();
}

for (const ex of EXAMPLES) {
  test(`golden: ${ex}`, () => {
    const files = buildExample(ex);
    const dir = join(GOLDEN, ex);
    if (process.env.UPDATE_GOLDEN) {
      rmSync(dir, { recursive: true, force: true });
      for (const [rel, { content, mode }] of files) {
        mkdirSync(dirname(join(dir, rel)), { recursive: true });
        writeFileSync(join(dir, rel), content, { mode });
      }
      return;
    }
    assert.ok(existsSync(dir), `no golden directory for ${ex}; run npm run update-golden`);
    assert.deepEqual([...files.keys()], walk(dir), 'set of generated files differs from golden');
    for (const [rel, { content, mode }] of files) {
      const want = readFileSync(join(dir, rel));
      assert.ok(Buffer.from(content).equals(want), `${ex}/${rel} differs from golden (run npm run update-golden and review the diff)`);
      if (rel.endsWith('.sh')) assert.equal(mode & 0o111, 0o111, `${rel} must be executable`);
    }
  });
}

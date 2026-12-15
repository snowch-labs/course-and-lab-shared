import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { mkdtempSync, mkdirSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { compileFile, loadCatalogue, validateScenario, compile } from '../src/index.js';

const here = dirname(fileURLToPath(import.meta.url));
export const ROOT = join(here, '..');
export const EXAMPLES = ['routed-lan', 'ssh-jump', 'dns-delegation'];
export const exampleFile = (name) => join(ROOT, 'examples', name, 'scenario.yaml');

export const catalogue = loadCatalogue();

// A small valid scenario that tests mutate.
export function base() {
  return {
    version: 1,
    name: 't',
    networks: { a: { subnet: '10.0.0.0/24' } },
    hosts: { h1: { networks: { a: '10.0.0.1' } }, h2: { networks: { a: '10.0.0.2' } } },
  };
}

export function check(doc) {
  return validateScenario(doc, { catalogue });
}

export function build(doc, baseDir) {
  const r = check(doc);
  if (r.errors.length) throw new Error(JSON.stringify(r.errors));
  return compile(doc, catalogue, { baseDir });
}

export function writeBuild(files, prefix = 'scn-') {
  const dir = mkdtempSync(join(process.env.LAB_TMP ?? tmpdir(), prefix));
  for (const [rel, { content, mode }] of files) {
    const dest = join(dir, rel);
    mkdirSync(dirname(dest), { recursive: true });
    writeFileSync(dest, content, { mode });
  }
  return dir;
}

export function buildExample(name) {
  return compileFile(exampleFile(name)).files;
}

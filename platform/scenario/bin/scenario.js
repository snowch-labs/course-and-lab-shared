#!/usr/bin/env node
// scenario validate <scenario.yaml> [--catalogue FILE] [--json]
// scenario build <scenario.yaml> -o <outdir> [--catalogue FILE]
import { mkdirSync, writeFileSync, existsSync, readdirSync, rmSync } from 'node:fs';
import { join, dirname, resolve } from 'node:path';
import { loadYamlFile, loadCatalogue, validateScenario, validateCatalogue, formatProblems, compileFile, ScenarioError } from '../src/index.js';

const USAGE = `usage:
  scenario validate <scenario.yaml> [--catalogue FILE] [--json]
  scenario build <scenario.yaml> -o <outdir> [--catalogue FILE]

build writes up.sh, down.sh, faults/, checks/, assets/ and manifest.json into <outdir>.
An existing <outdir> is replaced only if it holds an earlier build (has manifest.json) or is empty.`;

function parseArgs(argv) {
  const args = { _: [] };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '-o' || a === '--out') args.out = argv[++i];
    else if (a === '--catalogue') args.catalogue = argv[++i];
    else if (a === '--json') args.json = true;
    else if (a === '-h' || a === '--help') args.help = true;
    else if (a.startsWith('-')) throw new Error(`unknown option ${a}`);
    else args._.push(a);
  }
  return args;
}

function main() {
  const args = parseArgs(process.argv.slice(2));
  const [cmd, file] = args._;
  if (args.help || !cmd || !file) {
    console.error(USAGE);
    return args.help ? 0 : 2;
  }
  if (cmd === 'validate') {
    const doc = loadYamlFile(file);
    const catalogue = loadCatalogue(args.catalogue);
    const catErrors = validateCatalogue(catalogue).map((e) => ({ path: `catalogue.${e.path}`, message: e.message }));
    const { errors, warnings } = validateScenario(doc, { catalogue, baseDir: dirname(resolve(file)) });
    const all = [...catErrors, ...errors];
    if (args.json) console.log(JSON.stringify({ ok: all.length === 0, errors: all, warnings }, null, 2));
    else {
      for (const w of warnings) console.error(`warning: ${w.path}: ${w.message}`);
      if (all.length) console.error(formatProblems(all.map((e) => ({ ...e }))).split('\n').map((l) => `error: ${l}`).join('\n'));
      else console.error(`${file}: ok`);
    }
    return all.length ? 1 : 0;
  }
  if (cmd === 'build') {
    if (!args.out) {
      console.error('build needs -o <outdir>');
      return 2;
    }
    const { files, warnings } = compileFile(resolve(file), { catalogueFile: args.catalogue });
    for (const w of warnings) console.error(`warning: ${w.path}: ${w.message}`);
    const out = resolve(args.out);
    if (existsSync(out)) {
      const entries = readdirSync(out);
      if (entries.length && !existsSync(join(out, 'manifest.json'))) {
        console.error(`refusing to overwrite ${out}: not empty and not a previous build`);
        return 1;
      }
      rmSync(out, { recursive: true, force: true });
    }
    for (const [rel, { content, mode }] of files) {
      const dest = join(out, rel);
      mkdirSync(dirname(dest), { recursive: true });
      writeFileSync(dest, content, { mode });
    }
    console.error(`wrote ${files.size} files to ${out}`);
    return 0;
  }
  console.error(USAGE);
  return 2;
}

try {
  process.exitCode = main();
} catch (e) {
  if (e instanceof ScenarioError) console.error(e.problems.map((p) => `error: ${p.path || '(root)'}: ${p.message}`).join('\n'));
  else console.error(`error: ${e.message}`);
  process.exitCode = 1;
}

// Build the demo into OUT as a release: node demo/build.mjs OUT [--variant B]
// Copies the demo and the shell's browser modules flat into OUT (as a course
// would), then runs build-offline.mjs with the demo configuration.
import {cp, mkdir, readFile, rm, writeFile} from 'node:fs/promises';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {buildOffline} from '../src/build-offline.mjs';

const [out, flag, variant = 'A'] = process.argv.slice(2);
if (!out || (flag && flag !== '--variant')) { console.error('usage: node demo/build.mjs OUT [--variant NAME]'); process.exit(2); }
const demo = new URL('./', import.meta.url), src = new URL('../src/', import.meta.url);
const browserModules = ['backends.mjs', 'code-runner.mjs', 'code-runner-host.mjs', 'code-runner-settings.mjs', 'code-runner.css',
  'runtime-recovery.mjs', 'runtime-recovery.css', 'header-controls.mjs', 'settings-choice.mjs', 'header-controls.LICENSE.txt', 'offline.mjs', 'app-status.css',
  'release-contract.mjs', 'release-metadata.mjs', 'restart-participant.mjs', 'config.mjs', 'manuals.mjs', 'manuals.css'];
const demoFiles = ['index.html', 'styles.css', 'app.mjs', 'state.mjs', 'status.mjs', 'shell.config.mjs', 'demo-worker.mjs', 'demo-runtime.json'];
await rm(out, {recursive: true, force: true});
await mkdir(out, {recursive: true});
for (const name of browserModules) await cp(new URL(name, src), `${out}/${name}`);
for (const name of demoFiles) await cp(new URL(name, demo), `${out}/${name}`);
const html = await readFile(`${out}/index.html`, 'utf8');
await writeFile(`${out}/index.html`, html.replace('Release A', `Release ${variant}`));
// The configuration imports config.mjs from beside it, as in the served page.
const {shell} = await import(pathToFileURL(resolve(out, 'shell.config.mjs')).href);
const release = await buildOffline(out, {commit: null, date: null}, shell.offline);
console.log(`Built release ${release.id} (${release.files.length} files, ${release.bytes} bytes) in ${out}`);

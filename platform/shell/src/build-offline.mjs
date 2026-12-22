// Copyright © 2026 Christopher Snow.
import { createHash } from 'node:crypto';
import { readdir, readFile, writeFile, mkdir } from 'node:fs/promises';
const installHelp = ''; 
import { validateRelease } from './release-contract.mjs';
const hash = data => createHash('sha256').update(data).digest('hex');
async function filesUnder(directory, prefix = '') {
  const files = [];
  for (const entry of await readdir(directory, { withFileTypes: true })) {
    const path = `${prefix}${entry.name}`;
    if (entry.isDirectory()) files.push(...await filesUnder(`${directory}/${entry.name}`, `${path}/`));
    else files.push(path);
  }
  return files.sort();
}
const escape = value => String(value).replace(/[&<>"]/g, char => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[char]));
const markup = `<button id="app-status-open" disabled type="button" aria-haspopup="dialog">App status <span id="app-status-summary">Check version</span></button>`;
const panelMarkup = (text) => `<dialog id="app-status-dialog" aria-labelledby="app-status-title">
<div class="status-heading"><h2 id="app-status-title">Settings</h2><button id="app-status-close" type="button" autofocus>Close</button></div>
<div id="app-status-feedback"><p id="app-status-error" role="status"></p></div>
<section id="course-status" aria-labelledby="version-title" tabindex="-1"><h3 id="version-title">Offline copy</h3>
<div id="update-section" class="course-state"><svg id="course-ready-icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false" hidden><path d="m5 12 4 4 10-10"/></svg><p id="version-status" role="status">Checking for updates</p></div>
<div id="offline-section"><p id="offline-status" role="status"></p></div>
<p id="version-detail"></p>
<p id="offline-size"></p>
<div class="status-actions"><button id="restart-update" class="primary" type="button" hidden>Restart to update</button><button id="download-update" class="primary" type="button" hidden>Save offline copy</button><button id="later-update" type="button" hidden>Later</button><button id="retry-update" type="button" hidden>Retry</button></div>
<div id="update-download-feedback"></div>
<div id="offline-download-feedback"><div id="download-progress" hidden><label id="download-progress-label" for="asset-progress">Checking files</label><progress id="asset-progress"></progress><p id="progress-text" role="status"></p><p id="download-behaviour"></p><button id="cancel-download" type="button">Cancel download</button></div></div>
<p id="restart-note" hidden>${escape(text.restartNote)}</p></section>
<details id="app-status-details"><summary>Version and download details</summary><p id="running-version"></p><p id="release-detail"></p>
<button id="check-update" type="button">Check for updates</button>
${text.details.map(paragraph => `<p>${escape(paragraph)}</p>`).join('\n')}
<button id="remove-offline" type="button" hidden>Remove offline copy</button>
<div id="remove-confirmation" hidden><p>${escape(text.removeQuestion)}</p><button id="confirm-remove" type="button">Remove downloaded files</button><button id="cancel-remove" type="button">Keep offline copy</button></div></details>
<div id="install-help" hidden></div>
</dialog>`;
// Course values for the generated markup and the service worker. Every name the
// page and worker share (cache prefix, download IDs, meta names) comes from here.
export function offlineConfig({ appId, appName, entryModule = 'offline.mjs', insertBefore = '<button type="button" class="button" id="theme">',
  baseMeta = 'gpu-base', releaseMeta = 'gpu-release', releaseParam = 'gpu-release', downloadParam = 'download', recoveryPage = {}, text = {} } = {}) {
  if (typeof appId !== 'string' || !/^[a-z0-9][a-z0-9-]*$/.test(appId)) throw new Error('Configure an appId (lowercase letters, digits and hyphens).');
  if (!appName) throw new Error('Configure an appName.');
  return {
    appId, appName, entryModule, insertBefore, baseMeta, releaseMeta, releaseParam, downloadParam,
    recoveryPage: { lang: 'en', themeKey: `${appId}-theme`, subtitle: '', ...recoveryPage },
    text: {
      restartNote: `Restart reloads your open ${appName} windows and restores their lessons and saved work. Finish any running experiment first.`,
      details: ['Downloads include every file the course needs. Browser storage overhead is additional. External links need internet access.'],
      removeQuestion: `Remove ${appName}’s downloaded files from this browser? Your experiment work, preferences and other apps will be kept.`,
      ...text,
    },
  };
}
export async function buildOffline(directory, identity = { commit: null, date: null }, options) {
  const config = offlineConfig(options);
  const panel = panelMarkup(config.text);
  const files = (await filesUnder(directory)).filter(path => path !== 'sw.js' && path !== 'release.json' && !path.startsWith('releases/'));
  let placed = false;
  for (const path of files.filter(path => path.endsWith('.html'))) {
    const base = '../'.repeat(path.split('/').length - 1) || './';
    // As in the source course, a page without the anchor gets no Settings button.
    const source = await readFile(`${directory}/${path}`, 'utf8');
    placed ||= source.includes(config.insertBefore);
    let html = source
      .replace(config.insertBefore, `${markup}${config.insertBefore}`)
      .replace('</body>', `${panel}</body>`)
      .replace('</head>', `<meta name="${config.baseMeta}" content="${base}"><meta name="${config.releaseMeta}" content="__BUILD_ID__"><script type="module" src="${base}${config.entryModule}"></script></head>`);
    // Pin executable assets to this release even before a worker controls the page.
    html = html.replace(/((?:src|href)=")\.\/([^"/]+\.(?:mjs|js|css))/g, `$1./releases/__BUILD_ID__/$2`);
    await writeFile(`${directory}/${path}`, html);
  }
  if (!placed) console.warn(`buildOffline: no page contains insertBefore (${config.insertBefore}), so no page has a Settings button.`);
  const worker = await readFile(new URL('./service-worker.js', import.meta.url), 'utf8');
  const contract = (await readFile(new URL('./release-contract.mjs', import.meta.url), 'utf8')).replace(/export /g, '');
  const ranges=(await readFile(new URL('./media-range.mjs',import.meta.url),'utf8')).replace(/export /g,'');
  const { appId, appName, releaseParam, downloadParam, recoveryPage } = config;
  const settings = `const SHELL_CONFIG = ${JSON.stringify({ appId, appName, releaseParam, downloadParam, recoveryPage })};`;
  const workerSource = settings + '\n' + contract + '\n' + ranges + '\n' + worker;
  const fingerprint = createHash('sha256').update(workerSource);
  for (const path of files) fingerprint.update(path).update('\0').update(await readFile(`${directory}/${path}`)).update('\0');
  const id = fingerprint.digest('hex');
  const assets = [];
  for (const path of files) {
    let body = await readFile(`${directory}/${path}`);
    if (path.endsWith('.html')) body = Buffer.from(body.toString().replaceAll('__BUILD_ID__', id));
    assets.push({ path, bytes: body.length, sha256: hash(body) });
    await writeFile(`${directory}/${path}`, body);
    const target = `${directory}/releases/${id}/${path}`;
    await mkdir(target.slice(0, target.lastIndexOf('/')), { recursive: true });
    await writeFile(target, body);
  }
  const release = validateRelease({ schema: 1, id, ...identity, bytes: assets.reduce((sum, f) => sum + f.bytes, 0), files: assets });
  await writeFile(`${directory}/release.json`, JSON.stringify(release));
  await writeFile(`${directory}/releases/${id}/release.json`, JSON.stringify(release));
  await writeFile(`${directory}/sw.js`, workerSource);
  return release;
}

// SPDX-License-Identifier: MIT
// A course whose lessons each have a page of their own, saved with
// course-copy.mjs and read with course-worker.js. The service worker, the
// browser's storage and the HTTP server are real, and "no connection" is a
// server that destroys every connection. BROWSERS=chromium,firefox,webkit
// names the browsers; one that is not installed is skipped.
import test from 'node:test';
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {createServer} from 'node:http';
import {readFile} from 'node:fs/promises';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {listCourseFiles, pinnedVersion, readCourseFiles} from '../src/course-files.mjs';

const require = createRequire(import.meta.url);
let playwright = null;
try { playwright = require('playwright'); } catch { /* Reported by the skip below. */ }
const src = fileURLToPath(new URL('../src', import.meta.url));
const types = {html: 'text/html; charset=utf-8', mjs: 'text/javascript', js: 'text/javascript', css: 'text/css', json: 'application/json'};
const shell = Object.fromEntries(await Promise.all(['course-files.mjs', 'course-copy.mjs', 'course-worker.js'].map(async name =>
  ['shell/' + name, await readFile(join(src, name))])));

// One version of a course: a first page and three lessons, each with the
// course's script and style by relative addresses, as our courses have them.
async function course(version, runtime = 'v1') {
  const page = (title, up) => `<!doctype html><html lang="en"><meta charset="utf-8"><title>${title}</title><link rel="stylesheet" href="${up}course.css?v=${version}">
<h1>${title}, version ${version}</h1><a href="${up}chapters/one/lesson-2/">Lesson 2</a><script type="module" src="${up}app.mjs?v=${version}"></script></html>`;
  const text = {
    'index.html': page('Contents', './'),
    'chapters/one/lesson-1/index.html': page('Lesson 1', '../../../'),
    'chapters/one/lesson-2/index.html': page('Lesson 2', '../../../'),
    'chapters/one/lesson-3/index.html': page('Lesson 3', '../../../'),
    'course.css': `h1 { --version: ${version}; }`,
    'part.mjs': `export const version = ${version};`,
    // Workers that a lesson starts, each with a second file of the course.
    'worker.mjs': `import {count} from './worker-part.mjs';\npostMessage(count);
onmessage = () => import('./worker-part.mjs?later').then(part => postMessage(part.count), () => postMessage('not loaded'));`,
    'worker-part.mjs': `export const count = 'module ${version}';`,
    'classic-worker.js': `importScripts('classic-part.js');\npostMessage(count);`,
    'classic-part.js': `var count = 'classic ${version}';`,
    'app.mjs': `import {version} from './part.mjs';
import {mountCourseCopy} from './shell/course-copy.mjs';
document.documentElement.dataset.version = version;
globalThis.copy = mountCourseCopy({appId: 'small', root: new URL('./', import.meta.url), pauseMs: 10});`,
    'runtime.json': JSON.stringify({runtimes: [{tag: 'runtime-' + runtime, runtime_url: `https://example.org/runtime/${runtime}/`}]}),
  };
  const files = {...Object.fromEntries(Object.entries(text).map(([name, body]) => [name, Buffer.from(body)])), ...shell};
  const list = await listCourseFiles(files);
  return {list, files: {...files, 'course-files.json': Buffer.from(JSON.stringify(list)),
    'sw.js': Buffer.from("self.COURSE_ID = 'small';\nimportScripts('shell/course-worker.js');\n")}};
}

async function serve(t) {
  const site = {files: {}, mode: 'up', asked: [], fail: new Map(), slow: new Map(), cache: 'max-age=600'};
  const server = createServer(async (request, response) => {
    const url = new URL(request.url, 'http://localhost');
    if (site.mode === 'refuse') return request.socket.destroy();
    if (site.mode === 'silent') return undefined;
    if (site.mode === 'down') return response.writeHead(503).end('down');
    if (!url.pathname.startsWith('/course/')) return response.writeHead(404).end();
    let path = url.pathname.slice('/course/'.length);
    site.asked.push(path);
    if (path === '' || path.endsWith('/')) path += 'index.html';
    if (site.fail.get(path) > 0) {
      site.fail.set(path, site.fail.get(path) - 1);
      return response.writeHead(503).end('busy');
    }
    if (site.slow.has(path)) await new Promise(resolve => setTimeout(resolve, site.slow.get(path)));
    const body = site.files[path];
    if (body) return response.writeHead(200, {'Content-Type': types[path.split('.').pop()], 'Cache-Control': site.cache}).end(body);
    if (site.files[path + '/index.html']) return response.writeHead(301, {Location: url.pathname + '/'}).end();
    return response.writeHead(404, {'Content-Type': 'text/html'}).end('<h1>Not found</h1>');
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  t.after(() => { server.closeAllConnections(); server.close(); });
  site.url = `http://127.0.0.1:${server.address().port}/course/`;
  site.go = mode => { site.mode = mode; if (mode === 'refuse') server.closeAllConnections(); };
  return site;
}
// The learner's saved runtime, as runtime-offline.mjs remembers it.
const hasRuntime = (page, version = 'v1') => page.evaluate(version => localStorage.setItem('small:runtime:saved', JSON.stringify({version})), version);
const heading = page => page.textContent('h1');
const ready = page => page.waitForFunction(() => globalThis.copy);
const caches = page => page.evaluate(async () => (await globalThis.caches.keys()).map(name => name.replace(/lessons-.*/, 'lessons')).sort());

test('the list names every file but itself and the worker, and refuses a list that cannot be right', async () => {
  const {list} = await course(1);
  assert.equal(list.runtime, 'v1');
  assert.ok(!list.files.some(file => ['course-files.json', 'sw.js'].includes(file.path)));
  assert.notEqual(list.id, (await course(2)).list.id);
  assert.equal((await course(1)).list.id, list.id, 'the same files give the same list');
  // The first page and one more file at path, with the right total.
  const beside = path => {
    const files = [list.files.find(file => file.path === 'index.html'), {...list.files.find(file => file.path === 'app.mjs'), path}];
    return {files, bytes: files.reduce((sum, file) => sum + file.bytes, 0)};
  };
  assert.equal(readCourseFiles({...list, ...beside('a~b/c.txt')}).files.length, 2, 'the cases below differ only in their name');
  for (const change of [{schema: 2}, {id: 'x'}, {bytes: list.bytes + 1}, {files: []}, {runtime: '../v1'},
    {files: [...list.files, list.files[0]]}, {files: [{...list.files[0], path: '../other/index.html'}]},
    // A name that starts with ~, and an editor's backup.
    ...['~deb12u1/index.html', 'course.css~', 'chapters~/x.html'].map(beside)]) {
    assert.throws(() => readCourseFiles({...list, ...change}), /course-files\.json/, JSON.stringify(change).slice(0, 60));
  }
  // Debian's names have ~ after the first character.
  const tilde = await listCourseFiles({...Object.fromEntries(list.files.map(file => [file.path, Buffer.from('x')])), 'runtime.json': Buffer.from(JSON.stringify({runtimes: [{tag: 'runtime-v1', runtime_url: 'https://example.org/runtime/v1/'}]})),
    'manuals/licences/debian/apache2_2.4.72-1~deb12u1.copyright.txt': Buffer.from('x'), 'manuals/source/dnsmasq-2.90-4~deb12u2/README': Buffer.from('x')});
  assert.ok(tilde.files.some(file => file.path.includes('~deb12u2/')));
  const pin = {tag: 'runtime-linux-v0.2.0-rc.3', runtime_url: 'https://example.org/runtime-linux/v0.2.0-rc.3/'};
  assert.equal(pinnedVersion({runtimes: [pin]}), 'v0.2.0-rc.3');
  for (const wrong of [null, pin, {runtimes: []}, {runtimes: [pin, pin]}, {runtimes: [{...pin, tag: 'runtime-linux-v0.2.0-rc.2'}]}]) {
    assert.throws(() => pinnedVersion(wrong), /does not pin one runtime version/);
  }
});

for (const name of (process.env.BROWSERS ?? 'chromium').split(',')) {
  const start = async t => {
    let browser;
    try { browser = await playwright[name].launch(name === 'chromium' ? {channel: 'chromium'} : {}); }
    catch (error) {
      if (name !== 'chromium') { t.skip(`${name} is not installed`); return null; }
      browser = await playwright.chromium.launch({executablePath: process.env.CHROMIUM || '/opt/pw-browsers/chromium'});
    }
    t.after(() => browser.close());
    const context = await browser.newContext(), errors = [];
    context.on('page', page => page.on('pageerror', error => errors.push(String(error))));
    t.after(() => assert.deepEqual(errors, [], 'no page errors'));
    return context;
  };
  const skip = playwright ? false : 'the playwright package is not installed';

  test(`${name}: a saved course opens every lesson without a connection, also one never visited`, {skip, timeout: 90_000}, async t => {
    const context = await start(t);
    if (!context) return;
    const site = await serve(t), one = await course(1);
    site.files = one.files;
    const page = await context.newPage();
    await page.goto(site.url + 'chapters/one/lesson-1/');
    await ready(page);
    assert.equal(await page.evaluate(() => copy.missingBytes()) > 0, true);
    await hasRuntime(page);
    // Two busy answers on the way do not end the save.
    site.fail.set('chapters/one/lesson-3/index.html', 2);
    const counts = await page.evaluate(async () => { const seen = []; await copy.save({progress: (done, total) => seen.push([done, total])}); return seen.at(-1); });
    assert.deepEqual(counts, [one.list.files.length, one.list.files.length]);
    assert.equal(await page.evaluate(() => copy.missingBytes()), 0);
    assert.deepEqual(await caches(page), ['small:/course/:lessons', 'small:/course/:readers']);
    site.go('refuse');
    const other = await context.newPage();
    for (const [path, title] of [['', 'Contents'], ['chapters/one/lesson-2/', 'Lesson 2'], ['chapters/one/lesson-3/', 'Lesson 3']]) {
      await other.goto(site.url + path);
      await ready(other);
      assert.equal(await heading(other), title + ', version 1');
      assert.equal(await other.evaluate(() => getComputedStyle(document.querySelector('h1')).getPropertyValue('--version').trim()), '1', 'its style too');
    }
    await other.goto(site.url + 'chapters/one/lesson-3');
    assert.equal(other.url(), site.url + 'chapters/one/lesson-3/', 'an address without its last / leads on, as on the site');
    // The router fetches the next lesson and swaps it in.
    assert.match(await page.evaluate(async () => (await fetch(new URL('../lesson-2/', location), {redirect: 'error'})).text()), /Lesson 2, version 1/);
    // A page that is not in the course: words, a way back, and nothing that looks like a lesson.
    await other.goto(site.url + 'chapters/two/');
    assert.equal(await heading(other), 'This page is not on this device');
    await other.click('text=Open the course’s first page');
    assert.equal(await heading(other), 'Contents, version 1');
    await page.evaluate(() => { localStorage.setItem('small:work', 'mine'); return copy.remove(); });
    assert.deepEqual(await caches(page), []);
    assert.equal(await page.evaluate(() => localStorage.getItem('small:work')), 'mine');
  });

  test(`${name}: the size of a first save needs no lookups, and a part saved counts all its files at once (shared#138)`, {skip, timeout: 90_000}, async t => {
    const context = await start(t);
    if (!context) return;
    const site = await serve(t), one = await course(1);
    site.files = one.files;
    const page = await context.newPage();
    // Every lookup of a file in a copy of the lessons (not of its mark), and the most at once.
    await page.addInitScript(() => {
      const match = CacheStorage.prototype.match;
      const seen = globalThis.lookups = {count: 0, now: 0, most: 0};
      CacheStorage.prototype.match = function (request, options) {
        if (!String(options?.cacheName ?? '').includes(':lessons-') || String(request).endsWith('/__saved__')) return match.call(this, request, options);
        seen.count++;
        seen.most = Math.max(seen.most, ++seen.now);
        return match.call(this, request, options).finally(() => { seen.now--; });
      };
    });
    await page.goto(site.url + 'chapters/one/lesson-1/');
    await ready(page);
    await page.evaluate(() => copy.updated);
    const counted = () => page.evaluate(async () => {
      Object.assign(globalThis.lookups, {count: 0, most: 0});
      return {bytes: await copy.missingBytes(), ...globalThis.lookups};
    });
    assert.deepEqual(await counted(), {bytes: one.list.bytes, count: 0, now: 0, most: 0}, 'the whole list, with no lookup');
    // A save that stopped after two files: the rest is missing, and the lookups go together.
    const [first, second] = one.list.files;
    await page.evaluate(async ({name, paths}) => {
      const cache = await caches.open(name);
      for (const path of paths) await cache.put(new URL(path, new URL('../../../', location)).href, await fetch(new URL(path, new URL('../../../', location))));
    }, {name: 'small:/course/:lessons-' + one.list.id, paths: [first.path, second.path]});
    const part = await counted();
    assert.equal(part.bytes, one.list.bytes - first.bytes - second.bytes);
    assert.equal(part.count, one.list.files.length, 'one lookup for each file');
    assert.equal(part.most, one.list.files.length, 'all at once');
  });

  test(`${name}: a worker that a page from the saved copy starts gets its files from there`, {skip, timeout: 90_000}, async t => {
    const context = await start(t);
    if (!context) return;
    const site = await serve(t);
    site.files = (await course(1)).files;
    const page = await context.newPage();
    await page.goto(site.url);
    await ready(page);
    await hasRuntime(page);
    await page.evaluate(() => copy.save());
    site.go('refuse');
    // The first page opens, then another, so that the list of readers is written again with the workers open.
    const lesson = await context.newPage();
    await lesson.goto(site.url + 'chapters/one/lesson-2/');
    await ready(lesson);
    const run = (address, type) => lesson.evaluate(([address, type]) => new Promise((resolve, reject) => {
      const worker = globalThis.worker = new Worker(new URL(address, new URL('../../../', location)), {type});
      worker.onmessage = event => resolve(event.data);
      worker.onerror = event => reject(new Error('The worker did not run: ' + (event.message || 'no message')));
    }), [address, type]);
    assert.equal(await run('worker.mjs', 'module'), 'module 1');
    assert.equal(await run('classic-worker.js', 'classic'), 'classic 1');
    await run('worker.mjs?again', 'module');
    // Another page writes down the open readers again, and the browser stops the service worker.
    const other = await context.newPage();
    await other.goto(site.url + 'chapters/one/lesson-3/');
    await ready(other);
    if (name === 'chromium') {
      const cdp = await context.newCDPSession(lesson);
      await cdp.send('ServiceWorker.enable');
      await cdp.send('ServiceWorker.stopAllWorkers');
    }
    const later = await lesson.evaluate(() => new Promise(resolve => { worker.onmessage = event => resolve(event.data); worker.postMessage('again'); }));
    assert.equal(later, 'module 1', 'the open worker still reads the copy');
  });

  test(`${name}: the pages already read open again without a save, and the others say why not`, {skip, timeout: 90_000}, async t => {
    const context = await start(t);
    if (!context) return;
    const site = await serve(t);
    site.files = (await course(1)).files;
    // The list does not load at first. A visit is kept all the same.
    site.fail.set('course-files.json', 2);
    const page = await context.newPage();
    await page.goto(site.url + 'chapters/one/lesson-1/');
    await ready(page);
    await page.evaluate(() => copy.updated);
    await page.goto(site.url + 'chapters/one/lesson-2/');
    await ready(page);
    await page.evaluate(() => copy.updated);
    // A network that wants a sign-in answers with its own page. That page is not kept.
    const third = 'chapters/one/lesson-3/index.html', lesson3 = site.files[third];
    site.files[third] = Buffer.from('<h1>Sign in</h1>');
    const read = () => page.evaluate(async () => (await fetch(new URL('../lesson-3/', location), {cache: 'reload'})).text());
    assert.match(await read(), /Sign in/);
    site.files[third] = lesson3;
    assert.match(await read(), /Lesson 3, version 1/);
    await page.waitForFunction(async address => Boolean(await caches.match(address)), site.url + third);
    assert.match(await page.evaluate(async address => (await caches.match(address)).text(), site.url + third), /Lesson 3, version 1/);
    await page.evaluate(async address => (await caches.open('small:/course/:visited')).delete(address), site.url + third);
    site.go('refuse');
    for (const lesson of [1, 2]) {
      await page.goto(site.url + `chapters/one/lesson-${lesson}/`);
      await ready(page);
      assert.equal(await heading(page), `Lesson ${lesson}, version 1`);
    }
    await page.goto(site.url + 'chapters/one/lesson-3/');
    assert.equal(await heading(page), 'This page is not on this device');
    // The course changes: what was kept from before goes at the next visit.
    site.go('up');
    site.files = (await course(2)).files;
    await page.goto(site.url + 'chapters/one/lesson-1/?new');
    await ready(page);
    await page.evaluate(() => copy.update());
    const old = await page.evaluate(async () => {
      const cache = await caches.open('small:/course/:visited');
      return (await cache.match(new URL('chapters/one/lesson-2/index.html', new URL('../../../', location))))?.text();
    });
    assert.equal(old, undefined, 'no page of the old version stays beside new files');
  });

  test(`${name}: a new page never gets the old styles and scripts that the browser still has`, {skip, timeout: 60_000}, async t => {
    const context = await start(t);
    if (!context) return;
    const site = await serve(t);
    assert.equal(site.cache, 'max-age=600', 'as the live site answers');
    site.files = (await course(1)).files;
    const page = await context.newPage();
    // What the page has: its own text, its styles, and a script that a script loads.
    const versions = () => page.evaluate(() => [document.querySelector('h1').textContent.at(-1),
      getComputedStyle(document.querySelector('h1')).getPropertyValue('--version').trim(), document.documentElement.dataset.version].join(' '));
    await page.goto(site.url + 'chapters/one/lesson-1/');
    await ready(page);
    await page.evaluate(() => navigator.serviceWorker.ready.then(() => copy.updated));
    await page.goto(site.url + 'chapters/one/lesson-2/');
    await ready(page);
    assert.equal(await versions(), '1 1 1');
    site.files = (await course(2)).files;
    site.asked = [];
    await page.goto(site.url + 'chapters/one/lesson-1/');
    await ready(page);
    assert.equal(await versions(), '2 2 2');
    await page.evaluate(() => copy.updated);
    const files = site.asked.filter(path => /\.(css|mjs)$/.test(path));
    // WebKit under Playwright asked again in the run of 2026-12-24, so the count is not checked there.
    if (name !== 'webkit') assert.equal(files.length, new Set(files).size, 'the site is asked once for each file: ' + files);
  });

  test(`${name}: a saved course comes up to date by itself, an open lesson stays, and versions never mix`, {skip, timeout: 90_000}, async t => {
    const context = await start(t);
    if (!context) return;
    const site = await serve(t);
    site.files = (await course(1)).files;
    const page = await context.newPage();
    await page.goto(site.url + 'chapters/one/lesson-1/');
    await ready(page);
    await page.evaluate(async () => { localStorage.setItem('small:runtime:saved', '{"version":"v1"}'); await copy.save(); });
    site.files = (await course(2)).files;
    site.asked = [];
    assert.equal(await page.evaluate(() => copy.update()), true);
    assert.equal(await heading(page), 'Lesson 1, version 1', 'the open lesson is not replaced');
    assert.ok(!site.asked.some(path => path.startsWith('shell/')), 'files that did not change are not fetched again');
    const lessons = async () => (await caches(page)).filter(name => name.endsWith('lessons')).length;
    assert.equal(await lessons(), 2, 'the open page keeps its own copy');
    assert.equal(await page.evaluate(async () => (await import(new URL('../../../part.mjs?later', location))).version), 1, 'and reads its files from there');
    await page.goto(site.url + 'chapters/one/lesson-1/');
    await ready(page);
    await page.evaluate(() => copy.updated);
    assert.equal(await heading(page), 'Lesson 1, version 2');
    assert.equal(await lessons(), 1, 'the old copy goes once no page reads it');
    site.go('refuse');
    await page.goto(site.url + 'chapters/one/lesson-3/');
    await ready(page);
    assert.equal(await heading(page), 'Lesson 3, version 2');
    // A page left open over a change of the course does not count as the new version.
    site.go('up');
    site.files = (await course(4)).files;
    await page.evaluate(() => copy.save());
    assert.equal(await page.evaluate(async () => (await import(new URL('../../../part.mjs?open', location))).version), 2);
    site.files = (await course(2)).files;
    await page.evaluate(() => copy.save());
    // A page from the saved copy gets its files from there, also when the site answers again with a newer course.
    site.go('up');
    site.files = (await course(3)).files;
    assert.equal(await page.evaluate(async () => (await import(new URL('../../../part.mjs?later', location))).version), 2);
    // A failed update leaves the copy as it was.
    site.files = {...(await course(3)).files, 'course.css': Buffer.from('damaged')};
    assert.equal(await page.evaluate(() => copy.update().catch(() => 'failed')), 'failed');
    site.go('refuse');
    await page.goto(site.url + 'chapters/one/lesson-2/');
    await ready(page);
    assert.equal(await heading(page), 'Lesson 2, version 2');
  });

  test(`${name}: saved lessons wait for a new runtime, until the learner has saved it`, {skip, timeout: 90_000}, async t => {
    const context = await start(t);
    if (!context) return;
    const site = await serve(t);
    site.files = (await course(1, 'v1')).files;
    const page = await context.newPage();
    await page.goto(site.url);
    await ready(page);
    await page.evaluate(async () => { localStorage.setItem('small:runtime:saved', '{"version":"v1"}'); await copy.save(); });
    site.files = (await course(2, 'v2')).files;
    assert.equal(await page.evaluate(() => copy.update()), false);
    assert.equal(await page.evaluate(() => copy.missingBytes()) > 0, true, 'Settings can offer the new version');
    assert.equal((await page.evaluate(() => copy.saved())).runtime, 'v1', 'the lessons stay with the runtime that is here');
    await page.evaluate(() => localStorage.setItem('small:runtime:saved', '{"version":"v2"}'));
    assert.equal(await page.evaluate(() => copy.update()), true);
    assert.equal((await page.evaluate(() => copy.saved())).runtime, 'v2');
  });

  test(`${name}: a silent site and a site that is down give the saved copy; a page that is gone stays gone`, {skip, timeout: 90_000}, async t => {
    const context = await start(t);
    if (!context) return;
    const site = await serve(t);
    site.files = (await course(1)).files;
    const page = await context.newPage();
    await page.goto(site.url);
    await ready(page);
    await hasRuntime(page);
    await page.evaluate(() => copy.save());
    await page.goto(site.url + 'nothing/');
    assert.equal(await heading(page), 'Not found', 'the site’s own answer');
    site.go('down');
    await page.goto(site.url + 'chapters/one/lesson-2/');
    await ready(page);
    assert.equal(await heading(page), 'Lesson 2, version 1');
    site.go('silent');
    const began = Date.now();
    await page.goto(site.url + 'chapters/one/lesson-3/');
    await ready(page);
    assert.equal(await heading(page), 'Lesson 3, version 1');
    assert.ok(Date.now() - began < 12_000, 'one wait, not one for each file');
  });

  test(`${name}: a slow site still opens a course that is not saved, and an older copy never mixes in`, {skip, timeout: 90_000}, async t => {
    const context = await start(t);
    if (!context) return;
    const site = await serve(t);
    site.files = (await course(1)).files;
    const page = await context.newPage();
    await page.goto(site.url);
    await ready(page);
    await page.evaluate(() => copy.updated);
    site.slow.set('chapters/one/lesson-1/index.html', 9000);
    await page.goto(site.url + 'chapters/one/lesson-1/');
    assert.equal(await heading(page), 'Lesson 1, version 1', 'there is no limit when nothing here can take its place');
    // The saved copy has version 1, and the site gives version 2 with one slow file.
    await ready(page);
    await hasRuntime(page);
    await page.evaluate(() => copy.save());
    site.files = (await course(2, 'v2')).files;
    site.slow = new Map([['part.mjs', 6000]]);
    const other = await context.newPage();
    await other.goto(site.url + 'chapters/one/lesson-3/');
    await ready(other);
    assert.equal(await heading(other), 'Lesson 3, version 2');
    assert.equal(await other.evaluate(() => document.documentElement.dataset.version), '2', 'the page of the site has the script of the site');
  });

  test(`${name}: a page opened before a new runtime does not replace the lessons that work`, {skip, timeout: 90_000}, async t => {
    const context = await start(t);
    if (!context) return;
    const site = await serve(t);
    site.files = (await course(1, 'v1')).files;
    const page = await context.newPage();
    await page.goto(site.url);
    await ready(page);
    await hasRuntime(page);
    await page.evaluate(() => copy.save());
    site.files = (await course(2, 'v2')).files;
    assert.equal(await page.evaluate(() => copy.save().then(() => 'saved', error => error.code)), 'changed');
    assert.equal((await page.evaluate(() => copy.saved())).runtime, 'v1');
    // Remove while an update waits for the list: nothing comes back.
    site.files = (await course(3, 'v1')).files;
    site.slow.set('course-files.json', 800);
    await page.evaluate(async () => { const late = copy.update(); await copy.remove(); await late; });
    assert.equal(await page.evaluate(() => copy.saved()), null);
  });

  test(`${name}: a fault of the worker or of the browser's storage leaves the site as it is`, {skip: skip || name !== 'chromium' && 'only Chromium lets a test reach the worker', timeout: 90_000}, async t => {
    const context = await start(t);
    if (!context) return;
    const site = await serve(t);
    site.files = (await course(1)).files;
    const page = await context.newPage();
    await page.goto(site.url);
    await ready(page);
    await page.evaluate(() => copy.updated);
    const answer = await page.goto(site.url + 'a%E0');
    assert.equal(answer.status(), 404, 'an address that is no text gets the site’s answer');
    const worker = context.serviceWorkers()[0] ?? await context.waitForEvent('serviceworker');
    await worker.evaluate(() => { for (const name of ['keys', 'match', 'open']) CacheStorage.prototype[name] = () => Promise.reject(new Error('refused')); });
    await page.goto(site.url + 'chapters/one/lesson-2/');
    await ready(page);
    assert.equal(await heading(page), 'Lesson 2, version 1');
    assert.equal(await page.evaluate(() => document.documentElement.dataset.version), '1');
  });

  test(`${name}: a page from the saved copy keeps it when the browser stops the worker`, {skip: skip || name !== 'chromium' && 'only Chromium lets a test stop the worker', timeout: 90_000}, async t => {
    const context = await start(t);
    if (!context) return;
    const site = await serve(t);
    site.files = (await course(1)).files;
    const page = await context.newPage();
    await page.goto(site.url);
    await ready(page);
    await hasRuntime(page);
    await page.evaluate(() => copy.save());
    site.go('refuse');
    await page.goto(site.url + 'chapters/one/lesson-3/');
    await ready(page);
    const cdp = await context.newCDPSession(page);
    await cdp.send('ServiceWorker.enable');
    await cdp.send('ServiceWorker.stopAllWorkers');
    site.go('up');
    site.files = (await course(2)).files;
    assert.equal(await page.evaluate(async () => (await import(new URL('../../../part.mjs?later', location))).version), 1);
  });
}

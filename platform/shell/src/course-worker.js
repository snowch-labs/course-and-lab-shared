// SPDX-License-Identifier: MIT
// NEW in @lab-platform/shell: the service worker of a course whose lessons each
// have a page of their own (docs/offline-update-design.md, "A course of small
// pages"). It only reads the saved copy; course-copy.mjs writes and checks it.
// The course's own sw.js, beside its first page, holds two lines:
//
//   self.COURSE_ID = 'c-foundry';
//   importScripts('shell/course-worker.js');
//
// The network comes first, so a learner with a connection reads the course as
// it is now. Without an answer the saved copy is used, and then a page kept
// from a visit. A page that came from the saved copy gets all of its files
// from there, so that two versions of the course never mix in one page.
'use strict';
const SCOPE = new URL('./', self.registration.scope);
const PREFIX = `${self.COURSE_ID}:${SCOPE.pathname}:`;
const COPY = PREFIX + 'lessons-', KEPT = PREFIX + 'visited', READERS = PREFIX + 'readers';
const MARK = new URL('__saved__', SCOPE).href;
// How long the network may stay silent before the copy on this device is used.
const PAGE_MS = 8000, FILE_MS = 5000;
// After a silence the copy comes first for a while, so that a page with many
// files does not wait for each of them.
const REST_MS = 30_000;
let silentUntil = 0;
// Which copy each open page came from. Also kept in a cache, because the
// browser stops an idle worker and starts it again.
const readers = new Map();

self.addEventListener('install', event => event.waitUntil(self.skipWaiting()));
self.addEventListener('activate', event => event.waitUntil(self.clients.claim()));

// The name of a file in the copy: an address that ends in / is that folder's page.
function fileAt(url) {
  const path = decodeURIComponent(url.pathname.slice(SCOPE.pathname.length));
  return new URL(path === '' || path.endsWith('/') ? path + 'index.html' : path, SCOPE).href;
}
const response = async found => new Response(await found.blob(), {headers: {'Content-Type': found.headers.get('Content-Type') ?? ''}});

// The complete copy, newest first. The mark is written last, once every file was checked.
async function savedCopy() {
  let best = null;
  for (const name of await caches.keys()) {
    if (!name.startsWith(COPY)) continue;
    const mark = await caches.match(MARK, {cacheName: name});
    if (!mark) continue;
    const {savedAt} = await mark.json();
    if (!best || savedAt > best.savedAt) best = {name, savedAt};
  }
  return best?.name ?? null;
}
async function readerOf(id) {
  if (!id) return null;
  if (readers.has(id)) return readers.get(id);
  const row = await from(READERS, new URL('__reader__/' + id, SCOPE).href);
  const name = row ? await row.text() : null;
  readers.set(id, name);
  return name;
}
async function setReader(id, name) {
  if (!id) return;
  readers.set(id, name);
  const cache = await caches.open(READERS), open = new Set((await self.clients.matchAll({includeUncontrolled: true})).map(client => client.id));
  for (const request of await cache.keys()) if (!open.has(request.url.split('/').pop())) await cache.delete(request);
  await cache.put(new URL('__reader__/' + id, SCOPE), new Response(name));
}
async function from(name, href) {
  // Not caches.open, which would bring back a copy that another tab removes just now.
  return name ? await caches.match(href, {cacheName: name}) ?? null : null;
}

// The whole answer within the time, or null: no connection, silence, or a site that is down.
async function ask(request, ms, whole) {
  const stop = new AbortController();
  let timer = setTimeout(() => stop.abort(), ms);
  try {
    const answer = await fetch(request, {signal: stop.signal});
    if (answer.status >= 500) return null;
    if (!whole || answer.type === 'opaqueredirect') return answer;
    const body = await answer.blob();
    silentUntil = 0;
    // The body is unpacked by now, so what these two say of it is no longer true.
    const headers = new Headers(answer.headers);
    for (const name of ['Content-Encoding', 'Content-Length']) headers.delete(name);
    return new Response(body, {status: answer.status, statusText: answer.statusText, headers});
  } catch {
    if (stop.signal.aborted) silentUntil = Date.now() + REST_MS;
    return null;
  } finally {
    clearTimeout(timer);
  }
}
// A page or file that a learner without a saved copy has opened is kept, so
// that the lessons already read open again without a connection.
async function keep(href, answer) {
  if (answer.status !== 200 || answer.redirected || await savedCopy()) return;
  await (await caches.open(KEPT)).put(href, answer);
}

const notHere = page => new Response(`<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>This page is not on this device</title><style>:root{color-scheme:light dark}body{max-width:34rem;margin:15vh auto;padding:0 1rem;font:1.1rem/1.6 system-ui,sans-serif}a{display:inline-block;margin-right:1.5rem;padding:.8rem 0}</style>
<h1>This page is not on this device</h1><p>There is no connection, and this page was not saved. Your work is still on this device.</p>
<p>Connect to the internet, then try again. To use every lesson without a connection, save the course in Settings.</p>
<p><a href="">Try again</a>${page ? `<a href="${SCOPE.pathname}">Open the course’s first page</a>` : ''}</p></html>`,
{status: 503, headers: {'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store'}});

async function page(event) {
  const url = new URL(event.request.url), href = fileAt(url);
  const copy = await savedCopy();
  const here = async () => await from(copy, href) ?? (copy ? null : await from(KEPT, href));
  const resting = Date.now() < silentUntil && await here();
  const answer = resting ? null : await ask(event.request, PAGE_MS, true);
  if (answer) {
    if (answer.type === 'default') event.waitUntil(keep(href, answer.clone()).catch(() => {}));
    return answer;
  }
  const found = await here();
  if (found) {
    await setReader(event.resultingClientId, copy ?? KEPT).catch(() => {});
    return response(found);
  }
  // A folder's address without its last /, as the site itself would answer.
  if (!href.endsWith('/index.html') && (await from(copy ?? KEPT, href + '/index.html'))) return Response.redirect(url.pathname + '/' + url.search);
  return notHere(Boolean(await from(copy ?? KEPT, fileAt(SCOPE))));
}
async function file(event) {
  const href = fileAt(new URL(event.request.url));
  const reader = await readerOf(event.clientId);
  if (reader) {
    const found = await from(reader, href);
    if (found) return response(found);
  }
  const copy = await savedCopy(), name = copy ?? KEPT;
  if (Date.now() < silentUntil) {
    const found = await from(name, href);
    if (found) return response(found);
  }
  const answer = await ask(event.request, FILE_MS, true);
  if (answer) {
    event.waitUntil(keep(href, answer.clone()).catch(() => {}));
    return answer;
  }
  const found = await from(name, href);
  return found ? response(found) : Response.error();
}

self.addEventListener('fetch', event => {
  const {request} = event, url = new URL(request.url);
  if (request.method !== 'GET' || url.origin !== SCOPE.origin || !url.pathname.startsWith(SCOPE.pathname)) return;
  // The list of files is only ever read from the site, and a check asks past every cache.
  if (/\/(course-files\.json|sw\.js)$/.test(url.pathname) || request.cache === 'no-store' || request.headers.has('range')) return;
  event.respondWith(request.mode === 'navigate' ? page(event) : file(event));
});

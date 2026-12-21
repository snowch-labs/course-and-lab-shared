// SPDX-License-Identifier: MIT
// NEW in @lab-platform/shell: the pinned runtime's part of App status. The
// runtime saves itself for offline use through its frame (runtime-frame.mjs;
// runtime release contract, section 3). This section shows whether this
// device has the runtime saved, saves it on the learner's click with progress
// in the header's Offline control, checks it, removes it after a warning, and
// carries the source items beside Save (RRC-8, RRC-15). It says what clearing
// site data removes (OU-10) and shows what the site's status says about the
// version (OU-12 to OU-14).
//
// From runtime-linux v0.2.0-rc.2 the frame keeps the files a start fetches
// ("keep as you go", contract decision 46; offline design, "Keep as you go").
// With such a frame the section also shows the keep checkbox, what is kept,
// the core save with the size still missing, each add-on set, and other
// versions' files (OU-17). Remove stops Linux first. The mount also returns
// built(), the offer after the first successful build (OU-15, OU-16, OU-19),
// and needSet(), the add-on offer and offline guard (OU-18).

import {capabilities, plainError} from './runtime-frame.mjs';

// A status note without its closing full stop, to sit inside a sentence.
const sentence = note => String(note).trim().replace(/\.+$/, '');

export const defaultRuntimeText = {
  title: 'Linux',
  saved: {
    none: 'Linux is not saved on this device. Lessons download it when they start.',
    partial: 'The saved copy of Linux is incomplete. Save again to finish it; saved files are kept.',
    complete: 'Linux is saved on this device for offline use.',
  },
  save: 'Save Linux for offline use',
  repair: 'Save again to finish',
  size: bytes => `About ${roundMegabytes(bytes)} MB.`,
  saving: (done, total) => `Saving Linux: ${done.toLocaleString('en')} of ${total.toLocaleString('en')} files.`,
  savedAll: 'Linux is saved for offline use, and every file was checked.',
  savedSome: count => `Saving stopped: ${count.toLocaleString('en')} ${count === 1 ? 'file' : 'files'} could not be saved. ` +
    'Save again to finish; saved files are kept.',
  verify: 'Check saved files',
  verified: 'Every saved Linux file was checked and is complete.',
  verifyFailed: (missing, damaged) => `${missing + damaged} saved Linux ${missing + damaged === 1 ? 'file is' : 'files are'} ` +
    'missing or damaged. Save again to repair the copy.',
  remove: 'Remove saved Linux files',
  removeQuestion: label => `Remove the saved copy of ${label} from this device? Your code and progress are kept. ` +
    `Other courses on this site that use ${label} will download it again.`,
  confirmRemove: 'Remove',
  cancelRemove: 'Keep saved files',
  removed: 'The saved copy of Linux was removed.',
  storage: (usage, quota) => `This site uses ${roundMegabytes(usage)} MB of ${roundMegabytes(quota)} MB the browser allows.`,
  clearing: 'Clearing this site’s data in the browser removes every course’s offline copy and the saved Linux, ' +
    'any Linux files kept from visits, and work you have not exported, for every course on this site.',
  sources: 'Source and licences',
  archive: 'Offline archive',
  // Keep as you go (rc.2 and later).
  keep: 'Keep runtime files from my visits',
  kept: bytes => `Linux files kept from your visits: ${megabytes(bytes)}. They let Linux start without downloading again.`,
  keptNone: 'No Linux files are kept from your visits yet.',
  keepOff: 'Nothing more is kept. Files kept already stay until you remove them.',
  sizeMore: bytes => `About ${roundMegabytes(bytes)} MB more to save.`,
  persist: 'This browser may remove saved files when your device is short of space.',
  setsTitle: 'Add-ons',
  setRow: (title, bytes) => `${title}: about ${roundMegabytes(bytes)} MB.`,
  setSaved: 'Saved.',
  setSave: title => `Save ${title}`,
  othersTitle: 'Other versions of Linux',
  other: (version, bytes, files) => `Linux ${version}: ${bytes === null ? `${files.toLocaleString('en')} files` : megabytes(bytes)}. ` +
    'Other courses on this site may use it.',
  otherRemove: version => `Remove Linux ${version}`,
  otherQuestion: version => `Remove Linux ${version} from this device? Other courses on this site that use it will download it again.`,
  otherRemoved: version => `Linux ${version} was removed from this device.`,
  // The offers in the lesson.
  offer: missing => offerText(missing),
  offerAddons: title => `Add-ons, such as ${title}, are offered when a lesson needs them.`,
  offerSave: 'Save for offline use',
  offerLater: 'Not now',
  offerSaving: 'Saving for offline use. Offline in the header shows the progress. You can keep working.',
  offerDeclined: 'You can still save it for offline use in App status.',
  setOffer: (title, missing) => `This lesson uses ${title}. Save it for offline use too? About ${roundMegabytes(missing)} MB more.`,
  setMissing: title => `This needs ${title}, which is not saved on this device. Connect to the internet to save it for offline use.`,
  updateOffer: (label, missing) => `This course now uses ${label}. Update your offline copy? About ${roundMegabytes(missing)} MB.`,
  updateSave: 'Update offline copy',
  status: {
    withdrawn: notice => `This version of Linux was withdrawn${notice ? ': ' + sentence(notice) : ''}. It will not start. ` +
      'No update is available yet.',
    warn: (state, notice) => `This version of Linux is ${state}${notice ? ': ' + sentence(notice) : ''}. It still runs.`,
    report: 'Report a concern',
    update: 'A newer version of Linux is pinned by this course.',
    noSave: 'It cannot be saved for offline use.',
  },
};

// A size in whole megabytes, for what is kept and other versions' files.
export function megabytes(bytes) {
  const value = Math.round(Number(bytes) / 1e6);
  return value < 1 ? 'less than 1 MB' : `${value.toLocaleString('en')} MB`;
}

// Sizes shown to the learner are rounded to 10 MB, never below 10 MB.
export function roundMegabytes(bytes) {
  return Math.max(10, Math.round(bytes / 1e7) * 10);
}

// The offer text for a later runtime version's offer after the first build.
export function offerText(missingBytes) {
  return `Save this course for offline use? About ${roundMegabytes(missingBytes)} MB more.`;
}

// What the site's status.json row says about the version, for the panel.
// entry is the frame's status result's entry (null when unreadable).
export function describeStatus(entry, text = defaultRuntimeText.status) {
  if (!entry || entry.state === 'hosted' && !entry.withdrawn) return null;
  if (entry.withdrawn) return {level: 'withdrawn', text: text.withdrawn(entry.notice ?? ''), update: false};
  if (entry.state === 'retired' && entry.superseded) return {level: 'update', text: text.update, update: true};
  return {level: 'warn', text: text.warn(String(entry.state), entry.reason ?? ''), update: true,
    correction: entry.correction ?? null, source: entry.source ?? null};
}

// When to announce save progress in the panel's role="status" line: the
// first report, each tenth of the files, at least every `every` ms, and the
// last. The progress bar still shows every file; a screen reader hears a
// dozen or so lines instead of one per file.
export function progressAnnouncer({now = Date.now, every = 5000, steps = 10} = {}) {
  let step = -1, at = -Infinity;
  return (done, total) => {
    const current = total > 0 ? Math.floor(done * steps / total) : 0;
    const time = now();
    if (step >= 0 && current === step && time - at < every && done !== total) return false;
    step = current;
    at = time;
    return true;
  };
}

// The panel text for a save result.
export function saveSummary(result, text = defaultRuntimeText) {
  if (result?.complete) return text.savedAll;
  const errors = (result?.errors ?? []).join(' ');
  if (result?.code === 'quota' || /quota/i.test(errors)) return plainError('quota').message;
  return text.savedSome(result?.errorCount ?? result?.errors?.length ?? 0);
}

const escape = value => String(value).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));

// Open the page's source block (a details element once collapsed), move to
// it and focus it. Used by the panel's Source and licences link; a course may
// use it for its header link too (HC-35, HC-38, RRC-16).
export function openSourceBlock(doc = document, id = 'source-and-licences') {
  const block = doc.getElementById(id);
  if (!block) return false;
  const details = block.matches('details') ? block : block.querySelector(':scope > details');
  if (details) details.open = true;
  block.scrollIntoView({block: 'start'});
  block.focus({preventScroll: true});
  return true;
}

// The frame's usage reply (v0.2.0-rc.2 and later) in the form the panel
// uses, or null when it is missing or malformed. sets: core first, then each
// add-on {name, title, bytes, missing, present, saved}. present: every file of
// the set is on this device, kept or saved, so its commands work offline
// (save rule 12). saved: the learner asked for it and it is complete; kept
// files alone never count as saved (save rule 11).
export function readUsage(usage) {
  const count = value => Number.isSafeInteger(value) && value >= 0;
  const pair = value => value && count(value.files) && count(value.bytes) ? {files: value.files, bytes: value.bytes} : null;
  if (!usage || typeof usage !== 'object' || !['none', 'partial', 'complete'].includes(usage.saved)) return null;
  const chosen = usage.chosen === 'all' || Array.isArray(usage.chosen) ? usage.chosen : null;
  const asked = name => chosen === 'all' || Array.isArray(chosen) && (name === 'core' || chosen.includes(name));
  const sets = [];
  if (usage.sets && typeof usage.sets === 'object') {
    for (const [name, set] of Object.entries(usage.sets)) {
      if (!/^[a-z][a-z0-9-]{0,31}$/.test(name) || !set || !count(set.bytes) || !pair(set.kept)) continue;
      const missing = Math.max(0, set.bytes - set.kept.bytes);
      const present = set.saved === true;
      sets.push({name, title: typeof set.title === 'string' ? set.title : name, bytes: set.bytes, missing, present,
        saved: present && asked(name)});
    }
    sets.sort((a, b) => (b.name === 'core') - (a.name === 'core'));
  }
  const others = Array.isArray(usage.others) ? usage.others.filter(other => other && typeof other.version === 'string' &&
    /^v\d+\.\d+\.\d+(?:-rc\.\d+)?$/.test(other.version) && typeof other.base === 'string' && count(other.files))
    .map(other => ({version: other.version, base: other.base, files: other.files, bytes: count(other.bytes) ? other.bytes : null}))
    : [];
  return {saved: usage.saved, kept: pair(usage.kept) ?? {files: 0, bytes: 0}, total: pair(usage.total), keep: usage.keep !== false,
    chosen, sets, others};
}

// What Save saves, and how much is still missing: the core set first when the
// version has add-ons (save rule 10), else every file.
export function savePlan(usage) {
  if (!usage) return null;
  const core = usage.sets.find(set => set.name === 'core');
  if (core && usage.sets.length > 1) return {args: {sets: []}, bytes: core.bytes, missing: core.missing};
  if (!usage.total) return null;
  return {args: {}, bytes: usage.total.bytes, missing: Math.max(0, usage.total.bytes - usage.kept.bytes)};
}

// Whether a cache folder from usage.others is another version of the same
// runtime as base (a sibling version folder on the same site).
export function sameRuntime(base, other) {
  try {
    const one = new URL(base), two = new URL(other);
    return one.origin === two.origin && new URL('..', one).href === new URL('..', two).href && one.href !== two.href;
  } catch {
    return false;
  }
}

// Mount the runtime section in App status.
// runtime: a function that returns openRuntimeFrame's object (or a promise
//   of it). It is called only when the panel opens, the learner saves, a
//   lesson asks for the offer, or a save the learner started is resumed, so
//   App status never loads the frame on its own.
// label: "runtime-linux v0.2.0-rc.1"; bytes: the full save's size, shown
//   until the frame reports its own sizes (rc.2 and later).
// sources: selector of the page's runtime source block part, whose links are
//   copied beside Save; archive: {url, size, sha256} of the offline archive.
// control: the header's Offline control, which shows save progress.
// appId: names what this course remembers in localStorage (the offer's
//   answer, a save to resume, the version saved).
// stop: the course's way to stop Linux before Remove, such as
//   () => runner.release(), so its runner knows Linux stopped.
// course: the course's own offline copy, for the offer: {missingBytes(),
//   save(), remove()}, each optional and each may return a promise.
// offerAfter: a selector, or a function returning an element, after which
//   built() and needSet() put their notice (the lesson's status line).
export function mountRuntimeOffline({runtime, label, bytes = null, report, archive = null, sources = '.runtime-sources',
  dialog = '#app-status-dialog', after = '#course-status', control = '#app-status-open', text: custom = {},
  appId = 'course', stop = null, course = null, offerAfter = '[data-offline-offer-after]',
  storage = globalThis.localStorage ?? null, online = () => globalThis.navigator?.onLine !== false,
  document: doc = globalThis.document} = {}) {
  const text = {...defaultRuntimeText, ...custom, saved: {...defaultRuntimeText.saved, ...custom.saved},
    status: {...defaultRuntimeText.status, ...custom.status}};
  const panel = doc.querySelector(dialog);
  if (!panel) throw new Error('App status is missing: mount it before the runtime section.');
  // The source items must sit beside Save (RRC-8): no links, no section.
  const links = [...doc.querySelectorAll(sources + ' a[href]')];
  if (!links.length) throw new Error(`The runtime source links (${sources}) are missing: put the source block on the page ` +
    'before the runtime section.');
  const header = doc.querySelector(control);
  const section = doc.createElement('section');
  section.id = 'runtime-status';
  section.setAttribute('aria-labelledby', 'runtime-status-title');
  section.innerHTML = `<h3 id="runtime-status-title">${escape(text.title)}</h3>
<p id="runtime-name">${escape(label)}</p>
<p id="runtime-offline-status" role="status"></p>
<p id="runtime-warning" class="runtime-warning" hidden></p>
<div id="runtime-keep-rows" hidden><p><label class="runtime-keep"><input type="checkbox" id="runtime-keep">
<span>${escape(text.keep)}</span></label></p><p id="runtime-kept"></p></div>
<p id="runtime-size">${bytes === null ? '' : escape(text.size(bytes))}</p>
<div class="status-actions"><button id="runtime-save" class="primary" type="button">${escape(text.save)}</button>
<a href="#source-and-licences" id="runtime-sources-link" data-source-link>${escape(text.sources)}</a></div>
<div id="runtime-progress" hidden><label for="runtime-progress-bar">${escape(text.save)}</label>
<progress id="runtime-progress-bar"></progress><p id="runtime-progress-text"></p></div>
<p id="runtime-persist" hidden>${escape(text.persist)}</p>
<div id="runtime-sets" hidden><h4 id="runtime-sets-title">${escape(text.setsTitle)}</h4>
<ul id="runtime-set-list" aria-labelledby="runtime-sets-title"></ul></div>
<ul id="runtime-sources" class="runtime-source-list"></ul>
<p id="runtime-storage"></p>
<p id="runtime-clearing">${escape(text.clearing)}</p>
<div class="status-actions"><button id="runtime-verify" type="button">${escape(text.verify)}</button>
<button id="runtime-remove" type="button">${escape(text.remove)}</button></div>
<div id="runtime-remove-confirmation" hidden><p>${escape(text.removeQuestion(label))}</p>
<button id="runtime-confirm-remove" type="button">${escape(text.confirmRemove)}</button>
<button id="runtime-cancel-remove" type="button">${escape(text.cancelRemove)}</button></div>
<div id="runtime-others" hidden><h4 id="runtime-others-title">${escape(text.othersTitle)}</h4>
<ul id="runtime-other-list" aria-labelledby="runtime-others-title"></ul></div>`;
  const anchor = panel.querySelector(after);
  if (anchor) anchor.after(section); else panel.append(section);
  const $ = id => section.querySelector('#' + id);

  // The source items beside Save: the page's runtime block links, then the
  // offline archive with its size and SHA-256 (RRC-8).
  const list = $('runtime-sources');
  const copied = links.map(link => {
    const item = doc.createElement('li');
    const copy = doc.createElement('a');
    copy.href = link.href;
    copy.textContent = link.textContent;
    item.append(copy);
    const row = link.closest('li');
    if (row) item.append(doc.createTextNode(row.textContent.slice(link.textContent.length)));
    return item;
  });
  if (archive) {
    const item = doc.createElement('li');
    item.innerHTML = `<a href="${escape(archive.url)}">${escape(text.archive)}</a>, ` +
      `${Number(archive.size).toLocaleString('en')} bytes. SHA-256 <code>${escape(archive.sha256)}</code>`;
    copied.push(item);
  }
  list.replaceChildren(...copied);
  list.hidden = !copied.length;

  // What this course remembers in the browser. Storage may be refused, as in
  // some private windows; the section then works without remembering.
  const key = name => `${appId}:runtime:${name}`;
  const recall = name => { try { return JSON.parse(storage?.getItem(key(name)) ?? 'null'); } catch { return null; } };
  const remember = (name, value) => {
    try { if (value === null) storage?.removeItem(key(name)); else storage?.setItem(key(name), JSON.stringify(value)); }
    catch { /* Not remembered: the offer may show again. */ }
  };

  const state = {saved: 'none', busy: false, capabilities: capabilities(null), warning: null, damaged: false,
    usage: null, version: null, base: null, persisted: null};
  const status = $('runtime-offline-status');
  const setHeader = value => { if (header) header.dataset.runtimeState = value; };
  const plan = () => savePlan(state.usage);
  function render(message) {
    status.textContent = message ?? text.saved[state.saved] ?? text.saved.none;
    $('runtime-save').textContent = state.saved === 'partial' ? text.repair : text.save;
    const planned = plan();
    // The frame refuses a save of a version the site does not host (save
    // rule 7), so Save is off whenever the status warns.
    $('runtime-save').disabled = state.busy || Boolean(state.warning) ||
      Boolean(planned && planned.missing === 0 && state.saved === 'complete');
    if (planned) {
      $('runtime-size').textContent = planned.missing === 0 ? '' : planned.missing >= planned.bytes
        ? text.size(planned.bytes) : text.sizeMore(planned.missing);
    }
    const kept = state.usage?.kept.files ?? 0;
    $('runtime-verify').hidden = $('runtime-remove').hidden = state.saved === 'none' && kept === 0;
    $('runtime-verify').disabled = $('runtime-remove').disabled = state.busy;
    const keeping = state.capabilities.keep && state.usage;
    $('runtime-keep-rows').hidden = !keeping;
    if (keeping) {
      $('runtime-keep').checked = state.usage.keep;
      $('runtime-keep').disabled = state.busy;
      $('runtime-kept').textContent = (kept ? text.kept(state.usage.kept.bytes) : text.keptNone) +
        (state.usage.keep ? '' : ' ' + text.keepOff);
    }
    $('runtime-persist').hidden = state.persisted !== false || state.saved === 'none';
    for (const button of section.querySelectorAll('[data-set-save]')) button.disabled = state.busy || Boolean(state.warning);
    for (const button of section.querySelectorAll('[data-other-remove]')) button.disabled = state.busy;
    const warning = $('runtime-warning');
    warning.hidden = !state.warning;
    if (state.warning) {
      warning.textContent = state.warning.text + (state.warning.level === 'withdrawn' ? ' ' : ' ' + text.status.noSave + ' ');
      if (report && state.warning.level !== 'update') {
        const link = doc.createElement('a');
        link.href = report;
        link.textContent = text.status.report;
        warning.append(link);
      }
    }
    setHeader(state.busy ? 'busy' : state.saved === 'complete' ? 'saved' : 'none');
  }
  // The add-on rows and other versions' rows, rebuilt when usage changes.
  function renderUsage() {
    const usage = state.usage;
    const addons = usage?.sets.filter(set => set.name !== 'core') ?? [];
    $('runtime-sets').hidden = !addons.length;
    $('runtime-set-list').replaceChildren(...addons.map(set => {
      const item = doc.createElement('li');
      item.append(doc.createTextNode(text.setRow(set.title, set.bytes) + ' '));
      if (set.saved) item.append(doc.createTextNode(text.setSaved));
      else {
        const button = doc.createElement('button');
        button.type = 'button';
        button.dataset.setSave = set.name;
        button.textContent = text.setSave(set.title);
        button.addEventListener('click', () => save({sets: [set.name]}));
        item.append(button);
      }
      return item;
    }));
    const others = usage && state.base ? usage.others.filter(other => sameRuntime(state.base, other.base)) : [];
    $('runtime-others').hidden = !others.length;
    $('runtime-other-list').replaceChildren(...others.map(other => {
      const item = doc.createElement('li');
      const line = doc.createElement('span');
      line.textContent = text.other(other.version, other.bytes, other.files) + ' ';
      const button = doc.createElement('button');
      button.type = 'button';
      button.dataset.otherRemove = other.version;
      button.textContent = text.otherRemove(other.version);
      const confirm = doc.createElement('div');
      confirm.hidden = true;
      confirm.innerHTML = `<p>${escape(text.otherQuestion(other.version))}</p>` +
        `<button type="button" data-confirm>${escape(text.confirmRemove)}</button> ` +
        `<button type="button" data-cancel>${escape(text.cancelRemove)}</button>`;
      button.addEventListener('click', () => { confirm.hidden = false; confirm.querySelector('[data-confirm]').focus(); });
      confirm.querySelector('[data-cancel]').addEventListener('click', () => { confirm.hidden = true; button.focus(); });
      confirm.querySelector('[data-confirm]').addEventListener('click', () => removeOther(other.version));
      item.append(line, button, confirm);
      return item;
    }));
    render();
  }
  // A start refused as damaged marks the saved copy incomplete until a save
  // completes (openRuntimeFrame's damaged and its damaged event).
  const known = new WeakSet();
  const shown = saved => saved === 'complete' && state.damaged ? 'partial' : saved;
  async function frame() {
    const opened = await (typeof runtime === 'function' ? runtime() : runtime);
    await opened.ready;
    if (!known.has(opened)) {
      known.add(opened);
      opened.onEvent?.(event => {
        if (event?.event !== 'damaged') return;
        state.damaged = true;
        if (state.saved === 'complete') state.saved = 'partial';
        if (!state.busy) render();
      });
    }
    state.damaged = opened.damaged === true;
    return opened;
  }
  async function storageLine(opened) {
    const estimate = await opened.call('estimate').catch(() => null);
    $('runtime-storage').textContent = estimate?.quota ? text.storage(estimate.usage ?? 0, estimate.quota) : '';
    if (typeof estimate?.persisted === 'boolean') state.persisted = estimate.persisted;
  }
  // What is kept and saved, from a frame that keeps as you go.
  async function loadUsage(opened) {
    if (!state.capabilities.keep) return;
    const usage = readUsage(await opened.call('usage').catch(() => null));
    if (!usage) return;
    state.usage = usage;
    state.saved = shown(usage.saved);
    opened.setTitles = Object.fromEntries(usage.sets.map(set => [set.name, set.title]));
    renderUsage();
  }
  async function refresh() {
    try {
      const opened = await frame();
      const hello = await opened.call('hello');
      state.saved = shown(['none', 'partial', 'complete'].includes(hello?.saved) ? hello.saved : 'none');
      state.capabilities = capabilities(hello);
      state.version = typeof hello?.version === 'string' ? hello.version : null;
      state.base = typeof hello?.base === 'string' ? hello.base : null;
      const site = await opened.call('status').catch(() => null);
      state.warning = describeStatus(site?.entry ?? null, text.status);
      await loadUsage(opened);
      await storageLine(opened);
      render();
    } catch (error) {
      render(error?.code ? error.message : plainError('frame-load').message);
    }
  }
  // Save, from a click: the core set first, or the add-ons named, or with
  // resume: true a save the learner started earlier (no click needed).
  // listeners: called with the summary when it ends, for an offer's notice.
  async function save(args = plan()?.args ?? {}, {resume = false} = {}) {
    if (state.busy) return null;
    state.busy = true;
    const progress = $('runtime-progress'), bar = $('runtime-progress-bar'), note = $('runtime-progress-text');
    progress.hidden = false;
    bar.removeAttribute('value');
    note.textContent = '';
    render();
    let result = null, message;
    const announce = progressAnnouncer();
    try {
      const opened = await frame();
      // Only a frame that keeps as you go can resume without a click.
      if (!resume && state.capabilities.keep) remember('saving', {version: state.version});
      result = await opened.call('save', resume ? {resume: true} : args, (done, total) => {
        bar.max = total;
        bar.value = done;
        note.textContent = text.saving(done, total);
        if (announce(done, total)) status.textContent = note.textContent;
      });
      message = saveSummary(result, text);
      if (result.complete) {
        state.damaged = false;
        remember('saving', null);
        remember('saved', {version: state.version, label});
      }
      if (typeof result.persisted === 'boolean') state.persisted = result.persisted;
      state.saved = result.complete ? 'complete' : 'partial';
      await loadUsage(opened);
      await storageLine(opened);
    } catch (error) {
      message = error?.code ? error.message : plainError('failed').message;
    } finally {
      state.busy = false;
      progress.hidden = true;
    }
    render(message);
    state.lastMessage = message;
    return result;
  }
  async function verify() {
    state.busy = true;
    render();
    let message;
    try {
      const result = await (await frame()).call('verify');
      message = result.complete ? text.verified : text.verifyFailed(result.missing?.length ?? 0, result.damaged?.length ?? 0);
      if (!result.complete && state.saved === 'complete') state.saved = 'partial';
    } catch (error) {
      message = error?.code ? error.message : plainError('failed').message;
    }
    state.busy = false;
    render(message);
  }
  // Stop Linux before removing its files: a running Linux would keep the files
  // it reads next again (owner decision; runtime-linux offline/README.md).
  async function stopLinux(opened) {
    try { await stop?.(); } catch { /* The frame's stop below still runs. */ }
    await opened.call('stop').catch(() => {});
  }
  async function remove() {
    state.busy = true;
    render();
    let message;
    try {
      const opened = await frame();
      await stopLinux(opened);
      await opened.call('remove');
      state.saved = 'none';
      state.damaged = false;
      remember('saving', null);
      remember('saved', null);
      await course?.remove?.();
      message = text.removed;
      await loadUsage(opened);
      await storageLine(opened);
    } catch (error) {
      message = error?.code ? error.message : plainError('failed').message;
    }
    state.busy = false;
    render(message);
  }
  async function removeOther(version) {
    state.busy = true;
    render();
    let message;
    try {
      const opened = await frame();
      await opened.call('remove', {version});
      message = text.otherRemoved(version);
      await loadUsage(opened);
      await storageLine(opened);
    } catch (error) {
      message = error?.code ? error.message : plainError('failed').message;
    }
    state.busy = false;
    render(message);
    $('runtime-save').focus();
  }
  async function setKeep(on) {
    state.busy = true;
    // Show the learner's choice while the frame records it; a refusal reads
    // the frame's setting back.
    if (state.usage) state.usage.keep = on;
    render();
    let message;
    try {
      const opened = await frame();
      await opened.call('keep', {on});
      await loadUsage(opened);
    } catch (error) {
      message = error?.code ? error.message : plainError('failed').message;
      await frame().then(loadUsage).catch(() => {});
    }
    state.busy = false;
    render(message);
  }

  // The offers in the lesson: a notice after the lesson's status line, which
  // takes no focus and blocks nothing (offline design, "The offer"). One at
  // a time. Each carries a Source and licences link (RRC-15, OU-15).
  let notice = null;
  function place(where) {
    if (notice?.isConnected) return null;
    const target = typeof where === 'function' ? where() : where ? doc.querySelector(where) : null;
    if (!target) return null;
    notice = doc.createElement('div');
    notice.className = 'runtime-offer';
    target.after(notice);
    return notice;
  }
  function offerNotice(where, lines, saveLabel, onSave, onLater) {
    const box = place(where);
    if (!box) return false;
    box.innerHTML = lines.map(line => `<p>${escape(line)}</p>`).join('') +
      `<div class="runtime-offer-actions"><button type="button" class="primary" data-offer-save>${escape(saveLabel)}</button>` +
      `<button type="button" data-offer-later>${escape(text.offerLater)}</button>` +
      `<a href="#source-and-licences" data-source-link>${escape(text.sources)}</a></div>`;
    const say = (message, focus) => {
      box.innerHTML = '<p role="status" tabindex="-1"></p>';
      box.firstChild.textContent = message;
      if (focus) box.firstChild.focus();
      return box.firstChild;
    };
    box.querySelector('[data-offer-save]').addEventListener('click', async () => {
      const line = say(text.offerSaving, true);
      line.textContent = await onSave();
    });
    box.querySelector('[data-offer-later]').addEventListener('click', () => {
      onLater();
      say(text.offerDeclined, true);
    });
    box.querySelector('[data-source-link]').addEventListener('click', event => {
      if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      openSourceBlock(doc);
    });
    return true;
  }
  // The course's own part of the save, and the runtime's, from one click.
  async function saveBoth(args) {
    const own = Promise.resolve().then(() => course?.save?.()).catch(() => null);
    const result = await save(args);
    await own;
    return result?.complete ? text.savedAll : state.lastMessage ?? text.savedAll;
  }
  // What is kept now: hello and status once, usage each time (it grows as
  // Linux runs).
  async function current() {
    if (!state.version) await refresh();
    else if (state.capabilities.keep) await loadUsage(await frame()).catch(() => {});
    return state.usage;
  }
  // After the learner's first successful build: offer the rest, once
  // (OU-15, OU-16), or, when the course pins a new version and the learner
  // saved an earlier one, offer the update, once (OU-19). Nothing is
  // downloaded until the learner says yes. Returns whether it showed one.
  async function built({after: where = offerAfter} = {}) {
    if (notice?.isConnected || !online()) return false;
    const usage = await current();
    if (!state.capabilities.keep || !usage || state.warning || state.busy) return false;
    const planned = plan();
    if (!planned) return false;
    const earlier = recall('saved');
    if (earlier && earlier.version !== state.version && state.saved === 'none' && !recall('update-offered:' + state.version)) {
      // The update takes the place of the first offer: one answer for both.
      const answer = value => { remember('update-offered:' + state.version, true); remember('offer', value); };
      return offerNotice(where, [text.updateOffer(label, planned.missing)], text.updateSave,
        () => { answer('saved'); return saveBoth(planned.args); }, () => answer('declined'));
    }
    if (recall('offer') || state.saved === 'complete') return false;
    const own = Number(await Promise.resolve(course?.missingBytes?.()).catch(() => 0)) || 0;
    const missing = planned.missing + Math.max(0, own);
    if (missing <= 0) return false;
    const addon = usage.sets.find(set => set.name !== 'core');
    return offerNotice(where, [text.offer(missing), ...(addon ? [text.offerAddons(addon.title)] : [])], text.offerSave,
      () => { remember('offer', 'saved'); return saveBoth(planned.args); },
      () => remember('offer', 'declined'));
  }
  // Before a lesson offers a command whose files are in an add-on set: online,
  // offer the set once, when it is not on this device; offline, say which set
  // the command needs, and return ready: false so the lesson does not offer
  // the command (save rule 12, OU-18). An unknown set, or a frame without
  // sets, is ready.
  async function needSet(name, {after: where = offerAfter} = {}) {
    const usage = await current();
    const set = usage?.sets.find(one => one.name === name && name !== 'core');
    if (!set || set.present) return {ready: true, title: set?.title ?? null};
    if (!online()) {
      const box = place(where);
      if (box) {
        box.innerHTML = '<p></p>';
        box.firstChild.textContent = text.setMissing(set.title);
      }
      return {ready: false, title: set.title};
    }
    if (!recall('set-offered:' + name) && !state.warning) {
      offerNotice(where, [text.setOffer(set.title, set.missing)], text.setSave(set.title),
        () => { remember('set-offered:' + name, true); return saveBoth({sets: [name]}); },
        () => remember('set-offered:' + name, true));
    }
    return {ready: true, title: set.title};
  }
  // A save the learner started, cut off when the tab closed, carries on at
  // the next visit (offline design, "The offer"). The frame accepts it
  // without a click only for a save the learner asked for (resume: true).
  async function resume() {
    if (!recall('saving') || !online()) return false;
    await refresh();
    if (!state.capabilities.keep || state.saved !== 'partial' || state.warning) return false;
    if (recall('saving').version !== state.version) { remember('saving', null); return false; }
    await save({}, {resume: true});
    return true;
  }

  $('runtime-save').addEventListener('click', () => save());
  $('runtime-verify').addEventListener('click', verify);
  $('runtime-keep').addEventListener('change', event => setKeep(event.target.checked));
  $('runtime-remove').addEventListener('click', () => {
    $('runtime-remove-confirmation').hidden = false;
    $('runtime-confirm-remove').focus();
  });
  $('runtime-cancel-remove').addEventListener('click', () => {
    $('runtime-remove-confirmation').hidden = true;
    $('runtime-remove').focus();
  });
  $('runtime-confirm-remove').addEventListener('click', () => {
    $('runtime-remove-confirmation').hidden = true;
    remove().then(() => $('runtime-save').focus());
  });
  $('runtime-sources-link').addEventListener('click', event => {
    if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    panel.close?.();
    openSourceBlock(doc);
  });
  render();
  // Read the frame's state each time App status opens.
  new MutationObserver(() => { if (panel.open) refresh(); }).observe(panel, {attributes: true, attributeFilter: ['open']});
  if (panel.open) refresh();
  const resumed = recall('saving') ? resume().catch(() => false) : Promise.resolve(false);
  return {state, refresh, save, verify, remove, section, built, needSet, resumed};
}

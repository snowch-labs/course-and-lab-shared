// SPDX-License-Identifier: MIT
// NEW in @lab-platform/shell: the Settings part of a course of small pages that
// pins no runtime (docs/offline-update-design.md, "A course of small pages").
// Its machine or trial runtime is one of its own files, so the whole course is
// the copy that course-copy.mjs saves, and nothing here needs a runtime frame.
// The words say "machine"; a course gives its own in text. The part says
// whether the course is saved on this device, saves it with progress on one
// click, keeps what is saved when a save fails, and removes it after a
// question. Opening Settings reads only the course's list of files.

export const courseOfflineText = {
  title: 'Use without a connection',
  saved: {
    none: 'This course is not saved on this device.',
    partial: 'The saved copy of this course is not complete. Save again to finish it. The files already here stay.',
    complete: 'Every lesson and its machine are saved on this device. You can use this course without a connection.',
  },
  reading: 'Checking what is saved on this device…',
  unread: 'What is saved on this device could not be checked.',
  offline: 'There is no connection, so the course cannot be saved now.',
  cannotSave: 'Your browser blocks storage for this site, so this course cannot be saved.',
  unsupported: 'This browser cannot save the course for use without a connection.',
  retry: 'Try again',
  size: bytes => `About ${megabytes(bytes)} to download.`,
  save: 'Save this course',
  repair: 'Save again to finish',
  progressName: 'Saving the course',
  saving: (done, total) => `Saving the lessons and their machine: ${megabytes(done)} of ${megabytes(total)}. You can close this and keep working.`,
  savedAll: 'Every lesson and its machine are saved on this device, and every file was checked.',
  failed: 'Some files could not be saved, so this course does not work without a connection yet. ' +
    'The files already saved stay here. Save again to finish.',
  quota: 'This device does not have enough free space to save the course. The files already saved stay here. Free some space, then save again.',
  changed: 'The course has changed since you opened this page. Reload the page, then save the course again.',
  persist: 'This browser may remove saved files when your device is short of space.',
  clearing: 'Clearing this site’s data in the browser removes the saved course and your work in it.',
  remove: 'Remove the saved course',
  removeQuestion: 'Remove the saved lessons and their machine from this device? Your work and progress are kept.',
  confirmRemove: 'Remove',
  cancelRemove: 'Keep the course',
  removing: 'Removing the saved course…',
  removed: 'The saved course was removed.',
  removeFailed: 'The saved course could not be removed, so it may still be here.',
  removedSince: 'The course was saved, then removed from this device, perhaps in another tab. Save it again to use it without a connection.',
};

// A size for the learner: one decimal below 10 MB, whole megabytes above.
export function megabytes(bytes) {
  const value = Number(bytes) / 1e6;
  if (value < 0.1) return 'less than 0.1 MB';
  return `${value < 10 ? value.toFixed(1) : Math.round(value).toLocaleString('en')} MB`;
}

const escape = value => String(value).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const blocked = () => { try { return !globalThis.localStorage; } catch { return true; } };

// copy: what mountCourseCopy gives (status, save, remove). stop: the course's
// way to stop its machine before Remove; it may return a promise. control: the
// header's Settings control, whose badge shows "saving" and "saved". after: the
// element in the panel that this part follows; without one it goes last.
// appId: names the section's ids, for a page with two courses. text: the
// course's own words over courseOfflineText. persist: asks the browser to keep
// the files (navigator.storage.persist).
// Returns {section, refresh(), save(), remove()}; each gives a promise.
export function mountCourseOffline({copy, dialog = '#app-status-dialog', after = '#course-status', control = '#app-status-open',
  appId = 'course', text: custom = {}, stop = null, online = () => globalThis.navigator?.onLine !== false,
  persist = () => globalThis.navigator?.storage?.persist?.(), document: doc = globalThis.document} = {}) {
  if (!copy?.status || !copy.save || !copy.remove) throw new Error('mountCourseOffline needs the copy that mountCourseCopy gives.');
  const text = {...courseOfflineText, ...custom, saved: {...courseOfflineText.saved, ...custom.saved}};
  const panel = doc.querySelector(dialog);
  if (!panel) throw new Error('mountCourseOffline needs the Settings panel.');
  const id = name => `${appId}-offline-${name}`;
  const section = doc.createElement('section');
  section.id = 'course-offline';
  section.setAttribute('aria-labelledby', id('title'));
  section.innerHTML = `<h3 id="${id('title')}">${escape(text.title)}</h3>
<div class="runtime-state"><span data-part="icon" aria-hidden="true" hidden><svg viewBox="0 0 24 24" width="20" height="20"><path d="m5 12 4 4L19 6"/></svg></span>
<p><span id="${id('status')}" data-part="status" tabindex="-1"></span> <span id="${id('size')}" data-part="size"></span></p></div>
<p data-part="announcement" role="status"></p>
<progress data-part="bar" aria-label="${escape(text.progressName)}" hidden></progress>
<p id="${id('persist')}" data-part="persist" hidden>${escape(text.persist)}</p>
<div class="status-actions"><button data-part="save" class="primary" type="button" aria-describedby="${id('size')}"></button>
<button data-part="retry" type="button" hidden>${escape(text.retry)}</button></div>
<p class="runtime-storage-note">${escape(text.clearing)}</p>
<div class="status-actions"><button data-part="remove" type="button">${escape(text.remove)}</button></div>
<div data-part="confirmation" hidden><p id="${id('question')}">${escape(text.removeQuestion)}</p>
<div class="status-actions"><button data-part="confirm" type="button" aria-describedby="${id('question')}">${escape(text.confirmRemove)}</button>
<button data-part="cancel" type="button">${escape(text.cancelRemove)}</button></div></div>`;
  const anchor = after && panel.querySelector(after);
  if (anchor) anchor.after(section); else panel.append(section);
  const $ = name => section.querySelector(`[data-part="${name}"]`);
  const status = $('status'), bar = $('bar'), header = doc.querySelector(control);

  // saved: 'none', 'partial' or 'complete', or null while it is read. missing:
  // the bytes still to fetch. problem: why saving is off, or null. message:
  // what the last action said, until Settings opens again.
  const state = {saved: null, missing: null, problem: null, message: null, busy: false, persisted: null};
  const write = (node, value) => { if (node.textContent !== value) node.textContent = value; };
  const tell = words => { $('announcement').textContent = ''; setTimeout(() => { $('announcement').textContent = words; }, 50); };
  // The focus never stays on a button that goes: it moves to the status line.
  const hide = (node, off) => {
    if (off && node === doc.activeElement) status.focus();
    node.hidden = off;
  };

  function render() {
    const {saved, busy, problem} = state;
    const ready = saved !== null && !problem;
    write(status, state.message ?? problem ?? (saved === null ? text.reading : text.saved[saved]));
    write($('size'), ready && !busy && saved !== 'complete' && state.missing ? text.size(state.missing) : '');
    $('icon').hidden = saved !== 'complete' || busy;
    write($('save'), saved === 'partial' ? text.repair : text.save);
    hide($('save'), !ready || busy || saved === 'complete');
    hide($('retry'), busy || !problem || problem === text.cannotSave || problem === text.unsupported);
    hide($('remove'), busy || !saved || saved === 'none' || !$('confirmation').hidden);
    $('persist').hidden = state.persisted !== false || saved !== 'complete';
    bar.hidden = !busy;
    if (header) header.dataset.offlineState = busy ? 'busy' : saved === 'complete' ? 'saved' : 'none';
  }

  // What is here now. A save or a removal reads it before it ends, still busy,
  // so that no one sees it end before the part says how it went.
  const refresh = () => state.busy ? Promise.resolve() : read();
  async function read() {
    state.problem = blocked() ? text.cannotSave : !globalThis.caches || !globalThis.navigator?.serviceWorker ? text.unsupported : null;
    if (state.problem) return render();
    state.saved = null;
    render();
    try {
      Object.assign(state, await copy.status());
    } catch {
      state.problem = online() ? text.unread : text.offline;
    }
    render();
  }

  async function save() {
    if (state.busy) return false;
    Object.assign(state, {busy: true, message: null});
    bar.removeAttribute('value');
    render();
    tell(text.progressName + '…');
    // Asked at the click, as the browser wants; the save does not wait for the answer.
    const kept = Promise.resolve().then(persist).then(value => typeof value === 'boolean' ? value : null, () => null);
    let step = -1, outcome;
    try {
      await copy.save({progress: (done, total, bytes, all) => {
        const [now, end] = all ? [bytes, all] : [done, total];
        bar.max = end;
        bar.value = now;
        write(status, text.saving(bytes ?? 0, all ?? 0));
        // A screen reader hears each tenth, not every part of a file.
        const tenth = Math.floor(now * 10 / end);
        if (tenth > step) { step = tenth; tell(status.textContent); }
      }});
      outcome = text.savedAll;
    } catch (error) {
      outcome = error?.code === 'changed' ? text.changed : error?.name === 'QuotaExceededError' || /quota/i.test(error?.message) ? text.quota : text.failed;
    }
    state.persisted = await kept;
    await read();
    // Every file was checked, so only a removal since, such as in another tab, takes it away.
    if (outcome === text.savedAll && state.saved !== 'complete') outcome = text.removedSince;
    Object.assign(state, {busy: false, message: outcome});
    render();
    tell(outcome);
    return outcome === text.savedAll;
  }

  async function remove() {
    if (state.busy) return false;
    Object.assign(state, {busy: true, message: text.removing});
    render();
    let outcome = text.removed;
    try { await stop?.(); } catch { /* The files go all the same. */ }
    try { await copy.remove(); } catch { outcome = text.removeFailed; }
    await read();
    Object.assign(state, {busy: false, message: outcome});
    render();
    tell(outcome);
    return outcome === text.removed;
  }

  $('save').addEventListener('click', event => { if (event.detail < 2) save(); });
  $('retry').addEventListener('click', () => { status.focus(); refresh(); });
  $('remove').addEventListener('click', () => {
    $('confirmation').hidden = false;
    $('confirm').focus();
    render();
  });
  $('cancel').addEventListener('click', () => {
    $('confirmation').hidden = true;
    render();
    $('remove').focus();
  });
  $('confirm').addEventListener('click', () => {
    status.focus();
    $('confirmation').hidden = true;
    remove();
  });
  // Each time Settings opens, it reads again, unless a save runs.
  new MutationObserver(() => {
    if (!panel.open || state.busy) return;
    state.message = null;
    $('confirmation').hidden = true;
    refresh();
  }).observe(panel, {attributes: true, attributeFilter: ['open']});
  render();
  // The header knows at once whether a whole copy is here, without the network.
  Promise.resolve().then(() => copy.saved?.()).then(found => {
    if (state.saved === null && !state.busy && header) header.dataset.offlineState = found ? 'saved' : 'none';
  }, () => {});
  if (panel.open) refresh();
  return {section, state, refresh, save, remove};
}

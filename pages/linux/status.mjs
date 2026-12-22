// App status for a page without an offline copy of its own, adapted from
// C Foundry's site/status.mjs. The runtime section is added by the shell.
export function mountAppStatus(actions) {
  const button = document.createElement('button');
  button.type = 'button';
  button.id = 'app-status-open';
  button.setAttribute('aria-haspopup', 'dialog');
  button.setAttribute('aria-controls', 'app-status-dialog');
  // Disabled until the header controls have decorated it.
  button.disabled = true;
  button.textContent = 'App status';
  actions.append(button);
  const dialog = document.createElement('dialog');
  dialog.id = 'app-status-dialog';
  dialog.setAttribute('aria-labelledby', 'app-status-title');
  dialog.innerHTML = `<div class="status-heading"><h2 id="app-status-title">App status</h2><button type="button" data-status-close>Close</button></div>
<p id="offline-status">This page needs a connection.</p>
<p id="runtime-pin-status" role="status"></p>
<p><a href="#source-and-licences" data-source-link>Source and licences</a></p>`;
  document.body.append(dialog);
  const close = dialog.querySelector('[data-status-close]');
  button.addEventListener('click', () => {
    dialog.showModal();
    close.focus();
  });
  close.addEventListener('click', () => dialog.close());
  // The browser returns focus to the button. This is for when nothing has it.
  dialog.addEventListener('close', () => {
    if (!document.activeElement || document.activeElement === document.body) button.focus({preventScroll: true});
  });
  return dialog;
}

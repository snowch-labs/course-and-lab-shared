// SPDX-License-Identifier: MIT
// A line-oriented terminal. The host owns execution and serialises guest requests.
export function attachTerminal({panel, input, output, complete, interrupt}) {
  const history = [];
  let cursor = 0, draft = '', running = false, generation = 0;
  const heading = panel.querySelector('h2');
  const keys = document.createElement('div');
  keys.className = 'terminal-keys';
  keys.setAttribute('role', 'group');
  keys.setAttribute('aria-label', 'Command tools');
  const punctuation = document.createElement('div');
  punctuation.className = 'terminal-keys';
  punctuation.setAttribute('role', 'group');
  punctuation.setAttribute('aria-label', 'Shell symbols');
  const feedback = document.createElement('div');
  feedback.className = 'terminal-message';
  feedback.setAttribute('role', 'status');
  input.form.before(feedback, keys, punctuation);
  function button(parent, label, action) {
    const b = document.createElement('button');
    b.type = 'button';
    b.textContent = label;
    b.onclick = action;
    if (parent !== heading) b.onpointerdown = event => event.preventDefault();
    parent.append(b);
    return b;
  }

  const copy = button(heading, 'Copy', async () => {
    try {
      await navigator.clipboard.writeText(output.textContent);
      feedback.textContent = 'Output copied.';
    } catch {
      const range = document.createRange();
      range.selectNodeContents(output);
      const selection = getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
      feedback.textContent = 'Output selected. Use your device’s Copy command.';
    }
  });
  const clear = button(heading, 'Clear', () => {
    output.textContent = '';
    feedback.textContent = '';
  });
  let compact = false, alternate = false;
  const more = button(heading, 'More', () => {
    alternate = !alternate;
    renderKeys();
  });
  more.onpointerdown = event => event.preventDefault();
  const dialog = document.createElement('dialog');
  dialog.className = 'terminal-screen';
  dialog.setAttribute('aria-label', 'Terminal');
  document.body.append(dialog);
  const home = document.createComment('terminal');
  panel.before(home);
  function shrink() {
    home.after(panel);
    output.scrollTop = output.scrollHeight;
    dialog.close();
    expand.textContent = 'Expand';
    expand.focus();
  }
  const expand = button(heading, 'Expand', () => {
    if (dialog.open) return shrink();
    dialog.append(panel);
    expand.textContent = 'Exit';
    dialog.showModal();
    fit();
    output.scrollTop = output.scrollHeight;
    if (!input.disabled) input.focus();
  });
  dialog.oncancel = event => { event.preventDefault(); shrink(); };

  function fit() {
    const view = window.visualViewport;
    const short = (view?.height ?? innerHeight) <= 540;
    if (short !== compact) {
      compact = short;
      alternate = false;
      renderKeys();
    }
    if (dialog.open && view) {
      dialog.style.height = view.height + 'px';
      dialog.style.top = view.offsetTop + 'px';
    }
    if (document.activeElement === input) {
      input.scrollIntoView({block:'nearest'});
      if (!dialog.open && view) {
        const overlap = input.getBoundingClientRect().bottom - view.offsetTop - view.height;
        if (overlap > 0) window.scrollBy(0, overlap + 12);
      }
    }
  }
  input.addEventListener('focus', fit);
  (window.visualViewport || window).addEventListener('resize', fit);
  window.visualViewport?.addEventListener('scroll', () => {
    if (dialog.open) dialog.style.top = window.visualViewport.offsetTop + 'px';
  });

  const previous = button(keys, '↑', () => recall(-1));
  const next = button(keys, '↓', () => recall(1));
  previous.setAttribute('aria-label', 'Previous command');
  next.setAttribute('aria-label', 'Next command');
  const tab = button(keys, 'Tab', suggest);
  tab.setAttribute('aria-label', 'Tab — complete a command or filename');
  const stop = button(keys, 'Ctrl+C', () => {
    if (!running) return;
    interrupt();
    feedback.textContent = 'Interrupt requested. Some programs ignore Ctrl+C.';
  });
  const symbols = [...'/-|~>'].map(symbol => button(punctuation, symbol, () => {
    if (input.maxLength < 0 || input.value.length - (input.selectionEnd - input.selectionStart) < input.maxLength) {
      input.setRangeText(symbol, input.selectionStart, input.selectionEnd, 'end');
      input.dispatchEvent(new Event('input', {bubbles:true}));
    }
    input.focus();
  }));

  const names = ['Slash', 'Hyphen', 'Pipe', 'Tilde', 'Greater than'];
  symbols.forEach((b, i) => b.setAttribute('aria-label', names[i] + ' (' + b.textContent + ')'));
  const [slash, dash, pipe, tilde, redirect] = symbols;
  function renderKeys() {
    copy.hidden = alternate;
    clear.hidden = compact && !alternate;
    more.hidden = !compact;
    more.textContent = alternate ? 'Back' : 'More';
    more.setAttribute('aria-expanded', String(alternate));
    punctuation.hidden = compact;
    keys.classList.toggle('terminal-compact', compact);
    if (!compact) {
      keys.replaceChildren(previous, next, tab, stop);
      punctuation.replaceChildren(...symbols);
    } else if (alternate) {
      keys.replaceChildren(dash, pipe, tilde, redirect, stop);
    } else {
      keys.replaceChildren(previous, next, tab, slash, stop);
    }
  }
  renderKeys();
  fit();

  function update() {
    previous.disabled = input.disabled || !cursor;
    next.disabled = input.disabled || cursor === history.length;
    tab.disabled = input.disabled;
    stop.disabled = !running;
    for (const key of symbols) key.disabled = input.disabled;
  }
  function recall(direction) {
    if (direction < 0 ? previous.disabled : next.disabled) return;
    if (cursor === history.length) draft = input.value;
    cursor += direction;
    input.value = history[cursor] ?? draft;
    input.focus();
    input.setSelectionRange(input.value.length, input.value.length);
    feedback.textContent = '';
    update();
  }
  async function suggest() {
    if (tab.disabled) return;
    const before = input.value.slice(0, input.selectionStart);
    const after = input.value.slice(input.selectionEnd);
    const token = before.match(/(?:^|\s)([a-zA-Z0-9_./+-]*)$/)?.[1];
    if (token === undefined || (after && !/^\s/.test(after))) {
      feedback.textContent = 'Place the cursor after a simple command or path.';
      return;
    }
    const ticket = generation;
    const start = before.length - token.length;
    const original = input.value;
    feedback.textContent = 'Looking up matches…';
    const matches = await complete(token, !before.trimStart().includes(' ') && !token.includes('/'));
    if (ticket !== generation || input.value !== original) return;
    let prefix = matches[0] || '';
    for (const match of matches) while (!match.startsWith(prefix)) prefix = prefix.slice(0, -1);
    function insert(word) {
      const value = before.slice(0, start) + word + after;
      if (input.maxLength >= 0 && value.length > input.maxLength) {
        feedback.textContent = 'That match exceeds the command length limit.';
        return;
      }
      input.value = value;
      input.setSelectionRange(start + word.length, start + word.length);
      feedback.textContent = '';
      input.focus();
    }
    if (prefix.length > token.length) insert(prefix);
    if (matches.length > 1) {
      feedback.textContent = matches.length > 6 ? 'First six matches. Type more to narrow the list. ' : 'Choose a match. ';
      for (const word of matches.slice(0, 6)) button(feedback, word, () => insert(word));
    } else {
      feedback.textContent = matches[0] || 'No simple matches. Try a shorter prefix.';
    }
    input.focus();
  }
  input.oninput = () => { feedback.textContent = ''; };
  input.onkeydown = event => {
    if (event.isComposing) return;
    if (event.key === 'ArrowUp' || event.key === 'ArrowDown') {
      event.preventDefault();
      recall(event.key === 'ArrowUp' ? -1 : 1);
    } else if (event.altKey && event.key === '/') {
      event.preventDefault();
      suggest();
    }
  };
  document.addEventListener('keydown', event => {
    if (running && event.ctrlKey && event.key === 'c' && !getSelection().toString() &&
        !document.activeElement.matches('input, textarea')) {
      event.preventDefault();
      stop.click();
    }
  });
  update();
  return {
    remember(command) {
      history.push(command);
      cursor = history.length;
      input.value = draft = '';
      feedback.textContent = '';
    },
    update(canInterrupt = false) {
      if (running && !canInterrupt) feedback.textContent = '';
      running = canInterrupt;
      update();
    },
    reset() {
      generation++;
      history.length = cursor = 0;
      input.value = draft = feedback.textContent = '';
      running = false;
      alternate = false;
      renderKeys();
      if (dialog.open) shrink();
      update();
    }
  };
}

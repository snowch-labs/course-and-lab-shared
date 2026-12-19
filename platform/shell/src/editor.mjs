// SPDX-License-Identifier: MIT
// A plain textarea remains the source of truth for editing and compilation.
const indent = '    ';
const pairs = {'(': ')', '[': ']', '{': '}'};

function matchingBracket(text, position) {
  const stack = [];
  // Ignore quoted literals and comments when scanning C source.
  const tokens = /\/\/[^\n]*|\/\*[\s\S]*?(?:\*\/|$)|"(?:\\[\s\S]|[^"\\\n])*"?|'(?:\\[\s\S]|[^'\\\n])*'?|[(){}\[\]]/g;
  for (const {0: token, index} of text.matchAll(tokens)) {
    if (pairs[token]) stack.push(index);
    else if (')]}'.includes(token)) {
      const open = stack.pop();
      if (pairs[text[open]] !== token) continue;
      if (position === open) return index;
      if (position === index) return open;
    }
  }
  return -1;
}

export function attachEditor(field) {
  const make = (tag, name) => {
    const element = document.createElement(tag);
    element.className = name;
    return element;
  };
  const editor = make('div', 'code-editor');
  const tools = make('div', 'edit-tools');
  const extra = make('div', 'edit-tools edit-extra');
  const area = make('div', 'edit-area');
  const gutter = make('div', 'edit-lines');
  const message = make('div', 'edit-message');
  const dialog = make('dialog', 'edit-screen');
  dialog.setAttribute('aria-label', 'Expanded code editor');
  document.body.append(dialog);
  message.setAttribute('role', 'status');
  gutter.setAttribute('aria-hidden', 'true');
  extra.hidden = true;
  const home = document.createComment('code editor');
  field.before(home, editor);
  editor.append(area, tools, extra, message);
  area.append(gutter, field);
  field.wrap = 'off';

  function key(row, text, action, label = text) {
    const button = make('button', 'edit-key');
    button.type = 'button';
    button.textContent = text;
    button.title = label;
    if (label !== text) button.setAttribute('aria-label', label);
    button.onpointerdown = event => event.preventDefault();
    button.onclick = action;
    row.append(button);
    return button;
  }

  const undo = [], redo = [];
  const snapshot = () => ({value:field.value, start:field.selectionStart, end:field.selectionEnd});
  let previous = snapshot(), applying = false;
  function refresh() {
    const count = field.value.split('\n').length;
    gutter.textContent = Array.from({length: count}, (_, i) => i + 1).join('\n');
    gutter.style.width = (String(count).length + 2) + 'ch';
    gutter.scrollTop = field.scrollTop;
    back.disabled = !undo.length;
    forward.disabled = !redo.length;
  }
  field.addEventListener('scroll', () => { gutter.scrollTop = field.scrollTop; });
  function remember(state) {
    undo.push(state);
    if (undo.length > 150) undo.shift();
    redo.length = 0;
  }
  const context = document.createElement('canvas').getContext('2d');
  function select(start, end = start) {
    field.focus({preventScroll:true});
    field.setSelectionRange(start, end);
    const style = getComputedStyle(field);
    const height = parseFloat(style.lineHeight);
    const top = (field.value.slice(0, start).split('\n').length - 1) * height;
    if (top < field.scrollTop || top + height + 2 * parseFloat(style.paddingTop) > field.scrollTop + field.clientHeight)
      field.scrollTop = Math.max(0, top - height);
    // Keep button-driven edits visible as the cursor moves along an unwrapped line.
    const line = field.value.slice(0, start).split('\n').pop().replaceAll('\t', indent);
    context.font = style.fontSize + ' ' + style.fontFamily;
    const x = context.measureText(line).width;
    if (x < field.scrollLeft || x > field.scrollLeft + field.clientWidth - 24)
      field.scrollLeft = Math.max(0, x - field.clientWidth / 2);
    field.scrollIntoView({block:'nearest'});
  }
  function apply(state) {
    field.value = state.value;
    select(state.start, state.end);
    applying = true;
    try { field.dispatchEvent(new Event('input', {bubbles:true})); }
    finally { applying = false; }
  }
  function travel(from, to) {
    if (!from.length) return;
    to.push(snapshot());
    apply(from.pop());
  }
  function replace(text, start = field.selectionStart, end = field.selectionEnd,
                   left = start + text.length, right = left) {
    const value = field.value.slice(0, start) + text + field.value.slice(end);
    if (field.maxLength >= 0 && value.length > field.maxLength) {
      message.textContent = 'This edit exceeds the character limit.';
      return;
    }
    if (value !== field.value) remember(snapshot());
    apply({value, start:left, end:right});
  }
  function shift(outdent) {
    const {value, start, end} = snapshot();
    if (start === end && !outdent) return replace(indent);
    const first = value.slice(0, start).lastIndexOf('\n') + 1;
    const through = end > start && value[end - 1] === '\n' ? end - 1 : end;
    const newline = value.indexOf('\n', through);
    const last = newline === -1 ? value.length : newline;
    let offset = first, left = start, right = end;
    const text = value.slice(first, last).split('\n').map(line => {
      const removed = line.match(/^(?:\t| {0,4})/)[0].length;
      const adjust = pos => outdent ? -Math.min(removed, pos - offset) : indent.length;
      if (start >= offset) left += adjust(start);
      if (end >= offset) right += adjust(end);
      offset += line.length + 1;
      return outdent ? line.slice(removed) : indent + line;
    }).join('\n');
    replace(text, first, last, left, right);
  }
  function newline() {
    const {value, start, end} = snapshot();
    const line = value.slice(0, start).split('\n').pop();
    const padding = line.match(/^[ \t]*/)[0];
    const block = line.trimEnd().endsWith('{');
    const next = '\n' + padding + (block ? indent : '');
    const closing = block && value[end] === '}' ? '\n' + padding : '';
    replace(next + closing, start, end, start + next.length);
  }
  function insert(ch) {
    const {value, start, end} = snapshot();
    if (auto.checked && pairs[ch]) {
      replace(ch + value.slice(start, end) + pairs[ch], start, end, start + 1, end + 1);
    } else if (auto.checked && ')]}'.includes(ch) && start === end && value[end] === ch) {
      select(end + 1);
    } else replace(ch);
  }
  function move(direction) {
    const {value, start, end} = snapshot();
    if (start !== end) return select(direction < 0 ? start : end);
    const width = direction < 0 ? value.slice(0, start).match(/.$/us)?.[0].length :
      value.slice(end).match(/^./us)?.[0].length;
    select(start + direction * (width || 0));
  }
  function match() {
    const {value, start} = snapshot();
    const index = matchingBracket(value, /[(){}\[\]]/.test(value[start] || '') ? start : start - 1);
    if (index < 0) message.textContent = 'Place the cursor beside a paired bracket.';
    else {
      select(index, index + 1);
      message.textContent = 'Matching bracket on line ' + value.slice(0, index).split('\n').length + '.';
    }
  }

  const tab = key(tools, 'Tab', () => shift(false), 'Tab — indent code');
  const movement = [
    key(tools, '⇤', () => shift(true), 'Outdent code'),
    key(tools, '←', () => move(-1), 'Move left'),
    key(tools, '→', () => move(1), 'Move right')
  ];
  const back = key(tools, 'Undo', () => travel(undo, redo));
  const forward = key(tools, 'Redo', () => travel(redo, undo));
  const symbols = (row, chars, names) => [...chars].map((ch, i) =>
    key(row, ch, () => insert(ch), names[i] + ' (' + ch + ')'));
  const primary = symbols(tools, '{}();', ['Left brace','Right brace','Left parenthesis','Right parenthesis','Semicolon']);
  let compact = false, page = 0;
  const more = key(tools, 'More', () => {
    page = page ? 0 : 1;
    renderKeys();
    if (!compact) (page ? extra : more).scrollIntoView({block:'nearest'});
  });
  const secondary = symbols(extra, "[]#<>\"'\\_", ['Left bracket','Right bracket','Hash',
    'Less than','Greater than','Double quote','Single quote','Backslash','Underscore']);
  const jump = key(extra, 'Match', match, 'Find matching bracket');
  const label = document.createElement('label');
  const auto = document.createElement('input');
  auto.type = 'checkbox';
  label.append(auto, ' Auto-close brackets');
  extra.append(label);
  const actions = make('div', 'edit-actions');
  editor.prepend(actions);
  const copy = key(actions, 'Copy code', async () => {
    try {
      await navigator.clipboard.writeText(field.value);
      message.textContent = 'Code copied.';
    } catch {
      field.focus();
      field.select();
      message.textContent = 'Code selected. Use your device’s Copy command.';
    }
  });
  const next = key(actions, 'Next', () => {
    page = page % 3 + 1;
    renderKeys();
  }, 'Next set of keys');
  function renderKeys() {
    const focused = document.activeElement;
    const restoreFocus = editor.contains(focused) && focused !== field;
    more.textContent = page ? (compact ? 'Back' : 'Less') : 'More';
    more.title = more.textContent;
    more.setAttribute('aria-expanded', String(!!page));
    extra.hidden = !page;
    tools.hidden = compact && !!page;
    if (!compact) {
      actions.replaceChildren(copy, expand);
      tools.replaceChildren(tab, ...movement, back, forward, ...primary, more);
      extra.replaceChildren(...secondary, jump, label);
    } else if (!page) {
      actions.replaceChildren(back, forward, more, expand);
      tools.replaceChildren(tab, ...primary);
    } else {
      next.textContent = 'Next ' + page + '/3';
      next.setAttribute('aria-label', 'Next set of keys, currently ' + page + ' of 3');
      actions.replaceChildren(copy, next, more, expand);
      if (page === 1) extra.replaceChildren(...secondary.slice(0, 6));
      if (page === 2) extra.replaceChildren(...secondary.slice(6), ...movement);
      if (page === 3) extra.replaceChildren(jump, label);
    }
    if (restoreFocus && document.activeElement !== focused)
      (focused.isConnected && focused.offsetWidth ? focused : more).focus({preventScroll:true});
  }
  function fit() {
    const view = window.visualViewport;
    const short = (view?.height ?? innerHeight) <= 540;
    if (compact !== short) {
      compact = short;
      editor.classList.toggle('edit-compact', compact);
      page = 0;
      renderKeys();
    }
    if (!dialog.open || !view) return;
    dialog.style.height = view.height + 'px';
    dialog.style.top = view.offsetTop + 'px';
  }
  (window.visualViewport || window).addEventListener('resize', fit);
  window.visualViewport?.addEventListener('scroll', () => { if (dialog.open) fit(); });
  function close() {
    home.after(editor);
    dialog.close();
    expand.textContent = 'Expand editor';
    field.focus();
    refresh();
  }
  const expand = key(actions, 'Expand editor', () => {
    if (dialog.open) return close();
    dialog.append(editor);
    expand.textContent = 'Exit editor';
    dialog.showModal();
    fit();
    field.focus();
    refresh();
  });
  renderKeys();
  fit();
  dialog.oncancel = event => { event.preventDefault(); close(); };

  field.addEventListener('keydown', event => {
    if (event.isComposing) return;
    const shortcut = event.ctrlKey || event.metaKey;
    const letter = event.key.toLowerCase();
    if (event.key === 'Escape') (tools.hidden ? extra : tools).querySelector('button').focus();
    else if (event.key === 'Tab' && !shortcut) shift(event.shiftKey);
    else if (shortcut && letter === 'z' && !event.shiftKey) travel(undo, redo);
    else if (shortcut && (letter === 'y' || letter === 'z')) travel(redo, undo);
    else return;
    event.preventDefault();
  });
  field.addEventListener('beforeinput', event => {
    previous = snapshot();
    if (!event.cancelable || event.isComposing) return;
    if (event.inputType === 'insertLineBreak') newline();
    else if (event.inputType === 'insertText' && auto.checked && /^[(){}\[\]]$/.test(event.data)) insert(event.data);
    else if (event.inputType === 'historyUndo') travel(undo, redo);
    else if (event.inputType === 'historyRedo') travel(redo, undo);
    else return;
    event.preventDefault();
  });
  field.addEventListener('input', () => {
    if (!applying && previous.value !== field.value) remember(previous);
    previous = snapshot();
    message.textContent = '';
    refresh();
  });
  refresh();
  return {setText: text => replace(text, 0, field.value.length, 0)};
}

// Check that a course keeps the shared style.
//
//   node scripts/course-style.mjs --own course.css SITE
//
// SITE is the course's built site. --own is the path in SITE of the course's
// own style sheet. The check fails when
//   1. the own sheet styles a part of src/course-parts.css or a plain element
//   2. the own sheet holds a colour, other than the accent and its text colour
//   3. a page has a <style> block, a style attribute that sets a look, a style
//      sheet from elsewhere, or a class that no style sheet knows
//   4. the accent has less than 4.5:1 contrast on the page, on a card or under
//      its text, light or dark
//   5. the site's copy of course-parts.css differs from the one here
// It cannot see whether a page looks right. The pictures in a review do that.
// The pages of a manual set (fragments that a folder's index.json lists inside
// that folder, ending with a #licence-notice element) keep every rule except the
// one on unknown classes: their classes are mandoc's, not the course's.
import {readFileSync, readdirSync} from 'node:fs';
import {join, posix, relative, sep} from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';

const NAMED = new Set(`aliceblue antiquewhite aqua aquamarine azure beige bisque black blanchedalmond blue blueviolet brown
burlywood cadetblue chartreuse chocolate coral cornflowerblue cornsilk crimson cyan darkblue darkcyan darkgoldenrod darkgray
darkgreen darkgrey darkkhaki darkmagenta darkolivegreen darkorange darkorchid darkred darksalmon darkseagreen darkslateblue
darkslategray darkslategrey darkturquoise darkviolet deeppink deepskyblue dimgray dimgrey dodgerblue firebrick floralwhite
forestgreen fuchsia gainsboro ghostwhite gold goldenrod gray green greenyellow grey honeydew hotpink indianred indigo ivory
khaki lavender lavenderblush lawngreen lemonchiffon lightblue lightcoral lightcyan lightgoldenrodyellow lightgray lightgreen
lightgrey lightpink lightsalmon lightseagreen lightskyblue lightslategray lightslategrey lightsteelblue lightyellow lime
limegreen linen magenta maroon mediumaquamarine mediumblue mediumorchid mediumpurple mediumseagreen mediumslateblue
mediumspringgreen mediumturquoise mediumvioletred midnightblue mintcream mistyrose moccasin navajowhite navy oldlace olive
olivedrab orange orangered orchid palegoldenrod palegreen paleturquoise palevioletred papayawhip peachpuff peru pink plum
powderblue purple rebeccapurple red rosybrown royalblue saddlebrown salmon sandybrown seagreen seashell sienna silver skyblue
slateblue slategray slategrey snow springgreen steelblue tan teal thistle tomato turquoise violet wheat white whitesmoke
yellow yellowgreen`.split(/\s+/));
const ACCENT = new Set(['--accent', '--on-accent']);
const ROOT = /^(?:html|:root)(?::not\(\[data-theme\]\)|\[data-theme=["']?(?:dark|light)["']?\])?$/;

// Splits at a separator that stands outside brackets and quotation marks.
function split(text, separator) {
  const parts = [''];
  let depth = 0, quote = '';
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (c === '\\') { parts[parts.length - 1] += c + (text[++i] ?? ''); continue; }
    if (quote) { if (c === quote) quote = ''; } else if (c === '"' || c === "'") quote = c;
    else if ('([{'.includes(c)) depth++; else if (')]}'.includes(c)) depth--;
    else if (!depth && separator.test(c)) { parts.push(''); continue; }
    parts[parts.length - 1] += c;
  }
  return parts.map(part => part.trim()).filter(Boolean);
}

// The rules of a sheet: {selectors, declarations: [[name, value]], dark}. A rule
// may stand in @media, @supports, @container or @layer. Nested rules are refused.
export function rules(css) {
  const text = css.replace(/\/\*[^]*?\*\//g, ' '), found = [], problems = [];
  (function read(body, dark) {
    let at = 0;
    while (at < body.length) {
      let i = at, quote = '', depth = 0;
      for (; i < body.length; i++) {
        const c = body[i];
        if (c === '\\') i++; else if (quote) { if (c === quote) quote = ''; } else if (c === '"' || c === "'") quote = c;
        else if (c === '(') depth++; else if (c === ')') depth--;
        else if (!depth && (c === '{' || c === ';')) break;
      }
      const head = body.slice(at, i).trim();
      if (i >= body.length) { if (head) problems.push(`cannot read "${head.slice(0, 60)}"`); return; }
      if (body[i] === ';') {
        if (head) problems.push(/^@import/i.test(head) ? '@import brings in a sheet that this check does not read' : `cannot read "${head.slice(0, 60)}"`);
        at = i + 1; continue;
      }
      let end = i + 1, open = 1; quote = '';
      for (; end < body.length && open; end++) {
        const c = body[end];
        if (c === '\\') end++; else if (quote) { if (c === quote) quote = ''; } else if (c === '"' || c === "'") quote = c;
        else if (c === '{') open++; else if (c === '}') open--;
      }
      if (open) { problems.push(`has no closing bracket after "${head.slice(0, 60)}"`); return; }
      const inner = body.slice(i + 1, end - 1);
      at = end;
      if (/^@(?:media|supports|container|layer)\b/i.test(head)) read(inner, dark || /prefers-color-scheme\s*:\s*dark/.test(head));
      else if (/^@(?:-\w+-)?keyframes\b/i.test(head)) {
        read(inner, dark);
        for (const rule of found) if (rule.selectors.every(s => /^(?:from|to|[\d.]+%)$/.test(s))) rule.frame = true;
      } else if (head.startsWith('@')) problems.push(`does not allow "${head.split(/\s/)[0]}"`);
      else if (/\{/.test(inner.replace(/"[^"]*"|'[^']*'/g, ''))) problems.push(`has rules inside "${head}". Write them one after the other`);
      else found.push({selectors: split(head, /,/), dark, declarations: split(inner, /;/).map(line => {
        const colon = line.indexOf(':');
        return [line.slice(0, colon).trim(), line.slice(colon + 1).trim()];
      })});
    }
  })(text, false);
  return {rules: found, problems};
}

const classes = text => [...text.replace(/"[^"]*"|'[^']*'/g, '').matchAll(/\.(-?[A-Za-z_][\w-]*)/g)].map(match => match[1]);
export const classesOf = css => new Set(rules(css).rules.flatMap(rule => rule.selectors).flatMap(classes));
export const tokensOf = css => new Set(rules(css).rules.flatMap(rule => rule.declarations).map(([name]) => name).filter(name => name.startsWith('--')));

// Conditions say when a rule holds, and not what it styles.
const withoutConditions = compound => {
  let text = compound, before;
  do { before = text; text = text.replace(/:(?:not|has)\((?:[^()]|\([^()]*\))*\)/g, ''); } while (text !== before);
  return text;
};

// Why an own sheet may not have this selector, or null. The last part of a
// selector is what it styles. State names such as is-done belong to nobody.
export function refuse(selector, shared) {
  const parts = split(selector, /[\s>+~]/), last = withoutConditions(parts.at(-1));
  const names = classes(last), taken = names.filter(name => shared.has(name) && !name.startsWith('is-'));
  const own = text => classes(withoutConditions(text)).some(name => !shared.has(name) && !name.startsWith('is-'));
  if (taken.length) return `styles the shared part .${taken[0]}`;
  if (own(last)) return null;
  // An element or a state inside a part of the course's own.
  const inside = parts.slice(0, -1), nearest = inside.findLast(part => classes(withoutConditions(part)).some(name => !name.startsWith('is-')));
  if (nearest && own(nearest)) return null;
  return names.length ? `styles the state .${names[0]} of shared parts` : 'styles a plain element, an id or an attribute. Name a class of the course\u2019s own';
}

// The first colour written as a value, or null.
export function colourIn(value) {
  const text = value.replace(/"[^"]*"|'[^']*'|url\([^)]*\)/g, ' ').replace(/var\(\s*--[\w-]+/g, 'var(').toLowerCase();
  const found = /#[0-9a-f]{3,8}\b|\b(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch|color|light-dark)\(/.exec(text);
  if (found) return found[0];
  return (text.match(/(?<![\w-])[a-z]+(?![\w-]|\()/g) ?? []).find(word => NAMED.has(word)) ?? null;
}

const luminance = hex => {
  const full = hex.length === 4 ? '#' + [...hex.slice(1)].map(c => c + c).join('') : hex;
  const [r, g, b] = [1, 3, 5].map(i => parseInt(full.slice(i, i + 2), 16) / 255).map(v => v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4);
  return .2126 * r + .7152 * g + .0722 * b;
};
export const contrast = (a, b) => { const [high, low] = [luminance(a), luminance(b)].sort((x, y) => y - x); return (high + .05) / (low + .05); };

// The tokens on :root: light, dark by the device, and dark by the learner's choice.
function themes(sheets) {
  const light = {}, device = {}, chosen = {};
  for (const css of sheets) for (const rule of rules(css).rules) for (const selector of rule.selectors) {
    if (!ROOT.test(selector)) continue;
    const to = rule.dark ? [device] : /data-theme=["']?dark/.test(selector) ? [chosen] : [light];
    for (const [name, value] of rule.declarations) if (name.startsWith('--')) for (const theme of to) theme[name] = value;
  }
  return {'light': light, 'dark, as the device': {...light, ...device}, 'dark, as chosen in Settings': {...light, ...chosen}};
}

export function checkOwn(own, shared) {
  const names = classesOf(shared), tokens = tokensOf(shared), {rules: found, problems} = rules(own), errors = [...problems];
  for (const rule of found) {
    const where = rule.selectors.join(', '), root = rule.selectors.every(selector => ROOT.test(selector));
    if (!root && !rule.frame) for (const selector of rule.selectors) {
      const why = refuse(selector, names);
      if (why) errors.push(`"${selector}" ${why}`);
    }
    for (const [name, value] of rule.declarations) {
      if (root && ACCENT.has(name)) { if (!/^#(?:[0-9a-f]{3}|[0-9a-f]{6})$/i.test(value)) errors.push(`${name}: write ${value} as #rrggbb, so that its contrast can be checked`); continue; }
      if (root && !name.startsWith('--')) errors.push(`"${where}" sets ${name}. On the whole page a course sets only its accent and names of its own`);
      if (tokens.has(name)) errors.push(`"${where}" sets the shared ${name}`);
      const colour = colourIn(value);
      if (colour) errors.push(`"${where}" has the colour ${colour}. Use a shared name such as var(--accent)`);
    }
  }
  for (const [theme, token] of Object.entries(themes([shared, own])))
    for (const [text, ground] of [['--accent', '--page'], ['--accent', '--paper'], ['--on-accent', '--accent']]) {
      if (![text, ground].every(name => /^#(?:[0-9a-f]{3}|[0-9a-f]{6})$/i.test(token[name] ?? ''))) continue;
      const ratio = contrast(token[text], token[ground]);
      if (ratio < 4.5) errors.push(`${text} on ${ground} has a contrast of ${(Math.floor(ratio * 100) / 100).toFixed(2)}:1 (${theme}). It needs 4.5:1`);
    }
  return errors;
}

// `known` has every class that a style sheet of the site names.
export function checkPage(html, known, sheets, page = 'index.html') {
  const errors = [], text = html.replace(/<!--[^]*?-->/g, '').replace(/(<script\b[^>]*>)[^]*?<\/script>/gi, '$1').replace(/(<textarea\b[^>]*>)[^]*?<\/textarea>/gi, '$1');
  if (/<style\b/i.test(text)) errors.push('has a <style> block');
  const unknown = new Set();
  for (const [tag, name] of text.matchAll(/<([a-z][\w-]*)\b(?:"[^"]*"|'[^']*'|[^'">])*>/gi)) {
    const attribute = key => { const m = new RegExp(`\\s${key}\\s*=\\s*(?:"([^"]*)"|'([^']*)'|([^\\s>]+))`, 'i').exec(tag); return m && (m[1] ?? m[2] ?? m[3]); };
    const style = attribute('style');
    if (style && split(style, /;/).some(line => !line.startsWith('--'))) errors.push(`<${name} style="${style}"> sets a look`);
    for (const word of (attribute('class') ?? '').split(/\s+/).filter(Boolean)) if (!known.has(word)) unknown.add(word);
    if (/^link$/i.test(name) && /\bstylesheet\b/i.test(attribute('rel') ?? '')) {
      const href = (attribute('href') ?? '').replace(/[?#].*/, '');
      const path = /^(?:[a-z]+:|\/)/i.test(href) ? href : posix.normalize(posix.join(posix.dirname(page), href));
      if (!sheets.has(path)) errors.push(`loads ${href}, which is not a style sheet of this site`);
    }
  }
  for (const word of unknown) errors.push(`has the class "${word}", which no style sheet knows`);
  return errors;
}

// The fragments of the site's manual sets. A file counts only if a folder's
// index.json lists it with a path inside that folder (the reader's own rule, so
// no ".."), it is a fragment, not a whole document, and it ends with an element
// whose id is licence-notice. Comments do not count.
const SET_FILE = /^(?:[\w+-][\w.+-]*\/)*[\w+-][\w.+-]*$/;
export function isManualFragment(html) {
  const text = html.replace(/<!--[^]*?-->/g, '');
  if (/<!doctype\b|<(?:html|head|body)\b/i.test(text)) return false;
  const tags = [...text.matchAll(/<([a-z][\w-]*)\b((?:"[^"]*"|'[^']*'|[^'">])*)>/gi)];
  const at = tags.findIndex(([, , attributes]) => /(?:^|\s)id\s*=\s*(?:"licence-notice"|'licence-notice'|licence-notice(?=[\s/>]|$))/i.test(attributes));
  if (at < 0) return false;
  const name = tags[at][1].toLowerCase(), close = text.toLowerCase().lastIndexOf(`</${name}>`);
  if (close < tags[at].index) return false;
  // After the notice, only closing tags (of what holds it) and white space.
  return /^(?:\s*<\/[a-z][\w-]*\s*>)*\s*$/i.test(text.slice(close + name.length + 3));
}
export function manualPages(files, read) {
  const found = new Set();
  for (const index of files.filter(path => posix.basename(path) === 'index.json')) {
    let data;
    try { data = JSON.parse(read(index)); } catch { continue; }
    if (!Array.isArray(data?.pages)) continue;
    const folder = posix.dirname(index);
    for (const page of data.pages) {
      if (typeof page?.file !== 'string' || !SET_FILE.test(page.file) || !page.file.endsWith('.html')) continue;
      const path = folder === '.' ? page.file : `${folder}/${page.file}`;
      if (files.includes(path) && isManualFragment(read(path))) found.add(path);
    }
  }
  return found;
}

export function checkSite(site, own) {
  const files = readdirSync(site, {recursive: true, withFileTypes: true}).filter(entry => entry.isFile())
    .map(entry => relative(site, join(entry.parentPath, entry.name)).split(sep).join('/')).sort();
  const read = path => readFileSync(join(site, path), 'utf8');
  const source = fileURLToPath(new URL('../src/', import.meta.url)), shared = readFileSync(source + 'course-parts.css', 'utf8');
  const errors = [], copies = files.filter(path => posix.basename(path) === 'course-parts.css');
  if (!files.includes(own)) return [`${own} is not in the site`];
  if (!copies.length) errors.push('course-parts.css is not in the site');
  for (const path of copies) if (read(path) !== shared) errors.push(`${path} is not the shared file. Copy it again, and put changes in shared`);
  errors.push(...checkOwn(read(own), shared).map(error => `${own}: ${error}`));
  // The shell's other sheets have to be the shared files too, or a course could hide a style in one.
  const theirs = readdirSync(source).filter(name => name.endsWith('.css'));
  const sheets = new Set(files.filter(path => path.endsWith('.css')));
  for (const path of sheets) {
    const name = posix.basename(path);
    if (path === own || name === 'course-parts.css') continue;
    if (!theirs.includes(name)) errors.push(`${path} is a second style sheet. Put the course's own parts in ${own}`);
    else if (read(path) !== readFileSync(source + name, 'utf8')) errors.push(`${path} is not the shared file`);
  }
  const known = new Set([...sheets].flatMap(path => [...classesOf(read(path))]));
  // A manual set's pages keep every rule but one: their classes are mandoc's or the
  // documentation tool's, which no style sheet of the course names.
  const manual = manualPages(files, read), foreign = /^has the class ".*", which no style sheet knows$/;
  for (const page of files.filter(path => path.endsWith('.html')))
    errors.push(...checkPage(read(page), known, sheets, page).filter(error => !(manual.has(page) && foreign.test(error))).map(error => `${page}: ${error}`));
  return errors;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const args = process.argv.slice(2), at = args.indexOf('--own'), [own] = at < 0 ? [] : args.splice(at, 2).slice(1);
  if (args.length !== 1 || !own) { console.error('usage: node scripts/course-style.mjs --own course.css SITE'); process.exit(2); }
  const errors = checkSite(args[0], own);
  for (const error of errors) console.error('error: ' + error);
  console.log(errors.length ? `${errors.length} ${errors.length === 1 ? 'place leaves' : 'places leave'} the shared style` : 'The site keeps the shared style');
  process.exitCode = errors.length ? 1 : 0;
}

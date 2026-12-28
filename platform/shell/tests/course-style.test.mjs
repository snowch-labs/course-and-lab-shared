// The shared course style (src/course-parts.css), its demo pages and its check.
import test from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {createServer} from 'node:http';
import {cpSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync} from 'node:fs';
import {createRequire} from 'node:module';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {checkOwn, checkPage, checkSite, classesOf, colourIn, contrast} from '../scripts/course-style.mjs';

const root = fileURLToPath(new URL('..', import.meta.url)), demo = join(root, 'demo/course');
const shared = readFileSync(join(root, 'src/course-parts.css'), 'utf8');
const pages = readdirSync(demo).filter(name => name.endsWith('.html'));
const require = createRequire(import.meta.url);
let chromium;
try { ({chromium} = require('playwright')); } catch { /* Reported by the skip below. */ }
const skip = chromium ? false : 'the playwright package is not installed';

// The demo as a course would build it, with its files beside each other.
function built(t, change = () => {}) {
  const site = mkdtempSync(join(tmpdir(), 'course-style-'));
  t.after(() => rmSync(site, {recursive: true, force: true}));
  cpSync(demo, site, {recursive: true});
  mkdirSync(join(site, 'shell'));
  for (const name of ['course-parts.css', 'code-runner.css']) cpSync(join(root, 'src', name), join(site, 'shell', name));
  for (const name of pages) writeFileSync(join(site, name), readFileSync(join(site, name), 'utf8').replace('../../src/', 'shell/'));
  change({site, edit: (name, from, to) => {
    const text = readFileSync(join(site, name), 'utf8');
    assert.ok(text.includes(from), `${name} has ${from}`);
    writeFileSync(join(site, name), text.replace(from, to));
  }});
  return checkSite(site, 'course.css');
}

test('the demo keeps the shared style, and the command says so', t => {
  assert.deepEqual(built(t), []);
  const site = mkdtempSync(join(tmpdir(), 'course-style-'));
  t.after(() => rmSync(site, {recursive: true, force: true}));
  cpSync(demo, site, {recursive: true});
  const run = spawnSync(process.execPath, [join(root, 'scripts/course-style.mjs'), '--own', 'course.css', site], {encoding: 'utf8'});
  assert.equal(run.status, 1);
  assert.match(run.stderr, /course-parts\.css is not in the site/);
  assert.equal(spawnSync(process.execPath, [join(root, 'scripts/course-style.mjs'), site]).status, 2);
});

test('the demo shows every shared part', () => {
  const html = pages.map(name => readFileSync(join(demo, name), 'utf8')).join('\n');
  const shown = new Set([...html.matchAll(/class="([^"]*)"/g)].flatMap(match => match[1].split(/\s+/)));
  // The shell or a course's script makes these, or they show for a moment only.
  const elsewhere = ['header-actions', 'runtime-offer', 'is-wide', 'is-waiting', 'is-onward', 'is-fixing', 'is-problem', 'has-output',
    'step-need', 'step-notice', 'step-news', 'step-wait', 'step-paper', 'step-how', 'code-news', 'lesson-start'];
  const missing = [...classesOf(shared)].filter(name => !shown.has(name) && !elsewhere.includes(name));
  assert.deepEqual(missing, []);
});

test('an own sheet may style only the parts of its course', () => {
  const allowed = ['.registers{gap:0}', '.steps .registers dt{margin:0}', '.registers.is-done{opacity:1}', '.registers .is-changed::before{margin:0}',
    'html:not(.can-run) .needs-runtime{display:none}', '.rounds:has(.step) td{padding:0}', '@media(min-width:48rem){.play>*{min-width:0}}',
    '.lesson-code .caret{height:24px}', '.a:is(.b,.c){margin:0}', '.a::before{content:".step{"}', ':root{--cell:2rem}',
    '@keyframes blink{from{opacity:0}50%{opacity:1}}.a{animation:blink 1s}'];
  for (const css of allowed) assert.deepEqual(checkOwn(css, shared), [], css);
  const refused = {
    'h1{margin:0}': /plain element/, '.step{margin:0}': /shared part \.step/, '.registers .step{margin:0}': /shared part \.step/,
    '.registers.step{margin:0}': /shared part \.step/, '.registers,.output{margin:0}': /shared part \.output/, '.step dt{margin:0}': /plain element/,
    '.registers .step dt{margin:0}': /plain element/, '.is-done{margin:0}': /state/, '.step:not(.mine){margin:0}': /shared part/,
    'p:not(.mine){margin:0}': /plain element/, ':is(.mine,.step){margin:0}': /shared part/, '#main{margin:0}': /an id/, '[data-x]{margin:0}': /attribute/,
    '*{margin:0}': /plain element/, '@media print{.step{margin:0}}': /shared part/, '.a{.step{margin:0}}': /rules inside/,
    '@import "x.css";': /@import/, '@font-face{font-family:x}': /@font-face/, ':root{font-size:18px}': /sets font-size/,
    '.a{--line:var(--ink)}': /shared --line/, ':root{--soft:var(--line)}': /shared --soft/, '.a{margin:0': /no closing bracket/,
  };
  for (const [css, why] of Object.entries(refused)) assert.match(checkOwn(css, shared).join('\n'), why, css);
});

test('an own sheet has no colour except a readable accent', () => {
  for (const value of ['#fff', '1px solid #123456', 'RGB(0 0 0)', 'hsl(1 2% 3%)', 'oklch(1 0 0)', 'red', '1px solid Tomato', 'var(--x,#fff)', 'linear-gradient(white,var(--ink))', 'color-mix(in srgb,var(--ink),black)'])
    assert.ok(colourIn(value), value);
  for (const value of ['var(--red)', 'var(--accent)', 'transparent', 'currentColor', '"red"', 'url(red.svg#fff)', 'color-mix(in srgb,var(--ink) 20%,transparent)', 'inset 0 0 0 1px var(--line)', 'white-space', 'red-x'])
    assert.equal(colourIn(value), null, value);
  assert.match(checkOwn('.a{--mine:#fff}', shared).join(), /has the colour #fff/);
  assert.match(checkOwn('.a{--accent:#ad3b13}', shared).join('\n'), /shared --accent/);
  assert.match(checkOwn(':root{--accent:rebeccapurple}', shared).join('\n'), /write rebeccapurple as #rrggbb/);
  assert.ok(Math.abs(contrast('#000', '#ffffff') - 21) < .001);
  assert.match(checkOwn(':root{--accent:#d98c6f}', shared).join('\n'), /--accent on --page has a contrast of 2\.\d\d:1 \(light\)/);
  // Dark is checked for both ways to get it.
  const dark = checkOwn(':root[data-theme=dark]{--accent:#ad3b13}', shared).join('\n');
  assert.match(dark, /dark, as chosen in Settings/);
  assert.doesNotMatch(dark, /dark, as the device/);
});

test('the shared colours can be read, light and dark', () => {
  const roots = [...shared.matchAll(/:root[^{]*\{([^}]*)\}/g)].map(match => Object.fromEntries([...match[1].matchAll(/(--[\w-]+):(#[0-9a-f]{3,6})/g)].map(m => [m[1], m[2]])));
  const [light, device, chosen] = roots;
  assert.equal(roots.length, 3);
  assert.deepEqual(device, chosen, 'both ways to dark have the same colours');
  for (const theme of [light, {...light, ...device}]) {
    for (const [text, ground, least] of [['ink', 'page', 7], ['ink', 'paper', 7], ['muted', 'page', 4.5], ['muted', 'paper', 4.5], ['ink', 'good-bg', 7], ['ink', 'warn-bg', 7],
      ['code-ink', 'code-bg', 7], ['code-ink', 'code-next', 4.5], ['code-ink', 'code-error', 4.5], ['code-dim', 'code-bg', 4.5], ['code-dim', 'code-next', 4.5], ['code-dim', 'code-error', 4.5], ['code-dim', 'code-look', 4.5], ['done', 'paper', 4.5], ['paper', 'done', 4.5], ['line', 'page', 3], ['line', 'paper', 3]]) {
      const ratio = contrast(theme['--' + text], theme['--' + ground]);
      assert.ok(ratio >= least, `${text} on ${ground}: ${ratio.toFixed(2)}`);
    }
  }
});

test('pages bring no look of their own', t => {
  const known = new Set(['a']), sheets = new Set(['course.css', 'shell/x.css']);
  const page = (html, path) => checkPage(html, known, sheets, path);
  assert.deepEqual(page('<p class="a" style="--part:8%">x</p><textarea><b class="z"></textarea><!-- <style> --><script>"<style>"</script>'), []);
  assert.deepEqual(page('<link rel="stylesheet" href="../../shell/x.css?v=1">', 'chapters/one/index.html'), []);
  assert.match(page('<style>p{}</style>').join(), /<style> block/);
  assert.match(page('<p style="color:var(--ink)">').join(), /sets a look/);
  assert.match(page("<p class='a typo'>").join(), /class "typo"/);
  assert.match(page('<link rel=stylesheet href=https://example.com/x.css>').join(), /not a style sheet of this site/);
  assert.match(built(t, ({edit}) => edit('shell/course-parts.css', '--round:.75rem', '--round:0')).join('\n'), /not the shared file/);
  assert.match(built(t, ({edit}) => edit('shell/code-runner.css', '{', '{color:red;')).join('\n'), /code-runner\.css is not the shared file/);
  assert.match(built(t, ({site}) => writeFileSync(join(site, 'extra.css'), '')).join('\n'), /second style sheet/);
});

test('every part fits and can be tapped, from 320 px to a wide screen, light and dark', {skip, timeout: 180000}, async t => {
  const types = {html: 'text/html; charset=utf-8', css: 'text/css', mjs: 'text/javascript'};
  const server = createServer((request, response) => {
    try {
      const path = new URL(request.url, 'http://x').pathname, body = readFileSync(join(root, path));
      response.writeHead(200, {'content-type': types[path.split('.').pop()] ?? 'text/plain'}).end(body);
    } catch { response.writeHead(404).end(); }
  });
  await new Promise(done => server.listen(0, '127.0.0.1', done));
  t.after(() => server.close());
  let browser;
  try { browser = await chromium.launch(); } catch { browser = await chromium.launch({executablePath: process.env.CHROMIUM || '/opt/pw-browsers/chromium'}); }
  t.after(() => browser.close());
  for (const colorScheme of ['light', 'dark']) for (const width of [320, 390, 768, 820, 1440]) {
    const page = await browser.newPage({viewport: {width, height: 900}, colorScheme}), problems = [];
    page.on('pageerror', error => problems.push(String(error)));
    for (const name of pages) {
      await page.goto(`http://127.0.0.1:${server.address().port}/demo/course/${name}`);
      const found = await page.evaluate(() => {
        const wide = document.documentElement.scrollWidth - innerWidth;
        const small = [...document.querySelectorAll('a,button,summary,label.lesson-choice,input:not([type=radio])')].filter(node => {
          const box = node.getBoundingClientRect();
          // A link inside a sentence may be as small as its words.
          return node.checkVisibility() && !node.closest('.skip') && !(node.localName === 'a' && node.parentElement.localName === 'p' && !node.className && !node.closest('.place')) && box.height < 43.5;
        }).map(node => node.textContent.trim().slice(0, 30));
        return {wide, small};
      });
      // No button stands against the box above or below it.
      assert.deepEqual(await page.evaluate(() => [...document.querySelectorAll('.bar')].filter(bar => bar.checkVisibility() && bar.nextElementSibling).map(bar => Math.round(bar.nextElementSibling.getBoundingClientRect().top - bar.getBoundingClientRect().bottom)).filter(gap => gap < 6)), [], `${name} at ${width} px: a button touches the editor`);
      assert.deepEqual({...found, problems}, {wide: found.wide > 0 ? 0 : found.wide, small: [], problems: []}, `${name} at ${width} px, ${colorScheme}`);
      if (process.env.SHELL_EVIDENCE) {
        mkdirSync(process.env.SHELL_EVIDENCE, {recursive: true});
        await page.screenshot({path: join(process.env.SHELL_EVIDENCE, `course-${name.replace('.html', '')}-${width}-${colorScheme}.png`), fullPage: true});
      }
    }
    // The picture in the text above the steps: below the text on a phone, and on a wide screen beside it, as wide as the steps.
    await page.goto(`http://127.0.0.1:${server.address().port}/demo/course/lesson.html`);
    assert.deepEqual(await page.evaluate(() => {
      const box = selector => document.querySelector(selector).getBoundingClientRect(), near = (a, b) => Math.abs(a - b) < 1.5;
      const picture = box('.intro-picture'), text = box('.intro p'), form = box('.lesson-form'), wide = document.querySelector('.is-wide'), right = wide ? box('.steps') : form;
      return {left: near(picture.left, right.left), right: near(picture.right, right.right), place: wide ? picture.left >= text.right && Math.abs(picture.top - text.top) < 12 : picture.top >= text.bottom, clear: form.top - picture.bottom >= 8};
    }), {left: true, right: true, place: true, clear: true}, `picture at ${width} px, ${colorScheme}`);
    // Text at 200%: nothing scrolls sideways, and a title keeps room for its words.
    if (width < 1000 && colorScheme === 'light') for (const name of pages) {
      await page.goto(`http://127.0.0.1:${server.address().port}/demo/course/${name}`);
      const found = await page.evaluate(() => {
        const root = document.documentElement;
        root.style.fontSize = 2 * parseFloat(getComputedStyle(root).fontSize) + 'px';
        const cut = [...document.querySelectorAll('.lesson-verdict')].filter(node => { const words = document.createElement('span'); words.style.cssText = 'position:absolute;width:min-content;overflow-wrap:normal'; words.textContent = node.textContent; node.append(words); const wide = words.offsetWidth; words.remove(); return wide > node.clientWidth - parseFloat(getComputedStyle(node).paddingLeft); }).map(node => node.textContent);
        return {cut, wide: Math.max(0, root.scrollWidth - innerWidth), narrow: [...document.querySelectorAll('.what')].filter(node => node.checkVisibility() && node.getBoundingClientRect().width < 200).map(node => node.textContent.trim().slice(0, 30))};
      });
      assert.deepEqual(found, {cut: [], wide: 0, narrow: []}, `${name} at ${width} px, text at 200%`);
    }
    // A phone can make text larger, and then a line is not 24px high. A mark stays at its line.
    await page.goto(`http://127.0.0.1:${server.address().port}/demo/course/parts.html`);
    for (const line of ['24px', '27.5px', '40px']) assert.deepEqual(await page.evaluate(line => {
      const editor = document.querySelector('.editor:has(.marks)'), numbers = editor.querySelector('.numbers');
      editor.style.lineHeight = line;
      const {top, height} = numbers.getBoundingClientRect(), each = parseFloat(line);
      return {lines: Math.round(height / each), marks: [...editor.querySelectorAll('.marker')].map(mark => { const box = mark.getBoundingClientRect(); return [(box.top - top) / each + 1, box.height / each].map(n => Math.round(n * 100) / 100); })};
    }, line), {lines: 8, marks: [[4, 1], [5, 1], [6, 1]]}, `marks with lines of ${line} at ${width} px`);
    // After the run a choice says in words what it is, on a line of its own that starts after the button.
    assert.deepEqual(await page.$$eval('.lesson-verdict', marks => marks.map(mark => {
      const text = mark.previousElementSibling.getBoundingClientRect(), range = new Range(), box = mark.getBoundingClientRect();
      range.selectNodeContents(mark);
      return [mark.textContent, Math.abs(box.left + parseFloat(getComputedStyle(mark).paddingLeft) - mark.parentNode.children[1].getBoundingClientRect().left) < 2 && range.getClientRects().length === 1, box.top >= text.bottom, getComputedStyle(mark, '::before').content.includes('\u2713')];
    })), [['The answer', true, true, true], ['Your guess', true, true, false], ['Your guess was right', true, true, true]], `marked choices at ${width} px`);
    // In the step to fix, the text above the steps is one closed line that opens and closes. On paper the text shows.
    const start = page.locator('.lesson-start'), text = page.locator('[data-first-steps]');
    const state = async () => [await start.getAttribute('aria-expanded'), await text.isVisible()];
    assert.deepEqual(await state(), ['false', false]);
    await start.focus(); await page.keyboard.press('Enter');
    assert.deepEqual(await state(), ['true', true]);
    await start.click();
    assert.deepEqual(await state(), ['false', false]);
    await page.emulateMedia({media: 'print'});
    assert.deepEqual([await start.isVisible(), await text.isVisible()], [false, true]);
    await page.emulateMedia({media: null});
    // Another step opens the text and takes the line away. The same step again changes nothing.
    assert.deepEqual(await page.evaluate(async () => {
      const {mountLessonStart} = await import('../../src/lesson-start.mjs'), node = document.createElement('p'), seen = [];
      document.querySelector('main').append(node);
      const start = mountLessonStart(node), line = node.previousElementSibling, look = () => seen.push([line.hidden, node.hidden]);
      look(); start.fold(true); look(); line.click(); start.fold(true); look(); start.fold(false); look();
      mountLessonStart(null).fold(true);
      return seen;
    }), [[true, false], [false, true], [false, false], [true, false]]);
    // One part is open, and its rows lead to chapter pages, never to a lesson.
    await page.goto(`http://127.0.0.1:${server.address().port}/demo/course/index.html`);
    assert.deepEqual(await page.$$eval('.home-part', parts => parts.map(part => part.open)), [true, false, false]);
    assert.deepEqual(await page.$$eval('.home-rows a', links => [...new Set(links.map(link => link.getAttribute('href')))]), ['chapter.html']);
    await page.click('.home-part:nth-of-type(2)>summary');
    assert.equal(await page.isVisible('.home-planned'), true);
    await page.close();
  }
});

test('a manual set\'s pages may have classes no sheet knows, and keep every other rule; a page that only looks like one is a course page', t => {
  const notice = '<footer id="licence-notice"><p>Licence</p></footer>';
  const errors = built(t, ({site}) => {
    mkdirSync(join(site, 'manuals/pages'), {recursive: true});
    writeFileSync(join(site, 'manuals/index.json'), JSON.stringify({pages: ['ip.8', 'styled.1', 'odd.1', 'up.1'].map(id => ({id, file: id === 'up.1' ? '../lesson.html' : `pages/${id}.html`, name: id}))}));
    // mandoc's classes, which no style sheet of the course names, and the notice at the end.
    writeFileSync(join(site, 'manuals/pages/ip.8.html'), `<article class="man-page"><h1 class="Sh" id="name">NAME</h1><table class="tbl"><tr class="tr-rule"><td class="td-rule">x</td></tr></table>${notice}</article>`);
    // A set's page with a look of its own still fails.
    writeFileSync(join(site, 'manuals/pages/styled.1.html'), `<article class="man-page"><p class="Pp" style="color:red">x</p>${notice}</article>`);
    // Listed, but without the notice element: only the string, in a comment and in its text.
    writeFileSync(join(site, 'manuals/pages/odd.1.html'), '<p class="odd-class">see id=licence-notice</p><!-- id="licence-notice" -->');
    // Not listed: a course page, even with a notice.
    writeFileSync(join(site, 'manuals/pages/extra.html'), `<p class="extra-class">x</p>${notice}`);
    // A whole course page that a root index.json lists, with the notice in a comment,
    // and the same page named from another folder with ../.
    writeFileSync(join(site, 'lesson.html'), '<!doctype html><html><body><p class="lesson-class">x</p><!-- id="licence-notice" --></body></html>');
    writeFileSync(join(site, 'index.json'), JSON.stringify({pages: [{id: 'lesson', file: 'lesson.html'}]}));
    // A whole document is not a fragment, even with a real notice at its end.
    writeFileSync(join(site, 'whole.html'), `<!doctype html><html><body><p class="whole-class">x</p>${notice}</body></html>`);
    mkdirSync(join(site, 'deep'));
    writeFileSync(join(site, 'deep/index.json'), JSON.stringify({pages: [{id: 'whole', file: '../whole.html'}, {id: 'w2', file: 'w.html'}]}));
    writeFileSync(join(site, 'deep/w.html'), `<html><p class="w-class">x</p>${notice}</html>`);
  });
  assert.deepEqual(errors, [
    'deep/w.html: has the class "w-class", which no style sheet knows',
    'lesson.html: has the class "lesson-class", which no style sheet knows',
    'manuals/pages/extra.html: has the class "extra-class", which no style sheet knows',
    'manuals/pages/odd.1.html: has the class "odd-class", which no style sheet knows',
    'manuals/pages/styled.1.html: <p style="color:red"> sets a look',
    'whole.html: has the class "whole-class", which no style sheet knows']);
});

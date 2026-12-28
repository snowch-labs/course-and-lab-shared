// Runs the Linux demo page with the real published runtime.
//   node pages/linux-test.cjs SITE_DIR RUNTIME_DIR   the built site, served locally at its real address
//   node pages/linux-test.cjs --live                 the deployed site
// RUNTIME_DIR holds runtime-linux/<version>/, as runtime_pin.py runtime writes it.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {SITE, serve, launch} = require('./serve.cjs');

const live = process.argv[2] === '--live';
const pin = require('../runtime.json').runtimes[0];
const version = pin.tag.replace('runtime-linux-', '');
const RUNTIME = new URL(pin.runtime_url).pathname;
const demo = SITE + 'linux/';

(async () => {
  let server = null;
  if (!live) {
    server = await serve({'course-and-lab-shared': process.argv[2], 'runtime-linux': path.join(process.argv[3], 'runtime-linux')});
    // The runtime's Pages site serves this file beside the version folders.
    server.faults.set('/runtime-linux/status.json', (request, response) => {
      response.writeHead(200, {'content-type': 'application/json'});
      response.end(JSON.stringify({versions: {[version]: {state: 'hosted'}}}));
    });
  }
  const browser = await launch(server?.port);
  try {
    const context = await browser.newContext({viewport: {width: 1280, height: 850}});
    const page = await context.newPage();
    const problems = [], requests = [];
    // The favicon is the browser's own request. The site has none.
    context.on('request', r => { if (r.url().startsWith('http') && !r.url().endsWith('/favicon.ico')) requests.push(r.url()); });
    page.on('pageerror', e => problems.push(e.message));
    context.on('response', r => { if (r.status() >= 400 && !r.url().endsWith('/favicon.ico')) problems.push(r.status() + ' ' + r.url()); });
    page.on('console', m => { if (/Content Security Policy|mountCodeRunner ignores|unknown reply outcome/i.test(m.text())) problems.push(m.text()); });
    const button = name => page.getByRole('button', {name, exact: true});
    const state = () => page.getAttribute('#status', 'data-state');
    const settled = async (expected = 'ready', timeout = 200000) => {
      await page.waitForFunction(() => document.querySelector('#status').dataset.state !== 'busy', null, {timeout});
      const text = await page.innerText('#log');
      assert.equal(await state(), expected, text + await page.innerText('#feedback'));
      return text;
    };
    const wide = () => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth);

    await page.goto(SITE);
    await page.locator('.linux-link').click();
    assert.equal(page.url(), demo);
    await page.locator('#app-status-open:enabled').waitFor();
    // Every script and style has an address that changes with its content.
    const files = await page.evaluate(() => performance.getEntriesByType('resource').map(entry => entry.name));
    const addressed = files.filter(url => /\.(css|m?js)(\?|$)/.test(url));
    assert(addressed.length > 15, 'Scripts and styles are listed');
    assert.deepEqual(addressed.filter(url => !/\/linux\/[0-9a-f]{12}\/|\/style\.css\?v=[0-9a-f]{12}$/.test(url)), []);
    await page.locator('#runtime-status').waitFor({state: 'attached'});
    assert(!requests.some(url => url.includes(RUNTIME)), 'The page loads no runtime file before it is asked to');
    assert(!requests.some(url => url.includes('/linux/site/') || url.endsWith('.tar.gz')), 'The page loads nothing of rc.4');

    // Layout, both themes, target sizes and contrast at the widths we support.
    const luminance = `rgb => { const c = rgb.match(/[\\d.]+/g).slice(0, 3).map(v => (v /= 255) <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4);
      return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]; }`;
    const contrast = () => page.evaluate(`(() => { const lum = ${luminance}; const low = [];
      const back = el => { for (; el; el = el.parentElement) { const b = getComputedStyle(el).backgroundColor; if (!/, 0\\)$/.test(b)) return b; } return 'rgb(255, 255, 255)'; };
      for (const el of document.querySelectorAll('body *')) {
        if (!el.checkVisibility() || el.closest(':disabled,.lab-runtime-frame,.skip,.lab-header-badge') || ![...el.childNodes].some(n => n.nodeType === 3 && n.data.trim())) continue;
        const [a, b] = [lum(getComputedStyle(el).color), lum(back(el))].sort((x, y) => y - x);
        if ((a + .05) / (b + .05) < 4.5) low.push(el.tagName + '#' + el.id + '.' + el.className + ' ' + el.textContent.trim().slice(0, 40));
      } return low; })()`);
    // The theme is a choice in Settings. The gear is the one control for both.
    const settings = page.locator('#app-status-dialog'), gear = page.locator('#app-status-open');
    assert.equal(await page.locator('header').getByText('Theme').count(), 0);
    const pickTheme = async name => {
      await gear.click();
      assert.equal(await page.innerText('#app-status-title'), 'Settings');
      await settings.getByRole('radio', {name, exact: true}).check();
      await settings.getByRole('button', {name: 'Close', exact: true}).click();
    };
    for (const theme of ['light', 'dark']) {
      await pickTheme(theme === 'light' ? 'Light' : 'Dark');
      assert.equal(await page.evaluate(() => document.documentElement.dataset.theme), theme);
      for (const width of [320, 360, 390, 820, 1280]) {
        await page.setViewportSize({width, height: 850});
        // Off the header: a hovered control has a translucent tint, which contrast() cannot read.
        await page.mouse.move(1, 700);
        await page.evaluate(() => document.querySelectorAll('main > details').forEach(d => { d.open = true; }));
        assert(await wide(), width + ' overflow');
        assert.deepEqual(await contrast(), [], theme + ' ' + width);
        assert(await page.locator('header').evaluate(header => {
          const boxes = [...header.querySelectorAll('a, button')].filter(el => el.checkVisibility()).map(el => el.getBoundingClientRect());
          const middles = boxes.map(box => box.top + box.height / 2);
          return boxes.length === 3 && Math.max(...middles) - Math.min(...middles) < 12;
        }), 'The header is one row');
        // The source link stands beside Compile and run, and pushes nothing down, in a wide font too.
        for (const font of ['', '"DejaVu Sans", Verdana']) {
          await page.evaluate(font => {
            const sheet = new CSSStyleSheet();
            sheet.replaceSync(`body, body * { font-family: ${font} !important }
              body :is(textarea, pre, .workspace h2 label) { font-family: "DejaVu Sans Mono", Verdana !important }`);
            document.adoptedStyleSheets = font ? [sheet] : [];
          }, font);
          assert.deepEqual(await page.evaluate(() => {
            const link = document.querySelector('#compile + a[data-source-link]'), run = document.getElementById('compile'), next = document.querySelector('.shell');
            const [a, b] = [link, run].map(el => el.getBoundingClientRect()), top = () => Math.round(next.getBoundingClientRect().top + scrollY), before = top();
            link.style.display = 'none';
            const without = [top(), Math.round(run.getBoundingClientRect().top - b.top)];
            link.style.display = '';
            return [link.innerText, a.height >= 43.5, Math.abs(a.top + a.height / 2 - b.top - b.height / 2) < 2,
              before - without[0], without[1], document.querySelector('.workspace h2').offsetHeight < 60,
              document.querySelectorAll('header a[data-source-link]').length];
          }), ['Source and licences', true, true, 0, 0, true, 0], 'The source link at ' + width + ' ' + font);
          // Start Linux has one near it, in the first sentence below the buttons.
          assert(await page.locator('.launch ~ .note a[data-source-link]').evaluate(link => link.getClientRects().length === 1 &&
            link.getBoundingClientRect().top - document.getElementById('start').getBoundingClientRect().bottom < 200), 'The link near Start Linux at ' + width + ' ' + font);
        }
        await page.evaluate(() => { document.adoptedStyleSheets = []; });
        const small = await page.locator('header :is(a,button), main button, .run-source-link, .start-source-link, .source-links a, .source-files a').evaluateAll(nodes =>
          nodes.filter(n => n.checkVisibility() && n.getBoundingClientRect().height < 43.5).map(n => n.textContent));
        assert.deepEqual(small.filter(text => text !== 'Snowch Labs'), [], 'small targets at ' + width);
        await page.evaluate(() => document.querySelectorAll('main > details').forEach(d => { d.open = false; }));
      }
    }
    await page.reload();
    assert.equal(await page.evaluate(() => document.documentElement.dataset.theme), 'dark', 'The theme is remembered');
    await pickTheme('Same as device');
    assert.equal(await page.evaluate(() => document.documentElement.dataset.theme), 'light', 'It follows the device again');

    // The source block: closed, named by the link beside Compile and run, opened by keyboard, hash and print.
    const box = page.locator('.source-details'), block = page.locator('#source-and-licences');
    const focused = () => block.evaluate(el => document.activeElement === el);
    assert(await block.isHidden());
    await page.locator('#compile + a[data-source-link]').focus();
    await page.keyboard.press('Enter');
    assert(await block.isVisible() && await focused());
    // The two warnings start the block and are nowhere else on the page before the first start.
    const WARNINGS = 'Use trusted code only. Keep secrets out of the guest.';
    assert((await block.innerText()).startsWith(WARNINGS));
    // Settings offers the simulated GPU, so the page says this in plain sight.
    assert(await page.getByText('This project is independent of NVIDIA').isVisible());
    assert.equal((await page.innerText('main')).split('Use trusted code only').length, 2);
    assert.match(await block.innerText(), /Complete corresponding source for exactly this version:/);
    assert.equal(await block.locator('.source-files a').count(), 11);
    await page.goto(demo + '#source-and-licences');
    await page.reload();
    assert(await block.isVisible());
    await page.goto(demo + '?again');
    await page.evaluate(() => dispatchEvent(new Event('beforeprint')));
    assert(await block.isVisible());
    await page.evaluate(() => dispatchEvent(new Event('afterprint')));
    assert(await block.isHidden());
    assert.equal(await page.locator('.earlier-runtime a[href="site/index.html"]').count(), 1);

    // The editor works before Linux starts.
    const editor = page.locator('.code-editor'), code = page.locator('#code');
    const editKey = name => editor.getByRole('button', {name, exact: true});
    const select = (start, end = start) => code.evaluate((el, [a, b]) => el.setSelectionRange(a, b), [start, end]);
    const example = await code.inputValue();
    await code.fill('a\nb\nc');
    await select(0, 4);
    await code.press('Tab');
    assert.equal(await code.inputValue(), '    a\n    b\nc');
    await code.press('Shift+Tab');
    assert.equal(await code.inputValue(), 'a\nb\nc');
    await editKey('Undo').click();
    assert.equal(await code.inputValue(), '    a\n    b\nc');
    await editKey('Redo').click();
    assert.equal(await code.inputValue(), 'a\nb\nc');
    await code.press('Escape');
    assert(await editKey('Tab — indent code').evaluate(el => document.activeElement === el));
    await page.setViewportSize({width: 320, height: 740});
    await editKey('More').click();
    assert(await editor.evaluate(el => [...el.querySelectorAll('button')].every(b =>
      b.offsetWidth >= 44 && b.offsetHeight >= 44 && b.scrollWidth <= b.clientWidth)));
    await editKey('Expand editor').click();
    await editor.getByLabel('Auto-close brackets').check();
    await code.fill('int main(void) ');
    await editKey('Left brace ({)').click();
    await code.press('Enter');
    assert.equal(await code.inputValue(), 'int main(void) {\n    \n}');
    await code.pressSequentially('return 0');
    await editKey('Semicolon (;)').click();
    await select(15);
    await editKey('Find matching bracket').click();
    assert.match(await editor.innerText(), /Matching bracket on line 3/);
    await editor.getByLabel('Auto-close brackets').uncheck();
    await editKey('Less').click();
    // Its link leaves the full-screen view and opens the block.
    await editor.locator('.view-sources').click();
    assert(await page.locator('.edit-screen').isHidden() && await focused());
    assert(await editor.locator('.view-sources').isHidden());
    // The space above a phone's keyboard.
    const fits = panel => panel.evaluate(el => el.scrollHeight <= el.clientHeight &&
      el.scrollWidth <= el.clientWidth && [...el.querySelectorAll('button')].filter(b => b.offsetWidth)
        .every(b => b.offsetWidth >= 44 && b.offsetHeight >= 44 && b.scrollWidth <= b.clientWidth));
    await editKey('Expand editor').click();
    await page.setViewportSize({width: 320, height: 320});
    await editor.locator('.edit-actions').getByText('More').waitFor();
    await editKey('More').click();
    assert(await fits(editor), 'The expanded editor fits above a keyboard');
    await editKey('Back').click();
    await code.press('Escape');
    await page.keyboard.press('Escape');
    assert(await page.locator('.edit-screen').isHidden());
    await page.setViewportSize({width: 1280, height: 850});
    await code.fill('x'.repeat(8192));
    await editKey('Tab — indent code').click();
    assert.equal((await code.inputValue()).length, 8192);
    await page.click('#restore');
    assert.equal(await code.inputValue(), example);

    // Start by keyboard. The introduction shows the source links while Linux loads.
    await page.locator('#start').focus();
    await page.keyboard.press('Enter');
    const intro = page.locator('#code-runner-intro-dialog');
    await intro.waitFor();
    assert.match(await page.innerText('#status'), /Loading Linux|Checking Bash/);
    assert.match(await intro.locator('[data-intro-status]').textContent(), /^Linux is starting\. This does not run your program\.$/);
    // It opens with both warnings in view, before any program runs, also on a small phone and with doubled text.
    const warnings = intro.locator('#runner-intro-warnings');
    assert.equal(await warnings.textContent(), WARNINGS);
    for (const [width, height, size] of [[1280, 850, 16], [390, 740, 16], [320, 568, 16], [390, 740, 32], [360, 640, 32], [320, 568, 32]]) {
      await page.setViewportSize({width, height});
      await page.evaluate(value => { document.documentElement.style.fontSize = document.body.style.fontSize = value; }, size === 16 ? '' : size + 'px');
      await intro.evaluate(el => { el.scrollTop = 0; });
      await page.waitForTimeout(200);
      assert(await warnings.evaluate(el => { const range = document.createRange(); range.selectNodeContents(el);
        return [...range.getClientRects()].every(line => el.contains(document.elementFromPoint(line.left + 2, line.top + 2)) &&
          el.contains(document.elementFromPoint(line.right - 2, line.bottom - 2))); }), `warnings in view at ${width} by ${height}, ${size} px`);
    }
    await page.setViewportSize({width: 1280, height: 850});
    await page.evaluate(() => { document.documentElement.style.fontSize = document.body.style.fontSize = ''; });
    const theme = await page.evaluate(() => document.documentElement.dataset.theme);
    for (const shown of ['light', 'dark', theme]) {
      await page.evaluate(value => { document.documentElement.dataset.theme = value; }, shown);
      await page.waitForTimeout(400);
      assert.deepEqual(await contrast(), [], 'introduction, ' + shown);
    }
    const introLinks = await intro.locator('a').evaluateAll(links => links.map(a => a.href));
    for (const href of await page.locator('.runtime-sources a').evaluateAll(links => links.map(a => a.href)))
      assert.equal(introLinks.filter(link => link === href).length, 1, 'introduction link ' + href);
    for (let i = 0; i < 12; i++) {
      await page.keyboard.press('Tab');
      assert(await intro.evaluate(el => el.contains(document.activeElement)), 'Tab stays in the introduction');
    }
    assert.match(await settled(), /^Linux 6\.1\.195-lab-rc4 x86_64 · Bash 5\.2\.\d+ · GCC 12\.2\.0/);
    await page.keyboard.press('Escape');
    assert(await intro.isHidden());
    assert.match(await page.innerText('#versions'), /Running now · Linux 6\.1/);
    assert.equal(await page.innerText('#elapsed'), '');
    const origins = new Set(requests.map(url => new URL(url).pathname.split('/')[1]));
    assert.deepEqual([...origins].sort(), ['course-and-lab-shared', 'runtime-linux']);
    assert(requests.some(url => url.endsWith(RUNTIME + 'prepared.gz')), 'It uses the fast start');
    assert(!requests.some(url => url.includes('/linux/site/')), 'rc.4 files are not loaded');

    // Compile, run, edit, fail, recover: with the guest's real files.
    const command = async text => {
      await page.fill('#command', text);
      await page.press('#command', 'Enter');
      return settled();
    };
    assert.match(await command('uname -m && gcc -dumpmachine'), /x86_64\nx86_64-linux-gnu/);
    await page.click('#compile');
    assert.match(await settled(), /Hello from Linux!/);
    assert.equal(await page.innerText('#status'), 'Done');
    await page.fill('#code', 'int main(void) { return 42; }');
    assert.match(await page.innerText('#draft'), /rebuild/);
    assert.equal(await page.innerText('#status'), 'Editor changed');
    assert.match(await command('./hello'), /\.\/hello\nHello from Linux!\s*$/);
    await page.click('#compile');
    assert.match(await settled(), /Exit status 42/);
    assert.match(await page.innerText('#status'), /Check the terminal/);
    assert(await page.isHidden('#past'));
    await page.fill('#code', 'int main(void) { missing; }');
    await page.click('#compile');
    assert.match(await settled(), /error:.*missing/);
    // Quotes reach Bash as typed.
    assert.match(await command(`printf '%s|' "a b" 'c'"'"'d'`), /a b\|c'd\|/);
    // The compiler step may write files over the guest's 48 KB limit.
    await page.fill('#code', '#include <stdio.h>\nchar big[90000] = {1};\nint main(void) { printf("%zu\\n", sizeof big); }');
    await page.click('#compile');
    assert.match(await settled(), /90000/);

    // Terminal keys, at phone sizes. There is no Ctrl+C key to press.
    const input = page.locator('#command'), shell = page.locator('.shell');
    await page.setViewportSize({width: 360, height: 740});
    await input.fill('partial draft');
    await button('Previous command').click();
    assert.match(await input.inputValue(), /printf/);
    await button('Next command').click();
    assert.equal(await input.inputValue(), 'partial draft');
    await input.fill('unam');
    await input.press('Alt+/');
    await page.waitForFunction(() => document.querySelector('#command').value === 'uname', null, {timeout: 60000});
    await input.fill('cat hel');
    await shell.getByRole('button', {name: /Tab —/}).click();
    await button('hello.c').click();
    assert.equal(await input.inputValue(), 'cat hello.c');
    await button('Expand').click();
    await page.setViewportSize({width: 360, height: 360});
    await shell.getByText('More', {exact: true}).click();
    assert.equal(await page.getByText('Ctrl+C', {exact: true}).filter({visible: true}).count(), 0);
    assert(await fits(shell), 'The expanded terminal fits above a keyboard');
    await shell.getByText('Back', {exact: true}).click();
    await page.setViewportSize({width: 360, height: 740});
    await shell.locator('.view-sources').click();
    assert(await page.locator('.terminal-screen').isHidden() && await focused());

    // A program that never ends stops at the limit, and Linux keeps its files.
    await page.fill('#code', 'int main(void) { for (;;) {} }');
    const stopHint = 'Ctrl+C cannot stop this. Wait for the time limit, or use Stop and reset.';
    const message = page.locator('.terminal-message');
    assert.match(await page.innerText('.shell #limits'), /Ctrl\+C does not work here/);
    await page.keyboard.press('Control+c');
    assert.notEqual(await message.textContent(), stopHint, 'No hint while nothing runs');
    await page.click('#compile');
    await page.waitForFunction(() => document.querySelector('#status').textContent === 'Compiling and running…');
    await page.keyboard.press('Control+c');
    assert.equal(await message.textContent(), stopHint);
    assert(await message.isVisible());
    assert.match(await settled(), /Stopped: the time limit is 60 seconds\.\s*$/);
    assert.equal(await message.textContent(), '');
    // Other endings say what they mean. A quick exit 124 is not the time limit.
    assert.match(await command('exit 124'), /Exit status 124\s*$/);
    await page.fill('#code', 'int main(void) { *(volatile int *)0 = 1; }');
    await page.click('#compile');
    assert.match(await settled(), /Exit status 139\. This usually means the program crashed/);
    assert.match(await command('yes | head -c 200000'), /Exit status 153\. This usually means the program was stopped because it wrote more than 48 KB\.\s*$/);
    assert.match(await command('ls hello.c'), /ls hello\.c\nhello\.c/);

    // The runner panel carries the block's link. Settings carries the block's items in one closed line by Save.
    await page.locator('#code-runner-open').click();
    await page.locator('#code-runner-dialog a[data-source-link]').click();
    assert(await page.locator('#code-runner-dialog').isHidden() && await focused());
    // From v0.2.0-rc.3 the frame keeps its files once nothing has run for 3 seconds. Settings looks once, so wait for that.
    const frame = page.frames().find(f => f.url().includes('/runtime-linux/'));
    const keptFiles = () => frame.evaluate(async () => {
      let files = 0;
      for (const name of await caches.keys()) files += (await (await caches.open(name)).keys()).length;
      return files;
    });
    // The notices come first, then the files of the start.
    for (let tries = 0; await keptFiles() < 270; tries++) {
      assert(tries < 60, 'Linux files are kept after a quiet moment');
      await page.waitForTimeout(500);
    }
    await page.locator('#app-status-open').click();
    // The part on Linux loads when it is asked for.
    await page.locator('#runtime-look').click();
    await page.waitForFunction(() => /kept from your visits: \d+ MB/.test(document.querySelector('#runtime-kept').textContent), null, {timeout: 30000});
    const line = page.locator('#runtime-sources-line');
    assert.equal(await line.evaluate(el => el.open), false);
    assert.equal(await page.isVisible('#runtime-name'), false);
    assert.match(await page.textContent('#runtime-name'), new RegExp('^runtime-linux ' + version.replaceAll('.', '\\.') + '$'));
    assert.match(await page.innerText('#app-status-dialog'), /MB more to save\. Add-on tools are not included\./);
    await line.locator('summary').click();
    const panel = await page.innerText('#app-status-dialog');
    assert.match(panel, /Complete corresponding source for exactly this version:/);
    assert.match(panel, /de5feed4ffce9c54723a6afe7f80fcee374415573846affcf3c9590d38fece06/);
    await page.locator('#runtime-save:enabled').waitFor({timeout: 30000});
    for (const width of [320, 820]) {
      await page.setViewportSize({width, height: 740});
      assert(await page.locator('#app-status-dialog').evaluate(el => el.scrollWidth <= el.clientWidth));
    }
    // The add-ons are behind one more closed line, each with its size and its link.
    const addons = page.locator('#runtime-sets');
    assert.equal(await addons.evaluate(el => el.open), false);
    assert.match(await addons.locator('summary').innerText(), /^Add-on tools: .*GDB and Python 3\.11/);
    await addons.locator('summary').click();
    const rows = addons.locator('li');
    assert(await rows.count() > 1);
    for (const row of await rows.all()) {
      assert.match(await row.innerText(), /: downloads about \d+ MB/);
      assert.equal(await row.getByRole('button').count(), 1);
      assert.equal(await row.getByRole('link', {name: 'Source and licences', exact: true}).count(), 1);
    }
    for (const theme of ['Dark', 'Light']) {
      await settings.getByRole('radio', {name: theme, exact: true}).check();
      assert.deepEqual(await contrast(), [], 'Settings, ' + theme);
    }
    const small = await settings.locator('a, button, summary').evaluateAll(nodes =>
      nodes.filter(n => n.checkVisibility() && n.getBoundingClientRect().height < 43.5).map(n => n.textContent));
    assert.deepEqual(small, [], 'small targets in Settings');
    await settings.getByRole('radio', {name: 'Same as device', exact: true}).check();
    await page.keyboard.press('Escape');
    assert(await settings.isHidden());

    // Stop clears Linux, keeps the code, and a second start works. Compile starts it by itself.
    await page.click('#stop');
    assert.equal(await state(), 'off');
    assert(await page.isHidden('#versions') && await input.isDisabled());
    await page.click('#restore');
    await page.click('#compile');
    assert.match(await settled(), /Hello from Linux!/);
    await page.click('#stop');
    await page.click('#start');
    await page.click('#stop');
    assert.equal(await state(), 'off');
    assert(await page.isHidden('#diagnostics'));
    assert.deepEqual(problems, []);
    await context.close();
    console.log('Demo with ' + pin.tag + ': start, compile, terminal, limits, sources, themes and sizes passed');
    if (live) return;

    // Failures. Each uses a fresh browser context, so nothing is kept from above.
    async function failing(name, faults, check) {
      for (const [file, fault] of faults) server.faults.set(file, fault);
      const context = await browser.newContext({viewport: {width: 390, height: 844}});
      const page = await context.newPage();
      const errors = [];
      page.on('pageerror', e => errors.push(e.message));
      await page.goto(demo);
      await page.fill('#code', 'int main(void) { return 7; }');
      await page.click('#start');
      await check(page);
      assert.deepEqual(errors, [], name);
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
      for (const [file] of faults) server.faults.delete(file);
      await context.close();
      console.log('Failure shown clearly: ' + name);
    }
    const answer = status => (request, response) => { response.writeHead(status, {'content-type': 'text/html'}); response.end('fault'); };
    const stopped = page => page.waitForFunction(() => document.querySelector('#status').dataset.state === 'error', null, {timeout: 200000});
    await failing('runtime missing', [[RUNTIME + 'frame.html', answer(404)]], async page => {
      await stopped(page);
      assert.match(await page.innerText('#feedback'), /Linux is not running[\s\S]*Linux could not be loaded/);
      const recovery = page.locator('.runtime-recovery-dialog');
      assert.match(await recovery.innerText(), /Linux could not be loaded/);
      // Reload keeps the edited code, and with the files back Linux starts.
      server.faults.delete(RUNTIME + 'frame.html');
      await Promise.all([page.waitForEvent('load'), recovery.locator('button.primary').click()]);
      assert.match(await page.inputValue('#code'), /return 7/);
      await page.click('#compile');
      await page.waitForFunction(() => /Exit status 7/.test(document.querySelector('#log').textContent), null, {timeout: 200000});
    });
    await failing('pin missing', [['/course-and-lab-shared/runtime.json', answer(404)]], async page => {
      await stopped(page);
      assert.match(await page.innerText('#feedback'), /Linux could not be loaded/);
    });
    await failing('kernel damaged, no fast start', [[RUNTIME + 'prepared.gz', answer(404)],
      [RUNTIME + 'linux.bin', (request, response) => { response.writeHead(200); response.end(Buffer.alloc(4301824, 1)); }]], async page => {
      await stopped(page);
      assert.match(await page.innerText('#feedback'), /Linux could not|Linux is not running/);
      assert(await page.isVisible('#diagnostics'));
      assert.equal(await page.innerText('#start'), 'Try again');
    });
    // With short limits: GCC's own limit has its own words, and so does a program that ignores the signal.
    const script = `/course-and-lab-shared/linux/${fs.readdirSync(path.join(process.argv[2], 'linux')).find(name => /^[0-9a-f]{12}$/.test(name))}/linux.mjs`;
    const short = fs.readFileSync(path.join(process.argv[2], script.replace('/course-and-lab-shared/', '')), 'utf8')
      .replace('LIMIT = 60, GCC_LIMIT = 120', 'LIMIT = 3, GCC_LIMIT = 5');
    assert(short.includes('GCC_LIMIT = 5'));
    await failing('time limits', [[script, (request, response) => {
      response.writeHead(200, {'content-type': 'text/javascript'}); response.end(short); }]], async page => {
      await page.waitForFunction(() => document.querySelector('#status').dataset.state === 'ready', null, {timeout: 200000});
      await page.locator('[data-intro-back]').click();
      const result = async () => {
        await page.waitForFunction(() => document.querySelector('#status').dataset.state === 'ready', null, {timeout: 100000});
        return page.innerText('#log');
      };
      await page.fill('#command', `trap '' TERM; while :; do :; done`);
      await page.press('#command', 'Enter');
      assert.match(await result(), /Stopped: the time limit is 3 seconds\. It ignored the first signal to stop, so Linux ended it\.\s*$/);
      const slow = Array.from({length: 21}, (_, i) => `#define X${i + 1} X${i} X${i}`).join('\n');
      await page.fill('#code', `#define X0 ;\n${slow}\nint main(void) { X21 }`);
      await page.click('#compile');
      assert.match(await result(), /Stopped: the time limit for GCC is 5 seconds\.\s*$/);
    });
    // A visitor who has the previous deploy's page and script cached reloads after a deploy.
    {
      const context = await browser.newContext(), page = await context.newPage();
      const old = '/course-and-lab-shared/linux/linux.mjs', cached = {'cache-control': 'max-age=600'};
      server.faults.set('/course-and-lab-shared/linux/', (request, response) => {
        response.writeHead(200, {'content-type': 'text/html', ...cached});
        response.end('<!doctype html><script type="module" src="./linux.mjs"></script>');
      });
      server.faults.set(old, (request, response) => {
        response.writeHead(200, {'content-type': 'text/javascript', ...cached});
        response.end('document.documentElement.dataset.old = "yes";');
      });
      await page.goto(demo);
      await page.waitForFunction(() => document.documentElement.dataset.old);
      server.faults.delete('/course-and-lab-shared/linux/');
      await page.reload();
      await page.locator('#start:enabled').waitFor({timeout: 10000});
      assert.equal(await page.innerText('#status'), 'Ready to start');
      server.faults.delete(old);
      await context.close();
      console.log('A reload after a deploy starts with the new files');
    }
    // Scripts that do not arrive: the page says what to do.
    {
      const context = await browser.newContext(), page = await context.newPage();
      server.faults.set(script, answer(404));
      await page.goto(demo);
      assert.match(await page.innerText('#feedback'), /If this does not change, reload the page/);
      server.faults.delete(script);
      await context.close();
    }
    let sent = 0;
    await failing('no fast start: Linux boots the long way', [[RUNTIME + 'prepared.gz', answer(404)]], async page => {
      page.context().on('requestfinished', async r => { sent += (await r.sizes().catch(() => null))?.responseBodySize ?? 0; });
      await page.waitForFunction(() => document.querySelector('#status').dataset.state === 'ready', null, {timeout: 200000});
      await page.locator('[data-intro-back]').click();
      await page.click('#compile');
      await page.waitForFunction(() => /Exit status 7/.test(document.querySelector('#log').textContent), null, {timeout: 200000});
    });
    console.log('Without the fast start the page downloaded about', Math.round(sent / 1e6), 'MB');
  } finally {
    await browser.close();
    server?.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });

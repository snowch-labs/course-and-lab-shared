// SPDX-License-Identifier: MIT
// One public terminal session. Print selected OS facts only, never a transcript.
const {chromium} = require('playwright');
const url = 'https://bellard.org/jslinux/vm.html?cpu=x86_64&url=alpine-x86_64.cfg&mem=256' +
  (process.argv.includes('--timed') ? '&cmdline=printk.time%3D1' : '');
const prompt = 'localhost:~#';
const result = {url};

async function observe() {
  const browser = await chromium.launch({executablePath: process.env.CHROMIUM});
  try {
    result.browser = browser.version();
    const page = await browser.newPage({serviceWorkers: 'block'});
    page.on('dialog', d => d.dismiss().catch(() => {}));
    await page.goto(url, {waitUntil: 'domcontentloaded', timeout: 60000});
    if(page.url()!==url)throw Error('Unexpected location');
    const screen = page.locator('#term_container');
    const waitFor = suffix => page.waitForFunction(s =>
      document.querySelector('#term_container')?.innerText.replaceAll('\xa0', ' ')
        .trimEnd().endsWith(s), suffix, {timeout: 60000});
    await waitFor(prompt);
    result.promptMs = Math.round(await page.evaluate(() => performance.now()));
    await page.waitForTimeout(550);

    async function query(name, command, pattern) {
      console.error('Checking', name);
      const line = command + '; echo OK$?';
      if (line.length + prompt.length >= 79) throw Error('Long line');
      await page.keyboard.type(line, {delay: 14});
      await waitFor(line);
      await page.keyboard.press('Enter');
      await waitFor(prompt);
      const text = (await screen.innerText()).replaceAll('\xa0', ' ').trimEnd();
      const start = text.lastIndexOf(line);
      const output = text.slice(start + line.length, -prompt.length).trim();
      const rows = output.split('\n').map(s => s.trim());
      if (start < 0 || rows.pop() !== 'OK0' || rows.some(s => !pattern.test(s))) {
        result[name] = null;
      } else {
        result[name] = rows;
      }
      await page.waitForTimeout(150);
    }
    if (process.argv.includes('--boot-log')) {
      await query('raw', 'dmesg -r >/dev/null 2>&1', /^$/);
      const log = result.raw ? 'dmesg -r' : 'dmesg';
      await query('clock', 'cat /sys/module/printk/parameters/time', /^[YN01]$/);
      await query('timestamps', log + " | cut -d] -s -f1 | head -3", /^(<\d+>)?\[\s*\d+\.\d+$/);
      for (const word of ['BIOS', 'ACPI', 'firmware', 'initramfs', 'initrd', '9p', 'Mounted root', 'as init process']) {
        await query(word, log + " | grep -in '" + word + "' | cut -d: -f1", /^\d+$/);
      }
      return;
    }
    if (process.argv.includes('--timed'))
      await query('clock', 'cat /sys/module/printk/parameters/time', /^[YN01]$/);
    await query('uptimeSeconds', "cut -d' ' -f1 /proc/uptime", /^\d+\.\d+$/);
    result.afterUptimeMs = Math.round(await page.evaluate(() => performance.now()));
    await query('kernel', 'uname -r', /^[\w.+-]+$/);
    await query('pid1', 'cat /proc/1/comm', /^[\w.-]+$/);
    await query('rootTypes', "awk '$2==\"/\"{print $3}' /proc/mounts", /^[\w.-]+$/);
    await query('moduleCount', 'wc -l < /proc/modules', /^\d+$/);
    for (const path of ['/proc/config.gz', '/proc/modules', '/boot/config-$(uname -r)']) {
      await query(path, 'test -r ' + path + '; echo $?', /^[01]$/);
    }
    await query('bootFlags', "tr ' ' '\\n' </proc/cmdline | grep -E '^(ro|rw|quiet)$'", /^(ro|rw|quiet)$/);
    await query('rootFsFlag', "tr ' ' '\\n' </proc/cmdline | grep ^rootfstype=", /^rootfstype=[\w.-]+$/);
    await query('bootOptions', "tr ' ' '\\n' </proc/cmdline | cut -d= -f1", /^[\w.-]+$/);
    for (const [name, match] of Object.entries({
      start: 'Linux version', memory: 'Memory:', initrd: 'initramfs',
      mounted: 'Mounted root', freed: 'Freeing unused', init: 'as init process',
      virtio: 'virtio', p9: '9p:',
    })) {
      // Keep only bracketed kernel timestamps, even on the terminal.
      await query(name, "dmesg | grep '" + match + "' | cut -d] -f1 -s", /^\[\s*\d+\.\d+$/);
    }
    await query('dmesgLines', 'dmesg | wc -l', /^\d+$/);
  } finally {
    await browser.close();
  }
}
observe().catch(() => {
  console.error('Diagnostic incomplete');
  process.exitCode = 1;
}).finally(() => console.log(JSON.stringify(result, null, 2)));

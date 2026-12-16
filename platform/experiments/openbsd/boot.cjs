// Run only on the private site directory created by build.py.
const { chromium } = require('playwright');
const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');

async function measure(diskPin) {
  performance.setResourceTimingBufferSize(5000);
  const start = performance.now();
  const seconds = () => Math.round(performance.now() - start) / 1000;
  let serial = '', fatal;
  const fail = error => { fatal = error; };
  const mark = () => {
    const resources = performance.getEntriesByType('resource').filter(e => e.initiatorType === 'fetch');
    return {s: seconds(), bytes: resources.reduce((n, e) => n + e.encodedBodySize, 0),
      chunks: resources.filter(e => /\/\d+\.bin$/.test(e.name)).length};
  };
  async function read(file, pin) {
    const response = await fetch(file, {redirect: 'error', credentials: 'omit'});
    if (response.status !== 200) throw Error(file);
    const data = await response.arrayBuffer();
    const digest = new Uint8Array(await crypto.subtle.digest('SHA-256', data));
    if (Array.from(digest, x => x.toString(16).padStart(2, '0')).join('') !== pin)
      throw Error('Digest mismatch for ' + file);
    return data;
  }
  async function moduleFrom(bytes) {
    const url = URL.createObjectURL(new Blob([bytes], {type: 'text/javascript'}));
    try { return await import(url); } finally { URL.revokeObjectURL(url); }
  }
  const profiles = await moduleFrom(await read('profiles.mjs',
    '4942982624ae2c9ef5e9d5546314b2cbf325706e80d359da7595b1ba20912f57'));
  async function openbsd() {
    const json = async (...args) => JSON.parse(new TextDecoder().decode(await read(...args)));
    const [manifest, cd] = await Promise.all([
      json('c-dev.json', '90554de165301ea5e4105935060c0e01f8dc8da981ed52808a87db4ab3128b87'),
      json('iso.json', diskPin)
    ]);
    const [js, wasm, bios, vga] = await Promise.all(
      ['libv86.mjs', 'v86.wasm', 'seabios.bin', 'vgabios.bin'].map(n => read(n, manifest.files[n])));
    const { V86 } = await moduleFrom(js);
    return new V86({
      wasm_fn: async imports => (await WebAssembly.instantiate(wasm, imports)).instance.exports,
      bios: {buffer: bios}, vga_bios: {buffer: vga},
      cdrom: profiles.disk(new URL(location.href), 'cd', cd, 262144, fail),
      memory_size: 768 * 1024 * 1024, machine_type: 'q35', cpu_type: 'x86_64', cpu_cores: 1,
      acpi: true, net_device: {type: 'none'}, graphics_adapter: 'none', audio_device: 'none',
      uart1: true, disable_keyboard: true, disable_mouse: true, disable_speaker: true, autostart: true
    });
  }
  const vm = await openbsd();
  const result = {created: mark()};
  vm.add_listener('emulator-error', fail);
  vm.add_listener('serial0-output-byte', b => {
    if (b !== 13) serial += String.fromCharCode(b);
    if (b === 10 && !result.kernelBanner && serial.includes('OpenBSD 8.0 (GENERIC)'))
      result.kernelBanner = mark();
  });
  async function wait(re) {
    while (!re.test(serial)) {
      if (fatal || seconds() > 600) throw fatal || Error('Timeout ' + serial.slice(-500));
      await new Promise(resolve => setTimeout(resolve, 25));
    }
    if (fatal) throw fatal;
  }
  async function command(line) {
    serial = '';
    vm.serial0_send(line + '\n');
    await wait(/# $/);
    return serial;
  }
  try {
    await wait(/Enter pathname of shell or RETURN for sh: /);
    result.init = mark();
    await command('');
    await command('export PATH=/bin:/usr/bin:/sbin');
    const setup = 'mount_mfs -s 131072 swap /tmp && ';
    if (!/\nREADY\n/.test(await command(setup + "cd /tmp && echo RE''ADY"))) throw Error(serial);
    result.ready = mark();
    await command("echo '#include <stdio.h>' > hello.c");
    await command("echo 'int main(void){puts(\"Hello, C!\");}' >> hello.c");
    result.source = mark();
    for (const name of ['first', 'again']) {
      const log = await command('cc hello.c -o ' + name + ' && ./' + name + '; echo EXIT=$?');
      if (!/\nHello, C!\nEXIT=0\n/.test(log)) throw Error(log);
      result[name] = mark();
    }
    result.output = 'Hello, C!';
    result.os = (await command('uname -sr')).split('\n')[1];
    result.compiler = (await command('cc --version')).split('\n')[1];
    return result;
  } finally { vm.destroy(); }
}

async function main([site, ...guests]) {
  const manifests = {
    raw: '1efb9f189e34f69f2bfa21934f9a7a9ac587cc1e4e7513d57d32255b6590c510',
    gzip: 'a021a9659d53cd858c4e23fe2aa1f797205f0aa16a3d81296fc679cb8c74b80b',
  };
  if (!site || !guests.length || guests.some(g => !Object.hasOwn(manifests, g)))
    throw Error('Expected SITE and matching raw or gzip image type');
  const server = http.createServer((req, res) => {
    res.setHeader('Cache-Control', 'no-store');
    if (req.url === '/') return res.end('<!doctype html><title>Private boot test</title>');
    if (!/^\/(?:cd\/\d+\.bin|[a-z0-9-]+\.(?:mjs|json|bin|wasm|cpio))$/.test(req.url))
      return res.writeHead(404).end();
    fs.readFile(path.join(site, req.url), (error, bytes) => {
      if (error) return res.writeHead(404).end();
      res.end(bytes);
    });
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  try {
    for (const guest of guests) {
      const start = Date.now();
      const browser = await chromium.launch({executablePath: process.env.CHROMIUM});
      const record = {guest, browser: browser.version(), launchMs: Date.now() - start};
      const limit = setTimeout(() => browser.close(), 620000);
      try {
        const page = await browser.newPage({serviceWorkers: 'block'});
        await page.goto('http://127.0.0.1:' + server.address().port);
        Object.assign(record, await page.evaluate(measure, manifests[guest]));
      } catch (error) {
        record.error = error.message;
        process.exitCode = 1;
      } finally {
        clearTimeout(limit);
        await browser.close();
        console.log(JSON.stringify(record));
      }
    }
  } finally { server.close(); }
}
main(process.argv.slice(2)).catch(error => { console.error(error); process.exitCode = 1; });

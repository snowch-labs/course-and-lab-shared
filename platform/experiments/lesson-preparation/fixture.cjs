// SPDX-License-Identifier: MIT
// Loopback-only readback of an owner's existing private pilot. No downloads.
const {createHash} = require('node:crypto');
const {readFileSync, realpathSync} = require('node:fs');
const {createServer} = require('node:http');
const {join, sep, extname} = require('node:path');
const assert = require('node:assert/strict');

const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const types = {'.html':'text/html', '.mjs':'text/javascript', '.css':'text/css',
  '.json':'application/json', '.svg':'image/svg+xml', '.wasm':'application/wasm'};
const bridge = `
let editNumber=0;
globalThis.harness={
  source:data.library,
  async start(){active=machine();await boot(active)},
  send(line){return shell(active,line)},
  async write(content,path){
    const name='/edit'+(++editNumber);
    await active.vm.create_file(name,new TextEncoder().encode(content));
    const result=await shell(active,'cp /mnt/host'+name+' '+path);
    if(!result.ok)throw Error(result.text);
  },
  stop(){stop('done')}
};
`;

module.exports = async function fixture(pilot) {
  assert(pilot, 'Set PILOT to the private directory containing ui7/ and runtime/');
  const routes = new Map();
  function attach(name, prefix, pin) {
    const root = realpathSync(join(pilot, name));
    const receipt = readFileSync(join(root, 'receipt.json'));
    assert.equal(sha(receipt), pin);
    const {files, scope} = JSON.parse(receipt);
    assert.equal(scope, 'private-test-only');
    for (const [path, [hash, size]] of Object.entries(files)) {
      const file = join(root, path);
      assert.equal(realpathSync(file), file);
      assert(file.startsWith(root + sep));
      const read = () => {
        const bytes = readFileSync(file);
        assert.equal(bytes.length, size);
        assert.equal(sha(bytes), hash);
        return bytes;
      };
      read();
      routes.set(prefix + path, read);
    }
  }
  attach('ui7', '/', 'a78c36c916480225471beaccda0bea55cb0cc024f34b48438a2e004b22dfdd4e');
  attach('runtime', '/runtime/', '25bbae3215e9a134e7a845d4ee97f3c76a25f8d753911bdd17c4291834a2049e');
  const lab = routes.get('/lab.mjs')().toString();
  routes.set('/lab.mjs', () => lab + '\n' + bridge);
  for (const file of ['backends.mjs','code-runner.mjs','code-runner-settings.mjs']) {
    const bytes = readFileSync(join(__dirname, '../../shell/src', file));
    routes.set('/'+file, () => bytes);
  }
  const server = createServer((req, res) => {
    const read = routes.get(req.url);
    if (req.headers.host !== server.address().address + ':' + server.address().port ||
        !['same-origin','none'].includes(req.headers['sec-fetch-site']) ||
        req.method !== 'GET' || !read) return res.writeHead(404).end();
    try {
      const body = read();
      res.writeHead(200, {'Content-Type':types[extname(req.url)] || 'application/octet-stream',
        'Cache-Control':'private, no-store','Cross-Origin-Resource-Policy':'same-origin',
        'Content-Security-Policy':"default-src 'self'; script-src 'self' 'wasm-unsafe-eval' blob:; worker-src 'self' blob:; object-src 'none'; base-uri 'none'"});
      res.end(body);
    } catch { res.writeHead(500).end(); }
  });
  await new Promise((resolve,reject) => server.once('error',reject).listen(0,'127.0.0.1',resolve));
  return server;
};

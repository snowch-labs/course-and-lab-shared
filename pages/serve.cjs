// Serves the built site and the pinned runtime on one local HTTPS server, and
// opens Chrome so that https://snowch-labs.github.io is that server. The page,
// runtime.json, the frame, its worker and its fast start then run unchanged at
// their real addresses. Every other address fails.
const {execFileSync} = require('node:child_process');
const fs = require('node:fs');
const https = require('node:https');
const os = require('node:os');
const path = require('node:path');
const {chromium} = require('../templates/minimal-lab/tests/node_modules/playwright');

const HOST = 'snowch-labs.github.io';
const SITE = `https://${HOST}/course-and-lab-shared/`;
const types = {'.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css',
  '.json': 'application/json', '.wasm': 'application/wasm', '.txt': 'text/plain; charset=utf-8', '.gz': 'application/gzip'};

// folders: {'course-and-lab-shared': directory, 'runtime-linux': directory}.
// Returns {port, faults, close}. faults maps a path to a function that answers
// the request itself, or returns true to let it through.
async function serve(folders) {
  const work = fs.mkdtempSync(path.join(os.tmpdir(), 'demo-tls-'));
  const [key, cert] = ['key.pem', 'cert.pem'].map(name => path.join(work, name));
  let pair;
  try {
    execFileSync('openssl', ['req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '2', '-subj', '/CN=' + HOST,
      '-addext', 'subjectAltName=DNS:' + HOST, '-keyout', key, '-out', cert], {stdio: 'pipe'});
    pair = {key: fs.readFileSync(key), cert: fs.readFileSync(cert)};
  } finally { fs.rmSync(work, {recursive: true, force: true}); }
  const faults = new Map();
  const server = https.createServer(pair, async (request, response) => {
    const {pathname} = new URL(request.url, SITE);
    const fault = faults.get(pathname);
    if (fault && await fault(request, response) !== true) return;
    const [, top, ...rest] = decodeURIComponent(pathname).split('/');
    const root = Object.hasOwn(folders, top) && path.resolve(folders[top]);
    let file = root && path.join(root, ...rest);
    if (file && pathname.endsWith('/')) file = path.join(file, 'index.html');
    const stat = file && (file + path.sep).startsWith(root + path.sep) && fs.statSync(file, {throwIfNoEntry: false});
    if (!stat || !stat.isFile()) { response.writeHead(404, {'content-type': 'text/html'}); return response.end('Not found'); }
    response.writeHead(200, {'content-type': types[path.extname(file)] || 'application/octet-stream',
      'content-length': stat.size, 'cache-control': 'max-age=600'});
    if (request.method === 'HEAD') return response.end();
    fs.createReadStream(file).pipe(response);
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  return {port: server.address().port, faults, close() { server.closeAllConnections(); server.close(); }};
}

function launch(port) {
  const args = port ? ['--no-proxy-server', '--ignore-certificate-errors',
    `--host-resolver-rules=MAP ${HOST} 127.0.0.1:${port}, MAP * ~NOTFOUND, EXCLUDE 127.0.0.1`] : [];
  return chromium.launch({executablePath: process.env.CHROMIUM || '/usr/bin/google-chrome', args});
}
module.exports = {SITE, serve, launch};

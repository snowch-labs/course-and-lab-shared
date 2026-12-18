# SPDX-License-Identifier: MIT
"""Test private static content in fresh Chromium processes on one loopback origin."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
from threading import Thread

from assemble import verified
from fast import HERE, hard, once, original


class Static(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def do_GET(self):
        data=self.server.routes.get(self.path)
        if data is None:
            return self.send_error(404)
        if isinstance(data,Path):
            data=data.read_bytes()
        mime='text/javascript' if self.path.endswith('.mjs') else 'application/octet-stream'
        self.send_response(200)
        self.send_header('Content-Type','text/html' if self.path=='/' else mime)
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','private, no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Cross-Origin-Resource-Policy','same-origin')
        self.end_headers()
        self.wfile.write(data)


def make_routes(site,token):
    data=verified(site)
    data['/']=b'<!doctype html><title>Private validation</title><link rel="icon" href="data:,">'
    manifest=json.loads(data['/c-dev.json'])
    for name in manifest['files']:
        data.setdefault('/'+name,site/name)
    for i in range(len(manifest['c-dev']['parts'])):
        data[f'/c-dev/{i}.bin']=site/'c-dev'/f'{i}.bin'
    if token:
        for name,body in hard.course.exchange(Path(os.environ['COURSE'])).items():
            data['/'+token+'/'+name]=body
    return data


def lesson_script():
    js=(original/'trial.cjs').read_text()
    js=once(js,'const browser = await chromium.launch({executablePath:process.env.CHROMIUM});',"""
  const context = await chromium.launchPersistentContext(process.env.PROFILE,
    {executablePath:process.env.CHROMIUM,serviceWorkers:'block'});
  const browser=context.browser();""")
    js=once(js,"await browser.newPage({serviceWorkers:'block'})","context.pages()[0]")
    js=once(js,'await browser.close();','await context.close();')
    js=once(js,"const {bootProfile} = await import('./profiles.mjs');","""
      const {bootProfile,marks,enableReuse,reuse}=await import('./profiles.mjs');
      if(!await enableReuse())throw Error('Cache unavailable');""")
    js=once(js,"mark('install');","""vm.measureTier();
        await marks.compiler();
        if(marks.unavailable)throw Error('Missing pack');
        mark('install');""")
    js=once(js,"mark('workspace');","""mark('workspace');
        await command('isolation','test ! -e /tmp/previous-guest && touch /tmp/previous-guest && echo CLEAN',/\\nCLEAN\\n/);""")
    js=once(js,'return {events,bytes};',"""return {events,bytes,reuse,blocks:marks.misses.length,
          bundles:performance.getEntriesByType('resource').filter(r=>r.name.endsWith('.gz')).length};""")
    return js


def run(dest,work):
    course=work=='course'
    token=secrets.token_hex(16) if course else ''
    dest=dest.resolve()
    if dest.is_relative_to(HERE.parents[3]) or work not in ('course','short','recover'):
        raise ValueError('Use fresh private storage outside Git')
    dest.mkdir(mode=0o700)
    routes=make_routes(Path(os.environ['SITE']),token)
    with ThreadingHTTPServer(('127.0.0.1',0),Static) as server, tempfile.TemporaryDirectory(dir=dest) as tmp:
        root=Path(tmp)
        server.routes=routes
        Thread(target=server.serve_forever,daemon=True).start()
        url=f'http://127.0.0.1:{server.server_port}/'
        if course:
            (root/'course.json').write_bytes((original/'course.json').read_bytes())
            driver=root/'course.cjs'
            driver.write_text(lesson_script())
        else:
            driver=HERE/'short.cjs'
        try:
            cases=['cold','warm'] if work!='recover' else ['cold','repair','eviction','clear','disabled']
            for step in cases:
                print(step,flush=True)
                with (dest/(step+'.json')).open('x') as out,(dest/(step+'.log')).open('x') as err:
                    args=['node',driver,url,step,'lesson']
                    subprocess.run(args,text=True,input=token,stdout=out,stderr=err,check=True,
                                   env=dict(os.environ,PROFILE=str(root/'profile'),TMPDIR=tmp),
                                   timeout=420)
                row=json.loads((dest/(step+'.json')).read_text())
                if not row['ok'] or row['chromium']!='160.0.8195.19':
                    raise ValueError('Browser trial failed')
                stats=row['reuse']
                if step=='cold' and (stats['hits'] or stats['writes']<11):
                    raise ValueError('Invalid cold state')
                if step=='warm' and (stats['hits']<11 or row['bundles'] or stats['rejected']):
                    raise ValueError('No verified reuse')
                if stats['errors']:
                    raise ValueError('Cache errors')
        finally:
            server.shutdown()


if __name__=='__main__':
    os.umask(0o077)
    run(Path(sys.argv[1]),sys.argv[2])

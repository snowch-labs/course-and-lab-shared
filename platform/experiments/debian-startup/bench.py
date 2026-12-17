"""Private loopback trials. No release files are modified."""
import os
import io
import json
from pathlib import Path
import sys
import subprocess
from functools import partial
from threading import Thread
from http.server import ThreadingHTTPServer

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'linux-compare'))
import stage
import run
sys.path.pop(0)


from disk import DISKS


class Handler(run.Handler):
    def send_head(self):
        if self.path in self.server.replacements:
            body = self.server.replacements[self.path]
            self.send_response(200)
            self.send_header('Content-type', self.guess_type(self.path))
            self.send_header('Content-Length',str(len(body)))
            self.end_headers()
            return io.BytesIO(body)
        return super().send_head()


def replace_disk(site, kind, text, replacements):
    disk = Path(os.environ['TRIAL_DISKS'])/(kind+'.sqfs')
    data = disk.read_bytes()
    if stage.sha(data) != DISKS[kind]:
        raise ValueError('Disk pin mismatch')
    for profile in ('base','c-dev'):
        path = site/(profile+'.json')
        original = path.read_bytes()
        info = json.loads(original)
        step = info['chunk']
        parts = []
        for start in range(0,len(data),step):
            part = data[start:start+step]
            replacements[f'/base/{len(parts)}.bin'] = part
            parts.append(stage.sha(part))
        info['base'] = dict(parts=parts,size=len(data))
        new = (json.dumps(info,indent=2,sort_keys=True)+'\n').encode()
        text = stage.once(text,stage.sha(original),stage.sha(new))
        replacements['/'+path.name] = new
    return text


def loader(site, name, replacements):
    stage.verify(site)
    if name == 'stock':
        return None
    text = (site/'profiles.mjs').read_text()
    name, _, kind = name.partition('+')
    if kind:
        text = replace_disk(site,kind,text,replacements)
    if name in ('ahead','single'):
        if kind != 'direct':
            raise ValueError('Unreviewed working set')
        plan = (HERE/'plan.json').read_text().strip()
        extra = stage.once((HERE/'ahead.js').read_text(), 'STARTUP_PARTS', '('+plan+')')
        text = stage.once(text, '  let header;', extra+'  let header;')
        if name == 'single':
            text = stage.once(text,'tsc=reliable','tsc=reliable nr_cpus=1 preempt=none')
        name = 'lean'
    if name in DISKS:
        text = replace_disk(site,name,text,replacements)
    elif name == 'trace':
        text = stage.once(text, 'loglevel=5', 'loglevel=7')
    elif name in ('noacpi','serial','lean','nonpreempt'):
        serial = 'i8042.nokbd i8042.noaux i8042.nopnp'
        options = {'noacpi':'acpi=off', 'serial':serial, 'lean':'acpi=off '+serial,
                   'nonpreempt':'preempt=none'}
        text = stage.once(text,'loglevel=5','loglevel=5 '+options[name])
    elif name == 'sync':
        text = stage.once(text, 'wasm_fn:', 'ir_sync_publication: true, wasm_fn:')
    else:
        raise ValueError(name)
    return text.encode()


def bench(site, name, profile):
    replacements = {}
    data = loader(site, name, replacements)
    handler = partial(Handler, directory=str(site))
    with ThreadingHTTPServer(('127.0.0.1', 0), handler) as server:
        server.replacements = replacements
        server.loader = data
        server.files = {'/' + str(f.relative_to(site)) for f in site.rglob('*') if f.is_file()}
        Thread(target=server.serve_forever,daemon=True).start()
        try:
            url = f'http://127.0.0.1:{server.server_port}/'
            if profile == 'accept':
                script = HERE.parent/'musl-boot/debian/browser.cjs'
                subprocess.run(['node',script,url],check=True,timeout=540)
            else:
                subprocess.run(['node',HERE/'trial.cjs',url,name,profile],check=True,timeout=200)
        finally:
            server.shutdown()


if __name__ == '__main__':
    os.umask(0o077)
    bench(Path(sys.argv[1]).resolve(),sys.argv[2],*sys.argv[3:4] or ['c-dev'])

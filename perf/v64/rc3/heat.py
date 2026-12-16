"""Private paired cold Chromium trials. SPDX-License-Identifier: MIT"""
from functools import partial
from hashlib import sha256
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from threading import Thread


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(old)
    return text.replace(old, new)


def run(site, bench):
    loader = site / 'profiles.mjs'
    original = loader.read_text()
    if sha256(loader.read_bytes()).hexdigest() != '65f780ffa7c8a80f4621f1f36cea301b17c0e9f5d93d122b61d4d30f627ac5a5':
        raise ValueError('Wrong rc.3 loader')
    if sha256(bench.read_bytes()).hexdigest() != 'ba78baf061d28fb87acf8595f50e44386c7ca11ab32f993700397ef19bf5fa12':
        raise ValueError('Wrong benchmark')
    script = once(bench.read_text(), "['cold','warm']", "['cold']")
    script = once(script, 'async function trial(', 'let startTime;\nasync function trial(')
    script = once(script, 'const browser=await chromium.launch', 'startTime=start; const browser=await chromium.launch')
    script = once(script, 'const data = await page.evaluate', 'const setup=Math.round(performance.now()-startTime); const data = await page.evaluate')
    script = once(script, 'return {...data,peakKiB:peak}', 'return {...data,setup,peakKiB:peak}')
    variants = {'default':original, 'early':once(original, 'new V86({', 'new V86({jit_switches:{x64_legacy_heat:5000},')}
    handler = partial(SimpleHTTPRequestHandler, directory=str(site))
    with ThreadingHTTPServer(('127.0.0.1', 0), handler) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        url = f'http://127.0.0.1:{server.server_port}/'
        try:
            for pair in range(5):
                for mode in (list(variants)[::1 if pair%2==0 else -1]):
                    loader.write_text(variants[mode])
                    try:
                        p = subprocess.run(['node','-',url,'c-dev','cold'],input='(function(){'+script+'\n})();',text=True,
                                           stdout=subprocess.PIPE,timeout=240)
                        row = json.loads(p.stdout)
                        if p.returncode or 'error' in row:
                            print(row.get('error','trial failed'),file=sys.stderr)
                            row = {'error':'trial failed'}
                    except (subprocess.TimeoutExpired,ValueError) as exc:
                        row = {'error':type(exc).__name__}
                    print(json.dumps(dict(pair=pair+1,mode=mode,**row)),flush=True)
                    if 'error' in row:
                        raise RuntimeError('Inspect failed trial')
        finally:
            loader.write_text(original)
            server.shutdown()


if __name__ == '__main__':
    import shutil
    with tempfile.TemporaryDirectory() as temp:
        copy = Path(temp)/'site'
        shutil.copytree(sys.argv[1], copy)
        run(copy, Path(sys.argv[2]))

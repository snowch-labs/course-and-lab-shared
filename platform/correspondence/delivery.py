"""Local review trees and anonymous read-only verification. No upload path."""
import hashlib
from html import escape
import json
import rust_terms
from pathlib import Path
import ssl
import tarfile
import rights
import sys
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, build_opener, HTTPSHandler

from assets import STATIC_TERMS, ACK, HERE, LAYERS, PIN, fingerprint

sys.path.insert(0,str(HERE.parent/'profiles'))
import stage

LABEL = 'Licences, build instructions and corresponding source'
VERSION = 'v0.1.0-rc.2-sources.1'
ROOT = 'https://github.com/snowch-labs/course-and-lab-shared/releases/download/'+VERSION+'/'


def names():
    return {k:'complete-offline-release.tar' if k=='offline' else k+'-corresponding-source.tar' for k in LAYERS}


def describe(folder):
    entries = {}
    for layer,name in names().items():
        path = folder/name
        entries[layer] = dict(url=ROOT+name,bytes=path.stat().st_size,sha256=fingerprint(path))
    return dict(runtime=PIN,release=VERSION,assets=entries,approved=False)


def check(record):
    if record['runtime']!=PIN or record['release']!=VERSION or set(record['assets'])!=set(names()):
        raise ValueError('Wrong release or incomplete asset list')
    for key,name in names().items():
        entry = record['assets'][key]
        if entry['url']!=ROOT+name or entry['bytes']<=0 or len(entry['sha256'])!=64:
            raise ValueError('Wrong release link or metadata')
    if record!=json.loads((HERE/'review-lock.json').read_text()):
        raise ValueError('Unreviewed asset')


class Redirects(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        parts = urlsplit(newurl)
        if parts.scheme!='https' or parts.hostname not in {
                'github.com','release-assets.githubusercontent.com','objects.githubusercontent.com'
        } or parts.username or parts.password or parts.port not in (443,None):
            raise ValueError('Unexpected release redirect')
        return super().redirect_request(req,fp,code,msg,headers,newurl)


def anonymous(record,opener=None):
    check(record)
    opener = opener or build_opener(Redirects(), HTTPSHandler(context=ssl.create_default_context()))
    for entry in record['assets'].values():
        h = hashlib.sha256()
        count = 0
        with opener.open(entry['url'],timeout=90) as response:
            if response.status!=200:
                raise ValueError('Unavailable source')
            while block:=response.read(1024*1024):
                count+=len(block)
                h.update(block)
        if count!=entry['bytes'] or h.hexdigest()!=entry['sha256']:
            raise ValueError('Incorrect or inaccessible source')


def preview(archive,folder,root):
    record = describe(folder)
    check(record)
    stage.stage(archive,root)
    index = (root/'index.html').read_text()
    notices = index[index.index('<h2>Notices'):]
    for name in ['obligations.json','NOTICE.txt','packages.json','historic.json','extra.json']:
        (root/name).write_bytes((HERE/name).read_bytes())
    (root/'sources.json').write_text(json.dumps(record,indent=2)+'\n')
    head = '''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>body{font:1.05rem/1.55 system-ui;margin:2rem auto;padding:0 1rem;max-width:54rem;overflow-wrap:anywhere}
button{padding:.6rem;font:inherit}a{color:#174981}a:focus-visible,button:focus-visible{outline:3px solid #b94e00}
section{padding-block:1rem;border-top:1px solid #888}pre{white-space:pre-wrap;overflow-wrap:anywhere}</style>
<title>Browser Linux source review</title><h1>Browser Linux v0.1.0-rc.2</h1>
<p>Private review. Proposed download links are unpublished. Distribution remains blocked.</p>'''
    # Read only exact reviewed members from the already digest-checked base asset.
    pins = json.loads((HERE/'copyright-lock.json').read_text())
    rights.validate(pins)
    pins.update(rust_terms.pins())
    pins.update({path:entry[2] for path,entry in rights.notices().items()})
    (root/'licences/incorporated').mkdir()
    local = '<h2>Additional copyright records</h2><ul>'
    with tarfile.open(folder/names()['base'],'r:') as tar:
        for name,pin in pins.items():
            data = tar.extractfile(name).read()
            if hashlib.sha256(data).hexdigest()!=pin:
                raise ValueError(name)
            (root/name).write_bytes(data)
            local += f'<li><a href="{name}">{escape(Path(name).stem)}</a></li>'
    local += '</ul><h2>Static programs and library terms</h2><ul>'
    for path,pin in STATIC_TERMS.items():
        if stage.digest(root/path)!=pin:
            raise ValueError('Missing or changed terms '+path)
        local += f'<li><a href="{path}">{escape(Path(path).name)}</a></li>'
    local += '</ul>'
    (root/'BUILD.txt').write_bytes((HERE/'BUILD.txt').read_bytes())
    local += '<a href="BUILD.txt">Correction build and relinking instructions</a>'
    launches = ''
    for profile,source in [('base','base'),('c-dev','complete')]:
        item = record['assets'][source]
        launches += f'''<section><h2>{profile}</h2><button data-profile="{profile}">Launch Linux ({profile})</button>
<p><a href="licences.html">{LABEL}</a></p>
<a href="{item['url']}">Download {source} corresponding source ({item['bytes']:,} bytes)</a></section>'''
    credits = '<pre>'+escape((HERE/'NOTICE.txt').read_text())+'</pre>'
    (root/'index.html').write_text(head+launches+'<p role="status"></p>'+credits+
                                  '<script type="module" src="./launch.mjs"></script></html>')
    (root/'launch.mjs').write_bytes((HERE/'launch.mjs').read_bytes())
    links = ''.join(f'<p><a href="{item["url"]}">{key} ({item["bytes"]:,} bytes)</a><br>SHA-256 <code>{item["sha256"]}</code></p>'
                    for key,item in record['assets'].items())
    (root/'licences.html').write_text(head+credits+f'<h2>{VERSION}</h2>'+links+
        '<p>Use the supplement with the unmodified original release. The C supplement requires base. '
        'Use complete for standalone sources. Use offline for sources and binaries.</p>'
        '<a href="obligations.json">Open obligations</a> · <a href="packages.json">Package mapping</a> · '
        '<a href="historic.json">Historical sources</a> · <a href="extra.json">Additional sources</a> · '
        '<a href="sources.json">Download inventory</a> · <a href="SHA256SUMS">Site checksums</a>'+local+notices)
    (root/'SHA256SUMS').write_text(stage.inventory(root))
    print('Review bytes',sum(p.stat().st_size for p in root.rglob('*') if p.is_file()))


if __name__=='__main__':
    preview(*map(Path,sys.argv[1:]))

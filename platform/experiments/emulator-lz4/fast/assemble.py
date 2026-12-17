# SPDX-License-Identifier: MIT
"""Deterministic, private candidate assembly. Never modify the input site."""
from pathlib import Path
import hashlib
import json
import os
from fast import HERE,build,once

def digest(data):
    return hashlib.sha256(data).hexdigest()

def assemble(site):
    out={}
    text=build(site,out).decode()
    m=json.loads(out['/c-dev.json'])
    lengths={}
    for filename,pin in m['files'].items():
        key='/'+filename
        data=out[key] if key in out else (site/filename).read_bytes()
        if digest(data)!=pin:
            raise ValueError('Runtime file drift')
        lengths[pin]=len(data)
    prelude=(HERE/'cache.mjs').read_text().replace('export function createStore','function createStore')
    prelude+='\nconst store=createStore("'+digest(out['/c-dev.json'])+'");\n'
    prelude+='const assetSizes='+json.dumps(lengths,sort_keys=True)+';\n'
    prelude+='export const enableReuse=store.enable, clearReuse=store.clear, reuse=store.stats;\n'
    # Original manifests, fetched and authenticated on every boot, are never cached.
    text=once(text,"  const file = name => read(new URL(name, url), manifest.files[name]);","""
  const file = name => {
    const pin=manifest.files[name];
    return store.verified(pin,assetSizes[pin],()=>download(new URL(name,url)),
      async data=>{await check(data,pin);return data;});
  };""")
    text=once(text,'  return read(url,pin,size);',"""  return store.verified(pin,size,()=>download(url),
    async data=>{await check(data,pin);return data;});""")
    text=once(text,'async function read(url, expected, size) {',"""async function download(url) {
  const response=await fetch(url,{redirect:'error',credentials:'same-origin',cache:'no-store'});
  if(response.status!==200 || response.redirected)throw Error('Invalid asset response');
  return response.arrayBuffer();
}

async function read(url, expected, size) {""")
    text=once(text,"  const response=await fetch(new URL(spec.path,root),{redirect:'manual',credentials:'same-origin'});",
              """  const items=await store.verified(spec.sha256,spec.bytes,async()=>{
  const response=await fetch(new URL(spec.path,root),{redirect:'manual',credentials:'same-origin',cache:'no-store'});""")
    text=once(text,'  const items=await unpack(await response.arrayBuffer(),spec,m);',"""  return response.arrayBuffer();
  },body=>unpack(body,spec,m));
  if(items===null)return;""")
    text=once(text,'    marks.unavailable++;\n    return;\n  }\n  if(response.status','    marks.unavailable++;\n    return null;\n  }\n  if(response.status')
    out['/profiles.mjs']=(prelude+text).encode()
    return out

def inventory(site,out):
    files={}
    manifest=json.loads(out['/c-dev.json'])
    for name in manifest['files']:
        if '/'+name not in out:
            files['/'+name]=(site/name).read_bytes()
    files.update({k:v for k,v in out.items() if not k.startswith('/base/')})
    for group in ['base','c-dev']:
        spec=manifest[group]
        for i,pin in enumerate(spec['parts']):
            name=f'/{group}/{i}.bin'
            data=out[name] if name in out else (site/name[1:]).read_bytes()
            if digest(data)!=pin or len(data)!=min(manifest['chunk'],spec['size']-i*manifest['chunk']):
                raise ValueError('Unexpected block')
    return {key:{'bytes':len(data),'sha256':digest(data)} for key,data in sorted(files.items())}

def verified(site):
    out=assemble(site)
    if inventory(site,out)!=json.loads((HERE/'inventory.json').read_text()):
        raise ValueError('Candidate differs from reviewed inventory')
    return out

if __name__=='__main__':
    site=Path(os.environ['SITE'])
    a=assemble(site)
    b=assemble(site)
    if a!=b:
        raise ValueError('Different private builds')
    print(json.dumps(inventory(site,a),sort_keys=True,indent=2))

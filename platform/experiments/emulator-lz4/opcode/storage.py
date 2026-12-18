# SPDX-License-Identifier: MIT
"""Private, deterministic C layer repacks. Never edit the input site or mount an image."""
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
MANIFEST = '90554de165301ea5e4105935060c0e01f8dc8da981ed52808a87db4ab3128b87'
TOOLS = {'mksquashfs':'ea9ac9b6697186082d68b88cb20a747bc981bfbb6cf383233eb22532bf53d0ec',
         'unsquashfs':'1ecc68e64fbc975c0b1959cbf21cefb4c2376b0bcc5cec695f757b60165aae1e'}
EXTRA = ['x86_64-linux-gnu-as','x86_64-linux-gnu-ld.bfd','collect2','libbfd-2.40-system.so']


def digest(data):
    return hashlib.sha256(data).hexdigest()


def validated(file, pin):
    data=file.read_bytes()
    if digest(data)!=pin:
        raise ValueError('Unexpected input '+file.name)
    return data


@contextmanager
def memory():
    with os.fdopen(os.memfd_create('disk'),'w+b') as file:
        yield file, f'/proc/{os.getpid()}/fd/{file.fileno()}'


def export(tool, source, file, path):
    subprocess.run([tool,'-processors','1','-no-progress','-pf',path,source],
                   stdout=subprocess.DEVNULL,check=True)
    file.seek(0)
    return hashlib.file_digest(file,'sha256').hexdigest()


def flags(n):
    if n not in (18,19,20):
        raise ValueError('Unknown storage trial')
    args=['-b','65536' if n==18 else '131072']
    files=[] if n==18 else ['cc1']
    if n==20:
        files+=EXTRA
    for file in files:
        args+=['-true-action','uncompressed@name('+file+')']
    return args


TARGETS=['usr/lib/gcc/x86_64-linux-gnu/12/cc1','usr/bin/'+EXTRA[0],'usr/bin/'+EXTRA[1],
         'usr/lib/gcc/x86_64-linux-gnu/12/collect2','usr/lib/x86_64-linux-gnu/'+EXTRA[3]]


def materialize(tree, root, n):
    # Actions run on real inputs before pseudo-files are added.
    # Only write the five pinned paths, never arbitrary archive names.
    if n==18:
        return []
    targets=TARGETS[:1 if n==19 else 5]
    entries={}
    directories={str(p) for name in targets for p in Path(name).parents if str(p)!='.'}
    skip=[]
    tree.seek(0)
    while True:
        pos=tree.tell()
        line=tree.readline(4096)
        if line==b'#\n':
            break
        if not line or not line.endswith(b'\n'):
            raise ValueError('Unexpected pseudo entry')
        fields=line.split()
        name=fields[0].decode()
        if name in directories:
            if fields[1:]!=[b'D',b'0',b'755',b'0',b'0']:
                raise ValueError('Unexpected target directory')
            skip.append(pos)
        if name in targets:
            if name in entries or fields[1]!=b'R' or len(fields)!=9:
                raise ValueError('Invalid compiler target')
            entries[name]=(pos,int(fields[3],8),int(fields[6]),int(fields[7]))
    if set(entries)!=set(targets) or tree.readline()!=b'# START OF DATA - DO NOT MODIFY\n' or tree.readline()!=b'#\n':
        raise ValueError('Missing pseudo data')
    start=tree.tell()
    for name,(pos,mode,size,offset) in entries.items():
        child=root/name
        child.parent.mkdir(parents=True,exist_ok=True)
        for parent in child.parents:
            if parent==root:
                break
            parent.chmod(0o755)
        tree.seek(start+offset)
        body=tree.read(size)
        if len(body)!=size:
            raise ValueError('Incomplete compiler target')
        child.write_bytes(body)
        child.chmod(mode)
        tree.seek(pos)
        tree.write(b'#')
    # Comment out duplicate directory records without moving file data.
    for pos in skip:
        tree.seek(pos)
        tree.write(b'#')
    tree.flush()
    return targets


def pack(site, n):
    tools={}
    for name,pin in TOOLS.items():
        path=Path(shutil.which(name)).resolve()
        validated(path,pin)
        tools[name]=path
    manifest=json.loads(validated(site/'c-dev.json',MANIFEST))
    with memory() as (tree,pseudo):
        with memory() as (disk,source):
            for i,pin in enumerate(manifest['c-dev']['parts']):
                disk.write(validated(site/'c-dev'/f'{i}.bin',pin))
            disk.flush()
            tree_pin=export(tools['unsquashfs'],source,tree,pseudo)
        with tempfile.TemporaryDirectory(dir=os.environ['BUILDS']) as tmp:
            root=Path(tmp)
            (root/'empty').mkdir()
            targets=materialize(tree,root/'empty',n)
            out=root/'trial.sqfs'
            # Match the reviewed filesystem root inside the image only.
            # The host temporary directory remains private.
            args=[tools['mksquashfs'],root/'empty',out,'-pf',pseudo,'-comp','lz4','-Xhc',
                  '-noappend','-no-xattrs','-no-exports','-always-use-fragments','-all-root',
                  '-mkfs-time','0','-all-time','0','-processors','3','-no-progress','-quiet',
                  '-reproducible','-root-mode','0777']
            result=subprocess.run(args+flags(n),check=True,stdout=subprocess.PIPE,text=True)
            expected=[f'/{name}=uncompressed@name({Path(name).name})=True' for name in targets]
            if sorted(result.stdout.splitlines())!=sorted(expected):
                raise ValueError('Unexpected uncompressed files')
            tree.truncate(0)
            tree.seek(0)
            if export(tools['unsquashfs'],out,tree,pseudo)!=tree_pin:
                raise ValueError('Expanded tree drift')
            return out.read_bytes(),tree_pin


def inspect(site, n):
    first,tree=pack(site,n)
    data,second=pack(site,n)
    if first!=data or tree!=second:
        raise ValueError('Non-reproducible C disk')
    return dict(size=len(first),sha256=digest(first),tree=tree)


def install(n,text,replacements,site,stage):
    disk,tree=pack(site,n)
    spec=json.loads((HERE/'disks.json').read_text())[str(n)]
    if dict(size=len(disk),sha256=digest(disk),tree=tree)!=spec:
        raise ValueError('Unreviewed disk')
    before=replacements['/c-dev.json']
    info=json.loads(before)
    parts=[]
    for i in range(0,len(disk),info['chunk']):
        block=disk[i:i+info['chunk']]
        replacements[f'/c-dev/{len(parts)}.bin']=block
        parts.append(digest(block))
    info['c-dev']=dict(size=len(disk),parts=parts)
    after=(json.dumps(info,indent=2,sort_keys=True)+'\n').encode()
    replacements['/c-dev.json']=after
    return stage.once(text,digest(before),digest(after))


if __name__=='__main__':
    os.umask(0o077)
    site=Path(os.environ['SITE'])
    outputs={str(n):inspect(site,n) for n in [18,19,20]}
    if len({r['tree'] for r in outputs.values()})!=1 or len({r['sha256'] for r in outputs.values()})!=3:
        raise ValueError('Inconsistent contents or ineffective repack')
    print(json.dumps(outputs,indent=2))

"""Apply reviewed security inputs after checking the frozen guest transformation."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
PLATFORM = HERE.parents[1]
sys.path.insert(0, str(PLATFORM/'c-dev'))
sys.path.insert(0, str(PLATFORM/'experiments/musl-boot/minimal'))
import layer
from layer import build, require
from image import records

ABI = '6.1.0-59-amd64'
VERSION = '6.1.195-1'
KERNEL = 'linux-image-'+ABI
HEADERS = 'linux-libc-dev'
FIX = '90921df445d34a802175cb32e929ff93b3d5037ed25342abd55980e2e217622b'
WASM = 'b43a4c824d0c6f08965de0f2eb679e7da0a2d52c39617f76f4f6ccc131203b35'
NOTICE = 'b747c37629e008bbb10bf2d44c5bb6e014ce2dde36b9ef1dc81e1425417c24bf'
LOCK = json.loads((HERE/'security.json').read_bytes())
PINS = {Path(k).name:v for k,v in LOCK.items()}


def deb(name):
    return name+'_'+VERSION+'_amd64.deb'


def inputs(cache):
    urls = {Path(path).name:['https://deb.debian.org/debian-security/'+path,
            'https://snapshot.debian.org/archive/debian-security/20261216T161001Z/'+path]
            for path in LOCK}
    urls['zstd.patch'] = ['https://github.com/facebook/zstd/commit/0c9d297531a9f15a717ff24604afc0843b3b1427.patch']
    for name,pin in {**PINS,'zstd.patch':FIX}.items():
        path = cache/name
        if not path.exists():
            for url in urls[name]:
                result = subprocess.run(['curl','-fsSL','--proto','=https','--proto-redir','=https',
                                         '--retry','3',url,'-o',path])
                if not result.returncode:
                    break
                path.unlink(missing_ok=True)
        require(not path.is_symlink() and build.sha256(path)==pin,'Unverified input '+name)


def update_record(row):
    if row['disk']=='kernel':
        row.update(package=KERNEL,version=VERSION,sha256=PINS[deb(KERNEL)],
                   incorporated={'Built-Using':'linux (= '+VERSION+')'},
                   descriptor='licences/sources/linux-signed-amd64_6.1.195+1.dsc',
                   notice='licences/notices/'+KERNEL)
    elif row['package']==HEADERS:
        row.update(version=VERSION,sha256=PINS[deb(HEADERS)],
                   descriptor='licences/c-dev/sources/linux_'+VERSION+'.dsc')


def boot(old, modules):
    pending = list(modules)
    output = bytearray()
    for name,header,data in records(old):
        if name.endswith('.ko'):
            path, data = pending.pop(0)
            require(name.split('-',1)[1]==Path(path).name, 'Changed boot module order')
            header = header[:54]+f'{len(data):08x}'.encode()+header[62:]
        output.extend(header+data+bytes(-len(data)%4))
    require(len(modules)==14 and not pending, 'Incomplete boot modules')
    return bytes(output)


def update_base(web, root, package, out):
    kernel = {p:(k,m,b) for p,k,m,b in build.read_deb(package)}
    (web/'linux.bin').write_bytes(kernel['boot/vmlinuz-'+ABI][2])
    order = build.module_order(kernel,ABI,layer.BASE['boot_modules']['names'])
    initrd = web/'boot.cpio'
    initrd.write_bytes(boot(initrd.read_bytes(), [(p,kernel[p][2]) for p in order]))
    selected = build.select_modules(kernel,ABI,layer.BASE['modules'])
    old = root/'lib/modules/6.1.0-58-amd64'
    require({str(p.relative_to(old/'kernel')) for p in old.rglob('*.ko')}==set(selected),
            'Review changed module selection')
    shutil.rmtree(old)
    prefix = 'lib/modules/'+ABI+'/'
    files = {'root/'+prefix+name:kernel[prefix+name][2] for name in
             ['kernel/'+p for p in selected]+['modules.builtin','modules.builtin.modinfo','modules.order']}
    # Generate indexes with the guest kmod and its pinned shared libraries.
    base = {}
    for p in [root/'bin/kmod',*(p for d in build.libdirs() for p in (root/d).glob('*.so*'))]:
        rel = str(p.relative_to(root))
        if p.is_symlink():
            base[rel] = ('l',0o777,os.readlink(p))
        elif p.is_file():
            base[rel] = ('f',0o755,p.read_bytes())
    for rel in list(base):
        build.add_parents(base,rel)
    _, generated = build.run_guest_program([base],'bin/kmod',
                        ['depmod','-b','@SCRATCH@/root',ABI],files)
    files.update({p:v for p,v in generated.items() if p.startswith('root/'+prefix+'modules.')})
    require('root/'+prefix+'modules.dep.bin' in files,'No module index')
    for name,data in files.items():
        path = root/name[5:]
        path.parent.mkdir(mode=0o755,parents=True,exist_ok=True)
        path.write_bytes(data)
    subprocess.run(['mksquashfs',root,out,'-comp','xz','-Xbcj','x86','-noappend',
                    '-no-xattrs','-no-exports','-always-use-fragments','-all-root',
                    '-mkfs-time','0','-all-time','0','-processors','2','-no-progress'],check=True)
    return kernel['usr/share/doc/'+KERNEL+'/copyright'][2]


def update_c(cache, original, work, out):
    packages = json.loads(layer.checked(layer.LOCK,layer.LOCK_SHA).read_bytes())['packages']
    for pkg in packages:
        if pkg['name']==HEADERS:
            pkg['sha256'] = PINS[deb(HEADERS)]
            path = cache/deb(HEADERS)
        else:
            path = original/pkg['sha256']
        require(not path.is_symlink() and build.sha256(path)==pkg['sha256'], 'Wrong C input '+pkg['name'])
        (work/pkg['sha256']).symlink_to(path.resolve())
    image = layer.assemble(packages,work)
    require(b'#define LINUX_VERSION_CODE 393667' in image['usr/include/linux/version.h'][2].splitlines(),
            'Unexpected Linux headers')
    build.write_squashfs(image,out,'lz4')
    return image['usr/share/doc/linux-libc-dev/copyright'][2]


def chunks(web, manifest, key, path):
    parts = []
    with path.open('rb') as stream:
        while block := stream.read(manifest['chunk']):
            (web/key/f'{len(parts)}.bin').write_bytes(block)
            parts.append(hashlib.sha256(block).hexdigest())
    manifest[key] = dict(size=path.stat().st_size,parts=parts)


def verify(web):
    data = json.loads((web/'c-dev.json').read_bytes())
    require({k:v for k,v in data.items() if k!='c-dev'}==json.loads((web/'base.json').read_bytes()),
            'Profile mismatch')
    for name,pin in {'v86.wasm':WASM,
                     'linux.bin':'43da7e5579303db485796e71477ea81f2e31534445fbfdbb82b27f38f6ca72c2',
                     'boot.cpio':'6b8110131063c65159ef048f40b28d1babdacff96c662a6d0a41105c438b7738'}.items():
        require(build.sha256(web/name)==data['files'][name]==pin,'Unreviewed '+name)
    for name,pin in {'base':'fe8dbf42385f2b83bde4762b6ecd8180ed7121fa9f4ef7fbed76870aca80a249',
                     'c-dev':'2d95495d536a699b957ffe9eb4751b0b824c540ae334b529d6680f4af5b93b59'}.items():
        digest = hashlib.sha256()
        length = 0
        for i,expected in enumerate(data[name]['parts']):
            block = (web/name/f'{i}.bin').read_bytes()
            require(hashlib.sha256(block).hexdigest()==expected,'Bad chunk')
            length += len(block)
            digest.update(block)
        require(length==data[name]['size'] and digest.hexdigest()==pin,'Unreviewed '+name+' disk')


def transform(disk,cache,original,wasm):
    os.umask(0o022)
    inputs(cache)
    require(build.sha256(wasm)==WASM,'Wrong emulator')
    subprocess.run(['sha256sum','--strict','-c',PLATFORM/'experiments/musl-boot/debian/outputs.sha256'],
                   cwd=disk,check=True)
    web = disk/'refreshed'
    shutil.copytree(disk/'web',web,ignore=shutil.ignore_patterns('base','c-dev'))
    shutil.copyfile(wasm,web/'v86.wasm')
    manifest = json.loads((web/'c-dev.json').read_bytes())
    with tempfile.TemporaryDirectory(dir=disk) as tmp:
        work = Path(tmp)
        root = work/'root'
        subprocess.run(['unsquashfs','-no-xattrs','-no-progress','-processors','2',
                        '-d',root,disk/'modified'],check=True)
        (disk/KERNEL).write_bytes(update_base(web,root,cache/deb(KERNEL),work/'base'))
        (disk/HEADERS).write_bytes(update_c(cache,original,work,work/'c-dev'))
        for profile in ('base','c-dev'):
            (web/profile).mkdir()
            chunks(web,manifest,profile,work/profile)
            print(profile,build.sha256(work/profile),flush=True)
    manifest['files'] = {k:build.sha256(web/k) for k in manifest['files']}
    loader = web/'profiles.mjs'
    text = loader.read_text()
    for profile in ('base','c-dev'):
        path = web/(profile+'.json')
        old = build.sha256(path)
        require(text.count(old)==1, 'Unexpected loader')
        data = manifest if profile=='c-dev' else {k:v for k,v in manifest.items() if k!='c-dev'}
        path.write_text(json.dumps(data,sort_keys=True)+'\n')
        text = text.replace(old,build.sha256(path))
    loader.write_text(text)
    verify(web)


if __name__=='__main__':
    if len(sys.argv)==2:
        inputs(Path(sys.argv[1]))
    else:
        transform(*map(Path,sys.argv[1:]))

"""Rebuild and compare the two installed static ELF files on Debian amd64."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
TOOLS = ('gcc-12 cpp-12 binutils-x86-64-linux-gnu libbinutils libctf0 libctf-nobfd0 '
         'libgcc-12-dev libjansson4 libisl23 libmpfr6 libmpc3 linux-libc-dev').split()


def digest(path):
    with path.open('rb') as handle:
        return hashlib.file_digest(handle,'sha256').hexdigest()


def checked(path, pin):
    if digest(path)!=pin:
        raise ValueError('Unverified input '+path.name)
    return path


def run(work, sources, cache, historical=False):
    records = {r['package']:r for r in json.loads((HERE/'packages.json').read_text())}
    dev = json.loads((HERE/'dev.json').read_text())
    result = {}
    for name,libc,program in [('tini','proposed','tini-static'),('busybox-static','u14','busybox')]:
        row = records[name]
        original = checked(work/program,row['elf'])
        pin = dev[libc]
        sysroot = Path(tempfile.mkdtemp(dir=work,prefix='compare-'))
        packages = [checked(cache/records[key]['sha256'],records[key]['sha256']) for key in TOOLS]
        if historical:
            headers = {'tini-static':('137.deb','0fc664e6e81677598e8bfa41cf377ebd353a6e50ad2099bc4603b9f66c9b854b'),
                       'busybox':('159.deb','117349f98e0d9c4522bf1b8f33c6239ab9c4c5904c56f6379be3eb790a97e7dc')}
            filename,header_pin = headers[program]
            packages[TOOLS.index('linux-libc-dev')] = checked(work/filename,header_pin)
            if program=='busybox':
                packages.append(checked(work/'dwz.deb','f0195c15a88006df2b64e027a33a9b63b51d4c0d19b59a557d5694ab4f7f0cd7'))
        packages.append(checked(work/Path(pin['url']).name,pin['sha256']))
        for deb in packages:
            subprocess.run(['dpkg-deb','-x',deb,sysroot],check=True)
        for tool in ('ld','as','strip','ar','nm','objcopy','objdump','readelf','size'):
            (sysroot/'usr/bin'/tool).symlink_to('x86_64-linux-gnu-'+tool)
        dsc = sources/Path(row['descriptor']).name
        # All original descriptors and tar parts are verified against the
        # reviewed release inventory before invoking dpkg-source.
        manifest = (work/'archive-SHA256SUMS').read_bytes()
        if hashlib.sha256(manifest).hexdigest()!=(HERE/'archive-inventory.sha256').read_text().strip():
            raise ValueError('Wrong release inventory')
        pins = dict(line.split('  ',1)[::-1] for line in manifest.decode().splitlines())
        checked(dsc,pins[row['descriptor']])
        for sha,file in re.findall(r'^ ([0-9a-f]{64}) +\d+ (\S+)$',dsc.read_text(),re.M):
            if Path(file).name!=file or pins['licences/sources/'+file]!=sha:
                raise ValueError(file)
            checked(sources/file,sha)
        subprocess.run(['dpkg-source','--no-check','-x',dsc,'source'],cwd=sysroot,check=True)
        subprocess.run(['bash',HERE/'compare.sh',program,original,'historical' if historical else 'standard'],cwd=sysroot,check=True)
        rebuilt = sysroot/'rebuilt'
        if program=='tini-static' and original.read_bytes()!=rebuilt.read_bytes():
            raise ValueError('tini differs')
        info = {'installed':row['elf'],'rebuilt':digest(rebuilt),'libc_dev':pin['sha256']}
        if program=='busybox':
            if (sysroot/'original.compare').read_bytes()!=(sysroot/'rebuilt.compare').read_bytes():
                raise ValueError('BusyBox differs outside diagnostic metadata')
            info['excluding_build_id_and_debuglink'] = digest(sysroot/'rebuilt.compare')
        text = (sysroot/'map').read_text()
        inputs = {}
        for archive,member in re.findall(r'^([^\n(]+?\.a)\(([^)]+)\)',text,re.M):
            path = Path(archive.strip())
            if not path.is_absolute():
                continue
            if not path.resolve().is_relative_to(sysroot):
                raise ValueError('Unexpected external archive '+str(path))
            inputs.setdefault(path.name,set()).add(member)
        if not {'libc.a','libgcc.a','libgcc_eh.a'} <= set(inputs):
            raise ValueError('Incomplete static link map')
        info['archive_members'] = {k:sorted(v) for k,v in inputs.items()}
        if historical:
            if original.read_bytes()!=rebuilt.read_bytes():
                raise ValueError('Historical output differs '+program)
            if program=='busybox':
                symbol, = sysroot.glob('*.debug')
                info['debug'] = digest(checked(symbol,'440ddddddbc22667355c080a9a2689e612f52f0c947d3369be42750e25c6ca00'))
            info['linux-libc-dev'] = header_pin
        result[program] = info
    (work/('historical-rebuild.json' if historical else 'rebuild.json')).write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')


if __name__=='__main__':
    run(*(Path(p).resolve() for p in sys.argv[1:]))

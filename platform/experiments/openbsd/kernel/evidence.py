"""Private OpenBSD kernel evidence. The output is incomplete by design."""
from collections import defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import re
import struct
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import build

MICRO = 'sys/dev/microcode/'
RGE = 'sys/dev/pci/if_rgereg.h'
MACROS = {'mac_r25_mcu': 'MAC_R25_MCU', 'mac_r25b_mcu': 'MAC_R25B_MCU',
          'mac_r25d_1_mcu': 'MAC_R25D_MCU'}
AIC = MICRO + 'aic7xxx/'
ARRAYS = [
    *((MICRO + f'isp/asm_{n}.h', f'isp_{n}_risc_code', 4 if n in (2400, 2500) else 2)
      for n in (1040, 1080, 12160, 2100, 2200, 2300, 2400, 2500)),
    *((MICRO + 'adw/adwmcode.c', 'adw_asc' + n + '_mcode', 1)
      for n in ('3550', '38C0800', '38C1600')),
    *((AIC + n + '_seq.h', 'seqprog', 1) for n in ('aic7xxx', 'aic79xx')),
    *((RGE, name, 2) for name in [*MACROS, 'mac_r25d_2_mcu', 'mac_r26_1_mcu',
                                  'mac_r26_2_mcu', 'mac_r27_mcu']),
    *((f'sys/dev/wsfont/spleen{n}.h', f'spleen{n}_data', 1)
      for n in ('8x16', '12x24', '16x32', '32x64')),
]
REQUIRED = {p for p, _, _ in ARRAYS} | {
    'sys/dev/pci/if_rge.c', 'sys/isofs/cd9660/cd9660_vfsops.c',
    *(AIC + n + ext for n in ('aic7xxx', 'aic79xx') for ext in ('.seq', '.reg')),
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def symbols(kernel):
    # Only called on the authenticated amd64 ELF. Read .symtab using its
    # own section links so duplicate local names never overwrite one another.
    offset = struct.unpack_from('<Q', kernel, 40)[0]
    length, number = struct.unpack_from('<HH', kernel, 58)
    sections = [struct.unpack_from('<IIQQQQIIQQ', kernel, offset + i * length)
                for i in range(number)]
    table, = [s for s in sections if s[1] == 2]
    strings = sections[table[6]][4]
    functions = set()
    data = defaultdict(list)
    targets = {symbol for _, symbol, _ in ARRAYS}
    for i in range(table[4], table[4] + table[5], table[9]):
        name, kind, _, index, vaddr, size = struct.unpack_from('<IBBHQQ', kernel, i)
        start = strings + name
        key = kernel[start:kernel.index(b'\0', start)].decode('ascii')
        if kind & 15 == 2 and index:
            functions.add(key)
        if key in targets and kind & 15 == 1 and index:
            section = sections[index]
            rel = vaddr - section[3]
            if section[1] != 1 or rel < 0 or rel + size > section[5]:
                raise ValueError(key)
            pos = section[4] + rel
            data[key].append((pos, kernel[pos:pos+size]))
    return functions, data


def match(source, symbol, width, candidates):
    if symbol in MACROS:
        source = source.replace(b'\\\n', b' ')
        pattern = rb'#define\s+' + MACROS[symbol].encode() + rb'\s+([^\n]+)'
    else:
        pattern = rb'\b' + symbol.encode() + rb'\[\]\s*=\s*\{(.*?)^\}\s*[;,]'
    found = []
    for m in re.finditer(pattern, source, re.S | re.M):
        body = re.sub(rb'/\*.*?\*/', b'', m[1], flags=re.S)
        if re.sub(rb'0x[0-9a-fA-F]+|[{},\s]', b'', body):
            raise ValueError('Unexpected initializer syntax for ' + symbol)
        encoded = b''.join(int(n, 16).to_bytes(width, 'little')
                           for n in re.findall(rb'0x[0-9a-fA-F]+', body))
        found.extend((pos, data) for pos, data in candidates if data == encoded and data)
    if len(found) != 1:
        raise ValueError('Expected one exact byte match for ' + symbol)
    pos, data = found[0]
    candidates.remove(found[0])
    return dict(symbol=symbol, offset=pos, size=len(data), sha256=sha(data))


def comments(src):
    blocks = re.findall(rb'/\*.*?\*/|^//[^\n]*', src, re.S | re.M)
    return b'\n'.join(x for x in blocks if re.search(
        rb'copyright|redistribution|advertising materials|permission to use|spdx-license|public domain', x, re.I))


def scan(archive, functions):
    inputs, candidates = {}, {}
    with tarfile.open(archive, 'r|gz') as stream:
        for item in stream:
            name = item.name
            required = name in REQUIRED
            if not item.isfile() or not (required or name.endswith('.c')):
                continue
            if name.startswith('sys/arch/') and not name.startswith('sys/arch/amd64/'):
                continue
            src = stream.extractfile(item).read()
            if required:
                if name in inputs:
                    raise ValueError(name)
                inputs[name] = src
            names = set(re.findall(rb'^([a-zA-Z0-9_]+)\(', src, re.M))
            shared = sorted(functions.intersection(x.decode() for x in names))
            if len(shared) >= 4 or required:
                notice = comments(src)
                candidates[name] = dict(sha256=sha(src), matching_names=shared,
                                        notice=notice, advertising=b'advertising' in notice.lower())
    if inputs.keys() != REQUIRED:
        raise ValueError(REQUIRED - inputs.keys())
    return inputs, candidates


def evidence(root, site):
    build.verify(root, direct=True)
    build.check(site / 'kernel.bin', build.KERNEL_GZIP)
    kernel = (root / 'bsd').read_bytes()
    if gzip.decompress((site / 'kernel.bin').read_bytes()) != kernel:
        raise ValueError('Kernel mismatch')
    functions, arrays = symbols(kernel)
    inputs, records = scan(root / 'sys.tar.gz', functions)
    rows = [dict(path=path, **match(inputs[path], sym, width, arrays[sym]))
            for path, sym, width in ARRAYS]
    if any(arrays.values()):
        raise ValueError('Unaccounted duplicate array')
    draft = bytearray(b'PRIVATE INCOMPLETE REVIEW MATERIAL - DO NOT DISTRIBUTE\n')
    for path, entry in sorted(records.items()):
        text = entry.pop('notice')
        entry['notice_sha256'] = sha(text) if text else None
        if text:
            draft.extend(b'\n' + path.encode() + b'\n' + text + b'\n')
        elif path in REQUIRED and not path.endswith('_seq.h'):
            raise ValueError('Missing notice ' + path)
    revisions = {}
    for chip in ('aic79xx', 'aic7xxx'):
        generated = inputs[AIC + chip + '_seq.h']
        for suffix in ('.reg', '.seq'):
            name = chip + suffix
            version = re.escape(name.encode()) + rb',v ([0-9.]+) '
            revisions[name] = dict(header=re.search(version, generated)[1].decode(),
                                   source=re.search(version, inputs[AIC + name])[1].decode())
    return dict(status='HOLD', kernel=sha(kernel), arrays=rows,
                sequencer_revisions=revisions,
                candidates=records, draft_sha256=sha(draft)), bytes(draft)


# Independently review all drift before changing the evidence identity.
EXPECTED = '747c2a60a56e3e010d5d006418a321a7e3089b81077db8d5bb55fde96f829762'


def check_review(data, draft):
    if sha(data) != EXPECTED:
        raise ValueError('Kernel review inventory changed')
    record = json.loads(data)
    if record['status'] != 'HOLD' or sha(draft) != record['draft_sha256']:
        raise ValueError('Kernel review comments changed')


def main(root, site, dest):
    if dest.resolve().is_relative_to(ROOT.parents[2]):
        raise ValueError('Keep private evidence outside the checkout')
    record, draft = evidence(root, site)
    data = (json.dumps(record, sort_keys=True, indent=2) + '\n').encode()
    check_review(data, draft)
    dest.mkdir(mode=0o700, exist_ok=False)
    (dest / 'review.json').write_bytes(data)
    (dest / 'candidate-comments.txt').write_bytes(draft)
    check_review((dest / 'review.json').read_bytes(), (dest / 'candidate-comments.txt').read_bytes())
    print('HOLD', sha(data), 'private review only')


if __name__ == '__main__':
    if len(sys.argv) != 5 or sys.argv[1] != '--private-review':
        sys.exit('Distribution blocked. Use --private-review INPUTS DIRECT_SITE NEW_OUTSIDE_DIRECTORY')
    main(*map(Path, sys.argv[2:]))

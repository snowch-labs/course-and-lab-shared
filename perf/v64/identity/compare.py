"""Local-only analysis of trusted v64 v11 captures. Export no page contents."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess
import sys


def inspect(work, number):
    name = f'donor{number}'
    meta = json.loads((work / (name+'.json')).read_text())
    data = (work / 'sites/course/linux' / (name+'.bin')).read_bytes()
    if len(data) != meta['size'] or sha256(data).hexdigest() != meta['sha']:
        raise ValueError('Unverified capture')
    magic, version, limit, length, _, memory, packed, _ = struct.unpack_from('<8I', data)
    if (magic, version, limit, memory) != (0x86768676, 11, 1048576, 768 << 20):
        raise ValueError('Unsupported state')
    pos = 32 + length
    manifest = json.loads(data[32:pos])
    state = manifest['state']
    map_id = state[78]['buffer_id']
    bitmap, pages, buffers = b'', bytearray(), {}
    while pos < len(data)-32:
        kind, idx, offset, raw, stored, codec, _ = struct.unpack_from('<IIQIIII', data, pos)
        if not (0 < stored <= raw <= limit and codec in (0,1)):
            raise ValueError('Invalid record')
        payload = data[pos+32:pos+32+stored]
        pos += 32+stored
        if codec:
            payload = subprocess.run(['zstd','-dq','--stdout'], input=payload,
                                     stdout=subprocess.PIPE, check=True).stdout
        if len(payload) != raw:
            raise ValueError('Unexpected record length')
        if kind == 2 and offset == len(pages):
            pages.extend(payload)
        elif kind == 1 and idx == map_id:
            bitmap = payload
        elif kind == 1:
            buffers[idx,offset] = sha256(payload).digest()
        else:
            raise ValueError('Unexpected device or record order')
    if len(bitmap)*8*4096 != memory or pos != len(data)-32 or len(pages) != packed:
        raise ValueError('Unsupported memory layout')
    active = [i for i in range(memory//4096) if bitmap[i//8] & (1 << (i%8))]
    if len(active)*4096 != packed:
        raise ValueError('Bitmap mismatch')
    ram = {i:sha256(pages[j*4096:j*4096+4096]).digest() for j,i in enumerate(active)}
    return meta,state,buffers,ram


def compare(work,a,b):
    x,s,u,p = inspect(work,a)
    y,t,v,q = inspect(work,b)
    if x['fingerprint'] != y['fingerprint'] or s[95][1] != t[95][1]:
        raise ValueError('Mixed configurations')
    common = p.keys() & q.keys()
    return dict(clock=s[95][1], identical=x['sha']==y['sha'], sizes=[x['size'],y['size']],
                stableStopped=[x['stable'],y['stable']], bootMs=[x['bootMs'],y['bootMs']],
                clockChanged=s[95]!=t[95], metadataSlotsChanged=sum(a!=b for a,b in zip(s,t,strict=True)),
                otherBuffersChanged=sum(u.get(k)!=v.get(k) for k in u.keys()|v.keys()),
                populatedPages=[len(p),len(q)], presenceChanged=len(p.keys()^q.keys()),
                sameAddressChanged=sum(p[i]!=q[i] for i in common),
                sameAddressIdentical=sum(p[i]==q[i] for i in common))


if __name__ == '__main__':
    print(json.dumps(compare(Path(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3])),indent=2))

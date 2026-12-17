# SPDX-License-Identifier: MIT
"""Generate offsets only from the pinned catalogue in a disposable source copy."""
from bisect import bisect_left
from hashlib import sha256
from pathlib import Path
import re
import subprocess
import sys
import tempfile

TABLE = '6aa06bc30f7148080bc165a92470c941f9c3a7550501d0a71daf4315fac1c658'
DECODER = '2b5c136d9f458fb64ddcf5a8b67b025cb8f97a0f1ce95ce8e9024a514a0f9dff'


def checked(path, pin):
    data = path.read_bytes()
    if path.is_symlink() or sha256(data).hexdigest() != pin:
        raise ValueError('Unreviewed source')
    return data.decode()


def offsets(keys, banks):
    if not keys or keys != sorted(keys) or len(keys)>65535:
        raise ValueError('Invalid encoding catalogue')
    return [[bisect_left(keys,(bank << 8)+i) for i in range(257)] for bank in banks]


def generate(keys, compact=False):
    banks = sorted({k>>8 for k in keys})
    if compact:
        banks = [0,15,242,243,0x660f,0xf20f,0xf30f]
    rows = offsets(keys,banks)
    cases = ''.join(f'{bank} => {i},' for i,bank in enumerate(banks))
    return """
#[inline]
fn candidates(opcode: u32) -> &'static [Encoding] {
    static OFFSETS: [[u16;257];COUNT] = DATA;
    let bank = match opcode >> 8 { CASES _ => return searched(opcode) };
    let start = (opcode & 255) as usize;
    let bounds = &OFFSETS[bank];
    &crate::decode::encodings()[bounds[start] as usize..bounds[start+1] as usize]
}
""".replace('COUNT',str(len(rows))).replace('DATA',str(rows)).replace('CASES',cases)


def verify(keys, original, generated):
    # Compile the two actual functions against the exact ordered opcode sequence.
    template = """
#[derive(Debug)] struct Encoding { opcode:u32 }
mod decode {
    use super::Encoding;
    static ROWS:[Encoding;COUNT]=[DATA];
    pub fn encodings()-> &'static [Encoding] { &ROWS }
}
ORIGINAL
GENERATED
fn check(k:u32) {
    let a=searched(k);
    let b=candidates(k);
    assert!(core::ptr::eq(a,b), "0x{:x}", k);
}
fn main() {
    for key in 0..=65535 { check(key); }
    for row in decode::encodings() {
        for byte in 0..=255 { check((row.opcode & !255) | byte); }
        for n in [row.opcode.wrapping_sub(1), row.opcode.wrapping_add(1)] {check(n);}
    }
    for map in [0xf38,0xf3a,0x660f,0xf20f,0xf30f,0x660f38,0x660f3a,
                0xf20f38,0xf20f3a,0xf30f38,0xf30f3a,0xffffff] {
        for byte in 0..=255 { check(map<<8 | byte); }
    }
}
"""
    data=','.join('Encoding{opcode:%d}'%key for key in keys)
    code=template.replace('COUNT',str(len(keys))).replace('DATA',data)
    code=code.replace('ORIGINAL',original).replace('GENERATED',generated)
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp,'main.rs').write_text(code)
        subprocess.run(['rustc','-O','--edition=2021','main.rs','-o','oracle'],cwd=tmp,check=True)
        subprocess.run(['./oracle'],cwd=tmp,check=True)


def apply(root, kind):
    if kind not in ("index","compact","wide"):
        raise ValueError("Unknown patch")
    path = root/'src/rust/x64/decode.rs'
    text = checked(path,DECODER)
    table = checked(root/'src/rust/decode/encodings.rs',TABLE)
    keys = [int(v,16) for v in re.findall(r'opcode: (0x[0-9a-fA-F]+),',table)]
    if (len(keys),len(set(keys))) != (1711,1102):
        raise ValueError('Unexpected catalogue')
    start = text.index('fn candidates(')
    end = text.index('fn invalid_long_opcode',start)
    original = text[start:end].replace('fn candidates(', 'fn searched(')
    generated = generate(keys,kind=='compact')
    verify(keys,original,generated)
    path.write_text(text[:start]+original+generated+text[end:])


if __name__=='__main__':
    apply(Path.cwd(),sys.argv[1])

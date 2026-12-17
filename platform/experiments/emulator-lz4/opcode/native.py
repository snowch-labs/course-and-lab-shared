# SPDX-License-Identifier: MIT
"""Compile the verified decoder modules and their upstream tests in isolation."""
import os
from pathlib import Path
import subprocess
import tempfile

from index import checked, TABLE, DECODER

PINS={
    'decode/decode.rs':'f8f1662881d7386e7e0decf4569265cff5b8216a05fc55a5930743d0f1b41c10',
    'decode/encodings.rs':TABLE,
    'prefix.rs':'284af9881aa4385d769733f7ac501a2be5cf6f32e55946809e0f921f689752b9',
    'decode_rules.rs':'13b7696e97f0791fc31ed27e9d9d54914b827f2fad9a24f632bfee38a4ba58c8',
    'cpu/features.rs':'2cd8592566f69d02f35288c7d8bb33abf7db142e7cb61f20be5aff55eb6ce789',
    'x64/state.rs':'c7fd0b9e5ebc3eb0b742a8309250c10c3c5854055ae5d44123b2fbe3c09d5a5a',
}
DECODE={'index':'49e403822de7cfcf4a7cd12e152037e90aea1875386a14e31edfc54c4f47031c',
        'compact':'de148245d8756a1c3c79554f8a31d72e366eb76b4605358c8c8fe9f8b654cc1f',
        'original':DECODER}
HARNESS="""
#![allow(dead_code,unused_macros)]
macro_rules! dbg_assert { ($e:expr) => { debug_assert!($e) }; }
mod cpu {
    pub mod features;
    pub mod instructions_0f { pub fn long_mode_capable()->bool { true } }
}
mod parallel { pub fn machine<T>(p:*mut T)->*mut T {p} }
mod prefix;
mod decode_rules;
#[path="decode/decode.rs"] mod decode;
mod x64 {pub mod state;pub mod decode;pub mod baseline;}
"""


def test(src,variant):
    with tempfile.TemporaryDirectory(dir=os.environ['BUILDS']) as temp, tempfile.TemporaryDirectory() as exe:
        work=Path(temp)
        for name,pin in {**PINS,'x64/decode.rs':DECODE[variant]}.items():
            data=checked(src/'src/rust'/name,pin)
            if name=='decode/decode.rs':
                # The private source bundle omits the external legacy test directory.
                data=data.split('#[cfg(test)]\n#[path = "../../../tests/decode/decode.rs"]')[0]
            if name=='x64/state.rs':
                lines=data.splitlines()
                data='\n'.join(lines[5:7]+lines[19:52])
            path=work/name
            path.parent.mkdir(exist_ok=True)
            path.write_text(data)
        baseline=checked(Path(os.environ['CORE'])/'a/src/rust/x64/decode.rs',DECODER)
        (work/'x64/baseline.rs').write_text(baseline.split('#[cfg(test)]\nmod tests {')[0])
        (work/'tests.rs').write_text(HARNESS+Path(__file__).with_name('compare.rs').read_text())
        target=Path(exe)/'tests'
        subprocess.run(['rustc','--edition=2021','--test','tests.rs','-C','strip=symbols',
                        '-o',target],cwd=temp,env=dict(os.environ,TMPDIR=temp),check=True)
        subprocess.run([target],cwd=temp,check=True)


if __name__=='__main__':
    test(Path(os.environ['CORE'])/'a','original')
    for kind in ['index','compact']:
        test(Path(os.environ['BUILDS'])/kind/'a',kind)

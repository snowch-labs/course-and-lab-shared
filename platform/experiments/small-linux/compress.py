# SPDX-License-Identifier: MIT
"""Time host compression only, on the exact verified Kbuild inner bytes."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from time import perf_counter_ns

from collect import CODECS, payload

# Includes six repeatable Kbuild settings and 14 speed/size alternatives.
TRIALS = {
    'lz4': ['-l -1 - -','-l -3 - -','-l -6 - -','-l -9 - -','-l -12 - -'],
    'gzip': ['-n -1','-n -2','-n -4','-n -6','-n -9'],
    'zstd': ['-1','-3','-6','-9','-15','-19','-22 --ultra'],
    'bzip2': ['-9'],
    'xz': ['--check=crc32 --x86 --lzma2=dict=32MiB'],
    'lzma': ['-9'],
}


def run(folder):
    pins = json.loads(Path(__file__).with_name('kernels.json').read_text())
    inner = {}
    pins.pop('lzo')  # The rejected stdin timestamp is recorded in the report.
    for kind, item in pins.items():
        kernel = (folder/(kind+'.bin')).read_bytes()
        if sha256(kernel).hexdigest() != item['kernel']:
            raise ValueError('Kernel digest mismatch')
        stream = payload(kernel)
        inner[kind] = stream if kind == 'gzip' else stream[:-4]
    data = subprocess.run(['gzip','-dc'],input=inner['gzip'],check=True,stdout=subprocess.PIPE).stdout
    if any(sha256(data).hexdigest() != item['raw'] for item in pins.values()):
        raise ValueError('Raw kernel digest mismatch')
    writer = csv.writer(sys.stdout,lineterminator='\n')
    writer.writerow(['codec','options','matches_boot_stream','bytes','sha256','ms1','ms2','ms3'])
    matched = set()
    for kind, options in TRIALS.items():
        tool = CODECS[kind]
        for option in options:
            times = []
            digests = set()
            for _ in range(3):
                start = perf_counter_ns()
                stream = subprocess.run([tool,*option.split()],input=data,check=True,
                                        stdout=subprocess.PIPE).stdout
                times.append(round((perf_counter_ns()-start)/1e6,1))
                digests.add(sha256(stream).hexdigest())
            if len(digests) != 1:
                raise ValueError('Non-repeatable stream ' + kind)
            raw = subprocess.run([tool,'-dc'],input=stream,check=True,stdout=subprocess.PIPE).stdout
            if raw != data:
                raise ValueError('Round trip mismatch')
            if stream == inner[kind]:
                matched.add(kind)
            writer.writerow([kind,option,int(stream == inner[kind]),len(stream),digests.pop(),*times])
            sys.stdout.flush()
    if matched != set(pins):
        raise ValueError('Unreproduced streams ' + str(set(pins)-matched))


if __name__ == '__main__':
    run(Path(sys.argv[1]))

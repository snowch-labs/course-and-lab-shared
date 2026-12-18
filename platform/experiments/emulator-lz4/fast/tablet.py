# SPDX-License-Identifier: MIT
"""Summarise a single cumulative dashboard export without recording session details."""
import csv
from statistics import median
import sys

FIELDS=('prompt_ms','shell_ms','first_program_ms','first_command_ms','repeat_ms',
        'shell_wait_ms','first_wait_ms','disk_requests','disk_verified',
        'failed_requests','verified_bytes')


def summary(rows):
    selected=[]
    seen=set()
    for row in rows:
        if (row['runtime'],row['method'],row['ram_mib'])!=('LZ4 Fast','v64','256'):
            continue
        if not row['utc'] or row['utc'] in seen:
            raise ValueError('Missing or repeated run identifier')
        seen.add(row['utc'])
        data={k:int(row[k]) for k in FIELDS}
        if min(data.values())<0 or not 0<data['prompt_ms']<=data['shell_ms']<data['first_program_ms']:
            raise ValueError('Inconsistent timings')
        if data['first_program_ms']-data['shell_ms']!=data['first_command_ms']:
            raise ValueError('Wrong first command interval')
        selected.append(data)
    if len(selected)<5:
        raise ValueError('Need at least five independent VM starts')
    for key in FIELDS:
        values=[r[key] for r in selected]
        yield key,len(values),min(values),median(values),max(values)


if __name__=='__main__':
    with open(sys.argv[1],encoding='utf-8-sig',newline='') as stream:
        observations=list(summary(csv.DictReader(stream)))
    writer=csv.writer(sys.stdout,lineterminator='\n')
    writer.writerow(['metric','runs','minimum','median','maximum'])
    writer.writerows(observations)

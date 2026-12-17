"""Derive a candidate startup set from a successful demand-only trace."""
import json
from pathlib import Path
import sys


def plan(records):
    sets = []
    for record in records:
        if (not record.get('ok') or record['name'] != 'lean+direct'
                or record['profile'] != 'c-dev'):
            raise ValueError('Require a successful demand-only C run')
        sets.append({part for part,start,_ in record['blocks']
                     if start < record['events']['ping']})
    common = set.intersection(*sets)
    return {layer:sorted(int(part.split('/')[1]) for part in common
                         if part.startswith(layer+'/') and not part.endswith('/0'))
            for layer in ('base','c-dev')}


if __name__ == '__main__':
    print(json.dumps(plan([json.loads(Path(p).read_bytes()) for p in sys.argv[1:]])))

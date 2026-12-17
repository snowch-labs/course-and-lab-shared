# SPDX-License-Identifier: MIT
"""Exercise both guest profiles on the exact private loader with storage off."""
from pathlib import Path
import os

from assemble import verified
from fast import HERE, trial


def loader(site, name, replacements):
    data=verified(site)
    body=data.pop('/profiles.mjs')
    replacements.update(data)
    return body


if __name__=='__main__':
    os.umask(0o077)
    handler=trial.parent['Slow']
    handler.cache=False
    handler.wait=0
    handler.audit=True
    bench=trial.bench
    bench.Handler=handler
    bench.HERE=HERE.parent
    bench.loader=loader
    bench.bench(Path(os.environ['SITE']).resolve(),'fast','accept')
    if handler.unexpected_errors:
        raise ValueError('Unexpected HTTP errors')

"""Exercise checked disk copies over loopback, never serve the evidence directory."""
from pathlib import Path
import sys

from guest import HERE, run
import verify_guest

if __name__ == '__main__':
    dest,cache,build = (Path(p).resolve() for p in sys.argv[1:])
    verify_guest.check(dest,cache,build)
    tests = [HERE/'browser.cjs']
    run.probe.run(dest/'web',None,prepare_site=lambda web,_,tmp:web,tests=tests)

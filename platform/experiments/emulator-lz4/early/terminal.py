# SPDX-License-Identifier: MIT
"""Run inside the disposable C guest with python3 -IS."""
import os
import sys
import tty

expected = int(sys.argv[1])
with open("/proc/tty/drivers") as drivers:
    entries = [line.split() for line in drivers]
legacy = [row[3] for row in entries if row[2] == "2" and row[-1] == "pty:master"]
assert legacy == (["0-" + str(expected - 1)] if expected else []), legacy
print("LEGACY-OK", flush=True)

pairs = [os.openpty() for _ in range(8)]
paths = {os.ttyname(slave) for _, slave in pairs}
assert len(paths) == 8 and all(path.startswith("/dev/pts/") for path in paths)
for index, (master, slave) in enumerate(pairs):
    tty.setraw(slave)
    assert os.write(master, bytes([65 + index])) == 1
    assert os.write(slave, bytes([97 + index])) == 1
for index, (master, slave) in enumerate(pairs):
    assert os.read(slave, 1) == bytes([65 + index])
    assert os.read(master, 1) == bytes([97 + index])
    os.close(master)
    os.close(slave)
print("UNIX98-OK")

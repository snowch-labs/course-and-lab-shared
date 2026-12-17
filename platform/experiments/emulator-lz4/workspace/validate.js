// SPDX-License-Identifier: MIT
// Validate after the timed repeat using an untouched copy of the input.
await command('cacheRead', [
  'mkdir /tmp/clean-check',
  'tar xf /mnt/host/modules.tar -C /tmp/clean-check',
  'PYTHONPYCACHEPREFIX=/tmp/clean-check python3 -B -S -v -c "import argparse, subprocess, pathlib" 2>/tmp/imports',
  ...['argparse','subprocess','pathlib'].map(module =>
    'grep -F "code object from \'/tmp/clean-check/usr/lib/python3.11/'+module+'.cpython-311.pyc\'" /tmp/imports >/dev/null'),
  'kill -0 "$(cat /tmp/native-example-worker.pid)"',
  'echo CACHE_OK'
].join(' && '), /\nCACHE_OK\nRESULT=0\n/);

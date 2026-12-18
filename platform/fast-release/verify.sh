#!/bin/bash
# SPDX-License-Identifier: MIT
set -euo pipefail
umask 077
here=$(dirname "$(realpath "$0")")
work=$(realpath -m "$1")
[[ "$work/" != "$(realpath "$here/../..")/"* ]]
mkdir "$work"
python3 -B -m unittest discover -s "$here"
for trial in one two; do
  python3 -B "$here/candidate.py" "$work/$trial"
done
diff -qr "$work/one" "$work/two"
python3 -B "$here/verify.py" "$work/two"
bash "$here/../distribution/rc3/relink-kmod.sh" "$work/two/base-corresponding-source.tar"

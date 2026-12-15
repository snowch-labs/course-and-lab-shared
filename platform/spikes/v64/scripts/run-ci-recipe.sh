#!/bin/bash
# Run each command of the ci-tests recipe body separately (make skips the
# body when a prerequisite such as test-glbridge fails), recording status.
cd /home/user/platform-build/v64/src
export PATH=/home/user/platform-build/v64/toolchain/node-v24.17.0-linux-x64/bin:$HOME/.cargo/bin:$PATH
while IFS= read -r cmd; do
    start=$(date +%s)
    echo "### $cmd"
    timeout 1200 bash -c "$cmd" 2>&1 | tail -15
    rc=${PIPESTATUS[0]}
    echo "### rc=$rc $(( $(date +%s) - start ))s :: $cmd"
done < ../ci-recipe.txt

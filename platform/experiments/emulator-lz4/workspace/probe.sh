#!/bin/sh
# SPDX-License-Identifier: MIT
# Diagnostic only. Keep the same arguments and propagate status.
tool=${0##*/}
bin=/usr/bin/$tool
[ -x "$bin" ] || bin=/bin/$tool
case "$tool:$1:$2" in
    tar:xf:*) label=support ;;
    tar:xzf:*) label=archive ;;
    cp:*) label=copy ;;
    python3:-Su:*) label=worker ;;
    python3:-S:terminal_resize.py) label=resize ;;
    python3:-S:upload_worker.py) label=upload ;;
    python3:*) label=python ;;
    gcc:*) label=gcc ;;
    *) exit 127 ;;
esac
echo "PHASE_${label}_start" >/dev/ttyS0
case "$label" in
    worker|resize|upload) exec "$bin" "$@" ;;
esac
"$bin" "$@"
result=$?
echo "PHASE_${label}_end" >/dev/ttyS0
exit "$result"

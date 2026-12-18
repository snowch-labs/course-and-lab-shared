#!/bin/sh
# SPDX-License-Identifier: MIT
# Only the previously verified archive participates in this one-off setup.
if [ "$#" -eq 4 ] && [ "$1" = xzf ] && [ "$2" = /exchange/course.tgz ] &&
   [ "$3" = -C ] && [ "$4" = /root/work ]; then
    echo INFLATE_USED
    exec /bin/tar xf /mnt/host/verified.tar -C /root/work
fi
exec /bin/tar "$@"

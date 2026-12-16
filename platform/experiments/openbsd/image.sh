# Run only under fakeroot in the private build directory.
set -eu
cd "$1"
for node in 'console 0 0' 'tty 1 0' 'null 2 2' 'zero 2 12' 'urandom 45 0' \
            'stdin 22 0' 'stdout 22 1' 'stderr 22 2'; do
    set -- $node
    mknod "dev/$1" c "$2" "$3"
done
export SOURCE_DATE_EPOCH=1791350754 TZ=UTC
find . -exec touch -h -d "@$SOURCE_DATE_EPOCH" {} +
xorriso -as mkisofs -quiet -r -V OPENBSD -iso-level 2 -N -d \
    -b 8.0/amd64/cdbr -no-emul-boot -boot-load-size 4 -o ../guest.iso .

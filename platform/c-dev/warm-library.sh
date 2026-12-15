#!/bin/sh
# Optional, once per guest before a time-limited shared library lesson.
set -eu
work=$(mktemp -d /tmp/v64-library.XXXXXX)
trap 'rm -rf "$work"' EXIT
cd "$work"
cat > probe.c <<'C'
#include <stdlib.h>
struct item { int n; };
struct item *make_item(int n) {
    struct item *x = malloc(sizeof *x);
    if (x) x->n = n;
    return x;
}
void drop_item(struct item *x) { free(x); }
C
echo 'int probe_version(void) { return 1; }' > version.c
printf '%s\n' 'all: probe.o version.o' '	ar rcs libprobe.a probe.o version.o' '	gcc -shared -O2 -g -Wl,-soname,libprobe.so.1 -o libprobe.so probe.o version.o' '	nm -D libprobe.so' > Makefile
make CFLAGS="-std=c17 -Wall -Wextra -Wpedantic -Werror -O2 -g -fPIC"
readelf -d libprobe.so
echo WARM

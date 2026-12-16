"""Small original C course fixture for local virtio-9p tests. SPDX-License-Identifier: MIT"""
from io import BytesIO
import gzip
import sys
import tarfile

FILES = {
    'src/count.c': 'int count(void){return 42;}\n',
    'main.c': '#include <stdio.h>\nint count(void);\nint main(void){printf("%d\\n",count());}\n',
    'Makefile': """all:
	cc -std=c17 -Wall -Wextra -Werror -fPIC -c src/count.c -o count.o
	ar rcs libcount.a count.o
	nm libcount.a | grep ' T count'
	cc main.c libcount.a -o static-client
	cc -shared -Wl,-soname,libcount.so.1 count.o -o libcount.so.1
	ln -sfn libcount.so.1 libcount.so
	cc main.c $$(pkg-config --libs count) -o shared-client
""",
    'count.pc': """Name: count
Version: 1.0
Description: Count example
Libs: -L${pcfiledir} -lcount
""",
}


def archive(files):
    buffer = BytesIO()
    with tarfile.open(fileobj=buffer,mode='w',format=tarfile.USTAR_FORMAT) as tar:
        for name,text in sorted(files.items()):
            data = text.encode()
            item = tarfile.TarInfo(name)
            item.size = len(data)
            tar.addfile(item,BytesIO(data))
    return buffer.getvalue()


if __name__ == '__main__':
    if sys.argv[1]=='support':
        data = archive({'setup.sh': 'set -eu\nmkdir -p /tmp/work\ntar xzf /mnt/host/course.tgz -C /tmp/work\ncp -R /tmp/work/src /tmp/starter\n'})
    else:
        data = gzip.compress(archive(FILES),mtime=0)
    sys.stdout.buffer.write(data)

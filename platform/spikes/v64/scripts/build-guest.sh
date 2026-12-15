#!/bin/bash
# Build the x86_64 guest used in this spike: Ubuntu 24.04's distribution
# kernel (bzImage) plus an initramfs holding busybox and the unmodified Ubuntu
# packages util-linux (lscpu), numactl, hwloc-nox (lstopo), pciutils (lspci)
# and pci.ids. Alpine's ISO (v64's documented guest) could not be used:
# dl-cdn.alpinelinux.org is blocked by this environment's network proxy.
#
# Inputs: ../downloads/debs/*.deb (apt-get download, see the report).
# Outputs: ../images/vmlinuz-6.8.0-155-generic, ../images/initrd.img (gzip)
set -euo pipefail
here=$(cd "$(dirname "$0")/.." && pwd)
debs=$here/downloads/debs
out=$here/images
work=$here/work/rootfs
kver=6.8.0-155-generic
rm -rf "$work" && mkdir -p "$work" "$out"

# kernel
tmp=$(mktemp -d)
dpkg-deb -x "$debs"/linux-image-${kver}_*.deb "$tmp"
cp "$tmp/boot/vmlinuz-$kver" "$out/vmlinuz-$kver"
rm -rf "$tmp"
# (the kernel configuration ships in linux-modules; only the config is kept)
tmp=$(mktemp -d)
dpkg-deb -x "$debs"/linux-modules-${kver}_*.deb "$tmp"
cp "$tmp/boot/config-$kver" "$out/config-$kver"
rm -rf "$tmp"

# userland: every downloaded package but the kernel
for deb in "$debs"/*.deb; do
    case "$deb" in *linux-image-*|*linux-modules-*) continue ;; esac
    dpkg-deb -x "$deb" "$work"
done
rm -rf "$work"/usr/share/{doc,man,locale,info,lintian,bug} "$work"/etc/init.d "$work"/usr/lib/systemd
# (not needed by the four tools: charset converters, whiptail's libraries)
rm -rf "$work"/usr/lib/x86_64-linux-gnu/gconv "$work"/usr/lib/x86_64-linux-gnu/lib{slang,newt,debian-installer,textwrap}*
# usrmerge layout (base-files is not installed)
for d in bin sbin lib lib64; do
    if [ -d "$work/$d" ] && [ ! -L "$work/$d" ]; then cp -a "$work/$d/." "$work/usr/$d/" 2>/dev/null || true; rm -rf "$work/$d"; fi
    mkdir -p "$work/usr/$d"; ln -sfn "usr/$d" "$work/$d"
done
# busybox applets for whatever the packages did not provide
for applet in $("$work/usr/bin/busybox" --list); do
    [ -e "$work/usr/bin/$applet" ] || [ -e "$work/usr/sbin/$applet" ] || ln -s busybox "$work/usr/bin/$applet"
done
mkdir -p "$work"/{proc,sys,dev,tmp,run,root,etc}
echo "root:x:0:0:root:/root:/bin/sh" > "$work/etc/passwd"
echo "root:x:0:" > "$work/etc/group"
echo "v64" > "$work/etc/hostname"
cat > "$work/init" <<'EOF'
#!/bin/sh
export PATH=/usr/sbin:/usr/bin
mount -t proc proc /proc
mount -t sysfs sysfs /sys
mount -t devtmpfs devtmpfs /dev
mount -t tmpfs tmpfs /tmp
hostname v64
echo "GUEST_INIT_DONE uptime=$(cut -d' ' -f1 /proc/uptime)"
export PS1='GUEST# ' HOME=/root TERM=dumb
cd /root
exec setsid cttyhack sh -i
EOF
chmod 755 "$work/init"
(cd "$work" && find . | LC_ALL=C sort | cpio -o -H newc --owner=0:0 --quiet) | gzip -9 -n > "$out/initrd.img"
ls -l "$out"
du -sh "$work"

# The same files as an ext4 root disk, for booting without an initrd
# (root=/dev/sda on the i440FX's IDE; unmodified v64 places every initrd at
# 64 MiB, where this kernel's decompressor overwrites it)
rm -f "$out/rootfs.ext4"
mkfs.ext4 -q -F -L v64root -d "$work" "$out/rootfs.ext4" 64M
ls -l "$out/rootfs.ext4"

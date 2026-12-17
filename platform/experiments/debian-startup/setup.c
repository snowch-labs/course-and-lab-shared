// SPDX-License-Identifier: MIT
// Private rc.3 base and C only. PID 1 has mounted /dev, /run, /proc and /sys.
// Both profiles require the host9p bridge before serving any course request.
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <net/if.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/ioctl.h>
#include <sys/mount.h>
#include <sys/socket.h>
#include <sys/syscall.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <unistd.h>

static void require(int result, const char *name)
{
    if (result < 0) {
        perror(name);
        exit(1);
    }
}

static void directory(const char *name)
{
    if (mkdir(name, 0755) < 0 && errno != EEXIST) require(-1, name);
    struct stat st;
    require(lstat(name, &st), name);
    if (!S_ISDIR(st.st_mode)) exit(1);
}

static void write_file(const char *name, int flags, const char *data, size_t size)
{
    int fd = open(name, O_WRONLY | O_NOFOLLOW | flags, 0644);
    require(fd, name);
    if (write(fd, data, size) != (ssize_t)size) exit(1);
    require(close(fd), name);
}

static void bridge(void)
{
#ifdef DIRECT
    // Only valid for this pinned base image. Ordered from its modules.dep.
    const char *modules[] = {
        "drivers/virtio/virtio_ring.ko", "drivers/virtio/virtio.ko",
        "drivers/virtio/virtio_pci_modern_dev.ko", "drivers/virtio/virtio_pci_legacy_dev.ko",
        "drivers/virtio/virtio_pci.ko", "net/9p/9pnet.ko", "net/9p/9pnet_virtio.ko",
        "fs/netfs/netfs.ko", "fs/fscache/fscache.ko", "fs/9p/9p.ko"
    };
    int root = open("/lib/modules/6.1.0-59-amd64/kernel", O_DIRECTORY | O_RDONLY | O_CLOEXEC);
    require(root, "modules");
    for (size_t i = 0; i < sizeof modules / sizeof *modules; i++) {
        int fd = openat(root, modules[i], O_RDONLY | O_NOFOLLOW | O_CLOEXEC);
        require(fd, modules[i]);
        require(syscall(SYS_finit_module, fd, "", 0), modules[i]);
        require(close(fd), modules[i]);
    }
    require(close(root), "modules");
#else
    pid_t child = fork();
    require(child, "fork");
    if (!child) {
        execl("/sbin/modprobe", "modprobe", "-a", "virtio_pci", "9pnet_virtio", "9p", (char *)NULL);
        _exit(127);
    }
    int status;
    require(waitpid(child, &status, 0), "modprobe");
    if (!WIFEXITED(status) || WEXITSTATUS(status)) exit(1);
#endif
    directory("/mnt/host");
    require(mount("host9p", "/mnt/host", "9p", 0,
                  "trans=virtio,version=9p2000.L,msize=262144"), "host9p");
}

int main(void)
{
    if (getppid() != 1 || access("/usr/sbin/nsd", F_OK) == 0) return 1;
    directory("/dev/pts");
    directory("/dev/shm");
    directory("/tmp");
    require(mount("devpts", "/dev/pts", "devpts", 0, "gid=5,mode=620,ptmxmode=666"), "devpts");
    require(mount("tmpfs", "/dev/shm", "tmpfs", 0, "mode=1777"), "shm");
    require(mount("tmpfs", "/tmp", "tmpfs", 0, "mode=1777"), "tmp");
    require(mount("cgroup2", "/sys/fs/cgroup", "cgroup2", 0, NULL), "cgroup2");
    write_file("/proc/sys/kernel/modprobe", 0, "/sbin/modprobe\n", sizeof("/sbin/modprobe\n") - 1);
    bridge();
    require(sethostname("lab", 3), "hostname");
    int fd = socket(AF_INET, SOCK_DGRAM, 0);
    require(fd, "socket");
    struct ifreq loop = {.ifr_name = "lo"};
    require(ioctl(fd, SIOCGIFFLAGS, &loop), "loopback");
    loop.ifr_flags |= IFF_UP;
    require(ioctl(fd, SIOCSIFFLAGS, &loop), "loopback up");
    require(close(fd), "socket close");
    directory("/run/lab");
    directory("/run/netns");
    directory("/run/sshd");
    directory("/var/log");
    require(chmod("/root", 0700), "root mode");
    write_file("/run/lab/sysinit", O_CREAT | O_EXCL, "ready\n", 6);
    return 0;
}

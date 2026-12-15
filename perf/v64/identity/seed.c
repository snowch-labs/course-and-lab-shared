// Private offline guest experiment. Linux x86-64, no linked runtime.
#include <asm/unistd.h>
#include <linux/fcntl.h>
#include <linux/magic.h>
#include <linux/random.h>
#include <asm/ioctl.h>

static long call(long nr, long a, long b, long c) {
    long result;
    __asm__ volatile("syscall" : "=a"(result) : "a"(nr), "D"(a), "S"(b), "d"(c)
                     : "rcx", "r11", "memory");
    return result;
}

static int put(const char *path, long flags, const char *data, long size) {
    long fd = call(__NR_open, (long)path, flags | O_NOFOLLOW | O_WRONLY, 0644);
    return fd >= 0 && call(__NR_write, fd, (long)data, size) == size &&
           call(__NR_close, fd, 0, 0) == 0;
}

static int provision(void) {
    static const char path[] = "/mnt/host/seed";
    static unsigned long fs[64];
    static unsigned char bytes[81], zeros[80];
    static char id[33], name[20] = "lab-";
    static const char hex[] = "0123456789abcdef";
    if (call(__NR_statfs, (long)path, (long)fs, 0) || fs[0] != V9FS_MAGIC) return 20;
    long fd = call(__NR_open, (long)path, O_RDONLY | O_NOFOLLOW, 0);
    if (fd < 0 || call(__NR_read, fd, (long)bytes, sizeof bytes) != 80 ||
        call(__NR_close, fd, 0, 0)) return 21;
    int seed = 0, machine = 0;
    for (int i = 0; i < 64; i++) seed |= bytes[i];
    for (int i = 0; i < 16; i++) {
        unsigned char v = bytes[64+i];
        machine |= v;
        id[2*i] = hex[v >> 4];
        id[2*i+1] = hex[v & 15];
    }
    if (!seed || !machine) return 21;
    if (!put(path, 0, (char *)zeros, 80) || call(__NR_unlink, (long)path, 0, 0)) return 22;
    fd = call(__NR_open, (long)"/dev/urandom", O_WRONLY, 0);
    if (fd < 0 || call(__NR_write, fd, (long)bytes, 64) != 64 ||
        call(__NR_ioctl, fd, RNDRESEEDCRNG, 0) || call(__NR_close, fd, 0, 0)) return 23;
    for (int i = 0; i < 80; i++) ((volatile unsigned char *)bytes)[i] = 0;
    for (int i = 0; i < 16; i++) name[i+4] = id[i];
    id[32] = '\n';
    if (call(__NR_sethostname, (long)name, sizeof name, 0) ||
        !put("/etc/machine-id", O_CREAT | O_TRUNC, id, sizeof id)) return 24;
    return 0;
}

void _start(void) {
    call(__NR_exit, provision(), 0, 0);
    __builtin_unreachable();
}

// SPDX-License-Identifier: MIT
// Early PID 1 for the verified base and C profiles on v64.
#define _GNU_SOURCE
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <glob.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mount.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <unistd.h>

static _Noreturn void stop(const char *step, int error)
{
    dprintf(2, "v64-init: stopped at %s (%s). Check the profile and restart.\n",
            step, strerror(error));
    for (;;) pause();  // PID 1 must not exit or offer an emergency prompt.
}

static void directory(const char *name)
{
    if (mkdir(name, 0755) < 0) stop(name, errno);
}

static void attach(const char *source, const char *target, const char *type,
                   unsigned long flags, const char *options)
{
    if (mount(source, target, type, flags, options) < 0) stop(target, errno);
}

static void modules(void)
{
    glob_t list = {0};
    if (glob("/modules/*.ko", GLOB_ERR, NULL, &list) || list.gl_pathc != 14)
        stop("module inventory", EINVAL);
    // The archive builder numbers modules in dependency order.
    for (size_t i = 0; i < list.gl_pathc; i++) {
        const char *name = list.gl_pathv[i];
        int fd = open(name, O_RDONLY | O_NOFOLLOW | O_CLOEXEC);
        if (fd < 0) stop(name, errno);
        if (syscall(SYS_finit_module, fd, "", 0) < 0) stop(name, errno);
        close(fd);
        if (unlink(name)) stop(name, errno);
    }
    globfree(&list);
}

struct layer {
    const char *tag, *place, *destination;
    int found;
};

static struct layer layers[] = {
    {"00-base", "/layers/00-base", "/newroot/run/lab/layer-00-base", 0},
    {"01-c-dev", "/layers/01-c-dev", "/newroot/run/lab/layer-01-c-dev", 0}
};

static void probe(const char *device, int count)
{
    struct stat st;
    int tries = 0;
    while (stat(device, &st) < 0) {
        if (errno != ENOENT) stop(device, errno);
        if (++tries > 200) stop(device, ETIMEDOUT);
        usleep(50000);
    }
    if (!S_ISBLK(st.st_mode)) stop(device, ENOTBLK);
    attach(device, "/probe", "squashfs", MS_RDONLY, NULL);
    // AHCI can probe disks in either order. Only use known marker names.
    int marker = open("/probe/etc/lab/layer.d", O_DIRECTORY | O_NOFOLLOW);
    if (marker < 0) stop("layer markers", errno);
    DIR *dir = fdopendir(marker);
    if (!dir) stop("layer markers", errno);
    struct layer *selected = NULL;
    for (;;) {
        errno = 0;
        struct dirent *entry = readdir(dir);
        if (!entry) {
            if (errno) stop("read markers", errno);
            break;
        }
        const char *name = entry->d_name;
        if (!strcmp(name, ".") || !strcmp(name, "..")) continue;
        if (selected || fstatat(marker, name, &st, AT_SYMLINK_NOFOLLOW) ||
            !S_ISREG(st.st_mode)) stop("invalid layer marker", EINVAL);
        for (int i = 0; i < count; i++)
            if (!strcmp(name, layers[i].tag)) selected = &layers[i];
        if (!selected || selected->found) stop("unexpected or duplicate layer", EINVAL);
    }
    closedir(dir);
    if (!selected) stop("missing layer marker", ENOENT);
    directory(selected->place);
    attach("/probe", selected->place, NULL, MS_MOVE, NULL);
    selected->found = 1;
}

int main(void)
{
    if (getpid() != 1) return 1;
    const char *profile = getenv("v64_profile");
    int count = profile && !strcmp(profile, "c-dev") ? 2 : 1;
    if (!profile || (count == 1 && strcmp(profile, "base"))) stop("profile", EINVAL);
    dprintf(2, "v64-init: loading %s\n", profile);
    attach("proc", "/proc", "proc", 0, NULL);
    attach("sysfs", "/sys", "sysfs", 0, NULL);
    attach("devtmpfs", "/dev", "devtmpfs", 0, NULL);
    modules();
    directory("/probe");
    probe("/dev/sda", count);
    if (count == 2) probe("/dev/sdb", count);

    const char *lower = count == 2 ? "/layers/01-c-dev:/layers/00-base" : "/layers/00-base";
    attach("tmpfs", "/rw", "tmpfs", 0, "mode=755");
    directory("/rw/upper");
    directory("/rw/work");
    char options[128];
    int size = snprintf(options, sizeof options, "lowerdir=%s,upperdir=/rw/upper,workdir=/rw/work", lower);
    if (size < 0 || (size_t)size >= sizeof options) stop("overlay options", EINVAL);
    attach("overlay", "/newroot", "overlay", 0, options);
    if (access("/newroot/init", X_OK)) stop("root init", errno);
    attach("tmpfs", "/newroot/run", "tmpfs", 0, "mode=755");
    directory("/newroot/run/lab");
    FILE *out = fopen("/newroot/run/lab/layers", "wx");
    if (!out || fprintf(out, "%s\n", lower) < 0 || fclose(out)) stop("record layers", errno);
    for (int i = 0; i < count; i++) {
        directory(layers[i].destination);
        attach(layers[i].place, layers[i].destination, NULL, MS_MOVE, NULL);
    }
    directory("/newroot/run/lab/rw");
    attach("/rw", "/newroot/run/lab/rw", NULL, MS_MOVE, NULL);
    attach("/dev", "/newroot/dev", NULL, MS_MOVE, NULL);
    if (umount("/proc") || umount("/sys")) stop("unmount", errno);
    if (unlink("/init") || chdir("/newroot")) stop("prepare root", errno);
    attach(".", "/", NULL, MS_MOVE, NULL);
    if (chroot(".") || chdir("/")) stop("switch root", errno);
    dprintf(2, "v64-init: handing off %s\n", lower);
    unsetenv("v64_profile");
    execl("/init", "/init", (char *)NULL);
    stop("exec /init", errno);
}

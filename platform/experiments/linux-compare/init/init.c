// SPDX-License-Identifier: MIT
// Single-disk v64 test guest, adapted from musl-boot/{minimal/init,debian/supervisor}.c.
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <glob.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mount.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <unistd.h>

static _Noreturn void stop(const char *step, int error)
{
    dprintf(2, "compare-init: stopped at %s (%s)\n", step, strerror(error));
    for (;;) pause();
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
    // The pinned archive numbers modules in dependency order.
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

static void rootfs(void)
{
    attach("devtmpfs", "/dev", "devtmpfs", 0, NULL);
    modules();
    struct stat st;
    for (int tries = 0; stat("/dev/sda", &st) < 0; tries++) {
        if (errno != ENOENT) stop("/dev/sda", errno);
        if (tries >= 200) stop("/dev/sda", ETIMEDOUT);
        usleep(50000);
    }
    if (!S_ISBLK(st.st_mode)) stop("/dev/sda", ENOTBLK);
    attach("/dev/sda", "/newroot", "squashfs", MS_RDONLY, NULL);
    attach("/dev", "/newroot/dev", NULL, MS_MOVE, NULL);
    if (unlink("/init") || chdir("/newroot")) stop("prepare root", errno);
    attach(".", "/", NULL, MS_MOVE, NULL);
    if (chroot(".") || chdir("/")) stop("switch root", errno);
    attach("proc", "/proc", "proc", 0, NULL);
    attach("sysfs", "/sys", "sysfs", 0, NULL);
    attach("tmpfs", "/tmp", "tmpfs", 0, "mode=1777");
    if (chdir("/tmp")) stop("/tmp", errno);
}

static _Noreturn void console(const char *shell)
{
    if (setsid() < 0) goto failed;
    int fd = open("/dev/ttyS0", O_RDWR | O_NOCTTY);
    if (fd < 0 || ioctl(fd, TIOCSCTTY, 0) < 0) goto failed;
    for (int i = 0; i < 3; i++)
        if (dup2(fd, i) < 0) goto failed;
    if (fd > 2) close(fd);
    char *env[] = {"PATH=/usr/bin:/bin:/usr/sbin:/sbin", "HOME=/tmp",
                   "TMPDIR=/tmp", "PS1=LAB> ", "TERM=dumb", "LC_ALL=C", NULL};
    if (!strcmp(shell, "/bin/bash"))
        execle(shell, "bash", "--noprofile", "--norc", "-i", (char *)NULL, env);
    else
        execle(shell, "ash", "-i", (char *)NULL, env);
failed:
    perror(shell);
    _exit(127);
}

int main(void)
{
    if (getpid() != 1) return 1;
    const char *shell = getenv("lab_shell");
    if (!shell || (strcmp(shell, "/bin/bash") && strcmp(shell, "/bin/ash")))
        stop("lab_shell", EINVAL);
    rootfs();
    if (access(shell, X_OK)) stop(shell, errno);
    dprintf(2, "compare-init: starting %s\n", shell);
    pid_t pid = fork();
    if (pid < 0) stop("fork", errno);
    if (!pid) console(shell);
    for (;;) {
        int status;
        pid_t child = wait(&status);
        if (child < 0 && errno != EINTR) stop("wait", errno);
        if (child == pid) {
            dprintf(2, "compare-init: shell ended (wait status %d), reset guest\n", status);
            for (;;) pause();
        }
    }
}

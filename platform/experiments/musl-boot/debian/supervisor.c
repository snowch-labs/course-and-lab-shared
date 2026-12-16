// SPDX-License-Identifier: MIT
// Debian guest PID 1. The minimal initramfs has already mounted /dev.
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/ioctl.h>
#include <sys/mount.h>
#include <sys/reboot.h>
#include <sys/wait.h>
#include <unistd.h>

static _Noreturn void stop(const char *message)
{
    perror(message);
    for (;;) pause();
}

static pid_t launch(const char *tty, const char *program, const char *arg0)
{
    pid_t pid = fork();
    if (pid < 0) stop("fork");
    if (pid) return pid;
    sigset_t empty;
    sigemptyset(&empty);
    sigprocmask(SIG_SETMASK, &empty, NULL);
    if (tty) {
        if (setsid() < 0) _exit(125);
        int fd = open(tty, O_RDWR | O_NOCTTY);
        if (fd < 0 || ioctl(fd, TIOCSCTTY, 0) < 0) _exit(125);
        for (int i = 0; i < 3; i++)
            if (dup2(fd, i) < 0) _exit(125);
        if (fd > 2) close(fd);
    }
    execl(program, arg0, (char *)NULL);
    perror(program);
    _exit(127);
}

static void handle(int sig) { (void)sig; }

int main(void)
{
    if (getpid() != 1) return 1;
    if (mount("proc", "/proc", "proc", 0, NULL) ||
        mount("sysfs", "/sys", "sysfs", 0, NULL)) stop("kernel filesystems");
    setenv("PATH", "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin", 1);
    setenv("HOME", "/root", 1);
    setenv("TERM", "vt100", 1);
    int signals[] = {SIGCHLD, SIGTERM, SIGINT, SIGUSR1, SIGUSR2};
    sigset_t blocked;
    sigemptyset(&blocked);
    for (unsigned i = 0; i < sizeof signals / sizeof signals[0]; i++) {
        signal(signals[i], handle);  // PID 1 accepts only explicitly handled signals.
        sigaddset(&blocked, signals[i]);
    }
    if (sigprocmask(SIG_BLOCK, &blocked, NULL)) stop("signal mask");
    int status;
    pid_t setup = launch(NULL, "/etc/lab/rc.sysinit", "rc.sysinit");
    if (waitpid(setup, &status, 0) != setup || status || access("/run/lab/sysinit", F_OK))
        stop("sysinit");
    pid_t agent = 0, console = 0;
    for (;;) {
        if (!agent) agent = launch("/dev/ttyS1", "/usr/local/sbin/lab-agent", "lab-agent");
        if (!console) console = launch("/dev/ttyS0", "/bin/bash", "-bash");
        int sig = sigwaitinfo(&blocked, NULL);
        if (sig < 0) {
            if (errno == EINTR) continue;
            stop("wait for signal");
        }
        if (sig != SIGCHLD) {
            kill(-1, SIGTERM);
            sleep(1);
            sync();
            reboot(sig == SIGUSR2 ? RB_POWER_OFF : sig == SIGUSR1 ? RB_HALT_SYSTEM : RB_AUTOBOOT);
            stop("shutdown");
        }
        pid_t child;
        while ((child = waitpid(-1, &status, WNOHANG)) > 0) {
            if (child == console) console = 0;
            if (child == agent) agent = 0;
        }
        if (!agent || !console) usleep(250000);
    }
}

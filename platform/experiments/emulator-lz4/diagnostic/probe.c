// SPDX-License-Identifier: MIT
// GCC -wrapper for the private x86-64 Linux guest. Only observe our own child.
#define _GNU_SOURCE
#include <errno.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ptrace.h>
#include <sys/resource.h>
#include <sys/syscall.h>
#include <sys/user.h>
#include <sys/wait.h>
#include <unistd.h>

static void fail(const char *where) {
    perror(where);
    exit(125);
}

static long micros(struct timeval v) {
    return 1000000L * v.tv_sec + v.tv_usec;
}

int main(int argc, char **argv) {
    if (argc < 2) return 125;
    const char *name = strrchr(argv[1], '/');
    name = name ? name + 1 : argv[1];
    if (strcmp(name,"cc1") && strcmp(name,"as") &&
        strcmp(name,"collect2") && strcmp(name,"hello")) return 125;
    const int trace = getenv("COUNT_CALLS") != NULL;
    fprintf(stderr, "START %s\n", name);
    pid_t child = fork();
    if (child < 0) fail("fork");
    if (!child) {
        if (trace) {
            if (ptrace(PTRACE_TRACEME,0,NULL,NULL) < 0) fail("trace");
            raise(SIGSTOP);
        }
        execvp(argv[1],argv+1);
        fail("exec");
    }
    int state, first = 1, enter = 1;
    long count[512] = {0}, total = 0;
    struct rusage usage;
    for (;;) {
        if (wait4(child,&state,0,&usage) < 0) fail("wait");
        if (WIFEXITED(state) || WIFSIGNALED(state)) break;
        if (!trace || !WIFSTOPPED(state)) return 125;
        int signal = WSTOPSIG(state);
        if (first) {
            if (signal != SIGSTOP) return 125;
            if (ptrace(PTRACE_SETOPTIONS,child,0,PTRACE_O_TRACESYSGOOD |
                       PTRACE_O_TRACEEXEC | PTRACE_O_EXITKILL) < 0) fail("options");
            first = 0;
            signal = 0;
        } else if (signal == (SIGTRAP | 0x80)) {
            if (enter) {
                errno = 0;
                long call = ptrace(PTRACE_PEEKUSER,child,
                    offsetof(struct user_regs_struct,orig_rax),0);
                if (errno) fail("syscall number");
                if (call >= 0 && call < 512) count[call]++;
                total++;
            }
            enter = !enter;
            signal = 0;
        } else if (signal == SIGTRAP && (state >> 16) == PTRACE_EVENT_EXEC) {
            signal = 0;
        }
        if (ptrace(PTRACE_SYSCALL,child,0,signal) < 0) fail("resume");
    }
    if (!WIFEXITED(state) || WEXITSTATUS(state)) return 125;
    fprintf(stderr,"FINISH %s %ld %ld %ld %ld %ld %ld %ld %ld %ld %ld %ld %ld\n",
            name,micros(usage.ru_utime),micros(usage.ru_stime),
            usage.ru_minflt,usage.ru_majflt,usage.ru_maxrss,total,
            count[SYS_openat],count[SYS_read],count[SYS_mmap],count[SYS_mprotect],
            count[SYS_newfstatat],count[SYS_write]);
    return 0;
}

#define _GNU_SOURCE
#include <dlfcn.h>
#include <errno.h>
#include <poll.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>
#include <unwind.h>

/* Experimental interposer: observe, never alter poll arguments or results. */
typedef int (*poll_impl)(struct pollfd *, nfds_t, int);
static poll_impl real_poll;
static int enabled;
static uint64_t last_report;
static unsigned slow_calls;
static uint64_t slow_ns;
static __thread const char *active_gl;
static __thread uintptr_t dispatch_caller;
struct poll_bucket { const char *name; unsigned count; uint64_t ns; };
static struct poll_bucket buckets[192];
static unsigned bucket_count;
const char *webos_gl_trace_enter(const char *name)
{
    const char *old = active_gl;
    active_gl = name;
    return old;
}
void webos_gl_trace_leave(const char *old) { active_gl = old; }
struct wl_display;
struct wl_event_queue;
typedef int (*dispatch_impl)(struct wl_display *, struct wl_event_queue *);
static dispatch_impl real_dispatch;
int wl_display_dispatch_queue(struct wl_display *display, struct wl_event_queue *queue)
{
    dispatch_impl next = __atomic_load_n(&real_dispatch, __ATOMIC_ACQUIRE);
    if (!next) {
        void *lib = dlopen("libwayland-client.so.0", RTLD_LAZY | RTLD_LOCAL);
        if (lib) next = (dispatch_impl)dlsym(lib, "wl_display_dispatch_queue");
        if (!next) next = (dispatch_impl)dlsym(RTLD_NEXT, "wl_display_dispatch_queue");
        if (!next) { errno = ENOSYS; return -1; }
        __atomic_store_n(&real_dispatch, next, __ATOMIC_RELEASE);
    }
    uintptr_t old = dispatch_caller;
    dispatch_caller = (uintptr_t)__builtin_return_address(0);
    int result = next(display, queue);
    dispatch_caller = old;
    return result;
}
static void add_bucket(uint64_t ns) {
    const char *name = active_gl;
    unsigned i;
    for (i = 0; i < bucket_count; ++i)
        if (buckets[i].name == name) break;
    if (i == bucket_count) {
        if (i == sizeof(buckets) / sizeof(buckets[0])) return;
        buckets[i] = (struct poll_bucket){name, 0, 0};
        ++bucket_count;
    }
    ++buckets[i].count;
    buckets[i].ns += ns;
}
static void report_buckets(void) {
    for (unsigned i = 0; i < bucket_count; ++i)
        fprintf(stderr, "[webOS glwait] api=%s calls=%u sum=%.2fms\n",
                buckets[i].name ? buckets[i].name : "outside GL",
                buckets[i].count, buckets[i].ns / 1000000.0);
    bucket_count = 0;
}


void webos_poll_profile_start(void)
{
    __atomic_store_n(&enabled, 1, __ATOMIC_RELEASE);
}

static uint64_t now_ns(void)
{
    struct timespec ts;
    if (clock_gettime(CLOCK_MONOTONIC, &ts)) return 0;
    return (uint64_t)ts.tv_sec * 1000000000u + ts.tv_nsec;
}

struct frames { uintptr_t ip[24]; unsigned count; };
static _Unwind_Reason_Code collect_frame(struct _Unwind_Context *ctx, void *arg)
{
    struct frames *f = arg;
    if (f->count == sizeof(f->ip) / sizeof(f->ip[0])) return _URC_END_OF_STACK;
    uintptr_t ip = _Unwind_GetIP(ctx);
    if (!ip) return _URC_END_OF_STACK;
    f->ip[f->count++] = ip;
    return _URC_NO_REASON;
}

static void describe(const char *label, unsigned index, uintptr_t ip)
{
    Dl_info info;
    if (dladdr((void *)(ip & ~(uintptr_t)1), &info) && info.dli_fbase)
        fprintf(stderr, "[webOS poll] %s%u %s+0x%lx %s\n", label, index,
                info.dli_fname ? info.dli_fname : "?",
                (unsigned long)((ip & ~(uintptr_t)1) - (uintptr_t)info.dli_fbase),
                info.dli_sname ? info.dli_sname : "");
    else
        fprintf(stderr, "[webOS poll] %s%u 0x%lx\n", label, index, (unsigned long)ip);
}

int poll(struct pollfd *fds, nfds_t nfds, int timeout)
{
    poll_impl next = __atomic_load_n(&real_poll, __ATOMIC_ACQUIRE);
    if (!next) {
        next = (poll_impl)dlsym(RTLD_NEXT, "poll");
        if (!next) return (int)syscall(SYS_poll, fds, nfds, timeout);
        __atomic_store_n(&real_poll, next, __ATOMIC_RELEASE);
    }
    int profile = __atomic_load_n(&enabled, __ATOMIC_ACQUIRE) &&
                  timeout != 0 && nfds == 1 && fds && syscall(SYS_gettid) == getpid();
    uint64_t begin = profile ? now_ns() : 0;
    int result = next(fds, nfds, timeout);
    int saved_errno = errno;
    if (begin) {
        uint64_t end = now_ns();
        if (end >= begin && end - begin >= 5000000u) {
            ++slow_calls;
            slow_ns += end - begin;
            add_bucket(end - begin);
            if (end - last_report >= 2000000000u) {
                last_report = end;
                int fd = fds[0].fd;
                char path[64], target[256];
                snprintf(path, sizeof(path), "/proc/self/fd/%d", fd);
                ssize_t size = readlink(path, target, sizeof(target) - 1);
                if (size >= 0) target[size] = 0;
                else target[0] = 0;
                fprintf(stderr, "[webOS poll] fd=%d %s events=0x%x revents=0x%x timeout=%d wait=%.2fms result=%d calls=%u sum=%.2fms\n",
                        fd, target, (unsigned)(unsigned short)fds[0].events,
                        (unsigned)(unsigned short)fds[0].revents, timeout,
                        (end - begin) / 1000000.0, result, slow_calls, slow_ns / 1000000.0);
                report_buckets();
                fprintf(stderr, "[webOS glwait] current=%s\n", active_gl ? active_gl : "outside GL");
                if (dispatch_caller) describe("wayland-caller", 0, dispatch_caller);
                slow_calls = 0;
                slow_ns = 0;
                describe("caller", 0, (uintptr_t)__builtin_return_address(0));
                struct frames f = {{0}, 0};
                _Unwind_Backtrace(collect_frame, &f);
                for (unsigned i = 0; i < f.count; ++i) describe("frame", i, f.ip[i]);
            }
        }
    }
    errno = saved_errno;
    return result;
}

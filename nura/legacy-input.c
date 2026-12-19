// Only loaded by Buffyboard. The J2's 3.10 kernel predates UI_DEV_SETUP.
#include <errno.h>
#include <linux/uinput.h>
#include <stdarg.h>

#include <string.h>
#include <sys/ioctl.h>
#include <sys/syscall.h>
#include <unistd.h>

static int keyboard = -1;

// Linux 3.10 accepts one event per write. Finish a short write so the
// EV_SYN event that commits the key reaches the console as well.
ssize_t write(int fd, const void *buf, size_t size) {
    if (fd != keyboard)
        return syscall(SYS_write, fd, buf, size);
    const unsigned char *p = buf;
    size_t done = 0;
    while (done < size) {
        ssize_t n = syscall(SYS_write, fd, p + done, size - done);
        if (n < 0 && errno == EINTR)
            continue;
        if (n <= 0)
            return done ? (ssize_t)done : n;
        done += n;
    }
    return done;
}

int ioctl(int fd, int request, ...) {
    va_list arguments;
    va_start(arguments, request);
    unsigned long arg = va_arg(arguments, unsigned long);
    va_end(arguments);

    int rc = syscall(SYS_ioctl, fd, request, arg);
    if (rc == -1 && (unsigned)request == UI_DEV_SETUP && (errno == EINVAL || errno == ENOTTY)) {
        const struct uinput_setup *setup = (void *)arg;
        struct uinput_user_dev legacy = { .id = setup->id, .ff_effects_max = setup->ff_effects_max };
        memcpy(legacy.name, setup->name, sizeof legacy.name);
        rc = write(fd, &legacy, sizeof legacy) == sizeof legacy ? 0 : -1;
        if (!rc) keyboard = fd;
    }

    return rc;
}

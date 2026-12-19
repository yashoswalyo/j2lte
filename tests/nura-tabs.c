// Run only inside tests/nura-tabs.py's disposable ARM guest.
#include <fcntl.h>
#include <linux/vt.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>
#include "../nura/tabs.h"

#define REQUIRE(expr) do { if (!(expr)) { printf("FAIL: %s\n", #expr); exit(1); } } while (0)
static int control, feed;

static int active(void) {
    int fd = open_terminal(1);
    struct vt_stat vt;
    REQUIRE(fd >= 0 && ioctl(fd, VT_GETSTATE, &vt) == 0);
    close(fd);
    return vt.v_active;
}

static void tap(int x) {
    struct input_event batch[] = {
        {.type = EV_ABS, .code = ABS_MT_TRACKING_ID, .value = 7},
        {.type = EV_ABS, .code = ABS_MT_POSITION_X, .value = x},
        {.type = EV_ABS, .code = ABS_MT_POSITION_Y, .value = 36},
        {.type = EV_SYN, .code = SYN_REPORT},
        {.type = EV_ABS, .code = ABS_MT_TRACKING_ID, .value = -1},
        {.type = EV_SYN, .code = SYN_REPORT},
    };
    REQUIRE(write(feed, batch, sizeof batch) == sizeof batch);
    poll_tabs(control, true);
    usleep(150000);
    poll_tabs(control, true);
}

static void hangup(void) {
    // A new login invalidates the renderer's long-lived tty1 descriptor.
    REQUIRE(ioctl(control, TIOCVHANGUP, 0) == 0);
    struct vt_stat vt;
    REQUIRE(ioctl(control, VT_GETSTATE, &vt) == -1 && errno == EIO);
}

int main(void) {
    if (getpid() == 1 || access("/isolated-tab-test", F_OK))
        return 2;
    setbuf(stdout, NULL);
    control = open_terminal(1);
    REQUIRE(control >= 0 && active() == 1);
    int pipefd[2];
    REQUIRE(pipe(pipefd) == 0);
    panel.fd = pipefd[0];
    feed = pipefd[1];
    REQUIRE(fcntl(panel.fd, F_SETFL, O_NONBLOCK) == 0);
    panel.ax.maximum = 539;
    panel.ay.maximum = 959;
    for (int i = 0; i < 2; i++) {
        hangup();
        tap(435);
        REQUIRE(active() == 2 && tabs[1].child > 0);
        hangup();
        tap(505);
        REQUIRE(active() == 2 && confirm_until);
        tap(505);
        REQUIRE(active() == 1);
        for (int n = 0; n < 20 && tabs[1].child; n++) {
            usleep(50000);
            poll_tabs(control, true);
        }
        REQUIRE(!tabs[1].child);
    }
    tap(505);
    REQUIRE(active() == 1 && !confirm_until);
    puts("Add and close survived repeated tty1 hangups");
    return 0;
}

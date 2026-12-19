// J2 console controls. Read only the board's GPIO and capacitive buttons.
#include <errno.h>
#include <fcntl.h>
#include <glob.h>
#include <linux/fb.h>
#include <linux/input.h>
#include <linux/uinput.h>
#include <poll.h>
#include <signal.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>
#include <sys/file.h>
#include <sys/ioctl.h>
#include <time.h>
#include <unistd.h>

#define PANEL "/sys/class/backlight/panel/"
#define BLANK "/sys/class/graphics/fb0/blank"
#define SAVED "/var/lib/j2-brightness"
#define TOGGLE "/run/j2-touch-toggle"
#define J2_RECENTS 254  // Samsung sec_touchkey code on the J200G
#define STEP 5

#if defined(__arm__)
_Static_assert(sizeof(struct input_event) == 16, "Expected the J2 evdev ABI");
#endif

static volatile sig_atomic_t stop;
static int maximum, touch = -1;
static int keyboard = -1;
static bool dark;
static int held;
static long long repeat_at;

static void shutdown_request(int sig) {
    (void)sig;
    stop = 1;
}

static long long now_ms(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (long long)t.tv_sec * 1000 + t.tv_nsec / 1000000;
}

static int number(const char *path) {
    FILE *f = fopen(path, "r");
    if (!f)
        return -1;
    int result;
    if (fscanf(f, "%d", &result) != 1)
        result = -1;
    fclose(f);
    return result;
}

static bool put_number(const char *path, int n) {
    FILE *f = fopen(path, "w");
    if (!f)
        return false;
    int result = fprintf(f, "%d\n", n);
    return fclose(f) == 0 && result > 0;
}

// Event numbers change when input devices are enumerated in a different order.
static int device(const char *name) {
    glob_t list = {0};
    int fd = -1;
    if (glob("/sys/class/input/event*/device/name", 0, NULL, &list) == 0) {
        for (size_t i = 0; i < list.gl_pathc; i++) {
            unsigned index;
            char text[80], path[64];
            FILE *f = fopen(list.gl_pathv[i], "r");
            if (!f)
                continue;
            bool found = fgets(text, sizeof text, f) && !strcmp(text, name);
            fclose(f);
            if (!found || sscanf(list.gl_pathv[i], "/sys/class/input/event%u/", &index) != 1)
                continue;
            snprintf(path, sizeof path, "/dev/input/event%u", index);
            fd = open(path, O_RDONLY | O_NONBLOCK | O_CLOEXEC);
            break;
        }
    }
    globfree(&list);
    return fd;
}

// The stock VT keymap defines the original Samsung navigation codes as
// U+0000. Consume them here so the console sees only the translated keys.
static int buttons(const char *name) {
    int fd = device(name);
    if (fd >= 0 && ioctl(fd, EVIOCGRAB, 1) < 0) {
        perror("j2-buttons: grab buttons");
        close(fd);
        return -1;
    }
    return fd;
}

static int percent(void) {
    int raw = number(PANEL "brightness");
    if (raw < 0 || raw > maximum)
        return -1;
    return (raw * 100 + maximum / 2) / maximum;
}

static bool set_brightness(int value) {
    return put_number(PANEL "brightness", (value * maximum + 50) / 100);
}

static void remember(void) {
    int level = percent();
    if (level < STEP || level == number(SAVED))
        return;
    if (!put_number(SAVED ".new", level) || rename(SAVED ".new", SAVED))
        perror("j2-buttons: save brightness");
}

static void adjust(int key) {
    int current = percent();
    if (current < 0)
        return;
    int next = current + (key == KEY_VOLUMEUP ? STEP : -STEP);
    if (next < STEP)
        next = STEP;
    if (next > 100)
        next = 100;
    if (next != current && !set_brightness(next))
        perror("j2-buttons: brightness");
}

static void release_touch(void) {
    if (touch >= 0)
        close(touch);
    touch = -1;
}

// Unblank powers up the panel, but the J2 needs a new scanout even when
// the tty has not changed. Present the existing console and keyboard together.
static bool present_frame(void) {
    int fb = open("/dev/fb0", O_RDWR | O_CLOEXEC);
    if (fb < 0)
        return false;
    struct fb_var_screeninfo v;
    bool ok = ioctl(fb, FBIOGET_VSCREENINFO, &v) == 0 &&
              ioctl(fb, FBIOPAN_DISPLAY, &v) == 0;
    close(fb);
    return ok;
}

static void power(void) {
    if (!dark) {
        // Block accidental taps while dark. We never read touchscreen data.
        touch = device("sec_touchscreen\n");
        if (touch >= 0 && ioctl(touch, EVIOCGRAB, 1) < 0) {
            perror("j2-buttons: block touch");
            release_touch();
        }
        if (!put_number(BLANK, FB_BLANK_POWERDOWN)) {
            perror("j2-buttons: blank");
            release_touch();
            return;
        }
        dark = true;
    } else {
        if (!put_number(BLANK, FB_BLANK_UNBLANK) || !present_frame()) {
            perror("j2-buttons: wake");
            return;
        }
        release_touch();
        dark = false;
    }
}

static void finish_hold(void) {
    if (held)
        remember();
    held = 0;
}

// Only advertise the two keys the physical controls can produce. The J2's
// 3.10 kernel expects the original uinput descriptor and one event per write.
static int open_keyboard(void) {
    int fd = open("/dev/uinput", O_WRONLY | O_CLOEXEC);
    if (fd < 0)
        return -1;
    struct uinput_user_dev dev = {
        .name = "J2 console keys",
        .id = { .bustype = BUS_VIRTUAL, .version = 1 }
    };
    if (ioctl(fd, UI_SET_EVBIT, EV_KEY) ||
        ioctl(fd, UI_SET_KEYBIT, KEY_BACKSPACE) ||
        ioctl(fd, UI_SET_KEYBIT, KEY_ENTER) ||
        write(fd, &dev, sizeof dev) != sizeof dev ||
        ioctl(fd, UI_DEV_CREATE, 0)) {
        close(fd);
        return -1;
    }
    return fd;
}

static void tap(int key) {
    if (keyboard < 0)
        keyboard = open_keyboard();
    if (keyboard < 0) {
        perror("j2-buttons: uinput");
        return;
    }
    const struct input_event events[] = {
        {.type = EV_KEY, .code = key, .value = 1},
        {.type = EV_SYN, .code = SYN_REPORT},
        {.type = EV_KEY, .code = key, .value = 0},
        {.type = EV_SYN, .code = SYN_REPORT}
    };
    for (size_t i = 0; i < sizeof events / sizeof *events; i++) {
        if (write(keyboard, &events[i], sizeof events[i]) != sizeof events[i]) {
            perror("j2-buttons: key");
            close(keyboard);
            keyboard = -1;
            return;
        }
    }
}

static void toggle_keyboard(void) {
    int fd = open(TOGGLE, O_WRONLY | O_NONBLOCK | O_CLOEXEC);
    if (fd < 0 || write(fd, "toggle\n", 7) != 7)
        perror("j2-buttons: keyboard toggle");
    if (fd >= 0)
        close(fd);
}

static void handle(const struct input_event *ev, bool capacitive) {
    if (capacitive) {
        if (!dark && ev->type == EV_KEY && ev->value == 1) {
            if (ev->code == KEY_BACK)
                tap(KEY_BACKSPACE);
            else if (ev->code == J2_RECENTS)
                toggle_keyboard();
        }
        return;
    }
    if (ev->type == EV_SYN && ev->code == SYN_DROPPED) {
        finish_hold();
        return;
    }
    if (ev->type != EV_KEY)
        return;
    if (ev->code == KEY_POWER && ev->value == 1) {
        finish_hold();
        power();
    } else if (ev->code == KEY_HOMEPAGE && ev->value == 1 && !dark) {
        tap(KEY_ENTER);
    } else if (ev->code == KEY_VOLUMEUP || ev->code == KEY_VOLUMEDOWN) {
        if (ev->value == 1 && !dark) {
            held = ev->code;
            adjust(held);
            repeat_at = now_ms() + 450;
        } else if (!ev->value && held == ev->code) {
            finish_hold();
        }
    }
}

static void listen_keys(int keys) {
    struct pollfd p[] = {
        {.fd = keys, .events = POLLIN},
        {.fd = buttons("sec_touchkey\n"), .events = POLLIN}
    };
    keyboard = open_keyboard();
    long long retry = now_ms() + 2000;
    while (!stop) {
        if (p[1].fd < 0 && now_ms() >= retry) {
            p[1].fd = buttons("sec_touchkey\n");
            retry = now_ms() + 2000;
        }
        long long remaining = repeat_at - now_ms();
        int wait = !held ? 1000 : remaining > 0 ? (int)remaining : 0;
        int result = poll(p, 2, wait);
        if (result < 0 && errno == EINTR)
            continue;
        if (result < 0)
            break;
        for (int source = 0; source < 2; source++) {
            if (p[source].revents & (POLLERR | POLLHUP | POLLNVAL))
                goto done;
            if (!(p[source].revents & POLLIN))
                continue;
            struct input_event batch[16];
            ssize_t n = read(p[source].fd, batch, sizeof batch);
            if (n < 0 && (errno == EINTR || errno == EAGAIN))
                continue;
            if (n <= 0)
                goto done;
            for (size_t i = 0; i < (size_t)n / sizeof *batch; i++)
                handle(&batch[i], source == 1);
        }
        if (held && now_ms() >= repeat_at) {
            adjust(held);
            repeat_at = now_ms() + 150;
        }
    }
done:
    if (p[1].fd >= 0)
        close(p[1].fd);
    if (keyboard >= 0)
        close(keyboard);
    keyboard = -1;
    finish_hold();
    if (dark)
        power();
    release_touch();
}

int main(void) {
    int lock = open("/run/j2-buttons.lock", O_CREAT | O_CLOEXEC | O_WRONLY, 0600);
    if (lock < 0 || flock(lock, LOCK_EX | LOCK_NB) < 0)
        return 1;
    struct sigaction sa = {.sa_handler = shutdown_request};
    sigaction(SIGTERM, &sa, NULL);
    sigaction(SIGINT, &sa, NULL);
    signal(SIGPIPE, SIG_IGN);
    while (!stop) {
        maximum = number(PANEL "max_brightness");
        int keys = buttons("gpio_keys.23\n");
        if (keys >= 0 && maximum > 0 && access(BLANK, W_OK) == 0) {
            int level = number(SAVED);
            if (level >= STEP && level <= 100)
                set_brightness(level);
            listen_keys(keys);
        }
        if (keys >= 0)
            close(keys);
        if (!stop)
            sleep(2);
    }
    return 0;
}

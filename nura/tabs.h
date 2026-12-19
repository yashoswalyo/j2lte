// Local VT tabs. Only secondary gettys started here can be closed here.
#pragma once
#include <errno.h>
#include <glob.h>
#include <linux/input.h>
#include <signal.h>
#include <sys/wait.h>
#include <time.h>

enum { TAB_COUNT = 4, TAB_WIDTH = 100, TAB_HEIGHT = 40, TAB_TOP = 16,
       TAB_ADD = TAB_COUNT, TAB_CLOSE, TAB_END = TAB_TOP + TAB_HEIGHT };

struct console_tab {
    int vt;
    pid_t child;
};

static struct console_tab tabs[TAB_COUNT] = {{ .vt = 1 }};
static int selected;
static bool tabs_dirty = true;
static time_t confirm_until;

static int tab_slot(int vt) {
    for (int i = 0; i < TAB_COUNT; ++i)
        if (tabs[i].vt == vt)
            return i;
    return -1;
}

static int empty_slot(void) {
    for (int i = 1; i < TAB_COUNT; ++i)
        if (!tabs[i].child)
            return i;
    return -1;
}

static int open_terminal(int vt) {
    char path[32];
    snprintf(path, sizeof path, "/dev/tty%d", vt);
    return open(path, O_RDWR | O_NOCTTY | O_CLOEXEC);
}

// login can hang up tty1 while /dev/vcsa and the touchscreen stay alive.
// Replace the stale descriptor before processing any taps in this batch.
static bool read_active_vt(int control, struct vt_stat *state) {
    if (ioctl(control, VT_GETSTATE, state) == 0)
        return true;
    if (errno != EIO && errno != ENOTTY)
        return false;
    int fresh = open_terminal(1);
    if (fresh < 0)
        return false;
    bool ready = ioctl(fresh, VT_GETSTATE, state) == 0 &&
                 dup2(fresh, control) >= 0 &&
                 fcntl(control, F_SETFD, FD_CLOEXEC) == 0;
    close(fresh);
    return ready;
}

static bool select_tab(int control, int slot) {
    int vt = tabs[slot].vt;
    if (vt <= 0 || ioctl(control, VT_ACTIVATE, vt) < 0)
        return false;
    selected = slot;
    confirm_until = 0;
    tabs_dirty = true;
    return true;
}

static void add_tab(int control) {
    int slot = empty_slot(), vt = 0;
    if (slot < 0 || ioctl(control, VT_OPENQRY, &vt) < 0 || vt <= 1 || vt > 63)
        return;
    int fd = open_terminal(vt);
    if (fd < 0)
        return;
    struct winsize size;
    if (ioctl(control, TIOCGWINSZ, &size) < 0 || ioctl(fd, TIOCSWINSZ, &size) < 0) {
        close(fd);
        ioctl(control, VT_DISALLOCATE, vt);
        return;
    }

    char name[16];
    snprintf(name, sizeof name, "tty%d", vt);
    pid_t child = fork();
    if (child == 0) {
        signal(SIGHUP, SIG_DFL);
        signal(SIGINT, SIG_DFL);
        signal(SIGTERM, SIG_DFL);
        // Use the same authenticated login path as tty1, without respawning.
        execl("/sbin/getty", "getty", "-L", "115200", name, "linux", (char *)NULL);
        _exit(127);
    }
    close(fd);
    if (child < 0) {
        ioctl(control, VT_DISALLOCATE, vt);
        return;
    }
    tabs[slot] = (struct console_tab){ .vt = vt, .child = child };
    tabs_dirty = true;
    select_tab(control, slot);
}

static void close_tab(int control) {
    if (selected <= 0)
        return;
    struct console_tab tab = tabs[selected];
    struct vt_stat active;
    if (tab.child <= 0 || tab.vt <= 1 || !read_active_vt(control, &active) ||
        active.v_active != tab.vt)
        return;
    struct timespec now;
    clock_gettime(CLOCK_MONOTONIC, &now);
    if (now.tv_sec >= confirm_until) {
        confirm_until = now.tv_sec + 4;
        tabs_dirty = true;
        return;
    }
    if (!select_tab(control, 0))
        return;
    // Hang up this VT so the foreground job and login know the terminal closed.
    int fd = open_terminal(tab.vt);
    if (fd >= 0) {
        ioctl(fd, TIOCVHANGUP, 0);
        close(fd);
    }
    kill(tab.child, SIGHUP);
}

static void manage_tabs(int control) {
    struct vt_stat active;
    if (read_active_vt(control, &active)) {
        int slot = tab_slot(active.v_active);
        if (slot != selected) {
            selected = slot;
            confirm_until = 0;
            tabs_dirty = true;
        }
    }
    if (confirm_until) {
        struct timespec now;
        clock_gettime(CLOCK_MONOTONIC, &now);
        if (now.tv_sec >= confirm_until) {
            confirm_until = 0;
            tabs_dirty = true;
        }
    }
    // tty1 is the source of geometry for every tab, including background jobs.
    static struct winsize last_size;
    struct winsize size;
    bool resized = ioctl(control, TIOCGWINSZ, &size) == 0 &&
        (size.ws_col != last_size.ws_col || size.ws_row != last_size.ws_row);
    for (int i = 1; i < TAB_COUNT; i++) {
        struct console_tab *tab = &tabs[i];
        if (!tab->child)
            continue;
        if (waitpid(tab->child, NULL, WNOHANG) == tab->child) {
            if (selected == i && select_tab(control, 0))
                ioctl(control, VT_WAITACTIVE, 1);
            ioctl(control, VT_DISALLOCATE, tab->vt);
            *tab = (struct console_tab){0};
            tabs_dirty = true;
        } else if (resized) {
            int fd = open_terminal(tab->vt);
            if (fd >= 0) {
                ioctl(fd, TIOCSWINSZ, &size);
                close(fd);
            }
        }
    }
    if (resized)
        last_size = size;
}

// Share the touch device with Buffyboard. Only complete single-finger taps
// starting and ending in the same control on the tab row trigger actions.
struct touch_state {
    int fd, slot, x, y, target;
    struct input_absinfo ax, ay;
    bool down, starting, ending;
};
static struct touch_state panel = { .fd = -1, .target = -1 };

static void open_panel(void) {
    glob_t events = {0};
    if (glob("/dev/input/event*", 0, NULL, &events) == 0) {
        for (size_t i = 0; i < events.gl_pathc; i++) {
            char name[80] = {0};
            int fd = open(events.gl_pathv[i], O_RDONLY | O_NONBLOCK | O_CLOEXEC);
            if (fd < 0)
                continue;
            if (ioctl(fd, EVIOCGNAME(sizeof name), name) >= 0 &&
                !strcmp(name, "sec_touchscreen") &&
                ioctl(fd, EVIOCGABS(ABS_MT_POSITION_X), &panel.ax) == 0 &&
                ioctl(fd, EVIOCGABS(ABS_MT_POSITION_Y), &panel.ay) == 0) {
                panel.fd = fd;
                panel.x = panel.ax.value;
                panel.y = panel.ay.value;
                break;
            }
            close(fd);
        }
    }
    globfree(&events);
}

static int tab_target(void) {
    if (panel.x < panel.ax.minimum || panel.x > panel.ax.maximum ||
        panel.y < panel.ay.minimum || panel.y > panel.ay.maximum)
        return -1;
    int x = (panel.x - panel.ax.minimum) * 540 / (panel.ax.maximum - panel.ax.minimum + 1);
    int y = (panel.y - panel.ay.minimum) * 960 / (panel.ay.maximum - panel.ay.minimum + 1);
    if (y < TAB_TOP || y >= TAB_END)
        return -1;
    return x < TAB_COUNT * TAB_WIDTH ? x / TAB_WIDTH : x < 470 ? TAB_ADD : TAB_CLOSE;
}

static void tab_press(int control, int target) {
    if (target == TAB_CLOSE) {
        close_tab(control);
        return;
    }
    confirm_until = 0;
    tabs_dirty = true;
    if (target == TAB_ADD)
        add_tab(control);
    else if (target >= 0 && target < TAB_COUNT && tabs[target].vt)
        select_tab(control, target);
}

static void touch_event(int control, const struct input_event *ev, bool enabled) {
    if (ev->type == EV_ABS) {
        if (ev->code == ABS_MT_SLOT)
            panel.slot = ev->value;
        else if (ev->code == ABS_MT_TRACKING_ID) {
            if (panel.slot != 0) {
                panel.target = -1;
                panel.starting = false;
            } else if (ev->value >= 0) {
                panel.down = panel.starting = true;
                panel.ending = false;
            } else {
                panel.ending = true;
            }
        } else if (panel.slot == 0 && ev->code == ABS_MT_POSITION_X)
            panel.x = ev->value;
        else if (panel.slot == 0 && ev->code == ABS_MT_POSITION_Y)
            panel.y = ev->value;
    } else if (ev->type == EV_SYN && ev->code == SYN_DROPPED) {
        panel.down = false;
        panel.target = -1;
    } else if (ev->type == EV_SYN && ev->code == SYN_REPORT && panel.down) {
        int target = enabled ? tab_target() : -1;
        if (panel.starting)
            panel.target = target;
        else if (target != panel.target)
            panel.target = -1;
        panel.starting = false;
        if (panel.ending) {
            panel.down = false;
            if (panel.target >= 0)
                tab_press(control, panel.target);
            panel.target = -1;
        }
    }
}

static void poll_tabs(int control, bool enabled) {
    manage_tabs(control);
    if (panel.fd < 0) {
        static time_t retry;
        time_t now = time(NULL);
        if (now < retry)
            return;
        retry = now + 3;
        open_panel();
        if (panel.fd < 0)
            return;
    }
    struct input_event batch[64];
    ssize_t n;
    while ((n = read(panel.fd, batch, sizeof batch)) > 0)
        for (size_t i = 0; i < (size_t)n / sizeof *batch; i++)
            touch_event(control, &batch[i], enabled);
    if (!n || (errno != EAGAIN && errno != EINTR)) {
        close(panel.fd);
        panel.fd = -1;
        panel.down = false;
    }
}

static void draw_tabs(uint8_t *base, unsigned stride, const uint8_t *font) {
    const uint32_t bg = 0xff101923, muted = 0xff48596c, accent = 0xff64d9fa;
    for (int y = 0; y < TAB_HEIGHT; y++) {
        uint32_t *line = (uint32_t *)(base + (TAB_TOP + y) * stride);
        for (int x = 0; x < 540; x++)
            line[x] = y == TAB_HEIGHT - 1 ? 0xff304457 : bg;
        for (int i = 0; i < TAB_COUNT; ++i) {
            if (!tabs[i].vt)
                continue;
            int left = i * TAB_WIDTH;
            if (i == selected)
                for (int x = 0; x < TAB_WIDTH; x++)
                    line[left + x] = y >= TAB_HEIGHT - 3 ? accent : 0xff20394b;
            if (y > 7 && y < TAB_HEIGHT - 8)
                line[left + TAB_WIDTH - 1] = muted;
        }
        if (y >= 11 && y <= 27) {
            uint32_t add = empty_slot() < 0 ? muted : 0xff74e3aa;
            for (int x = -8; x <= 8; x++)
                if ((x >= -1 && x <= 1) || (y >= 18 && y <= 20))
                    line[435 + x] = add;
            if (!confirm_until) {
                uint32_t close = selected > 0 ? 0xffff907e : muted;
                for (int x = -1; x <= 1; x++) {
                    line[505 + x + (y - 19)] = close;
                    line[505 + x - (y - 19)] = close;
                }
            }
        }
        if (y < 12 || y >= 28)
            continue;
        for (int i = 0; i <= TAB_COUNT; i++) {
            char label[16];
            if (i == TAB_COUNT) {
                if (!confirm_until)
                    continue;
                strcpy(label, "Close?");
            } else if (tabs[i].vt)
                snprintf(label, sizeof label, "tty%d", tabs[i].vt);
            else
                continue;
            int center = i == TAB_COUNT ? 505 : i * TAB_WIDTH + TAB_WIDTH / 2;
            int left = center - 4 * (int)strlen(label);
            uint32_t color = i == TAB_COUNT ? 0xffff907e : i == selected ? 0xffffffff : 0xffa6bacb;
            for (int j = 0; label[j]; j++) {
                uint8_t bits = font[16 * (unsigned char)label[j] + y - 12];
                for (int x = 0; x < 8; x++)
                    if (bits & (0x80u >> x))
                        line[left + j * 8 + x] = color;
            }
        }
    }
    tabs_dirty = false;
}

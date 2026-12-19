// Mirror the active console on the J2's 32-bit framebuffer without fbcon.
#include <errno.h>
#include <fcntl.h>
#include <linux/fb.h>
#include <linux/vt.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <unistd.h>
#ifdef J2_TOUCH
#include "nura/status.h"
#include "nura/tabs.h"
#endif

enum { COLS = 64, ROWS = 56, WIDTH = 8, HEIGHT = 16 };
struct font {
    unsigned width, height;
    uint8_t bitmap[256 * HEIGHT];
};
static struct font normal = { .width = WIDTH, .height = HEIGHT };
#ifdef J2_TOUCH
static struct font compact = { .width = 6, .height = 12 };
#endif

static bool load_font(struct font *font, const char *path) {
    int fd = open(path, O_RDONLY);
    if (fd < 0) {
        perror(path);
        return false;
    }
    ssize_t size = 256 * font->height;
    ssize_t n = read(fd, font->bitmap, size);
    close(fd);
    if (n != size)
        fprintf(stderr, "Cannot load %s\n", path);
    return n == size;
}

// The VT stores VGA color indices. The J2 framebuffer uses ARGB8888.
static const uint32_t palette[16] = {
    0xff000000, 0xff0000aa, 0xff00aa00, 0xff00aaaa,
    0xffaa0000, 0xffaa00aa, 0xffaa5500, 0xffdddddd,
    0xff555555, 0xff5555ff, 0xff55ff55, 0xff55ffff,
    0xffff5555, 0xffff55ff, 0xffffff55, 0xffffffff,
};

// /dev/vcsa supplies rows, columns, cursor position, then character/attribute pairs.
struct screen {
    unsigned char rows, cols, x, y;
    unsigned char cells[2 * 255 * 255];
};
static struct screen current, last;

#ifndef J2_TOUCH
// Magnify only the Alpine K380s pairing prompt. Never send the passkey to a log.
static void magnify_pairing(uint8_t *pixels, unsigned stride) {
    static const char prefix[] = "K380s: type ";
    const unsigned start = sizeof(prefix) - 1;
    if (current.cols != COLS || current.rows != ROWS)
        return;
    for (unsigned i = 0; i < start; i++)
        if (current.cells[2 * i] != prefix[i])
            return;
    for (unsigned i = start; i < start + 6; i++) {
        unsigned ch = current.cells[2 * i];
        if (ch < '0' || ch > '9')
            return;
    }

    const char *lines[] = {"Type on K380s", NULL, "then press Enter"};
    const unsigned scales[] = {3, 6, 3};
    const unsigned top[] = {320, 400, 528};
    for (unsigned y = 288; y < 608; y++)
        memset(pixels + y * stride, 0, COLS * WIDTH * 4);
    for (unsigned i = 0; i < 3; i++) {
        unsigned scale = scales[i];
        unsigned n = lines[i] ? strlen(lines[i]) : 6;
        unsigned left = (COLS * WIDTH - n * scale * WIDTH) / 2;
        for (unsigned j = 0; j < n; j++) {
            unsigned ch = lines[i] ? (unsigned char)lines[i][j] : current.cells[2 * (start + j)];
            for (unsigned y = 0; y < HEIGHT * scale; y++) {
                uint32_t *line = (uint32_t *)(pixels + (top[i] + y) * stride);
                for (unsigned x = 0; x < WIDTH * scale; x++)
                    if (normal.bitmap[ch * HEIGHT + y / scale] & (0x80u >> (x / scale)))
                        line[left + j * WIDTH * scale + x] = 0xffffffffu;
            }
        }
    }
}
#endif

static void render(uint8_t *pixels, unsigned stride, const struct font *font, bool full) {
    const unsigned w = font->width, h = font->height;
    for (unsigned row = 0; row < current.rows; row++) {
        unsigned start = 2 * row * current.cols;
        if (!full && row != current.y && row != last.y &&
            !memcmp(current.cells + start, last.cells + start, 2 * current.cols))
            continue;
        for (unsigned col = 0; col < current.cols; col++) {
            unsigned index = start + 2 * col;
            uint8_t ch = current.cells[index], attr = current.cells[index + 1];
            bool cursor = row == current.y && col == current.x;
            bool old_cursor = row == last.y && col == last.x;
            if (!full && cursor == old_cursor && ch == last.cells[index] &&
                attr == last.cells[index + 1])
                continue;

            // Linux has already exchanged the colors for reverse video.
            // Bit 3 brightens the foreground. Bit 7 is reserved for blink.
            uint32_t fg = palette[attr & 15], bg = palette[(attr >> 4) & 7];
            const uint8_t *glyph = font->bitmap + ch * h;
            for (unsigned y = 0; y < h; y++) {
                uint32_t *line = (uint32_t *)(pixels + (row * h + y) * stride) + col * w;
                if (cursor && y >= h - 2) {
                    for (unsigned x = 0; x < w; x++)
                        line[x] = bg ^ 0x00ffffffu;
                } else {
                    for (unsigned x = 0; x < w; x++)
                        line[x] = (glyph[y] & (0x80u >> x)) ? fg : bg;
                }
            }
        }
    }
}

#ifdef J2_TOUCH
// Buffyboard owns the lower third of the portrait framebuffer while visible.
int main(int argc, char **argv) {
    int second = argc == 2 && !strcmp(argv[1], "tty2");
    int tty = open(second ? "/dev/tty2" : "/dev/tty1", O_RDWR | O_NOCTTY | O_CLOEXEC);
    // The unnumbered node follows the same foreground VT as uinput.
    int vcs = open(second ? "/dev/vcsa2" : "/dev/vcsa", O_RDONLY | O_CLOEXEC);
    int fb = open("/dev/fb0", O_RDWR | O_CLOEXEC);
#else
int main(void) {
    int fb = open("/dev/fb0", O_RDWR);
    int tty = open("/dev/tty1", O_RDWR | O_NOCTTY);
    int vcs = open("/dev/vcsa1", O_RDONLY);
#endif
    struct fb_var_screeninfo v;
    struct fb_fix_screeninfo f;
    if (fb < 0 || tty < 0 || vcs < 0 ||
        ioctl(fb, FBIOGET_VSCREENINFO, &v) || ioctl(fb, FBIOGET_FSCREENINFO, &f)) {
        perror("display setup");
        return 1;
    }
    if (!load_font(&normal, "/etc/font"))
        return 1;
    if (v.bits_per_pixel != 32 || v.xres != 540 || v.yres != 960 ||
        (uint64_t)v.xoffset + v.xres > f.line_length / 4 ||
        (uint64_t)v.yoffset + v.yres > f.smem_len / f.line_length) {
        fprintf(stderr, "Unexpected J2 framebuffer geometry\n");
        return 1;
    }
    uint8_t *base = mmap(NULL, f.smem_len, PROT_READ | PROT_WRITE, MAP_SHARED, fb, 0);
    if (base == MAP_FAILED) {
        perror("mmap");
        return 1;
    }
#ifdef J2_TOUCH
    bool have_compact = load_font(&compact, "/etc/font-6x12");
    bool room_for_bar = false;
    bool room_for_tabs = false;
    signal(SIGCHLD, SIG_DFL);
    // j2-touch owns tty1's size at startup and whenever Buffyboard toggles.
    struct winsize size = { .ws_row = 38, .ws_col = COLS };
    if (second && ioctl(tty, TIOCSWINSZ, &size)) {
        perror("console geometry");
        return 1;
    }
#else
    struct vt_sizes size = { .v_rows = ROWS, .v_cols = COLS };
    if (ioctl(tty, VT_RESIZE, &size)) {
        perror("VT_RESIZE");
    }
#endif
    ioctl(fb, FBIOBLANK, FB_BLANK_UNBLANK);
    for (;;) {
        bool present = false;
#ifdef J2_TOUCH
        bool refresh_bar = false;
        if (!second)
            poll_tabs(tty, room_for_tabs);
#endif
        ssize_t n = pread(vcs, &current, sizeof(current), 0);
        if (n < 4) {
            if (n < 0 && errno == EINTR)
                continue;
            perror("read console");
            return 1;
        }
        if (current.rows && current.cols && n == 4 + 2 * current.rows * current.cols &&
            memcmp(&current, &last, n)) {
            const struct font *font = &normal;
            unsigned area = v.yres;
            bool resized = current.cols != last.cols || current.rows != last.rows;
#ifdef J2_TOUCH
            if (have_compact && current.cols > COLS)
                font = &compact;
            if (current.rows * font->height <= 2 * v.yres / 3)
                area = 2 * v.yres / 3;
#endif
            unsigned width = current.cols * font->width, height = current.rows * font->height;
            if (width > v.xres || height > area) {
                // An external stty can temporarily request an unsupported grid.
                usleep(100000);
                continue;
            }
            if (resized) {
                // Erase old margins without touching the visible keyboard.
                for (unsigned y = 0; y < area; ++y)
                    memset(base + (v.yoffset + y) * f.line_length + v.xoffset * 4, 0, 4 * v.xres);
            }
            unsigned left = v.xoffset + (v.xres - width) / 2;
            unsigned top = v.yoffset + (area - height) / 2;
#ifdef J2_TOUCH
            room_for_tabs = !second && area - height >= TAB_END;
            if (room_for_tabs)
                top = v.yoffset + TAB_END;
            room_for_bar = have_compact && top - v.yoffset >= BAR_HEIGHT;
            refresh_bar = resized;
#endif
            uint8_t *pixels = base + top * f.line_length + left * 4;
#ifdef J2_TOUCH
            render(pixels, f.line_length, font, resized);
#else
            // The Alpine pairing overlay paints over multiple rows in the 64x56 grid.
            bool pairing_grid = current.cols == COLS && current.rows == ROWS;
            render(pixels, f.line_length, font, resized || pairing_grid);
            if (pairing_grid)
                magnify_pairing(pixels, f.line_length);
#endif
            present = true;
            memcpy(&last, &current, n);
        }
#ifdef J2_TOUCH
        if (room_for_bar && update_status(base + v.yoffset * f.line_length + v.xoffset * 4,
                                          f.line_length, compact.bitmap, refresh_bar))
            present = true;
        if (room_for_tabs && (tabs_dirty || refresh_bar)) {
            draw_tabs(base + v.yoffset * f.line_length + v.xoffset * 4,
                      f.line_length, normal.bitmap);
            present = true;
        }
#endif
        if (present)
            ioctl(fb, FBIOPAN_DISPLAY, &v);
#ifdef J2_TOUCH
        usleep(50000);
#else
        usleep(250000);
#endif
    }
}

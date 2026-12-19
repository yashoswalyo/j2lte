// Private to the J2 framebuffer renderer. The shortest top margin is 16px.
#pragma once

#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

enum { BAR_HEIGHT = 16, BAR_WIDTH = 540 };
enum usb_state { USB_NONE, USB_POWER, USB_ATTACHED, USB_DATA };
enum charge_state { ON_BATTERY, CHARGING, FULL, NOT_CHARGING, UNKNOWN_POWER };
struct indicators {
    int hour, minute, wifi, dbm, bluetooth, capacity;
    enum usb_state usb;
    enum charge_state charge;
};

static void read_value(const char *path, char value[32]) {
    FILE *file = fopen(path, "r");
    value[0] = 0;
    if (!file)
        return;
    if (fgets(value, 32, file))
        value[strcspn(value, "\r\n")] = 0;
    fclose(file);
}

static int radio_state(void) {
    char state[32];
    read_value("/sys/class/rfkill/rfkill0/state", state);
    if (strcmp(state, "1"))
        return 0;
    // BTstack creates the keyboard input device only while HID is connected.
    FILE *devices = fopen("/proc/bus/input/devices", "r");
    if (!devices)
        return 1;
    char line[128];
    int result = 1;
    while (fgets(line, sizeof line, devices)) {
        if (strstr(line, "N: Name=\"J2 Pebble Keyboard\"")) {
            result = 2;
            break;
        }
    }
    fclose(devices);
    return result;
}

static int wifi_signal(void) {
    FILE *file = fopen("/proc/net/wireless", "r");
    if (!file)
        return 0;
    char line[192];
    int level = 0;
    while (fgets(line, sizeof line, file))
        if (sscanf(line, " wlan0: %*s %*s %d", &level) == 1)
            break;
    fclose(file);
    return level < 0 && level >= -120 ? level : 0;
}

static struct indicators indicators_at(time_t now) {
    struct tm local = {0};
    localtime_r(&now, &local);
    struct indicators state = { .hour = local.tm_hour, .minute = local.tm_min };
    char value[32];
    read_value("/sys/class/net/wlan0/carrier", value);
    state.wifi = !strcmp(value, "1");
    if (state.wifi)
        state.dbm = wifi_signal();
    state.bluetooth = radio_state();
    read_value("/sys/class/android_usb/android0/state", value);
    if (!strcmp(value, "CONFIGURED"))
        state.usb = USB_DATA;
    else if (!strcmp(value, "CONNECTED"))
        state.usb = USB_ATTACHED;
    else {
        read_value("/sys/class/power_supply/usb/online", value);
        state.usb = !strcmp(value, "1") ? USB_POWER : USB_NONE;
    }
    read_value("/sys/class/power_supply/battery/capacity", value);
    if (sscanf(value, "%d", &state.capacity) != 1 || state.capacity < 0 || state.capacity > 100)
        state.capacity = -1;
    read_value("/sys/class/power_supply/battery/status", value);
    if (!strcmp(value, "Charging"))
        state.charge = CHARGING;
    else if (!strcmp(value, "Full"))
        state.charge = FULL;
    else if (!strcmp(value, "Discharging"))
        state.charge = ON_BATTERY;
    else if (!strcmp(value, "Not charging"))
        state.charge = NOT_CHARGING;
    else
        state.charge = UNKNOWN_POWER;
    return state;
}

static uint32_t strip[BAR_HEIGHT][BAR_WIDTH];

static void bar_rect(unsigned left, unsigned top, unsigned w, unsigned h, uint32_t color) {
    for (unsigned y = top; y < top + h; y++)
        for (unsigned x = left; x < left + w; x++)
            strip[y][x] = color;
}

// All labels are ASCII in the 6x12 face, independent of the tty's font.
static void bar_label(const uint8_t *font, unsigned left, const char *text, uint32_t color) {
    for (; *text && left + 6 <= BAR_WIDTH; ++text, left += 6) {
        const uint8_t *glyph = font + 12 * (unsigned char)*text;
        for (unsigned y = 0; y < 12; y++)
            for (unsigned x = 0; x < 6; x++)
                if (glyph[y] & (0x80u >> x))
                    strip[2 + y][left + x] = color;
    }
}

static void paint_status(const struct indicators *s, const uint8_t *font) {
    const uint32_t bg = 0xff101923, light = 0xfff3f7fb, dim = 0xff98a6b5;
    const uint32_t cyan = 0xff64d9fa, green = 0xff74e3aa, low = 0xffff996b;
    char label[32];
    bar_rect(0, 0, BAR_WIDTH, BAR_HEIGHT - 1, bg);
    bar_rect(0, BAR_HEIGHT - 1, BAR_WIDTH, 1, 0xff304457);
    snprintf(label, sizeof label, "%02d:%02d", s->hour, s->minute);
    bar_label(font, 14, label, light);

    int bars = !s->dbm ? 0 : 1 + (s->dbm >= -80) + (s->dbm >= -70) + (s->dbm >= -60);
    for (int i = 0; i < 4; i++)
        bar_rect(79 + 4 * i, 10 - 2 * i, 3, 3 + 2 * i, i < bars ? cyan : 0xff465769);
    if (s->dbm)
        snprintf(label, sizeof label, "Wi-Fi %d dBm", s->dbm);
    else
        strcpy(label, s->wifi ? "Wi-Fi up" : "Wi-Fi down");
    bar_label(font, 100, label, s->wifi ? light : dim);

    static const char *const usb[] = {"USB off", "USB power", "USB attached", "USB data"};
    static const char *const bt[] = {"BT off", "BT on", "BT K380s"};
    bar_label(font, 215, usb[s->usb], s->usb ? cyan : dim);
    bar_label(font, 313, bt[s->bluetooth], s->bluetooth ? cyan : dim);

    static const char *const power[] = {"Battery", "Charging", "Full", "Not charging", "Power ?"};
    uint32_t color = s->charge == CHARGING || s->charge == FULL ? green :
                     s->capacity >= 0 && s->capacity <= 15 ? low : light;
    if (s->capacity < 0)
        snprintf(label, sizeof label, "%s --%%", power[s->charge]);
    else
        snprintf(label, sizeof label, "%s %d%%", power[s->charge], s->capacity);
    bar_label(font, 496 - 6 * strlen(label), label, color);
    bar_rect(502, 3, 22, 10, color);
    bar_rect(524, 6, 2, 4, color);
    bar_rect(503, 4, 20, 8, bg);
    if (s->capacity > 0)
        bar_rect(504, 5, (18 * s->capacity + 99) / 100, 6, color);
}

// Update idle consoles too, without spawning commands or presenting unchanged frames.
static bool update_status(uint8_t *pixels, unsigned stride, const uint8_t *font, bool force) {
    static time_t previous_tick;
    static bool visible;
    static struct indicators previous;
    time_t now = time(NULL);
    if (!force && now >= previous_tick && now - previous_tick < 3)
        return false;
    previous_tick = now;
    bool show = access("/var/lib/j2-status-hidden", F_OK) != 0;
    if (show) {
        struct indicators state = indicators_at(now);
        if (!force && visible && !memcmp(&previous, &state, sizeof state))
            return false;
        paint_status(&state, font);
        previous = state;
    } else if (visible || force) {
        bar_rect(0, 0, BAR_WIDTH, BAR_HEIGHT, 0xff000000);
    } else {
        return false;
    }
    visible = show;
    for (unsigned y = 0; y < BAR_HEIGHT; y++)
        memcpy(pixels + y * stride, strip[y], sizeof strip[y]);
    return true;
}

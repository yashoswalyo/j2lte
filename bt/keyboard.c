#include "hci.h"
#include "hci_transport_h4.h"
#include "btstack_event.h"
#include "btstack_memory.h"
#include "btstack_uart.h"
#include "l2cap.h"
#include "ble/sm.h"
#include "ble/gatt_client.h"
#include "ble/gatt-service/hids_host.h"
#include "btstack_chipset_bcm.h"
#include "btstack_run_loop_posix.h"
#include "btstack_tlv_posix.h"
#include "ble/le_device_db_tlv.h"
#include "classic/btstack_link_key_db_tlv.h"
#include <fcntl.h>
#include <linux/uhid.h>
#include <strings.h>
#include <sys/stat.h>
#include <unistd.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static hci_transport_config_uart_t uart = {.type = HCI_TRANSPORT_CONFIG_UART,
                                           .device_name = "/dev/ttySAC1",
                                           .baudrate_init = 115200,
                                           .baudrate_main = 0,
                                           .flowcontrol = BTSTACK_UART_FLOWCONTROL_ON,
                                           .parity = BTSTACK_UART_PARITY_OFF};
static btstack_packet_callback_registration_t hci_events;
static btstack_tlv_posix_t bonds;

#define DIR "/etc/j2-bt/"
#define MAX_HIDS 4

static uint8_t descriptors[8192];
static btstack_packet_callback_registration_t sm_events;
static uint16_t cid;
static hci_con_handle_t handle = HCI_CON_HANDLE_INVALID;
static bool pairing, connecting, discovering, showing, input_seen;
static struct {
    bd_addr_t addr;
    uint8_t type;
} peer;
static int hid[MAX_HIDS] = {-1, -1, -1, -1};

static void fail(const char *s) {
    perror(s);
    exit(1);
}

static void read_file(const char *path, void *dst, size_t len) {
    FILE *f = fopen(path, "rb");
    if (!f)
        fail(path);
    if (fread(dst, 1, len, f) != len || getc(f) != EOF) {
        fprintf(stderr, "Unexpected size of %s\n", path);
        exit(1);
    }
    fclose(f);
}

static void save_peer(void) {
    FILE *f = fopen(DIR "peer.new", "wb");
    if (!f || fwrite(&peer, 1, sizeof peer, f) != sizeof peer || fclose(f) ||
        rename(DIR "peer.new", DIR "peer"))
        fail("save keyboard");
}

// Draw above the login line, preserving the cursor and keeping the passkey out of logs.
static void display(bool show, unsigned code) {
    int tty = open("/dev/tty1", O_WRONLY | O_NOCTTY);
    if (tty < 0)
        fail("tty1");
    dprintf(tty, "\0337\033[1;1H\033[2K");
    if (show)
        dprintf(tty, "K380s: type %06u then Enter", code);
    dprintf(tty, "\0338");
    close(tty);
    showing = show;
}
static void clear_code(void) {
    if (showing)
        display(false, 0);
}

// The Samsung 3.10 kernel implements the pointer-based UHID v1 API.
static int create_device(const uint8_t *data, size_t size) {
    if (!data || !size || size > HID_MAX_DESCRIPTOR_SIZE) {
        fprintf(stderr, "Invalid keyboard descriptor size %zu\n", size);
        exit(1);
    }
    int fd = open("/dev/uhid", O_RDWR | O_NONBLOCK | O_CLOEXEC);
    if (fd < 0)
        fail("open uhid");
    struct uhid_event ev = {.type = UHID_CREATE};
    strcpy((char *)ev.u.create.name, "J2 Pebble Keyboard");
    ev.u.create.bus = BUS_BLUETOOTH;
    ev.u.create.rd_data = (uint8_t *)data;
    ev.u.create.rd_size = size;
    if (write(fd, &ev, sizeof ev) < 0)
        fail("create keyboard");
    return fd;
}
static void check_uhid(void) {
    // Minimal descriptor to verify HID and console drivers, without sending any keys.
    static const uint8_t desc[] = {0x05, 1, 0x09, 6,    0xa1, 1, 0x05, 7, 0x19, 0, 0x29, 0x65,
                                   0x15, 0, 0x25, 0x65, 0x75, 8, 0x95, 6, 0x81, 0, 0xc0};
    int fd = create_device(desc, sizeof desc);
    puts("UHID created");
    sleep(2);
    close(fd);
}

static void hid_event(uint8_t type, uint16_t channel, uint8_t *p, uint16_t len) {
    (void)channel;
    // BTstack delivers report notifications as GATTSERVICE_META and
    // service lifecycle events as HCI_EVENT_PACKET.
    if ((type != HCI_EVENT_PACKET && type != HCI_EVENT_GATTSERVICE_META) || len < 3 ||
        hci_event_packet_get_type(p) != HCI_EVENT_GATTSERVICE_META)
        return;
    switch (hci_event_gattservice_meta_get_subevent_code(p)) {
    case GATTSERVICE_SUBEVENT_HID_SERVICE_CONNECTED: {
        int status = gattservice_subevent_hid_service_connected_get_status(p);
        if (status) {
            printf("HID service discovery failed %02x\n", status);
            exit(1);
        }
        unsigned count = gattservice_subevent_hid_service_connected_get_num_instances(p);
        if (!count || count > MAX_HIDS)
            exit(1);
        for (unsigned i = 0; i < count; i++) {
            const uint8_t *data = hids_host_descriptor_storage_get_descriptor_data(cid, i);
            size_t size = hids_host_descriptor_storage_get_descriptor_len(cid, i);
            hid[i] = create_device(data, size);
        }
        puts("Keyboard registered");
        break;
    }
    case GATTSERVICE_SUBEVENT_HID_REPORT: {
        if (len < 10)
            return;
        unsigned idx = gattservice_subevent_hid_report_get_service_index(p);
        if (idx >= MAX_HIDS || hid[idx] < 0)
            return;
        const uint8_t *data = gattservice_subevent_hid_report_get_report(p);
        size_t n = gattservice_subevent_hid_report_get_report_len(p);
        if (!n || n > (size_t)len - 9 || n > UHID_DATA_MAX)
            return;
        // BTstack prefixes even unnumbered reports with an ID.
        if (!*data) {
            data++;
            n--;
        }
        struct uhid_event ev = {.type = UHID_INPUT};
        ev.u.input.size = n;
        memcpy(ev.u.input.data, data, n);
        if (write(hid[idx], &ev, sizeof ev) < 0)
            fail("UHID input");
        if (!input_seen) {
            puts("First input report delivered");
            input_seen = true;
        }
        break;
    }
    }
}

static void encrypted(void) {
    if (discovering)
        return;
    if (!gap_authenticated(handle) || gap_encryption_key_size(handle) < 12) {
        puts("Refusing unauthenticated link");
        exit(1);
    }
    if (pairing) {
        save_peer();
        pairing = false;
        puts("Keyboard bonded");
    }
    discovering = true;
    uint8_t rc = hids_host_connect(handle, hid_event, HID_PROTOCOL_MODE_REPORT, &cid);
    if (rc) {
        printf("HID setup failed %02x\n", rc);
        exit(1);
    }
    puts("Discovering HID services");
}
static void security(uint8_t type, uint16_t channel, uint8_t *p, uint16_t len) {
    (void)channel;
    (void)len;
    if (type != HCI_EVENT_PACKET)
        return;
    switch (hci_event_packet_get_type(p)) {
    case SM_EVENT_PASSKEY_DISPLAY_NUMBER:
        if (!pairing) {
            sm_bonding_decline(handle);
            break;
        }
        display(true, sm_event_passkey_display_number_get_passkey(p));
        puts(sm_event_passkey_display_number_get_secure_connection(p)
                 ? "Passkey displayed on J2 (LE Secure Connections)"
                 : "Passkey displayed on J2 (LE legacy)");
        break;
    case SM_EVENT_PASSKEY_DISPLAY_CANCEL:
        clear_code();
        break;
    case SM_EVENT_JUST_WORKS_REQUEST:
    case SM_EVENT_NUMERIC_COMPARISON_REQUEST:
        sm_bonding_decline(handle);
        puts("Rejected unexpected pairing method");
        break;
    case SM_EVENT_PAIRING_COMPLETE: {
        clear_code();
        int status = sm_event_pairing_complete_get_status(p);
        if (status)
            printf("Pairing failed %02x reason %02x\n", status,
                   sm_event_pairing_complete_get_reason(p));
        else
            encrypted();
        break;
    }
    case SM_EVENT_REENCRYPTION_COMPLETE: {
        int status = sm_event_reencryption_complete_get_status(p);
        if (status)
            printf("Bond re-encryption failed %02x\n", status);
        else
            encrypted();
        break;
    }
    }
}
static bool matches_keyboard(const uint8_t *data, size_t size) {
    static const char *names[] = {"Pebble K380s", "Pebble K3",      "Pebble Keys 2 K380s",
                                  "K380s",        "Logitech K380s", NULL};
    while (size && data[0] && data[0] < size) {
        size_t n = data[0];
        if (data[1] == 8 || data[1] == 9) {
            for (unsigned i = 0; names[i]; i++) {
                if (n - 1 == strlen(names[i]) &&
                    !strncasecmp((const char *)data + 2, names[i], n - 1))
                    return true;
            }
        }
        data += n + 1;
        size -= n + 1;
    }
    return false;
}
static void scan(void) {
    connecting = discovering = input_seen = false;
    gap_set_scan_parameters(pairing, 0x60, pairing ? 0x60 : 0x30);
    gap_start_scan();
    puts(pairing ? "Waiting for K380s pairing mode" : "Waiting for bonded keyboard");
}
// Wait until BTstack has finished releasing the old connection before scanning.
static void resume_scan(btstack_timer_source_t *timer) {
    (void)timer;
    scan();
}
static void packet(uint8_t type, uint16_t channel, uint8_t *p, uint16_t len) {
    (void)channel;
    (void)len;
    if (type != HCI_EVENT_PACKET)
        return;
    switch (hci_event_packet_get_type(p)) {
    case BTSTACK_EVENT_STATE:
        if (btstack_event_state_get_state(p) == HCI_STATE_WORKING) {
            puts("Broadcom controller ready");
            scan();
        }
        break;
    case GAP_EVENT_ADVERTISING_REPORT: {
        if (connecting)
            break;
        bd_addr_t addr;
        gap_event_advertising_report_get_address(p, addr);
        uint8_t kind = gap_event_advertising_report_get_address_type(p);
        if (pairing) {
            if (!matches_keyboard(gap_event_advertising_report_get_data(p),
                                  gap_event_advertising_report_get_data_length(p)))
                break;
            memcpy(peer.addr, addr, sizeof addr);
            peer.type = kind;
        } else if (kind != peer.type || memcmp(peer.addr, addr, sizeof addr))
            break;
        puts("Keyboard found");
        connecting = true;
        gap_stop_scan();
        if (gap_connect(peer.addr, peer.type))
            scan();
        break;
    }
    case HCI_EVENT_META_GAP:
        if (hci_event_gap_meta_get_subevent_code(p) != GAP_SUBEVENT_LE_CONNECTION_COMPLETE)
            break;
        if (gap_subevent_le_connection_complete_get_status(p)) {
            scan();
            break;
        }
        handle = gap_subevent_le_connection_complete_get_connection_handle(p);
        puts("Connected, authenticating");
        sm_request_pairing(handle);
        break;
    case HCI_EVENT_DISCONNECTION_COMPLETE:
        clear_code();
        printf("Disconnected %02x\n", hci_event_disconnection_complete_get_reason(p));
        for (int i = 0; i < MAX_HIDS; i++) {
            if (hid[i] >= 0)
                close(hid[i]);
            hid[i] = -1;
        }
        handle = HCI_CON_HANDLE_INVALID;
        static btstack_timer_source_t reconnect;
        btstack_run_loop_set_timer_handler(&reconnect, resume_scan);
        btstack_run_loop_set_timer(&reconnect, 350);
        btstack_run_loop_add_timer(&reconnect);
        break;
    }
}
static void expired(btstack_timer_source_t *ts) {
    (void)ts;
    if (pairing) {
        puts("Pairing window expired");
        exit(1);
    }
}

int main(int argc, char **argv) {
    setvbuf(stdout, NULL, _IOLBF, 0);
    umask(077);
    if (argc == 2 && !strcmp(argv[1], "check")) {
        check_uhid();
        return 0;
    }
    if (argc != 2 || (strcmp(argv[1], "pair") && strcmp(argv[1], "run")))
        return 2;
    pairing = !strcmp(argv[1], "pair");
    if (!pairing)
        read_file(DIR "peer", &peer, sizeof peer);
    uint8_t identity[38];
    read_file(DIR "identity", identity, sizeof identity);
    atexit(clear_code);
    btstack_memory_init();
    btstack_run_loop_init(btstack_run_loop_posix_get_instance());
    hci_init(hci_transport_h4_instance_for_uart(btstack_uart_posix_instance()), &uart);
    btstack_chipset_bcm_set_hcd_file_path(DIR "bcm43438A1.hcd");
    hci_set_chipset(btstack_chipset_bcm_instance());
    const btstack_tlv_t *db = btstack_tlv_posix_init_instance(&bonds, DIR "bonds.tlv");
    btstack_tlv_set_instance(db, &bonds);
    hci_set_link_key_db(btstack_link_key_db_tlv_get_instance(db, &bonds));
    le_device_db_tlv_configure(db, &bonds);
    gap_discoverable_control(0);
    gap_connectable_control(0);
    gap_set_local_name("J2 Linux");
    l2cap_init();
    sm_init();
    sm_set_er(identity);
    sm_set_ir(identity + 16);
    gap_random_address_set(identity + 32);
    sm_set_io_capabilities(IO_CAPABILITY_DISPLAY_ONLY);
    sm_set_accepted_stk_generation_methods(SM_STK_GENERATION_METHOD_PASSKEY);
    sm_set_authentication_requirements(SM_AUTHREQ_SECURE_CONNECTION | SM_AUTHREQ_BONDING |
                                       SM_AUTHREQ_MITM_PROTECTION);
    // BTstack 1.8.3 dispatches disconnects in registration order. Unregister
    // HID queries before GATT frees the connection they refer to.
    hids_host_init(descriptors, sizeof descriptors);
    gatt_client_init();
    hci_events.callback = packet;
    hci_add_event_handler(&hci_events);
    sm_events.callback = security;
    sm_add_event_handler(&sm_events);
    btstack_timer_source_t timeout = {0};
    if (pairing) {
        btstack_run_loop_set_timer_handler(&timeout, expired);
        btstack_run_loop_set_timer(&timeout, 240000);
        btstack_run_loop_add_timer(&timeout);
    }
    puts("Starting Bluetooth");
    hci_power_control(HCI_POWER_ON);
    btstack_run_loop_execute();
    return 0;
}

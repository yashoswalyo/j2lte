# J2 port history and maintenance

For a new installation, start with [the flash guide](INSTALL.md). For daily use, see [controls and Wi-Fi](../nura/README.md). The notes below explain how the port evolved, what the files do and how to diagnose an installed phone.

## What worked on the reference J2

| Stage | Result and lesson |
| --- | --- |
| Stock inventory | Confirmed SM-J200G, Exynos 3475 rev 4, Android 5.1.1 and the live PIT. Saved matching stock firmware, BOOT, recovery, kernel, device tree and modem. The stock BOOT and recovery payloads matched the lengths and SHA-1 values in Android's install-recovery script. |
| Alpine in RECOVERY | Repacked the J2 LTE TWRP kernel and device tree with an ARMv7 Alpine initramfs. Normal BOOT still launched Android. Android occasionally restored Samsung recovery before the first custom boot. The custom flash tripped Knox. |
| Remote access | Started Dropbear and an authenticated adbd, added USB Ethernet, then joined Wi-Fi with the stock Broadcom files. Tested USB SSH without a router and wireless SSH after idle time. |
| Physical keyboard | Paired a Logitech Pebble Keys 2 K380s in Alpine. Tested typing, switching to the receiver channel and reconnecting to the J2. A dedicated Bluetooth LE host supplies keyboard events to Linux. |
| Nura trial | Brought up a Nura console and Buffyboard. The keyboard initially drew but did not type. Touch classification and the legacy input adapter made touchscreen login work. The microSD proposal was superseded by internal installation. |
| Internal boot | Backed up stock BOOT and SYSTEM, wrote and read back the 2,304 MiB Nura root and loader, tested login, then restored Samsung RECOVERY. |
| Expansion | Saved pre-expansion images. Switched to a loader with offline maintenance tools, erased Android USERDATA and expanded ext4 across two extents. CACHE became separate package storage. The microSD is outside this layout. |
| Persistent settings | Corrected the early design where the password reverted after reboot. The first boot now copies initial secrets from RAM into root-only files on internal storage. Reboot checks covered changed settings. |
| Console improvements | Updated power and navigation handling, added VT colors, reverse video, box glyphs, an 80-column option, status indicators and four touch tabs. Matched the keyboard colors to the tabs. Verified the normal white change on the framebuffer. |
| Network management | Added a BusyBox startup path for NetworkManager and nmtui. After a transient APK DNS failure, verified package downloads and set 1.1.1.1 for NetworkManager connections. Nano 9.3 was installed separately on the reference phone. |

The final system is a console port with an old Samsung kernel. No graphical desktop, Niri/DMS, alternative operating system, custom key rearrangement, general Bluetooth audio or cellular stack was installed. The phone has no measured battery runtime guarantee. Power blanks the panel while services continue to run.

## Boot and storage

1. [bootimg.py](../bootimg.py) checks the legacy Android header, page size and DTBH device tree entries. [build.py](../build.py) repacks the kernel and device tree with the Alpine RAM environment.
2. [make-image.py](../nura/make-image.py) builds the Nura filesystem in QEMU. [configure](../nura/configure) adds the login, timezone, device programs and links for initial settings. [make-loader.py](../nura/make-loader.py) builds two alternative BOOT images.
3. The small loader checks SYSTEM. The [combined loader](../nura/combined) checks the extent identities, ext4 label and size, creates the linear table and validates it. The [entry script](../nura/enter) mounts the root, verifies Nura, prepares private defaults and switches to init. Failure before the switch can return to Alpine. It never grows a filesystem automatically.
4. [BusyBox init](../nura/files/etc/inittab) runs [j2-start](../nura/files/etc/j2-start), then supervises Dropbear, the button handler and tty1 login. The startup script launches USB, Wi-Fi, the display and touch helpers. [j2-stop](../nura/files/etc/j2-stop) records a clock floor and syncs writes.

| Path on Nura | Purpose |
| --- | --- |
| `/etc/shadow`, `/etc/dropbear_host_key`, `/etc/wpa_supplicant.conf` | Persisted once by [j2-persist](../nura/files/sbin/j2-persist) from the private BOOT defaults. Changes survive normal restarts. |
| `/var/lib/j2-bt/` | Radio firmware, identity and any saved bond. Accessed through `/etc/j2-bt`. |
| `/var/lib/j2-*` | Brightness, keyboard visibility, status strip, compact font and Bluetooth startup preferences. |
| `/etc/NetworkManager/system-connections/` | Private NetworkManager profiles. The standalone profile is separate. |
| `/tmp`, `/root`, `/etc` | Persistent on the installed image. Remove sensitive temporary files when finished. |
| `/run` | Volatile. Includes logs, sockets and initial defaults under `j2-private`. Check `/run/j2-persist.error` before trusting a changed password. |
| `/var/cache/apk` | [j2-cache](../nura/files/sbin/j2-cache) binds CACHE's `nura-apk` directory here on combined boot. `/etc/apk/cache` enables package caching. |

The original BOOT defaults remain recoverable by someone with access to the raw image. Changing a Nura password or Wi-Fi profile does not update the embedded copy or the separate Alpine recovery. Internal storage is unencrypted. Keep private images offline and avoid exposing this device directly to the internet.

## USB and Dropbear SSH

Use these commands from the project root on the laptop.

```bash
adb -s j2lte-linux shell id
./ssh-j2 usb
```

[The USB helper](../rootfs/sbin/j2-usb) starts the Samsung RNDIS and ADB gadget. ADB accepts the build laptop's public key from `/adb_keys` and runs as UID 2000. [ssh-j2](../ssh-j2) temporarily forwards an unused local port to device TCP 22 via ADB, connects as root with `local/id_ed25519`, checks `local/known_hosts` using alias `j2lte`, then removes the forward. The client private key stays on the laptop. The public key lives at `/root/.ssh/authorized_keys` on the device.

If ADB is down, [RNDIS](../rootfs/sbin/j2-rndis) can still provide USB networking. With the laptop on 172.16.42.2 on that interface, try `./ssh-j2 172.16.42.1`. For Wi-Fi use `./check-j2 wifi` while USB is attached, then the printed address directly.

**Where to configure SSH.** Both [Nura](../nura/files/etc/inittab) and [Alpine](../rootfs/etc/inittab) launch Dropbear from `/etc/inittab`. Changes to OpenSSH's `sshd_config` do not control this listener. The source default is

```text
::respawn:/usr/sbin/dropbear -F -E -s -r /etc/dropbear_host_key
```

BusyBox respawns the process. [Dropbear options](https://manpages.debian.org/trixie/dropbear-bin/dropbear.8.en.html) keep it in the foreground with `-F`, log to stderr with `-E`, disable password logins with `-s` and select the host key with `-r`. Without `-p`, Dropbear uses port 22. A port change also requires updating the forward target and direct connection port in the laptop wrapper.

The installed reference phone later had **no `-s`** in both the startup entry and running listener. Password login may therefore be available on that installation. This is a local difference from the build defaults. Verify your own settings on the phone with

```sh
grep dropbear /etc/inittab
for p in $(pidof dropbear); do
  if grep -q '^PPid:[[:space:]]*1$' "/proc/$p/status"; then
    tr '\000' ' ' <"/proc/$p/cmdline"
    echo
  fi
done
/usr/sbin/dropbear -h
```

For key-only access, first verify a fresh `./ssh-j2 usb` login and keep local console access. Restore the source line in Nura's `/etc/inittab` with a local editor and reboot after saving work. Verify the live flags again. Edit the corresponding source file for future builds. Keep a strong root password even with SSH passwords disabled.

## Wi-Fi, DNS and package downloads

The base image uses [wpa_supplicant and udhcpc](../rootfs/sbin/j2-wifi). It triggers Samsung's deferred Wi-Fi initialization. To switch to NetworkManager, follow [Wi-Fi startup](../nura/README.md#wi-fi-startup). Run `nmtui` over the phone console or USB SSH so changing the network will not close your session. The manager owns only wlan0. D-Bus and the missing udev record are prepared by [j2-networkmanager](../nura/files/sbin/j2-networkmanager).

The Broadcom firmware re-enabled power saving after association. [The connection hook](../rootfs/sbin/j2-wifi-connected) waits 12 seconds, then switches it on and off. This helped idle SSH connections and can cost battery life. The NetworkManager dispatcher and standalone Wi-Fi both use the hook.

The [DNS override](../nura/files/etc/NetworkManager/conf.d/95-j2-dns.conf) sets `1.1.1.1` for [all NetworkManager connections](https://networkmanager.pages.freedesktop.org/NetworkManager/NetworkManager/NetworkManager.conf.html). Local-only names, captive portals or networks blocking public DNS may require the router's DNS. To return to profile DNS on the phone, move that file outside the configuration directory, then run `nmcli general reload`. Move it back and reload to reapply. Direct edits to generated `/etc/resolv.conf` can be overwritten. The override does not apply to standalone Wi-Fi.

For an APK error, run these on the phone in order.

```sh
ip -4 addr show wlan0
ip route show default
cat /etc/resolv.conf
nslookup dl-cdn.alpinelinux.org
nslookup mirror.nura.eco
date
apk update
apk add nano
```

No address suggests a Wi-Fi or DHCP problem. A transient DNS error means the repository name could not be resolved at that moment, even if cached indexes showed a package version. For TLS failures, verify the clock and `/run/time.log`. Startup uses a saved time floor because the RTC previously reset to 2015. The build defaults to Asia/Kolkata. For low package-cache space, inspect `df -h / /var/cache/apk` and run `apk cache clean`.

## Bluetooth keyboard

This is a dedicated K380s path. The kernel lacks the normal Bluetooth sockets and HCI UART line discipline. [The radio helper](../bt/j2-bluetooth) controls rfkill and owns the serial port. [The BTstack host](../bt/keyboard.c) talks to the BCM43438A1 over ttySAC1 and passes HID reports into the kernel's legacy UHID API. Check [the BTstack license](https://github.com/bluekitchen/btstack/blob/51e11ce3692abfe31b4ee3d66cffdeb1ae1626f2/LICENSE) before redistribution.

For a fresh, unpaired internal installation, the following uses the same helper that was tested in Alpine. The first pairing on Nura is a separate hardware check.

1. Select tty1 on the phone and leave it visible. Keep USB attached. In a laptop terminal open `./ssh-j2 usb` and run `bt-off`, then `/sbin/j2-bluetooth pair`. Leave that command running. The pairing window is four minutes.
2. Hold an **unused** K380s Easy-Switch key for three seconds until it blinks rapidly. Preserve the receiver channel. Read the current six digits on the **J2 screen**, type them on the physical keyboard and press Enter. Do not post the digits or log the screen.
3. Confirm typing. From another laptop terminal run `./check-j2 keyboard`. Once paired, stop the foreground helper with Ctrl+C in the original SSH terminal. Wait for radio shutdown. Run `bt-on` on Nura and briefly tap the same channel. Tap Shift to wake it. Check typing again.
4. Use `bt-off` to disconnect while keeping the bond. A short channel tap reconnects. Holding the key reopens pairing. Never copy a different user's identity or bond. Pairing in RAM alone will be lost on reboot unless the matching private files are preserved and rebuilt into the image.

## Display and buttons

[display.c](../display.c) reads Linux VT cells from `/dev/vcsa` and draws into a 540×960, 32-bit ARGB framebuffer. VT attributes select 16 foreground and eight background colors. Normal white is `#DDDDDD` and bright white is `#FFFFFF`. The earlier normal white was `#AAAAAA`. The palette affects applications that select the same color. [The compact font](../nura/console_font.py) maps Terminus glyphs into VT slots. Unicode coverage remains limited.

[The status strip](../nura/status.h) and [touch tabs](../nura/tabs.h) share the top of the screen. Each additional tab starts its own getty. The renderer follows the active VT and handles tty1 login hangups. Save work and close secondary tabs before replacing the live renderer. [The button daemon](../nura/buttons.c) handles power, brightness and navigation. See [all controls and sizes](../nura/README.md#console-controls).

[j2-touch](../nura/files/sbin/j2-touch) marks the Samsung touchscreen for libinput, selects the keyboard and starts it with [the legacy input adapter](../nura/legacy-input.c). Recents stops the keyboard while hidden. [The theme builder](../nura/keyboard_theme.py) changes only the known Buffyboard 3.6.0 palette in a private copy. The packaged binary remains intact. [The configuration](../nura/files/etc/buffyboard.conf) selects dark colors and touchscreen mode. A new arrangement of keys would require separate development.

## Verification

| Check on the laptop | Prerequisites and meaning |
| --- | --- |
| `./check-j2 usb`, `./check-j2 radio` | ADB/SSH and console, or wireless interface and supplicant. No Bluetooth bond needed. |
| `./check-j2 wifi`, `./check-j2 wifi-idle` | Keep USB connected. Tests a separate Wi-Fi SSH route immediately or after 45 idle seconds. |
| `./check-j2 keyboard` | Requires an active K380s connection and Linux keyboard input handler. |
| `./check-j2 nura` | Internal Nura, tty1 active, expected geometry and **saved peer and bond**. It can fail on a healthy unpaired phone. |
| `./check-j2 storage`, `./check-j2 persistence` | Include the preceding Nura check and require the expanded root and separate CACHE. For unpaired phones use the manual checks in [Install](INSTALL.md) and [Expand](EXPAND.md). |
| `python3 tests/nura-tabs.py` | Disposable ARM guest checks add/close behavior across repeated tty1 hangups. |
| [Boot and storage tests](BUILD.md#5-build-and-test) | VM tests cover a small root, offline growth, persistence and a damaged cache. They cannot validate Samsung bootloader acceptance, physical touch, radios or charging. |

For diagnosis on the phone inspect `/run/display.log`, `/run/buffy.log`, `/run/usb.log`, `/run/wifi.log`, `/run/j2-networkmanager.log`, `/run/wifi-power.log`, `/run/j2-bt.log` and `/run/apk-cache.log` as applicable. Save relevant logs privately before a restart and redact network and device identifiers when sharing.

### How this guide was checked

The guide was rehearsed in a separate workspace using the cached package snapshot, a fresh identity and no saved keyboard bond. The stock ZIP and extracted payloads matched the published checksums in this guide. ARM QEMU booted the new small image, tested tabs, grew a disposable volume, booted the combined root and checked persistence and fallback with an unusable CACHE.

The write commands were also exercised with virtual device names and simulated hardware checks. A full-size initial write in emulation exceeded the session limit. The same sequence passed on a smaller virtual partition and on full-size regular files with matching readback hashes. The separate expansion simulation covered the full 4,740 MiB USERDATA extent and passed the final filesystem check. These tests do not cover Download Mode, a fresh public mirror download or a second physical J2.

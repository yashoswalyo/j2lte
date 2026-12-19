# Nura console for the Galaxy J2 LTE

This is a local SM-J200G port. The Nura v26.12 ARMv7 userspace uses the
Samsung 3.10.9 kernel and device tree from the working J2 TWRP build.
The [Nura release table](https://docs.nura.eco/pmaports/main/releases.html)
listed v26.12 as upcoming when this image was built. This is a pre-release build.
It has a local text login, a touch keyboard, Wi-Fi, authenticated USB ADB
and key-only SSH by default. It has no desktop, Android framework, calls, SMS or mobile
data stack. Keep this old kernel on a trusted network.

For a new device, start with [the installation guide](../docs/INSTALL.md).
For system internals, [Dropbear configuration](../docs/PORT.md#usb-and-dropbear-ssh)
and [Bluetooth pairing](../docs/PORT.md#bluetooth-keyboard), see the maintenance notes.

## Everyday use

* Use the physical Power button to start normally. Log in on the phone as
  `root` with the current console password. Password entry does not echo.
  Run `passwd` to change it. Changes survive a reboot.
* Volume Up and Volume Down change brightness in steps of five percentage
  points, from 5% to 100%. Hold a button to repeat. On release, `j2-buttons`
  saves the level in `/var/lib/j2-brightness` for the next boot.
* Tap Power to switch the display off or back on. While the display is off,
  touches and the other buttons are ignored. The console stays logged in and
  network services keep running. Turning off the display does not lock it.
* Tap Back for Backspace or Home for Enter. Home submits the current line.
  Both work with the on-screen keyboard visible or hidden.
* Tap Recents to hide the keyboard and expand the console. Tap again to
  restore the keyboard. Each tab keeps its session.
  The flag `/var/lib/j2-keyboard-hidden` remembers the hidden state across boots.
* With the keyboard visible, the upper two thirds show the console and tabs.
  [Buffyboard](https://gitlab.nura.eco/nura/buffybox/-/tree/3.6.0/buffyboard)
  uses the lower third. The renderer draws the active VT through the framebuffer.
  Only Buffyboard loads the compatibility library that translates keyboard
  setup and completes partial input writes on this kernel.
* Run `bt-on` on the phone, then briefly tap the
  existing J2 channel on the K380s. Run `bt-off` to disconnect it.
  Both commands save the startup preference via `/var/lib/j2-bt-enabled`.
  The Bluetooth service supports this keyboard, with no general BlueZ stack.
* From the project root on the laptop, use `./ssh-j2 usb` or `./check-j2 wifi`.
  The latter prints the current Wi-Fi SSH command. Use `adb -s j2lte-linux shell`
  for an unprivileged USB shell. `./check-j2 nura` checks internal boot
  and assumes a previously paired K380s.
* Use `apk update` and `apk add PACKAGE` for ARMv7 packages. A full distribution
  upgrade may replace device-specific startup or kernel integration. Test it
  on a spare image first. Check `date` if TLS fails. This J2's RTC has reset
  to 2015 before. Startup uses a clock floor and requests network time.
* Files in `/tmp` persist on internal storage. Logs and sockets in `/run`
  are temporary. See `display.log`, `buffy.log`, `wifi.log`, `j2-networkmanager.log`,
  `wifi-power.log`, `usb.log`, `time.log` and, after `bt-on`, `j2-bt.log`.

## Console controls

![J2 tab row with tty1 active, green plus and disabled close button](../docs/images/tabs.png)

Tap **+** to open a separate login prompt. Tap a **tty** label to switch
between up to four local consoles. To end a secondary session, tap **×**,
then tap **Close?** within a few seconds. Save your work first. Closing a
tab hangs up its terminal and can stop running jobs. The main tty1 stays
open. Switching tabs leaves other sessions unlocked. Log out before
handing the phone to someone else. A reboot ends all console sessions.

| Mode command | Font | Keyboard visible | Keyboard hidden |
| --- | --- | --- | --- |
| `j2-console-mode normal` | 8×16 | 64×36 | 64×56 |
| `j2-console-mode compact` | 6×12 | 80×48 | 80×74 |

Run either command as root on the phone or via `./ssh-j2 usb`. Run
`j2-console-mode` without arguments to print the setting. All tabs share
the size. Compact mode persists via `/var/lib/j2-console-compact`.

The status strip shows local time, Wi-Fi link and signal level, USB state,
Bluetooth radio or K380s connection, and battery level and charging state.
It refreshes about every three seconds. Use `j2-status-bar off` to hide
the indicators or `j2-status-bar on` to show them. The tab row remains
available. The hidden preference is stored in `/var/lib/j2-status-hidden`.

![J2 on-screen keyboard with Ctrl, Alt, arrows, Shift and number layer](../docs/images/keyboard.png)

The keyboard matches the tab row. The check mark sends Enter and
the key marked **123** switches to numbers and symbols. Cyan marks action keys and pressed
keys. Mint marks latched modifiers. `nura/keyboard_theme.py` changes
the Breezy Dark keyboard palette in a private copy of the pinned ARMv7
Buffyboard 3.6.0 program at `/usr/lib/j2/buffyboard`. The packaged
`/usr/bin/buffyboard` stays intact. If an upgrade changes the packaged
program, `j2-touch` uses its stock dark theme on the next start.

The renderer uses Linux VT attributes for 16 foreground colors, eight
backgrounds, bright text and reverse video. The J2 supports the standard
eight colors with bold for bright variants. Normal white is `#DDDDDD`
and bright white is `#FFFFFF` in [the palette](../display.c). The compact font uses
Terminus glyphs mapped to the original VT slots so box borders line up.
The kernel still limits which Unicode characters reach the renderer.
Only changed cells and cursor positions need repainting during normal use.

## Wi-Fi startup

On the installed J2, run `nmtui` as root to join or edit a Wi-Fi network.
Use `nmcli general status` and `nmcli device status` to inspect the service.
The phone stores NetworkManager profiles under
`/etc/NetworkManager/system-connections/`. Keep these files private.

BusyBox init runs `/etc/j2-start`. This port uses the link created by
`rc-update add networkmanager default` as a boot preference. OpenRC
runlevels and `rc-service` are inactive. The J2 startup helper initializes
the Broadcom interface, supplies its udev record and starts the system
D-Bus, the supplicant and NetworkManager. It manages only `wlan0`.
USB networking and ADB stay under the existing J2 scripts.

The [DNS configuration](files/etc/NetworkManager/conf.d/95-j2-dns.conf)
selects `1.1.1.1` for all NetworkManager profiles. See
[DNS and package troubleshooting](../docs/PORT.md#wi-fi-dns-and-package-downloads).

The base image uses standalone Wi-Fi. To enable NetworkManager on a
fresh installation, install the packages while online, then set the
boot preference.

```sh
apk add networkmanager networkmanager-openrc networkmanager-cli networkmanager-tui networkmanager-wifi wpa_supplicant dbus
rc-update add networkmanager default
```

On the next boot, use the phone console or USB SSH to configure a profile
with `nmtui` if one has not already been saved. The original standalone
profile remains in `/etc/wpa_supplicant.conf`. The boot script uses it if
NetworkManager fails to start. Use `rc-update del networkmanager default`
to select standalone Wi-Fi again at the next boot. An unavailable router
does not cause a switch between managers.

## Image layout

| Component | Role |
| --- | --- |
| BOOT, mmcblk0p10 | Kernel, device tree and private initramfs. The combined loader verifies both extents, creates the mapping and runs switch_root. Alpine runs from RAM if the checks or mount fail. |
| SYSTEM, mmcblk0p20 | First 2,304 MiB of the ext4 root filesystem. |
| CACHE, mmcblk0p21 | Separate 200 MiB Samsung filesystem. Only the nura-apk directory is bound to /var/cache/apk. If it cannot mount, the root filesystem supplies the cache. |
| HIDDEN, mmcblk0p22 | Unchanged and outside the root volume. |
| USERDATA, mmcblk0p23 | Last 4,740 MiB of the same ext4 root filesystem. The old Android data filesystem was erased. |
| RECOVERY, mmcblk0p11 | Samsung stock recovery, restored and verified against J200GDCU2ARL1. |
| microSD | Outside the installation. |

The partition table is unchanged. Linux assembles `/dev/mapper/j2-root`
using two linear extents, totaling 7,044 MiB before filesystem overhead.
Use `df -h / /var/cache/apk` on the phone or `./check-j2 storage` on the laptop.
The 200 MiB CACHE partition appears at both `/run/j2-cache/fs` and
`/var/cache/apk`. These paths refer to the same space. The second path
exposes only the package directory. The `/etc/apk/cache` link enables APK
package caching. Use `apk cache clean` to remove obsolete cached packages.

**Never factory-reset, wipe data, or format SYSTEM or USERDATA in Samsung
recovery while using this layout.** Both partitions are part of one volume.
Never mount or repair either partition by itself. For offline maintenance,
use the complete, unmounted mapping. A clear or reformat of CACHE can
discard package indexes, which can be downloaded again with `apk update`.

The Nura root includes `postmarketos-base`, the OpenRC package set and
BusyBox init. The hardware uses a dedicated `/etc/j2-start` instead of the
standard OpenRC runlevels. BOOT provides first-boot defaults in
`/run/j2-private`. On first boot, `j2-persist` replaces the factory links
with the console password hash, Wi-Fi profile and Dropbear host key in
`/etc`. It stores the Bluetooth bond under `/var/lib/j2-bt`. Subsequent
boots keep those settings. In standalone mode, run
`wpa_cli -i wlan0 save_config` as root to save changes made through the
Wi-Fi control interface. NetworkManager saves its own profiles. Use
`./check-j2 persistence` from the laptop to check storage and permissions.

The installed root is unencrypted. Protect the private images, credentials
and backups. The Alpine maintenance environment still uses the original
BOOT defaults, including the password from `local/console-password`.

## Build and verify

These commands operate on the laptop and do not flash a phone. This
short version assumes the original prepared workspace and a paired
keyboard. For new builds, use [the complete build guide](../docs/BUILD.md)
including its unpaired test commands.

```sh
./build.py
python3 nura/make-image.py --internal
python3 nura/make-loader.py
python3 tests/nura-boot.py
python3 nura/make-loader.py --combined
python3 tests/nura-combined.py
python3 tests/nura-tabs.py
```

The build uses the existing local Alpine recovery inputs, Clang/LLD,
`build/sbin/apk.static`, the pinned Alpine keys and Linux virt package in
`cache/`, the prepared ARM emulator and `build/vmlinuz`. Keep the package
snapshot in `cache/nura`. The build checks `nura/repo.sha256` and uses the
signed repository indexes to install packages inside an offline guest.
The 2,304 MiB base image and `out/j2-nura-boot.img` target the original
SYSTEM-only layout. Neither should be flashed to the expanded installation.
The combined loader is `out/j2-nura-combined-boot.img`. It expects an
already expanded volume. With an ordinary 2,304 MiB SYSTEM it starts the
Alpine RAM environment. No resize or wipe runs automatically at boot.

The private `out/j2-nura-7044.img` is the expanded root prepared for this
J2 with its settings and the rebuilt button handler. The base build above
does not recreate that snapshot. It contains credentials. Keep it private
and use it only with the entire offline `/dev/mapper/j2-root` volume.
Its pre-update backup is `build/nura-refresh/old.qcow2`. This backup
includes allocated ext4 blocks from the combined volume. BOOT and CACHE
are separate. Verify the backup using `old.sha256` in the same directory.

The combined test uses a disposable GPT disk with the original partition
offsets and sizes. It checks the maintenance path, grows a copy of the
base image offline, boots it, and boots again with an unusable CACHE.
The tabs test hangs up tty1 in an isolated ARM guest, then taps add and
close through the renderer's event handler to exercise login resets.
Phone hardware and the Samsung bootloader need separate physical tests.

The backup directory `build/nura-safety` is local and private. Preserve
`stock/J200GDCU2ARL1` and the original BOOT and SYSTEM images together.
Stock recovery alone does not reinstall Android.

## Verified installation

The expanded phone booted with 6.74 GiB available on `/`. Two offline
filesystem checks passed. After reboot, `apk update` succeeded and
`apk cache download busybox` wrote BusyBox and musl to CACHE. Both files
passed `apk verify`. The kernel, console, touch keyboard processes, USB ADB
and both SSH paths were checked. BOOT and stock RECOVERY matched their
expected images on readback.

The J2 booted the internal system. On-device tests covered the touchscreen
login, ADB shell, USB SSH, Wi-Fi SSH after 45 seconds of inactivity, the
package indexes and the UHID keyboard driver. The K380s was paired and
tested on the Alpine build and left disconnected in Nura.

The two independent reads of the original SYSTEM partition matched. The
raw copy differs from the factory archive, and the filesystem checker
reported unset padding at the end of the Android inode bitmap. The raw
backup was left unchanged. `build/nura-safety/SHA256SUMS` identifies the
original BOOT and SYSTEM copies. The stock firmware is a separate fallback.

The initial SYSTEM write and BOOT write were read back and verified before
the normal boot. The initial pre-configuration image is
`build/nura-safety/system-as-flashed.img`.

The pre-expansion snapshot lives in `build/nura-merge/`. Its `SHA256SUMS`
covers the original Nura BOOT image and compressed SYSTEM, USERDATA and
CACHE images. These private files include old Android user data. Keep them
on trusted storage. A rollback needs a consistent set of pre-expansion
images, since the old BOOT cannot mount the expanded filesystem.

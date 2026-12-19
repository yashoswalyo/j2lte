# Nura Linux for the Galaxy J2 LTE

The [Nura console port](nura/README.md) targets the Samsung SM-J200G,
board revision 4. It pairs a writable ARMv7 Nura root filesystem with
the J2 LTE TWRP kernel 3.10.9. Buffyboard and the text login share the
screen. No desktop is required. The earlier Alpine RAM image is also
available as a separate build.

## Start here

**[Read the documentation](https://yashoswalyo.github.io/j2lte/)** · [Installation guide](https://yashoswalyo.github.io/j2lte/INSTALL/) · [Credits](docs/CREDITS.md)

Clone the project on your Linux laptop.

```sh
git clone https://github.com/yashoswalyo/j2lte.git
cd j2lte
```

Build your own images using the [build guide](docs/BUILD.md).
The [dependency manifest](https://github.com/yashoswalyo/j2lte/releases/tag/build-inputs-v1)
lists the upstream URLs and checksums for the 179 build inputs. The build
downloads BTstack from BlueKitchen's repository and checks the pinned
revision. Review the [BTstack license](docs/CREDITS.md#package-credits-and-licenses)
before building or distributing the Bluetooth integration.
Supply your own Samsung firmware and Wi-Fi settings. The builder creates
new SSH keys for a fresh workspace.

**[Flash Nura on a stock SM-J200G](docs/INSTALL.md)** walks through
the model check, stock firmware, Download Mode, RAM trial, raw backups,
internal installation, first login and recovery. Read it before flashing.
Custom images can permanently trip Knox. Installing Nura replaces Android.

| Goal | Guide |
| --- | --- |
| Prepare your own images and run ARM tests | [Build guide](docs/BUILD.md) |
| Reclaim USERDATA after a working small install | [Optional expansion](docs/EXPAND.md) **erases USERDATA** |
| Use the phone, keyboard, tabs and Wi-Fi | [Operating guide](nura/README.md) |
| Understand the port, Dropbear, DNS and troubleshooting | [History and maintenance](docs/PORT.md) |
| Find the projects, maintainers and sources behind the port | [Credits and references](docs/CREDITS.md) · [Package inventory](docs/PACKAGES.md) |

See [console controls](nura/README.md#console-controls) for touch tabs,
the status strip and the persistent 64- and 80-column modes.

The expanded installation joins SYSTEM and USERDATA as one ext4 volume.
**Do not factory-reset this phone in Samsung recovery.** Erasing either
partition destroys part of the Linux filesystem. See the
[partition layout and recovery notes](nura/README.md#image-layout).

## Access from the paired laptop

Run these commands in the project directory. The `nura`, `storage` and
`persistence` checks expect a saved K380s bond. See [verification](docs/PORT.md#verification)
for the checks that work before pairing.

| Command | Purpose |
| --- | --- |
| `./ssh-j2` | Root SSH over USB using a temporary ADB forward. Works without a router or USB network address. |
| `./ssh-j2 usb 'uname -a'` | Run one command over that connection. |
| `adb -s j2lte-linux shell` | Unprivileged USB shell as user `shell` (UID 2000). |
| `./ssh-j2 172.16.42.1` | Direct SSH over USB Ethernet when the laptop has the address `172.16.42.2` on the J2 interface. |
| `./check-j2 nura` | Check the internal Nura root, login keyboard and device configuration. |
| `./check-j2 storage` | Verify the combined root volume and independent APK cache. |
| `./check-j2 persistence` | Check where settings and temporary files live, and verify permissions on private files. |
| `./check-j2 usb` | Check ADB, SSH, getty, and the display process. |
| `./check-j2 keyboard` | Verify the K380s connection and Linux keyboard driver over USB. |
| `./check-j2 radio` | Check the Wi-Fi interface and supplicant without a router. |
| `./check-j2 wifi` | While USB is attached, get the phone's Wi-Fi address and test a separate SSH connection to that address. |
| `./check-j2 wifi-idle` | Wait 45 seconds before testing the Wi-Fi SSH path. Leave the phone's Wi-Fi connection idle during the check. |

When the last check succeeds, use the printed `./ssh-j2 PHONE_IP` command
over Wi-Fi. The laptop needs a route to the phone, normally by joining the
same network. DHCP can change the address. Use `nmtui` on the J2 to manage
saved networks. See [Wi-Fi startup](nura/README.md#wi-fi-startup) for the
BusyBox boot setup. Check the link without printing network names or keys
with the following command.

```sh
./ssh-j2 usb 'nmcli -g GENERAL.STATE,IP4.ADDRESS device show wlan0'
```

The Broadcom driver enables Wi-Fi power saving ten seconds after joining a
network. On the tested J2, that caused incoming SSH connections to time out
when idle. Both NetworkManager and the standalone Wi-Fi script use the
J2 connection hook to switch power saving off after this
delay on each connection. This can increase battery use. Allow about 15
seconds after connecting before testing SSH.

SSH uses the key in `local/id_ed25519` and pins the phone's host key in
`local/known_hosts`. Source builds disable password SSH login. Check
[the installed Dropbear settings](docs/PORT.md#usb-and-dropbear-ssh)
before relying on that default. On Nura, log in locally
as `root` with the current console password. Change it with `passwd`. The
change persists on internal storage. The Alpine maintenance environment
uses the original password from `local/console-password`.

## Bluetooth keyboard support

The Logitech Pebble Keys 2 K380s works at the Linux login prompt.
For the first connection, see [pairing instructions](docs/PORT.md#bluetooth-keyboard).
Nura remembers whether Bluetooth was enabled. To enable it, run
`bt-on` or `./ssh-j2 usb bt-on`. Briefly
tap its paired Easy-Switch channel, then tap Shift to wake the keyboard and
give the J2 a few seconds to reconnect. A long press starts pairing again.
The original receiver channel remains available.

The J2 kernel lacks the Bluetooth socket family and HCI UART line discipline.
A dedicated host uses [BTstack](https://github.com/bluekitchen/btstack) on
`/dev/ttySAC1` with the stock BCM43438A1 firmware. It connects to the saved
keyboard over Bluetooth LE, authenticates the link, and passes HID reports
to Linux via legacy UHID. This supports the K380s. It provides no general
BlueZ service, audio profiles, or graphical Bluetooth settings.

Run `bt-off` on Nura to disconnect and preserve pairing. See
`/run/j2-bt.log` for status. The separate Alpine recovery build enables
the keyboard at startup when a saved bond is present.

## Boot and storage

Use a normal boot for Nura. On the expanded J2, BOOT assembles the 7,044 MiB volume from
SYSTEM and USERDATA before starting Nura. CACHE supplies space for APK
downloads. The microSD card remains unmounted. The custom recovery
previously tripped Knox. See [Nura boot and recovery](nura/README.md)
for the image layout, limitations and build commands.

## Original Alpine RAM build and tests

Run `./build.py` to create `out/j2lte-linux-recovery.img` without flashing it.
The build uses pinned [Alpine ARMv7 packages](https://dl-cdn.alpinelinux.org/alpine/v3.25/main/armv7/),
the [J2 LTE recovery kernel and ADB daemon](https://dl.twrp.me/j2lte/),
and the phone's `bcmdhd_sta.bin` and `nvram_net.txt` under `local/`.
For the Bluetooth build, `local/bcm43438A1.hcd` is the stock J200GDCU2ARL1
`/vendor/firmware/bcm43438A1_V0048.0199.hcd`. The build checks its SHA-256
and pins BTstack v1.8.3 and the ARM compiler runtime. This is a personal
build under [BlueKitchen's license](https://github.com/bluekitchen/btstack/blob/51e11ce3692abfe31b4ee3d66cffdeb1ae1626f2/LICENSE).
Run `python3 tests/keyboard-image.py` to verify a paired build. Run
`python3 tests/keyboard-startup.py` to check automatic startup, locking,
shutdown, and the unpaired case in ARM QEMU with a simulated radio.

Keep `local/`, `build/`, `out/` and `stock/` private. The image can contain Wi-Fi
credentials, keyboard pairing keys and the SSH server private key. Keep the old kernel on trusted
networks and avoid forwarding port 22 from the internet.

On this laptop, `python3 tests/usb-reconnect.py` boots the built ramdisk in
ARM QEMU using the prepared `build/vmlinuz`, `build/virt/*.ko`, and
`build/usr/bin/qemu-system-arm`. It checks DHCP before and after replacing a
virtual network interface. Use the phone for the display, Wi-Fi chip and
physical USB tests.

The original laptop keeps Samsung firmware, boot, recovery, kernel,
device tree, modem and checksums in the ignored `stock/J200GDCU2ARL1/`.
These files are local to that installation. Verify that set locally with

```sh
(cd stock/J200GDCU2ARL1 && sha256sum -c SHA256SUMS)
```

## Documentation site

The [Documentation workflow](https://github.com/yashoswalyo/j2lte/actions/workflows/docs.yml)
builds the guides with MkDocs and the shadcn theme. It checks pull requests
and pushes to `main` and can also run manually. Preview locally from the
project root with Python 3.14.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-docs.txt
python -m mkdocs build --strict
python -m mkdocs serve
```

Open `http://127.0.0.1:8000/j2lte/` for the preview. The build uses
`README.md` and `nura/README.md` alongside the guides and images in `docs/`.
The workflow uploads only the generated `site/` directory. Keep device
backups, personal settings and release archives out of the docs directory.

The workflow deploys successful builds from `main` to
[GitHub Pages](https://yashoswalyo.github.io/j2lte/). Pull requests
build the site for review without deploying it.

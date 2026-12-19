# Credits and references

Thank you to the maintainers, contributors and archivists who made it possible to turn the Galaxy J2 LTE into a pocket Linux console. This is an independent SM-J200G port. The links below identify the work we used, the references that guided decisions and the people behind them.

## Getting the J2 to boot

| Project or resource | Contribution to this port |
| --- | --- |
| [Samsung Galaxy J2 on Team Win](https://twrp.me/samsung/samsunggalaxyj2.html) · [j2lte downloads](https://dl.twrp.me/j2lte/) | Team Win and listed maintainer Dees_Troy provided the device-specific recovery. We used `twrp-3.7.0_9-0-j2lte.img` for the 3.10.9 kernel, device tree and ADB daemon. |
| [Team Win kernel sources](https://github.com/TeamWin/android_kernel_samsung_j2lte) · [device files](https://github.com/TeamWin/android_device_samsung_j2lte) | Reference material for the Exynos 3475 board, its drivers and recovery layout. The build uses the kernel from the recovery image. |
| [FWAtlas](https://fwatlas.com/samsung/galaxy-j2-sm-j200g/j200gdcu2arl1) · [Internet Archive copy](https://archive.org/details/fwatlas-samsung-sm-j200g-j200gdcu2arl1) | Preserved the J200GDCU2ARL1 Samsung firmware used to verify the original BOOT and RECOVERY. The reference phone supplied its Broadcom Wi-Fi and Bluetooth files. |
| [Samsung Knox documentation](https://docs.samsungknox.com/admin/fundamentals/whitepaper/samsung-knox-mobile-security/system-security/hw-backed-security/) | Explains the permanent warranty bit and why the [installation guide](INSTALL.md) warns about custom images before the first flash. |
| [Heimdall](https://git.sr.ht/~grimler/Heimdall) · [Fedora packages](https://packages.fedoraproject.org/pkgs/heimdall/heimdall/) | The Download Mode tool used to read Samsung's partition table and flash recovery from Linux. |

## Linux and the touch console

- [Nura](https://docs.nura.eco/pmaports/main/releases.html) and [postmarketOS](https://postmarketos.org/) provided the mobile Linux packaging foundation. The [console package](https://pkgs.nura.eco/package/main/postmarketos/armv7/postmarketos-ui-console), [v26.12 repository](https://mirror.nura.eco/postmarketos/v26.12/) and [signing key](https://mirror.nura.eco/build.postmarketos.org.rsa.pub) guided the choice and verification of the ARMv7 userspace.
- [Alpine Linux](https://alpinelinux.org/), its [ARMv7 package archive](https://dl-cdn.alpinelinux.org/alpine/v3.25/main/armv7/), [apk-tools](https://gitlab.alpinelinux.org/alpine/apk-tools), [musl](https://musl.libc.org/) and [BusyBox](https://busybox.net/) supplied the RAM recovery environment, package management and compact boot utilities.
- [Buffybox and Buffyboard](https://gitlab.nura.eco/nura/buffybox/-/tree/3.6.0/buffyboard) provided the on-screen keyboard. [LVGL](https://lvgl.io/), [libinput](https://wayland.freedesktop.org/libinput/doc/latest/) and the kernel's [uinput interface](https://docs.kernel.org/input/uinput.html) underpin the keyboard and input path. The [J2 adapter](../nura/legacy-input.c) handles the older kernel interface.
- The Linux [virtual console manual](https://man7.org/linux/man-pages/man4/vcs.4.html) documents the character and attribute data used by [the renderer](../display.c). [kbd](https://kbd-project.org/) and [Terminus Font](https://terminus-font.sourceforge.net/) supplied glyphs for the regular and compact consoles.

## USB, remote access and wireless

| Project or reference | How it helped |
| --- | --- |
| [Android Debug Bridge](https://developer.android.com/tools/adb) · [Debian adbd for ARM](https://packages.debian.org/trixie/armhf/adbd) · [Linux USB gadget documentation](https://docs.kernel.org/usb/gadget_configfs.html) | Helped distinguish the laptop client, device daemon and USB gadget. The J2 uses Samsung's legacy Android USB interface and the TWRP daemon. |
| [Dropbear SSH](https://matt.ucc.asn.au/dropbear/dropbear.html) · [Debian Dropbear manual](https://manpages.debian.org/trixie/dropbear-bin/dropbear.8.en.html) · [OpenSSH](https://www.openssh.com/) | Lightweight SSH server, startup flags and the laptop client used by [ssh-j2](../ssh-j2). See [Dropbear configuration](PORT.md#usb-and-dropbear-ssh). |
| [wpa_supplicant](https://w1.fi/wpa_supplicant/) · [iw](https://wireless.docs.kernel.org/en/latest/en/users/documentation/iw.html) | Wi-Fi association, automatic reconnection and control of Broadcom power saving. |
| [NetworkManager](https://networkmanager.dev/) · [configuration reference](https://networkmanager.pages.freedesktop.org/NetworkManager/NetworkManager/NetworkManager.conf.html) · [D-Bus](https://www.freedesktop.org/wiki/Software/dbus/) · [Cloudflare DNS](https://developers.cloudflare.com/1.1.1.1/) | The optional network manager, terminal network selector, system bus and DNS configuration described in [Wi-Fi startup](../nura/README.md#wi-fi-startup). |
| [BlueKitchen BTstack](https://github.com/bluekitchen/btstack/tree/51e11ce3692abfe31b4ee3d66cffdeb1ae1626f2) · [Linux UHID](https://docs.kernel.org/hid/uhid.html) | Bluetooth LE and keyboard input for the Logitech Pebble Keys 2 K380s. This build uses the older UHID interface available on the J2. |

The BTstack build also uses [micro-ecc](https://github.com/kmackay/micro-ecc), [tinydir](https://github.com/cxong/tinydir) and [Philip J. Erdelsky's Rijndael implementation](https://github.com/bluekitchen/btstack/blob/51e11ce3692abfe31b4ee3d66cffdeb1ae1626f2/3rd-party/rijndael/rijndael.c).

## Building, storage and testing

- [Fedora](https://fedoraproject.org/), [Python](https://www.python.org/), [Clang](https://clang.llvm.org/), [LLD](https://lld.llvm.org/) and [compiler-rt](https://compiler-rt.llvm.org/) provided the host environment and ARM cross-build tools.
- [QEMU](https://www.qemu.org/) ran package installation and the disposable ARM guests used for boot, storage, keyboard and tab tests.
- The [Linux device-mapper linear target](https://docs.kernel.org/admin-guide/device-mapper/linear.html), [LVM2 tools](https://sourceware.org/lvm2/), [util-linux](https://github.com/util-linux/util-linux), [e2fsprogs](https://e2fsprogs.sourceforge.net/) and [LZ4](https://github.com/lz4/lz4) helped us [combine SYSTEM and USERDATA](EXPAND.md), check ext4 and preserve offline backups.

## Other ports we studied

[Cheip OS](https://github.com/cheipstudio-cmyk/cheip-os), its [porting guide](https://github.com/cheipstudio-cmyk/cheip-os/blob/main/docs/PORTING.md), [issue 44](https://github.com/cheipstudio-cmyk/cheip-os/issues/44), [display code](https://github.com/cheipstudio-cmyk/cheip-os/blob/main/shell/vendor/i-slint-backend-linuxkms-1.19.1/display/swdisplay.rs) and [system integration](https://github.com/cheipstudio-cmyk/cheip-os/blob/main/shell/src/system.rs#L19-L26) helped us assess the graphics requirements of a full mobile shell.

We also compared the [Droidian porting guide](https://docs.droidian.org/docs/porting/), [UBports preparation guide](https://docs.ubports.com/en/latest/porting/introduction/Preparations.html) and [postmarketOS device catalogue](https://wiki.postmarketos.org/wiki/Devices). These were research references. The tested installation boots Nura with a text console.

## Documentation and hosting

[MkDocs](https://www.mkdocs.org/), [mkdocs-shadcn by asiffer](https://asiffer.github.io/mkdocs-shadcn/), [shadcn/ui](https://ui.shadcn.com/) and [Pygments](https://pygments.org/) provide the site generator, theme, design inspiration and code highlighting. [GitHub Actions](https://github.com/features/actions) builds the site using [checkout](https://github.com/actions/checkout), [setup-python](https://github.com/actions/setup-python) and [upload-pages-artifact](https://github.com/actions/upload-pages-artifact). [deploy-pages](https://github.com/actions/deploy-pages) handles publishing when [GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages) is enabled.

## Package credits and licenses

See the [package inventory](PACKAGES.md) for upstream links, versions and declared licenses of all 173 APK files listed in [the dependency manifest](https://github.com/yashoswalyo/j2lte/releases/tag/build-inputs-v1). The other six files are three signed repository indexes, one public signing key, the Team Win image and the BTstack source archive.

Each project retains its own license. In particular, the [pinned BTstack license](https://github.com/bluekitchen/btstack/blob/51e11ce3692abfe31b4ee3d66cffdeb1ae1626f2/LICENSE) limits use and redistribution to personal, noncommercial purposes and requires notices. See `/usr/share/licenses/j2-keyboard/` on the built system. Review upstream distribution terms before sharing binaries or archives. Credits alone do not grant redistribution rights.

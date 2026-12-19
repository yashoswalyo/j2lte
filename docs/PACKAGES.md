# Package inventory

This list credits all 173 APK files listed in [the build-inputs-v1 manifest](https://github.com/yashoswalyo/j2lte/releases/tag/build-inputs-v1). Each link, version, architecture and license comes from the package’s own `.PKGINFO` record. Some historical project URLs may have moved. Packages used in multiple stages appear in each relevant group. The manifest includes build tools as well as software installed on the J2.

See [Credits and references](CREDITS.md) for the kernel, firmware, tools and research behind the port. The [Alpine manifest](../armv7.sha256) and [Nura manifest](../nura/repo.sha256) record the pinned package hashes. The [build guide](BUILD.md) covers the remaining inputs.

## Nura ARMv7

| Package | Version | Architecture | Declared license |
| --- | --- | --- | --- |
| [boot-deploy](https://gitlab.nura.eco/nura/boot-deploy) | `0.25.0-r1` | noarch | GPL-2.0-or-later |
| [buffyboard](https://gitlab.postmarketos.org/postmarketOS/buffybox) | `3.6.0-r0` | armv7 | GPL-3.0-or-later |
| [buffybox-doc](https://gitlab.postmarketos.org/postmarketOS/buffybox) | `3.6.0-r0` | noarch | GPL-3.0-or-later |
| [devicepkg-utils](https://postmarketos.org) | `0.3.3-r0` | noarch | MIT |
| [esystemd-sysusers-openrc](https://github.com/systemd/systemd) | `262-r0` | noarch | MIT AND GPL-2.0-only AND LGPL-2.1-or-later |
| [esystemd-sysusers](https://github.com/systemd/systemd) | `262-r0` | armv7 | MIT AND GPL-2.0-only AND LGPL-2.1-or-later |
| [esystemd-tmpfiles-openrc](https://github.com/systemd/systemd) | `262-r0` | noarch | MIT AND GPL-2.0-only AND LGPL-2.1-or-later |
| [esystemd-tmpfiles](https://github.com/systemd/systemd) | `262-r0` | armv7 | MIT AND GPL-2.0-only AND LGPL-2.1-or-later |
| [esystemd](https://github.com/systemd/systemd) | `262-r0` | armv7 | MIT AND GPL-2.0-only AND LGPL-2.1-or-later |
| [eudev-openrc](https://github.com/eudev-project/eudev) | `9999.3.2.14-r7` | noarch | GPL-2.0-or-later |
| [eudev](https://github.com/eudev-project/eudev) | `9999.3.2.14-r7` | armv7 | GPL-2.0-or-later |
| [iskey](https://gitlab.postmarketos.org/postmarketOS/buffybox) | `3.6.0-r0` | armv7 | GPL-3.0-or-later |
| [postmarketos-base-apk](https://postmarketos.org) | `81-r0` | noarch | GPL-3.0-or-later |
| [postmarketos-base-openrc](https://postmarketos.org) | `81-r0` | noarch | GPL-3.0-or-later |
| [postmarketos-base-ssh](https://postmarketos.org) | `81-r0` | noarch | GPL-3.0-or-later |
| [postmarketos-base-sudo](https://postmarketos.org) | `81-r0` | noarch | GPL-3.0-or-later |
| [postmarketos-base-udev](https://postmarketos.org) | `81-r0` | noarch | GPL-3.0-or-later |
| [postmarketos-base](https://postmarketos.org) | `81-r0` | noarch | GPL-3.0-or-later |
| [postmarketos-baselayout](https://postmarketos.org) | `81-r0` | noarch | GPL-3.0-or-later |
| [postmarketos-buffybox-iskey](https://postmarketos.org) | `1-r0` | noarch | GPL-3.0-or-later |
| [postmarketos-buffybox-unl0kr](https://postmarketos.org) | `1-r0` | noarch | GPL-3.0-or-later |
| [postmarketos-initramfs](https://postmarketos.org) | `3.12.8-r0` | noarch | GPL-2.0-or-later |
| [postmarketos-keys](https://postmarketos.org/) | `1-r1` | noarch | MIT |
| [postmarketos-mkinitfs](https://gitlab.postmarketos.org/postmarketOS/postmarketos-mkinitfs) | `2.12.2-r0` | armv7 | GPL-2.0-or-later |
| [postmarketos-release](https://postmarketos.org) | `81-r0` | noarch | GPL-3.0-or-later |
| [postmarketos-zram-openrc](https://postmarketos.org) | `4-r0` | noarch | GPL-3.0-or-later |
| [postmarketos-zram](https://postmarketos.org) | `4-r0` | noarch | GPL-3.0-or-later |
| [unl0kr](https://gitlab.postmarketos.org/postmarketOS/buffybox) | `3.6.0-r0` | armv7 | GPL-3.0-or-later |
| [xkeyboard-config](https://gitlab.freedesktop.org/xkeyboard-config/xkeyboard-config) | `99992.49-r0` | armv7 | MIT |

## Alpine main ARMv7

| Package | Version | Architecture | Declared license |
| --- | --- | --- | --- |
| [alpine-baselayout-data](https://gitlab.alpinelinux.org/alpine/aports/-/tree/master/main/alpine-baselayout) | `3.8.0-r0` | noarch | GPL-2.0-only |
| [alpine-baselayout](https://gitlab.alpinelinux.org/alpine/aports/-/tree/master/main/alpine-baselayout) | `3.8.0-r0` | noarch | GPL-2.0-only |
| [alpine-conf](https://gitlab.alpinelinux.org/alpine/alpine-conf) | `3.23.0-r0` | armv7 | MIT |
| [alpine-keys](https://alpinelinux.org) | `2.6-r0` | armv7 | MIT |
| [alpine-release](https://alpinelinux.org) | `3.25.1-r0` | noarch | MIT |
| [apk-tools-static](https://gitlab.alpinelinux.org/alpine/apk-tools) | `3.0.12-r0` | armv7 | GPL-2.0-only |
| [apk-tools](https://gitlab.alpinelinux.org/alpine/apk-tools) | `3.0.12-r0` | armv7 | GPL-2.0-only |
| [blkid](https://git.kernel.org/cgit/utils/util-linux/util-linux.git) | `2.42.4-r3` | armv7 | LGPL-1.0-only |
| [bridge](https://wiki.alpinelinux.org/wiki/Bridge) | `1.5-r5` | noarch | GPL-2.0-or-later |
| [btrfs-progs-openrc](https://btrfs.wiki.kernel.org) | `7.3-r0` | noarch | GPL-2.0-or-later |
| [btrfs-progs-udev](https://btrfs.wiki.kernel.org) | `7.3-r0` | noarch | GPL-2.0-or-later |
| [btrfs-progs](https://btrfs.wiki.kernel.org) | `7.3-r0` | armv7 | GPL-2.0-or-later |
| [busybox-binsh](https://busybox.net/) | `1.38.0-r9` | noarch | GPL-2.0-only |
| [busybox-extras](https://busybox.net/) | `1.38.0-r9` | armv7 | GPL-2.0-only |
| [busybox-mdev-openrc](https://busybox.net/) | `1.38.0-r9` | noarch | GPL-2.0-only |
| [busybox-openrc](https://busybox.net/) | `1.38.0-r9` | noarch | GPL-2.0-only |
| [busybox](https://busybox.net/) | `1.38.0-r9` | armv7 | GPL-2.0-only |
| [bzip2](https://sourceware.org/bzip2/) | `1.0.8-r6` | armv7 | bzip2-1.0.6 |
| [ca-certificates-bundle](https://www.mozilla.org/en-US/about/governance/policies/security-group/certs/) | `20261020-r0` | noarch | MPL-2.0 AND MIT |
| [ca-certificates](https://www.mozilla.org/en-US/about/governance/policies/security-group/certs/) | `20261020-r0` | armv7 | MPL-2.0 AND MIT |
| [cryptsetup-libs](https://gitlab.com/cryptsetup/cryptsetup) | `2.8.8-r0` | armv7 | GPL-2.0-or-later WITH cryptsetup-OpenSSL-exception |
| [cryptsetup-openrc](https://gitlab.com/cryptsetup/cryptsetup) | `2.8.8-r0` | noarch | GPL-2.0-or-later WITH cryptsetup-OpenSSL-exception |
| [cryptsetup](https://gitlab.com/cryptsetup/cryptsetup) | `2.8.8-r0` | armv7 | GPL-2.0-or-later WITH cryptsetup-OpenSSL-exception |
| [dbus-libs](https://www.freedesktop.org/Software/dbus) | `1.16.6-r0` | armv7 | AFL-2.1 OR GPL-2.0-or-later |
| [device-mapper-libs](https://sourceware.org/lvm2/) | `2.03.44-r1` | armv7 | GPL-2.0-or-later AND LGPL-2.1-or-later |
| [device-mapper-udev](https://sourceware.org/lvm2/) | `2.03.44-r1` | noarch | GPL-2.0-or-later AND LGPL-2.1-or-later |
| [device-mapper](https://sourceware.org/lvm2/) | `2.03.44-r1` | armv7 | GPL-2.0-or-later AND LGPL-2.1-or-later |
| [dosfstools](https://github.com/dosfstools/dosfstools) | `4.2-r2` | armv7 | GPL-3.0-or-later |
| [dropbear-openrc](https://matt.ucc.asn.au/dropbear/dropbear.html) | `2026.94-r0` | noarch | MIT |
| [dropbear](https://matt.ucc.asn.au/dropbear/dropbear.html) | `2026.94-r0` | armv7 | MIT |
| [e2fsprogs-extra](https://e2fsprogs.sourceforge.net/) | `1.47.4-r0` | armv7 | GPL-2.0-or-later AND LGPL-2.0-or-later AND BSD-3-Clause AND MIT |
| [e2fsprogs-libs](https://e2fsprogs.sourceforge.net/) | `1.47.4-r0` | armv7 | GPL-2.0-or-later AND LGPL-2.0-or-later AND BSD-3-Clause AND MIT |
| [e2fsprogs](https://e2fsprogs.sourceforge.net/) | `1.47.4-r0` | armv7 | GPL-2.0-or-later AND LGPL-2.0-or-later AND BSD-3-Clause AND MIT |
| [eudev-libs](https://github.com/eudev-project/eudev) | `3.2.15-r0` | armv7 | GPL-2.0-or-later |
| [f2fs-tools-libs](http://git.kernel.org/cgit/linux/kernel/git/jaegeuk/f2fs-tools.git) | `1.17.0-r0` | armv7 | GPL-2.0-or-later OR LGPL-2.1-or-later |
| [f2fs-tools](http://git.kernel.org/cgit/linux/kernel/git/jaegeuk/f2fs-tools.git) | `1.17.0-r0` | armv7 | GPL-2.0-or-later OR LGPL-2.1-or-later |
| [font-terminus](https://terminus-font.sourceforge.net/) | `4.49.1-r4` | noarch | OFL-1.1 |
| [hwdata-pci](https://github.com/vcrhonek/hwdata) | `0.413-r0` | noarch | GPL-2.0-or-later OR XFree86-1.1 |
| [ifupdown-ng-wifi](https://github.com/ifupdown-ng/ifupdown-ng) | `0.13.0-r0` | armv7 | ISC |
| [ifupdown-ng](https://github.com/ifupdown-ng/ifupdown-ng) | `0.13.0-r0` | armv7 | ISC |
| [inih](https://github.com/benhoyt/inih) | `62-r0` | armv7 | BSD-3-Clause |
| [iw](https://wireless.docs.kernel.org/en/latest/en/users/documentation/iw.html) | `6.17-r0` | armv7 | ISC |
| [json-c](https://github.com/json-c/json-c/wiki) | `0.19-r1` | armv7 | MIT |
| [kbd-misc](https://kbd-project.org/) | `2.10.0-r0` | noarch | GPL-2.0-or-later |
| [kbd-openrc](https://kbd-project.org/) | `2.10.0-r0` | noarch | GPL-2.0-or-later |
| [kbd](https://kbd-project.org/) | `2.10.0-r0` | armv7 | GPL-2.0-or-later |
| [kmod-libs](http://git.kernel.org/?p=utils/kernel/kmod/kmod.git;a=summary) | `34.4-r0` | armv7 | LGPL-2.1-or-later |
| [kmod](http://git.kernel.org/?p=utils/kernel/kmod/kmod.git;a=summary) | `34.4-r0` | armv7 | GPL-2.0-or-later |
| [libapk](https://gitlab.alpinelinux.org/alpine/apk-tools) | `3.0.12-r0` | armv7 | GPL-2.0-only |
| [libblkid](https://git.kernel.org/cgit/utils/util-linux/util-linux.git) | `2.42.4-r3` | armv7 | LGPL-2.1-or-later |
| [libcap2](https://sites.google.com/site/fullycapable/) | `2.78-r1` | armv7 | BSD-3-Clause OR GPL-2.0-only |
| [libcom_err](https://e2fsprogs.sourceforge.net/) | `1.47.4-r0` | armv7 | GPL-2.0-or-later AND LGPL-2.0-or-later AND BSD-3-Clause AND MIT |
| [libcrypto3](https://www.openssl.org/) | `3.5.10-r0` | armv7 | Apache-2.0 |
| [libdrm](https://gitlab.freedesktop.org/mesa/drm) | `2.4.134-r0` | armv7 | MIT |
| [libeconf](https://github.com/openSUSE/libeconf) | `0.8.8-r0` | armv7 | MIT |
| [libedit](https://www.thrysoee.dk/editline) | `20260512.3.1-r0` | armv7 | BSD-3-Clause |
| [libfdisk](https://git.kernel.org/cgit/utils/util-linux/util-linux.git) | `2.42.4-r3` | armv7 | LGPL-2.1-or-later |
| [libgcc](https://gcc.gnu.org) | `15.2.0-r9` | armv7 | GPL-2.0-or-later AND LGPL-2.1-or-later |
| [liblastlog2](https://git.kernel.org/cgit/utils/util-linux/util-linux.git) | `2.42.4-r3` | armv7 | BSD-2-Clause |
| [libmount](https://git.kernel.org/cgit/utils/util-linux/util-linux.git) | `2.42.4-r3` | armv7 | LGPL-2.1-or-later |
| [libncursesw](https://invisible-island.net/ncurses/) | `6.6_p20261114-r0` | armv7 | X11 |
| [libnl3](http://www.infradead.org/~tgr/libnl/) | `3.12.0-r0` | armv7 | LGPL-2.1-or-later |
| [libpciaccess](https://xorg.freedesktop.org/) | `0.19-r0` | armv7 | X11 |
| [libsmartcols](https://git.kernel.org/cgit/utils/util-linux/util-linux.git) | `2.42.4-r3` | armv7 | LGPL-2.1-or-later |
| [libssl3](https://www.openssl.org/) | `3.5.10-r0` | armv7 | Apache-2.0 |
| [libucontext](https://github.com/kaniini/libucontext) | `1.5.2-r0` | armv7 | ISC |
| [libuuid](https://git.kernel.org/cgit/utils/util-linux/util-linux.git) | `2.42.4-r3` | armv7 | BSD-3-Clause |
| [libxkbcommon](https://xkbcommon.org/) | `1.13.2-r0` | armv7 | MIT AND MIT-open-group AND HPND AND HPND-sell-variant AND LicenseRef-digital-equipment-corporation |
| [libxml2](https://gitlab.gnome.org/GNOME/libxml2) | `2.13.9-r5` | armv7 | MIT |
| [linux-pam](https://www.kernel.org/pub/linux/libs/pam) | `1.7.3-r0` | armv7 | BSD-3-Clause |
| [losetup](https://git.kernel.org/cgit/utils/util-linux/util-linux.git) | `2.42.4-r3` | armv7 | GPL-2.0-or-later |
| [lz4](https://github.com/lz4/lz4) | `1.10.0-r1` | armv7 | BSD-2-Clause AND GPL-2.0-or-later |
| [lzo](https://www.oberhumer.com/opensource/lzo) | `2.10-r5` | armv7 | GPL-2.0-or-later |
| [mdev-conf](https://gitlab.alpinelinux.org/alpine/mdev-conf) | `4.11.1-r0` | noarch | MIT |
| [merge-usr](https://gitlab.alpinelinux.org/postmarketos/merge-usr) | `1.0.3_git20260616-r0` | armv7 | GPL-2.0-or-later |
| [mount](https://git.kernel.org/cgit/utils/util-linux/util-linux.git) | `2.42.4-r3` | armv7 | GPL-3.0-or-later AND GPL-2.0-or-later AND GPL-2.0-only AND GPL-1.0-only AND LGPL-2.1-or-later AND BSD-1-Clause AND BSD-3-Clause AND BSD-4-Clause-UC AND MIT AND Public-Domain |
| [musl-utils](https://musl.libc.org/) | `1.2.6-r7` | armv7 | MIT AND BSD-2-Clause AND GPL-2.0-or-later |
| [musl](https://musl.libc.org/) | `1.2.6-r7` | armv7 | MIT |
| [ncurses-terminfo-base](https://invisible-island.net/ncurses/) | `6.6_p20261114-r0` | noarch | X11 |
| [openrc-user-pam](https://github.com/OpenRC/openrc) | `0.64.3-r1` | armv7 | BSD-2-Clause |
| [openrc](https://github.com/OpenRC/openrc) | `0.64.3-r1` | armv7 | BSD-2-Clause |
| [openssh-keygen](https://www.openssh.com/portable.html) | `10.6_p2-r0` | armv7 | SSH-OpenSSH |
| [openssh-server-common-openrc](https://www.openssh.com/portable.html) | `10.6_p2-r0` | noarch | SSH-OpenSSH |
| [openssh-server-common](https://www.openssh.com/portable.html) | `10.6_p2-r0` | noarch | SSH-OpenSSH |
| [openssh-server-pam](https://www.openssh.com/portable.html) | `10.6_p2-r0` | armv7 | SSH-OpenSSH |
| [parted](https://www.gnu.org/software/parted/parted.html) | `3.8-r0` | armv7 | GPL-3.0-or-later |
| [pcsc-lite-libs](https://pcsclite.apdu.fr/) | `2.5.2-r0` | armv7 | BSD-3-Clause AND BSD-2-Clause AND ISC |
| [pkgconf](https://github.com/pkgconf/pkgconf) | `3.0.11-r0` | armv7 | ISC |
| [popt](https://github.com/rpm-software-management/popt) | `1.19-r4` | armv7 | MIT |
| [readline](https://tiswww.cwru.edu/php/chet/readline/rltop.html) | `8.3.3-r1` | armv7 | GPL-3.0-or-later |
| [runuser](https://git.kernel.org/cgit/utils/util-linux/util-linux.git) | `2.42.4-r3` | armv7 | GPL-2.0-or-later |
| [scanelf](https://wiki.gentoo.org/wiki/Hardened/PaX_Utilities) | `1.3.11-r0` | armv7 | GPL-2.0-only |
| [setarch](https://git.kernel.org/cgit/utils/util-linux/util-linux.git) | `2.42.4-r3` | armv7 | GPL-3.0-or-later AND GPL-2.0-or-later AND GPL-2.0-only AND GPL-1.0-only AND LGPL-2.1-or-later AND BSD-1-Clause AND BSD-3-Clause AND BSD-4-Clause-UC AND MIT AND Public-Domain |
| [skalibs-libs](https://skarnet.org/software/skalibs/) | `2.16.0.0-r0` | armv7 | ISC |
| [sqlite-libs](https://www.sqlite.org/) | `3.54.1-r0` | armv7 | blessing |
| [ssl_client](https://busybox.net/) | `1.38.0-r9` | armv7 | GPL-2.0-only |
| [tzdata](https://www.iana.org/time-zones) | `2026f-r0` | noarch | Public-Domain |
| [udev-init-scripts-openrc](https://gitweb.gentoo.org/repo/gentoo.git/tree/sys-fs/udev-init-scripts) | `35-r1` | noarch | GPL-2.0-only |
| [udev-init-scripts](https://gitweb.gentoo.org/repo/gentoo.git/tree/sys-fs/udev-init-scripts) | `35-r1` | noarch | GPL-2.0-only |
| [umount](https://git.kernel.org/cgit/utils/util-linux/util-linux.git) | `2.42.4-r3` | armv7 | GPL-3.0-or-later AND GPL-2.0-or-later AND GPL-2.0-only AND GPL-1.0-only AND LGPL-2.1-or-later AND BSD-1-Clause AND BSD-3-Clause AND BSD-4-Clause-UC AND MIT AND Public-Domain |
| [userspace-rcu](https://liburcu.org/) | `0.15.3-r0` | armv7 | LGPL-2.1-or-later |
| [util-linux-login](https://git.kernel.org/cgit/utils/util-linux/util-linux.git) | `2.42.4-r3` | armv7 | GPL-2.0-or-later AND BSD-1-Clause |
| [util-linux-misc](https://git.kernel.org/cgit/utils/util-linux/util-linux.git) | `2.42.4-r3` | armv7 | GPL-3.0-or-later AND GPL-2.0-or-later AND GPL-2.0-only AND GPL-1.0-only AND LGPL-2.1-or-later AND BSD-1-Clause AND BSD-3-Clause AND BSD-4-Clause-UC AND MIT AND Public-Domain |
| [utmps-libs](https://skarnet.org/software/utmps/) | `0.1.3.4-r1` | armv7 | ISC |
| [wpa_supplicant-openrc](https://w1.fi/wpa_supplicant/) | `2.12.2-r0` | noarch | BSD-3-Clause |
| [wpa_supplicant](https://w1.fi/wpa_supplicant/) | `2.12.2-r0` | armv7 | BSD-3-Clause |
| [xfsprogs-extra](https://xfs.org/index.php/Main_Page) | `7.3.0-r0` | armv7 | LGPL-2.1-or-later |
| [xfsprogs](https://xfs.org/index.php/Main_Page) | `7.3.0-r0` | armv7 | LGPL-2.1-or-later |
| [xz-libs](https://tukaani.org/xz/) | `5.8.5-r0` | armv7 | GPL-2.0-or-later AND 0BSD AND Public-Domain AND LGPL-2.1-or-later |
| [xz](https://tukaani.org/xz/) | `5.8.5-r0` | armv7 | GPL-2.0-or-later AND 0BSD AND Public-Domain AND LGPL-2.1-or-later |
| [zlib](https://zlib.net/) | `1.4-r0` | armv7 | Zlib |
| [zstd-libs](https://facebook.github.io/zstd/) | `1.6.0-r1` | armv7 | BSD-3-Clause OR GPL-2.0-or-later |

## Alpine community ARMv7

| Package | Version | Architecture | Declared license |
| --- | --- | --- | --- |
| [beebzzr](https://scm.dersco.re/utils/beebzzr.git) | `0_git20251214-r0` | armv7 | BSD-3-Clause |
| [generate-kernel-cmdline](https://gitlab.nura.eco/nura/generate-kernel-cmdline) | `1.0-r1` | armv7 | GPL-3.0-or-later |
| [libevdev](https://www.freedesktop.org/wiki/Software/libevdev) | `1.13.6-r0` | armv7 | MIT |
| [libinput-libs](https://www.freedesktop.org/wiki/Software/libinput) | `1.32.0-r0` | armv7 | MIT |
| [libinput-udev](https://www.freedesktop.org/wiki/Software/libinput) | `1.32.0-r0` | armv7 | MIT |
| [logbookd-openrc](https://git.sr.ht/~martijnbraam/logbookd) | `0.2.4-r4` | noarch | MIT |
| [logbookd](https://git.sr.ht/~martijnbraam/logbookd) | `0.2.4-r4` | armv7 | MIT |
| [mtdev](http://bitmath.org/code/mtdev/) | `1.1.7-r0` | armv7 | MIT |
| [sudo](https://www.sudo.ws/sudo/) | `1.9.17_p2-r4` | armv7 | custom ISC |
| [unudhcpd-openrc](https://gitlab.nura.eco/nura/unudhcpd) | `0.5.0-r1` | noarch | GPL-3.0-or-later |
| [unudhcpd](https://gitlab.nura.eco/nura/unudhcpd) | `0.5.0-r1` | armv7 | GPL-3.0-or-later |

## Recovery and build tools

| Package | Version | Architecture | Declared license |
| --- | --- | --- | --- |
| [alpine-keys](https://alpinelinux.org) | `2.6-r0` | x86_64 | MIT |
| [apk-tools-static](https://gitlab.alpinelinux.org/alpine/apk-tools) | `3.0.12-r0` | x86_64 | GPL-2.0-only |
| [busybox-extras](https://busybox.net/) | `1.38.0-r9` | armv7 | GPL-2.0-only |
| [busybox](https://busybox.net/) | `1.38.0-r9` | armv7 | GPL-2.0-only |
| [compiler-rt](https://llvm.org/) | `23.1.6-r0` | armv7 | Apache-2.0 |
| [dbus-libs](https://www.freedesktop.org/Software/dbus) | `1.16.6-r0` | armv7 | AFL-2.1 OR GPL-2.0-or-later |
| [dropbear](https://matt.ucc.asn.au/dropbear/dropbear.html) | `2026.94-r0` | armv7 | MIT |
| [iw](https://wireless.docs.kernel.org/en/latest/en/users/documentation/iw.html) | `6.17-r0` | armv7 | ISC |
| [kbd-misc](https://kbd-project.org/) | `2.10.0-r0` | noarch | GPL-2.0-or-later |
| [libcrypto3](https://www.openssl.org/) | `3.5.10-r0` | armv7 | Apache-2.0 |
| [libnl3](http://www.infradead.org/~tgr/libnl/) | `3.12.0-r0` | armv7 | LGPL-2.1-or-later |
| [libssl3](https://www.openssl.org/) | `3.5.10-r0` | armv7 | Apache-2.0 |
| [linux-headers](https://kernel.org/) | `7.2.1-r0` | armv7 | GPL-2.0-only |
| [linux-virt](https://www.kernel.org) | `7.3.9-r0` | armv7 | GPL-2.0-only |
| [musl-dev](https://musl.libc.org/) | `1.2.6-r7` | armv7 | MIT |
| [musl](https://musl.libc.org/) | `1.2.6-r7` | armv7 | MIT |
| [pcsc-lite-libs](https://pcsclite.apdu.fr/) | `2.5.2-r0` | armv7 | BSD-3-Clause AND BSD-2-Clause AND ISC |
| [skalibs-libs](https://skarnet.org/software/skalibs/) | `2.16.0.0-r0` | armv7 | ISC |
| [utmps-libs](https://skarnet.org/software/utmps/) | `0.1.3.4-r1` | armv7 | ISC |
| [wpa_supplicant](https://w1.fi/wpa_supplicant/) | `2.12.2-r0` | armv7 | BSD-3-Clause |
| [zlib](https://zlib.net/) | `1.4-r0` | armv7 | Zlib |

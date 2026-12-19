#!/usr/bin/env python3
"""Create a RAM-only Linux recovery test image for the SM-J200G."""

import gzip
import hashlib
import os
from pathlib import Path
import secrets
import shutil
import struct
import subprocess
import tarfile
import tempfile

import bootimg

BASE = Path(__file__).resolve().parent
ALPINE = "https://dl-cdn.alpinelinux.org/alpine/v3.25/main/armv7/"
TWRP = "https://dl.twrp.me/j2lte/twrp-3.7.0_9-0-j2lte.img"
TWRP_HASH = "511cdb53beb756ba39f587032eae28a3b3779accadb501bc10537019d88b6775"
LOCAL = BASE / "local"


def download(name, url, expected):
    path = Path("cache") / name
    if not path.exists():
        with tempfile.NamedTemporaryFile(dir=path.parent) as tmp:
            subprocess.run(["curl", "-fsSL", "--retry", "2", "--max-time", "180",
                            "--referer", url + ".html", url], stdout=tmp, check=True)
            if hashlib.sha256(Path(tmp.name).read_bytes()).hexdigest() != expected:
                raise ValueError(f"Invalid download for {name}")
            shutil.copyfile(tmp.name, path)
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(f"Invalid SHA-256 for {path}")
    return path


def install_packages(root, sysroot):
    for line in Path("armv7.sha256").read_text().splitlines():
        checksum, name = line.split()
        package = download(name, ALPINE + name, checksum)
        with tarfile.open(package, ignore_zeros=True) as archive:
            if name.startswith(("linux-headers-", "musl-dev-")):
                archive.extractall(sysroot, members=(m for m in archive if m.name.startswith("usr/")),
                                   filter="data")
            elif name.startswith("kbd-misc-"):
                font = archive.extractfile("usr/share/consolefonts/default8x16.psfu.gz")
                psf = gzip.decompress(font.read())
                magic, _, offset, _, count, size, height, width = struct.unpack_from("<8I", psf)
                if (magic, size, height, width) != (0x864ab572, 16, 16, 8) or count < 256:
                    raise ValueError("Expected a PSF2 8x16 console font")
                (root / "etc/font").write_bytes(psf[offset:offset + 4096])
            else:
                members = (m for m in archive if m.name.startswith(
                    ("bin/", "lib/", "sbin/", "usr/bin/", "usr/sbin/", "usr/lib/",
                     "usr/share/udhcpc/", "etc/busybox-paths.d/"))
                    and m.name not in ("sbin/eapol_test", "sbin/wpa_passphrase"))
                archive.extractall(root, members=members, filter="data")
    for applet in (root / "etc/busybox-paths.d/busybox").read_text().splitlines():
        if applet != "bin/busybox":
            (root / applet).symlink_to("/bin/busybox")
    (root / "system/bin/sh").symlink_to("/bin/sh")
    (root / "sbin/sh").symlink_to("/bin/sh")
    (root / "var/run").symlink_to("/run")


def build_display(root, sysroot):
    lib = sysroot / "usr/lib"
    subprocess.run([
        "clang", "--target=armv7-alpine-linux-musleabihf", f"--sysroot={sysroot}",
        "-mcpu=cortex-a7", "-mfpu=vfpv3-d16", "-fuse-ld=lld", "-Oz", "-Wall", "-Wextra",
        "-Werror", "-nostdlib", "-no-pie", "-Wl,-s", "-Wl,--dynamic-linker=/lib/ld-musl-armhf.so.1",
        lib / "crt1.o", lib / "crti.o", "display.c", root / "lib/ld-musl-armhf.so.1",
        lib / "crtn.o", "-o", root / "sbin/j2-display",
    ], check=True)


def write_private(path, data):
    with open(path, "wb", opener=lambda p, flags: os.open(p, flags, 0o600)) as f:
        f.write(data)


def install_keyboard(root, sysroot):
    from bt import build_bt

    private = LOCAL / "j2-bt"
    fw = LOCAL / "bcm43438A1.hcd"
    if not fw.exists() and not private.exists():
        return
    if hashlib.sha256(fw.read_bytes()).hexdigest() != build_bt.FIRMWARE:
        raise ValueError("Unexpected Broadcom firmware")
    private.mkdir(mode=0o700, exist_ok=True)
    identity = private / "identity"
    if not identity.exists():
        if (private / "peer").exists() or (private / "bonds.tlv").exists():
            raise ValueError("Missing Bluetooth identity for saved keyboard")
        write_private(identity, secrets.token_bytes(38))
    if identity.stat().st_size != 38:
        raise ValueError("Invalid Bluetooth identity")

    directory = root / "etc/j2-bt"
    directory.mkdir(mode=0o700)
    write_private(directory / fw.name, fw.read_bytes())
    write_private(directory / "identity", identity.read_bytes())
    if (private / "peer").exists() or (private / "bonds.tlv").exists():
        peer = (private / "peer").read_bytes()
        bonds = (private / "bonds.tlv").read_bytes()
        if len(peer) != 7 or not bonds.startswith(b"BTstack") or len(bonds) <= 56:
            raise ValueError("Incomplete keyboard bond")
        write_private(directory / "peer", peer)
        write_private(directory / "bonds.tlv", bonds)

    binary, source = build_bt.compile_bt(sysroot, root / "lib/ld-musl-armhf.so.1", download, ALPINE)
    for file in (binary, BASE / "bt/j2-bluetooth"):
        target = root / "sbin" / file.name
        shutil.copyfile(file, target)
        target.chmod(0o700)
    notices = root / "usr/share/licenses/j2-keyboard"
    notices.mkdir(parents=True)
    shutil.copyfile(source / "LICENSE", notices / "BTstack")
    shutil.copyfile(source / "3rd-party/micro-ecc/LICENSE.txt", notices / "micro-ecc")
    tinydir = (source / "3rd-party/tinydir/tinydir.h").read_text()
    (notices / "tinydir").write_text(tinydir.partition("*/")[0][2:].strip() + "\n")


def install_keys(root):
    client = LOCAL / "id_ed25519"
    if not client.exists():
        subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "j2lte",
                        "-f", client], check=True)
    public = subprocess.check_output(["ssh-keygen", "-y", "-f", client])
    write_private(root / "root/.ssh/authorized_keys", public)
    host = LOCAL / "dropbear_ed25519_host_key"
    keygen = ["qemu-arm-static", "-L", root, root / "usr/bin/dropbearkey"]
    if not host.exists():
        subprocess.run([*keygen, "-t", "ed25519", "-f", host], check=True,
                       stdout=subprocess.DEVNULL)
    write_private(root / "etc/dropbear_host_key", host.read_bytes())
    description = subprocess.check_output([*keygen, "-y", "-f", host])
    key = next(line for line in description.splitlines() if line.startswith(b"ssh-ed25519 "))
    (LOCAL / "known_hosts").write_bytes(b"j2lte " + b" ".join(key.split()[:2]) + b"\n")

    password = LOCAL / "console-password"
    if not password.exists():
        write_private(password, secrets.token_urlsafe(15).encode() + b"\n")
    shadow = LOCAL / "console-hash"
    if not shadow.exists():
        write_private(shadow, subprocess.check_output(["openssl", "passwd", "-6", "-stdin"],
                                                      input=password.read_bytes()))
    write_private(root / "etc/shadow", b"root:" + shadow.read_bytes().strip() +
                  b":19000:0:99999:7:::\nshell:!:19000:0:99999:7:::\n")


def install_adb(root, ramdisk):
    adbd = subprocess.check_output(["cpio", "--quiet", "-i", "--to-stdout", "sbin/adbd"],
                                   input=gzip.decompress(ramdisk))
    if b"/dev/android_adb" not in adbd or b"ro.adb.secure" not in adbd:
        raise ValueError("Incompatible recovery adbd")
    (root / "sbin/adbd").write_bytes(adbd)
    (root / "sbin/adbd").chmod(0o750)
    public = (Path.home() / ".android/adbkey.pub").read_bytes().split()[0]
    (root / "adb_keys").write_bytes(public + b" j2lte-host\n")
    # Android 5 Bionic reads this legacy read-only property area at process startup.
    # ADB verifies the host key and runs as uid 2000. No Android init is involved.
    props = {b"ro.adb.secure": b"1", b"ro.secure": b"1", b"ro.product.device": b"j2lte"}
    area = bytearray(32768)
    struct.pack_into("<4I", area, 0, len(props), 0, 0x504f5250, 0x45434f76)
    for i, (name, value) in enumerate(props.items()):
        offset = 1024 + i * 128
        struct.pack_into("<I", area, 32 + i * 4, (len(name) << 24) | offset)
        struct.pack_into("<32sI92s", area, offset, name, len(value) << 24, value)
    (root / "etc/adb.properties").write_bytes(area)


def main():
    os.chdir(BASE)
    for directory in ("out", "build", "cache", "local"):
        Path(directory).mkdir(mode=0o700, exist_ok=True)
    template = download("twrp.img", TWRP, TWRP_HASH).read_bytes()
    _, recovery_ramdisk, _ = bootimg.parse(template)
    with tempfile.TemporaryDirectory(dir="build") as stage:
        root = Path(stage).resolve() / "root"
        sysroot = root.parent / "sysroot"
        shutil.copytree("rootfs", root)
        for directory in ("dev", "sys", "proc", "run", "var", "tmp", "root/.ssh",
                          "system/etc/wifi", "system/bin", "home/shell", "usr/sbin"):
            (root / directory).mkdir(parents=True, exist_ok=True)
        for directory in ("root", "root/.ssh"):
            (root / directory).chmod(0o700)
        (root / "tmp").chmod(0o1777)
        install_packages(root, sysroot)
        build_display(root, sysroot)
        install_keyboard(root, sysroot)
        install_keys(root)
        install_adb(root, recovery_ramdisk)
        for firmware in ("bcmdhd_sta.bin", "nvram_net.txt"):
            shutil.copyfile(LOCAL / firmware, root / "system/etc/wifi" / firmware)
        wifi = LOCAL / "wpa_supplicant.conf"
        if wifi.exists():
            write_private(root / "etc/wpa_supplicant.conf", wifi.read_bytes())
        ramdisk = bootimg.initramfs(root)
        image = bootimg.repack(template, ramdisk)
        target = Path("out/j2lte-linux-recovery.img")
        write_private(Path(stage) / "image", image)
        os.replace(Path(stage) / "image", target)
        print(f"{target}  {len(image)} / {bootimg.RECOVERY_SIZE} bytes  Wi-Fi profile: {wifi.exists()}")
        print(f"SHA256  {hashlib.sha256(image).hexdigest()}")


if __name__ == "__main__":
    main()

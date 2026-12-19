#!/usr/bin/env python3
"""Build a private Nura ARMv7 ext4 image with package scripts isolated inside QEMU."""
from concurrent.futures import ThreadPoolExecutor
import gzip
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile

BASE = Path(__file__).resolve().parents[1]
os.chdir(BASE)
sys.path.insert(0, str(BASE))
import bootimg
import build
from nura.console_font import compact_font
from nura.keyboard_theme import install_keyboard

WORK = BASE / "build"
REPO = BASE / "cache/nura"
URLS = {
    "nura": "https://mirror.nura.eco/postmarketos/v26.12",
    "main": build.ALPINE.split("/main/")[0] + "/main",
    "community": build.ALPINE.split("/main/")[0] + "/community",
}
APK = WORK / "sbin/apk.static"


def run(*cmd, **kw):
    subprocess.run(cmd, check=True, **kw)


def check(path, expected):
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(f"SHA256 mismatch: {path}")


def package(line):
    sha, name = line.split()
    repo, rel = name.split("/", 1)
    dest = REPO / name
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.is_file():
        with tempfile.NamedTemporaryFile(dir=dest.parent) as f:
            run("curl", "-fsSL", "--proto", "=https", "--proto-redir", "=https",
                "--retry", "2", URLS[repo]+"/"+rel, stdout=f)
            check(Path(f.name), sha)
            shutil.copyfile(f.name, dest)
    check(dest, sha)
    return name


def extract(source, target, member, mode=0o644):
    with tarfile.open(source, ignore_zeros=True) as tar:
        target.write_bytes(tar.extractfile(member).read())
    target.chmod(mode)


def prepare(guest):
    for folder in ("lib", "bin", "sbin", "mnt", "dev", "proc", "sys", "etc/apk/keys"):
        (guest / folder).mkdir(parents=True)
    with ThreadPoolExecutor(max_workers=6) as pool:
        for name in pool.map(package, Path("nura/repo.sha256").read_text().splitlines()):
            target = guest / "repo" / name
            target.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(REPO / name, target)
    (guest / "repositories").write_text("".join(s+"\n" for s in URLS.values()))
    keys = guest / "etc/apk/keys"
    key = build.download("nura/build.postmarketos.org.rsa.pub",
                         "https://mirror.nura.eco/build.postmarketos.org.rsa.pub",
                         "b70e6ffc64a652d63aee0c28cb9ecb2ca3b49d759ca7a023bcb854d08780964b")
    shutil.copyfile(key, keys / key.name)
    key_archive = BASE / "cache/alpine-keys.apk"
    check(key_archive, "7da53029da16114e6879e074b59ef3f5a8aab42c01865b91c35f3715d3fd6afb")
    for suffix in ("524d27bb", "616adfeb"):
        name = f"alpine-devel@lists.alpinelinux.org-{suffix}.rsa.pub"
        extract(key_archive, keys / name, f"usr/share/apk/keys/{name}")
    check(APK, "45a313a83e21e161b6bdaf843cd65e81a9e5b4f7a3a51b3e1345e3e88c792132")
    main = guest / "repo/main/armv7"
    static = next(main.glob("apk-tools-static-*.apk"))
    run(APK, "--keys-dir", keys, "verify", *guest.glob("repo/*/*/APKINDEX.tar.gz"), static)
    extract(static, guest / "apk.static", "sbin/apk.static", 0o755)
    extract(next(main.glob("busybox-[0-9]*.apk")), guest / "bin/busybox", "bin/busybox", 0o755)
    loader = "lib/ld-musl-armhf.so.1"
    extract(next(main.glob("musl-[0-9]*.apk")), guest / loader, loader, 0o755)
    kernel = BASE / "cache/linux-virt-7.3.9-r0.apk"
    check(kernel, "9e524c564d999876f899b415722351a717dffa6e415a7d3229595d3412c296a6")
    with tarfile.open(kernel, ignore_zeros=True) as archive:
        modules = {"virtio_blk", "virtio_mmio", "ext4", "jbd2", "mbcache", "crc16", "loop"}
        for item in archive:
            if item.isfile() and item.name.endswith(".ko.gz") and Path(item.name).name.removesuffix(".ko.gz") in modules:
                (guest / Path(item.name).stem).write_bytes(gzip.decompress(archive.extractfile(item).read()))
    for name in ("guest-init", "packages", "configure"):
        shutil.copy("nura/" + name, guest / ("init" if name == "guest-init" else name))


def j2_files(guest, internal):
    custom = guest / "custom"
    shutil.copytree("nura/files", custom)
    alpine = Path("out/j2lte-linux-recovery.img").read_bytes()
    _, ramdisk, _ = bootimg.parse(alpine)
    private = ["etc/dropbear_host_key", "etc/wpa_supplicant.conf", "etc/j2-bt/*", "etc/shadow"]
    run("cpio", "--quiet", "-id", "--no-absolute-filenames", "sbin/adbd", "sbin/j2-wifi*",
        "sbin/j2-usb", "sbin/j2-rndis", "sbin/j2-bluetooth", "sbin/j2-keyboard",
        "etc/adb.properties", "etc/udhcpd.conf", "etc/font", "adb_keys",
        "root/.ssh/authorized_keys", "system/etc/wifi/*", "usr/share/licenses/j2-keyboard/*",
        *([] if internal else private), cwd=custom, input=gzip.decompress(ramdisk))
    if not internal:
        (custom / "etc/shadow").rename(guest / "console-shadow")
    (custom / "etc/font-6x12").write_bytes(compact_font(REPO))
    install_keyboard(REPO, custom / "usr/lib/j2")
    (custom / "etc/j2-clock").write_text(subprocess.check_output(["date", "+%s"], text=True))
    sysroot = guest.parent / "sysroot"
    for line in Path("armv7.sha256").read_text().splitlines():
        digest, name = line.split()
        if name.startswith(("musl-dev-", "linux-headers-")):
            archive = build.download(name, build.ALPINE + name, digest)
            with tarfile.open(archive, ignore_zeros=True) as tar:
                tar.extractall(sysroot, members=(m for m in tar if m.name.startswith("usr/")), filter="data")
    cc = ["clang", "--target=armv7-alpine-linux-musleabihf", f"--sysroot={sysroot}",
          "-mcpu=cortex-a7", "-mfpu=vfpv3-d16", "-fuse-ld=lld", "-Wall", "-Wextra",
          "-Werror", "-nostdlib", "-Wl,-s"]
    lib = sysroot / "usr/lib"
    musl = guest / "lib/ld-musl-armhf.so.1"
    run(*cc, "-DJ2_TOUCH", "-Oz", "-no-pie", "-Wl,--dynamic-linker=/lib/ld-musl-armhf.so.1",
        lib / "crt1.o", lib / "crti.o", "display.c", musl, lib / "crtn.o",
        "-o", custom / "sbin/j2-console")
    run(*cc, "-Oz", "-no-pie", "-Wl,--dynamic-linker=/lib/ld-musl-armhf.so.1",
        lib / "crt1.o", lib / "crti.o", "nura/buttons.c", musl, lib / "crtn.o",
        "-o", custom / "sbin/j2-buttons")
    (custom / "usr/lib").mkdir(parents=True, exist_ok=True)
    run(*cc, "-Os", "-shared", "-fPIC", "nura/legacy-input.c", musl,
        "-o", custom / "usr/lib/j2-input.so")


def main():
    if sys.argv[1:] not in ([], ["224"], ["--internal"]):
        raise SystemExit("usage: python3 nura/make-image.py [--internal]")
    internal = sys.argv[1:] == ["--internal"]
    size = 2304 if internal else 224
    with tempfile.TemporaryDirectory(dir=WORK) as temp:
        stage = Path(temp)
        guest = stage / "guest"
        prepare(guest)
        j2_files(guest, internal)
        archive = stage / "boot.gz"
        archive.write_bytes(bootimg.initramfs(guest))
        image = stage / "nura.img"
        with image.open("xb") as f:
            image.chmod(0o600)
            f.truncate(size * 1024 * 1024)
        run("mkfs.ext4", "-q", "-m", "0", "-b", "4096", "-L", "j2-nura", "-J", "size=4",
            "-O", "^64bit,^metadata_csum,^metadata_csum_seed,^orphan_file", "-i", "32768",
            "-E", "lazy_itable_init=0,lazy_journal_init=0", image)
        log = WORK / "nura-build.log"
        with log.open("wb") as output:
            run(WORK / "usr/bin/qemu-system-arm", "-M", "virt", "-m", "768M", "-smp", "2",
                "-cpu", "cortex-a15", "-display", "none", "-serial", "stdio", "-monitor",
                "none", "-no-reboot", "-nic", "none", "-kernel", WORK / "vmlinuz",
                "-initrd", archive, "-append", "console=ttyAMA0 quiet panic=1",
                "-drive", f"if=none,id=system,file={image},format=raw",
                "-device", "virtio-blk-device,drive=system", stdout=output,
                stderr=subprocess.STDOUT, timeout=160)
        if b"NURA COMPLETE" not in log.read_bytes():
            raise RuntimeError(f"Guest install failed. Check {log}")
        run("e2fsck", "-fn", image)
        target = BASE / f"out/j2-nura-{size}.img"
        os.replace(image, target)
        print(target)


if __name__ == "__main__":
    main()

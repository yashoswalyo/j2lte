#!/usr/bin/env python3
"""Build a J2 loader with Alpine fallback. Does not write any device partition."""
import argparse
import gzip
import hashlib
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
os.chdir(BASE)
import bootimg

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--combined", action="store_true",
                    help="Boot an already expanded SYSTEM + USERDATA volume; never resize at boot")
args = parser.parse_args()


def storage_tools(root):
    # Use the same pinned ARMv7 packages as Nura. Include repair tools in
    # the RAM fallback so the root filesystem can be checked while offline.
    wanted = {
        "sbin/dmsetup", "usr/lib/libdevmapper.so.1.02", "sbin/e2fsck",
        "usr/sbin/resize2fs", "usr/sbin/tune2fs", "usr/bin/lz4",
        "usr/lib/libe2p.so.2", "usr/lib/libext2fs.so.2", "usr/lib/libcom_err.so.2",
        "usr/lib/libblkid.so.1", "usr/lib/libuuid.so.1", "usr/lib/libeconf.so.0",
        "usr/lib/libgcc_s.so.1",
    }
    for line in Path("nura/repo.sha256").read_text().splitlines():
        digest, name = line.split()
        if not Path(name).name.startswith(("device-mapper-", "e2fsprogs-", "libblkid-",
                                          "libcom_err-", "libuuid-", "libeconf-", "libgcc-", "lz4-")):
            continue
        path = Path("cache/nura") / name
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Invalid package: {name}")
        with tarfile.open(path, ignore_zeros=True) as archive:
            for item in sorted(wanted.intersection(archive.getnames())):
                target = root / item
                # Resolve versioned SONAME links inside the verified archive.
                target.write_bytes(archive.extractfile(item).read())
                target.chmod(0o755)
                wanted.remove(item)
    if wanted:
        raise ValueError(f"Missing storage tools: {sorted(wanted)}")
    shutil.copyfile("nura/combined", root / "nura-combined")
    subprocess.run(["sh", "-n", root / "nura-combined"], check=True)

select = """
for pass in $(seq 1 5); do
    [ -b /dev/mmcblk0p20 ] && break
    sleep 1
done
if grep -qx PARTNAME=SYSTEM /sys/class/block/mmcblk0p20/uevent &&
   [ "$(cat /sys/class/block/mmcblk0p20/size)" = 4718592 ]; then
    nura_enter /dev/mmcblk0p20
fi
"""

source = Path("out/j2lte-linux-recovery.img").read_bytes()
kernel, ramdisk, dt = bootimg.parse(source)
with tempfile.TemporaryDirectory(dir="build") as work:
    root = Path(work).resolve()
    subprocess.run(["cpio", "--quiet", "-id", "--no-absolute-filenames",
                    "--nonmatching", "dev/null", "dev/console"], cwd=root,
                   input=gzip.decompress(ramdisk), check=True)
    init = root / "init"
    text = init.read_text()
    if text.count("exec /sbin/init") != 1:
        raise ValueError("Missing fallback")
    if args.combined:
        storage_tools(root)
        select = ". /nura-combined\nj2_combined_boot\n"
    init.write_text(text.replace("exec /sbin/init",
        ". /nura-enter\n" + select + "echo 'Using Alpine recovery'\nexec /sbin/init"))
    shutil.copyfile("nura/enter", root / "nura-enter")
    rc = root / "etc/rcS"
    # Respect the user preference to leave Bluetooth off, even in fallback.
    rc.write_text(rc.read_text().split("if [ -s /etc/j2-bt/peer ]")[0] + 'echo "J2 Linux ready"\n')
    for path in (init, root / "nura-enter", rc):
        subprocess.run(["sh", "-n", path], check=True)
    result = bootimg.repack(source, bootimg.initramfs(root))
    new_kernel, _, new_dt = bootimg.parse(result)
    if kernel != new_kernel or dt != new_dt or len(result) > 13 * 1024 * 1024:
        raise ValueError("Unexpected J2 boot layout")
    target = BASE / "out" / ("j2-nura-combined-boot.img" if args.combined else "j2-nura-boot.img")
    path = root / "image"
    path.write_bytes(result)
    path.chmod(0o600)
    path.replace(target)
    print(target.name, len(result), hashlib.sha256(result).hexdigest())

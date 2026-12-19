"""Test the actual Nura initramfs and SYSTEM in a disposable ARM virtual machine."""
from pathlib import Path
import gzip
import os
import subprocess
import sys
import tarfile
import tempfile

BASE = Path(__file__).resolve().parents[1]
os.chdir(BASE)
sys.path.insert(0, str(BASE))
import bootimg

image = Path("out/j2-nura-2304.img")
_, ramdisk, _ = bootimg.parse(Path("out/j2-nura-boot.img").read_bytes())
assert image.stat().st_size == 4718592 * 512
assert subprocess.check_output(["cpio", "--quiet", "-i", "--to-stdout", "nura-enter"],
                               input=gzip.decompress(ramdisk)) == Path("nura/enter").read_bytes()
with tempfile.TemporaryDirectory(dir="build") as work:
    tmp = Path(work)
    root = tmp / "overlay"
    root.mkdir()
    with tarfile.open("cache/linux-virt-7.3.9-r0.apk", ignore_zeros=True) as archive:
        for member in archive:
            module = Path(member.name).name
            if module in {"virtio_blk.ko.gz", "virtio_mmio.ko.gz", "jbd2.ko.gz",
                          "mbcache.ko.gz", "crc16.ko.gz", "ext4.ko.gz"}:
                (root / module[:-3]).write_bytes(gzip.decompress(archive.extractfile(member).read()))
    # Replace only the Samsung partition lookup. Run the packaged switch_root
    # path and the real Nura startup scripts. The VM has no network or host disks.
    init = subprocess.check_output(["cpio", "--quiet", "-i", "--to-stdout", "init"],
                                   input=gzip.decompress(ramdisk)).decode()
    prefix = init.split(". /nura-enter")[0]
    assert "nura_enter /dev/mmcblk0p20" in init
    assert "PARTNAME=SYSTEM" in init
    init = prefix + """
set -e
for m in virtio_mmio virtio_blk crc16 jbd2 mbcache ext4; do insmod "/$m.ko"; done
. /nura-enter
mount -t ext4 /dev/vda /scratch-test
cp /self-test /scratch-test/self-test
echo 'ttyAMA0::once:/bin/sh /self-test' >>/scratch-test/etc/inittab
umount /scratch-test
nura_enter /dev/vda
poweroff -f
"""
    (root / "scratch-test").mkdir()
    (root / "init").write_text(init)
    (root / "init").chmod(0o755)
    (root / "self-test").write_text(r"""
set -eu
trap 'sync; poweroff -f' EXIT
sleep 3
head -4 /etc/os-release
test "$(cat /proc/1/comm)" = init
grep -qE '^/dev/vda / ext4 ' /proc/mounts
grep -q '^root:\$6\$' /etc/shadow
test -s /etc/dropbear_host_key
grep -q ' /run tmpfs ' /proc/mounts
test "$(stat -c %a /run/j2-private)" = 700
test ! -e /run/j2-persist.error
for path in /etc/shadow /etc/dropbear_host_key /etc/wpa_supplicant.conf /etc/j2-bt/peer; do
    test "$(stat -c %d "$path")" = "$(stat -c %d /)"
    test "$(stat -c %u:%a "$path")" = 0:600
done
test -s /etc/j2-bt/bonds.tlv
test -s /etc/j2-bt/identity
test -s /etc/j2-bt/bcm43438A1.hcd
test -s /etc/font
test -s /etc/adb.properties
test -s /system/etc/wifi/bcmdhd_sta.bin
test -s /system/etc/wifi/nvram_net.txt
grep -q ' /dev/pts ' /proc/mounts
test -r /sys/class/net/lo/operstate
test -s /etc/j2-bt/peer
test -s /etc/wpa_supplicant.conf
test -s /adb_keys
for dir in /usr /usr/lib /usr/share /system /system/etc /system/etc/wifi; do
    test "$(stat -c %a "$dir")" = 755
done
test -x /sbin/adbd
test -x /sbin/j2-console
test -x /sbin/j2-touch
test -x /sbin/bt-on
test -x /sbin/bt-off
test -x /sbin/j2-usb
test -x /sbin/j2-wifi
test -x /sbin/j2-keyboard
test -s /root/.ssh/authorized_keys
test -z "$(pidof j2-keyboard || :)"
pidof dropbear
pidof getty
apk --no-network info -e postmarketos-base postmarketos-base-openrc buffyboard
echo 'Nura standalone boot passed'
""")
    archive = tmp / "test.gz"
    archive.write_bytes(ramdisk + bootimg.initramfs(root))
    run = subprocess.run([
        "build/usr/bin/qemu-system-arm", "-M", "virt", "-cpu", "cortex-a15",
        "-m", "384M", "-nographic", "-nic", "none", "-no-reboot",
        "-kernel", "build/vmlinuz", "-initrd", archive, "-append", "console=ttyAMA0 quiet panic=1",
        "-drive", f"if=none,id=backing,file={image},format=raw,snapshot=on",
        "-device", "virtio-blk-device,drive=backing"
    ], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=65)
    print(run.stdout.decode(errors="replace")[-1050:])
    sys.exit(run.returncode or int(b"Nura standalone boot passed" not in run.stdout))

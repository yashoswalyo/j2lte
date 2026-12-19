"""Exercise the combined loader and step through an offline migration in an ARM VM."""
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

layout = """label: gpt
unit: sectors

20 : start=344064,size=4718592,name="SYSTEM"
21 : start=5062656,size=409600,name="CACHE"
22 : start=5472256,size=81920,name="HIDDEN"
23 : start=5554176,size=9707520,name="USERDATA"
"""
source = Path("out/j2-nura-2304.img")
_, archive, _ = bootimg.parse(Path("out/j2-nura-combined-boot.img").read_bytes())


def member(name):
    return subprocess.check_output(["cpio", "--quiet", "-i", "--to-stdout", name],
                                   input=gzip.decompress(archive)).decode()


assert member("nura-combined") == Path("nura/combined").read_text()
assert member("nura-enter") == Path("nura/enter").read_text()
init = member("init")
assert "j2_combined_boot" in init
prefix, boot = init.split(". /nura-enter\n", 1)
prefix += """
set -e
trap 'sync; poweroff -f' EXIT
for m in virtio_mmio virtio_blk crc16 jbd2 mbcache ext4 dm-mod; do insmod "/$m.ko"; done
. /nura-enter
. /nura-combined
"""
# Test just the same ext4 growth as the one-time operator action. The
# production boot image contains no command to erase or resize partitions.
migrate = r"""
j2_extents
test "$(j2_blocks /dev/vda20)" = 589824
if j2_combined_boot; then exit 1; fi
test ! -b /dev/mapper/j2-root
echo "Small SYSTEM held for maintenance"
j2_map
dmsetup table j2-root
dev=/dev/mapper/j2-root
e2fsck -fp "$dev"
resize2fs "$dev" 1803264
e2fsck -fn "$dev"
test "$(j2_blocks "$dev")" = 1803264
mkdir /mnt-test
mount -t ext4 "$dev" /mnt-test
cp /test-start /mnt-test/etc/j2-start
cp /test-cache /mnt-test/sbin/j2-cache
chmod 755 /mnt-test/etc/j2-start /mnt-test/sbin/j2-cache
cp /verify-root /mnt-test/verify-root
echo "ttyAMA0::once:/bin/sh /verify-root" >> /mnt-test/etc/inittab
umount /mnt-test
dmsetup --noudevsync --noudevrules remove j2-root
echo "Offline growth passed"
"""
verify = r"""
set -eu
trap 'sync; poweroff -f' EXIT
sleep 2
grep -Eq '^/dev/(mapper/j2-root|dm-[0-9]+) / ext4 rw' /proc/mounts
grep -q '^NAME="Nura"$' /etc/os-release
test "$(blockdev --getsz /dev/mapper/j2-root)" = 14426112
test "$(stat -c %a /run/j2-private)" = 700
test ! -e /run/j2-persist.error
for path in /etc/shadow /etc/dropbear_host_key /etc/wpa_supplicant.conf /etc/j2-bt/identity /etc/j2-bt/bonds.tlv; do
    test -s "$path"
    test "$(stat -c %u:%g:%a "$path")" = 0:0:600
    test "$(stat -c %d "$path")" = "$(stat -c %d /)"
done
test "$(stat -Lc %u:%g:%a /etc/j2-bt)" = 0:0:700
test "$(stat -c %a /tmp)" = 1777
test "$(stat -c %d /tmp)" = "$(stat -c %d /)"
grep -q '^update_config=1$' /etc/wpa_supplicant.conf
pidof dropbear
cat /run/apk-cache.log
if test -e /cache-tested; then
    test "$(hostname)" = j2vm
    test -f /tmp/persist-test
    test ! -f /run/volatile-test
    sha256sum -c /root/test-settings >/dev/null
    ! cmp -s /etc/shadow /run/j2-private/shadow || exit 1
    echo "Changed password and system settings survived reboot"
    ! grep -q ' /var/cache/apk ' /proc/mounts || exit 1
    touch /var/cache/apk/probe
    rm /var/cache/apk/probe
    echo "Cache fallback passed"
else
    grep -q ' /var/cache/apk ext4 rw' /proc/mounts
    test "$(readlink /etc/apk/cache)" = /var/cache/apk
    test "$(stat -c %d /var/cache/apk)" != "$(stat -c %d /)"
    touch /var/cache/apk/probe
    test -f /run/j2-cache/fs/nura-apk/probe
    rm /var/cache/apk/probe
    # Change only the disposable VM password. Never log passwords or hashes.
    umask 077
    cmp -s /etc/shadow /run/j2-private/shadow
    pw=$(head -c 24 /dev/urandom | base64)
    printf '%s\n%s\n' "$pw" "$pw" | passwd root >/dev/null 2>&1
    unset pw
    ! cmp -s /etc/shadow /run/j2-private/shadow || exit 1
    echo '# VM persistence check' >>/etc/wpa_supplicant.conf
    echo j2vm >/etc/hostname
    touch /tmp/persist-test /run/volatile-test
    sha256sum /etc/shadow /etc/dropbear_host_key /etc/wpa_supplicant.conf /etc/j2-bt/* >/root/test-settings
    /sbin/j2-persist
    sha256sum -c /root/test-settings >/dev/null
    touch /cache-tested
    echo "Combined root and separate cache passed"
fi
df -h / /var/cache/apk
sync
umount /var/cache/apk 2>/dev/null || :
umount /run/j2-cache/fs 2>/dev/null || :
mount -o remount,ro /
"""


def run_vm(root, disk, phrase):
    ram = root.parent / "test.gz"
    ram.write_bytes(archive + bootimg.initramfs(root))
    result = subprocess.run([
        "build/usr/bin/qemu-system-arm", "-M", "virt", "-cpu", "cortex-a15", "-m", "384M",
        "-nographic", "-nic", "none", "-no-reboot", "-kernel", "build/vmlinuz",
        "-initrd", ram, "-append", "console=ttyAMA0 quiet panic=1",
        "-drive", f"if=none,id=test,file={disk},format=raw",
        "-device", "virtio-blk-device,drive=test"
    ], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=100)
    log = result.stdout.decode(errors="replace")
    print(log[-1700:], flush=True)
    assert result.returncode == 0 and phrase in log


with tempfile.TemporaryDirectory(dir="build") as work:
    tmp = Path(work)
    disk = tmp / "phone.img"
    with disk.open("xb") as image:
        image.truncate(15269888 * 512)
    subprocess.run(["sfdisk", "-q", disk], input=layout.encode(), check=True)
    subprocess.run(["dd", f"if={source}", f"of={disk}", "bs=1M", "seek=168",
                    "conv=sparse,notrunc", "status=none"], check=True)
    subprocess.run(["mkfs.ext4", "-q", "-F", "-b", "4096", "-E", "offset=2592079872,nodiscard",
                    disk, "51200"], check=True)
    root = tmp / "overlay"
    root.mkdir()
    with tarfile.open("cache/linux-virt-7.3.9-r0.apk", ignore_zeros=True) as apk:
        for item in apk:
            name = Path(item.name).name
            if name in {m+".ko.gz" for m in ("virtio_mmio", "virtio_blk", "crc16", "jbd2",
                                              "mbcache", "ext4", "dm-mod")}:
                (root / name[:-3]).write_bytes(gzip.decompress(apk.extractfile(item).read()))
    # Only change the device prefix and add the VM's block/DM kernel modules.
    (root / "nura-combined").write_text(member("nura-combined").replace("mmcblk0p", "vda"))
    (root / "test-cache").write_text(Path("nura/files/sbin/j2-cache").read_text().replace("mmcblk0p", "vda"))
    (root / "test-start").write_bytes(Path("nura/files/etc/j2-start").read_bytes())
    (root / "verify-root").write_text(verify)
    (root / "init").write_text(prefix + migrate)
    (root / "init").chmod(0o755)
    run_vm(root, disk, "Offline growth passed")
    (root / "init").write_text(prefix + boot)
    run_vm(root, disk, "Combined root and separate cache passed")
    with disk.open("r+b") as image:
        image.seek(5062656*512)
        image.write(bytes(4096))
    run_vm(root, disk, "Cache fallback passed")

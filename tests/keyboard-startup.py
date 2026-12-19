"""Boot the actual rcS and Bluetooth wrapper on ARM QEMU with a stand-in for the radio."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
import bootimg

os.chdir(BASE)
_, ramdisk, _ = bootimg.parse(Path("out/j2lte-linux-recovery.img").read_bytes())
with tempfile.TemporaryDirectory(dir="build") as work:
    root = Path(work) / "overlay"
    (root / "etc").mkdir(parents=True)
    (root / "etc/inittab").write_text("::sysinit:/bin/sh /keyboard-test\n")
    (root / "keyboard-test").write_text(r"""
set -eu
trap 'poweroff -f' EXIT
mkdir /run/radio
echo bluetooth >/run/radio/type
echo 'bcm43xx Bluetooth' >/run/radio/name
echo 0 >/run/radio/state
echo 0 >/run/radio/hard
# Only the sysfs path and hardware executable are replaced in the guest.
sed -i 's:/sys/class/rfkill/rfkill0:/run/radio:' /sbin/j2-bluetooth
cat >/sbin/j2-keyboard <<'STUB'
#!/bin/sh
set -eu
test "$1" = run
test "$(cat /run/radio/state)" = 1
echo connected >/run/connected
exec sleep 30
STUB
chmod 700 /sbin/j2-keyboard
/etc/rcS
sleep 2
test -s /run/connected
test "$(stat -c %a /run/j2-bt.log)" = 600
if /sbin/j2-bluetooth pair >/dev/null 2>&1; then exit 1; fi
kill -TERM "$(cat /run/j2-bt.pid)"
sleep 1
test "$(cat /run/radio/state)" = 0
rm /etc/j2-bt/peer /run/connected /run/j2-bt.pid
/etc/rcS
sleep 2
test ! -e /run/j2-bt.pid
test ! -e /run/connected
test "$(cat /run/radio/state)" = 0
echo 'Keyboard startup passed'
""")
    archive = Path(work) / "test.gz"
    archive.write_bytes(ramdisk + bootimg.initramfs(root))
    result = subprocess.run([
        "build/usr/bin/qemu-system-arm", "-M", "virt", "-cpu", "cortex-a15",
        "-m", "256M", "-nographic", "-nic", "none", "-no-reboot",
        "-kernel", "build/vmlinuz", "-initrd", archive, "-append", "console=ttyAMA0 quiet",
    ], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=40)
    print(result.stdout.decode(errors="replace")[-750:])
    sys.exit(result.returncode or int(b"Keyboard startup passed" not in result.stdout))

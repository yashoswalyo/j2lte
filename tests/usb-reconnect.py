"""Exercise the image's USB DHCP service across interface removal in ARM QEMU."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
import bootimg

os.chdir(BASE)
image = Path(sys.argv[1] if len(sys.argv) > 1 else "out/j2lte-linux-recovery.img")
_, ramdisk, _ = bootimg.parse(image.read_bytes())
with tempfile.TemporaryDirectory(dir="build") as work:
    root = Path(work) / "overlay"
    (root / "etc").mkdir(parents=True)
    (root / "etc/inittab").write_text("::sysinit:/bin/sh /usb-test\n")
    for module in ("af_packet", "veth"):
        shutil.copyfile(f"build/virt/{module}.ko", root / f"{module}.ko")
    shutil.copyfile("tests/usb-reconnect.sh", root / "usb-test")
    archive = Path(work) / "test.gz"
    archive.write_bytes(ramdisk + bootimg.initramfs(root))
    result = subprocess.run([
        "build/usr/bin/qemu-system-arm", "-M", "virt", "-cpu", "cortex-a15",
        "-m", "256M", "-nographic", "-nic", "none", "-no-reboot",
        "-kernel", "build/vmlinuz", "-initrd", archive, "-append", "console=ttyAMA0 quiet",
    ], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=40)
    print(result.stdout.decode(errors="replace")[-1500:])
    sys.exit(result.returncode or int(b"USB reconnect passed" not in result.stdout))

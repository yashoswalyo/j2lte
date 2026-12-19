"""Check the J2 keyboard recovery against its private build inputs and optional prior image."""
import gzip
from pathlib import Path
import stat
import sys

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
import bootimg


def unpack(path):
    kernel, ramdisk, dt = bootimg.parse(path.read_bytes())
    data = gzip.decompress(ramdisk)
    files = {}
    offset = 0
    while True:
        assert data[offset:offset + 6] == b"070701"
        fields = [int(data[i:i + 8], 16) for i in range(offset + 6, offset + 110, 8)]
        mode, uid, gid, size, length = (fields[i] for i in (1, 2, 3, 6, 11))
        offset += 110
        name = data[offset:offset + length - 1].decode()
        if name == "TRAILER!!!":
            break
        offset = (offset + length + 3) & ~3
        assert not uid and not gid and name not in files, name
        files[name] = (mode, data[offset:offset + size])
        offset = (offset + size + 3) & ~3
    return kernel, files, dt


kernel, files, dt = unpack(BASE / "out/j2lte-linux-recovery.img")
assert (kernel, dt) == tuple(bootimg.parse((BASE / "cache/twrp.img").read_bytes())[::2])
assert files["etc/j2-bt"][0] == stat.S_IFDIR | 0o700
for item in ("identity", "peer", "bonds.tlv", "bcm43438A1.hcd"):
    private = BASE / "local"
    if item != "bcm43438A1.hcd":
        private /= "j2-bt"
    assert files["etc/j2-bt/" + item] == (stat.S_IFREG | 0o600, (private / item).read_bytes()), item
assert files["sbin/j2-bluetooth"] == (stat.S_IFREG | 0o700, (BASE / "bt/j2-bluetooth").read_bytes())
mode, binary = files["sbin/j2-keyboard"]
assert mode == stat.S_IFREG | 0o700 and binary[:4] == b"\x7fELF" and binary[18:20] == b"\x28\0"
assert b"j2-test-disconnect" not in binary
assert files["etc/rcS"][1] == (BASE / "rootfs/etc/rcS").read_bytes()
assert b"/sbin/j2-bluetooth run" in files["etc/rcS"][1]
assert b"/sbin/j2-bluetooth pair" not in files["etc/rcS"][1]
if len(sys.argv) == 2:
    old_kernel, old_files, old_dt = unpack(Path(sys.argv[1]))
    assert kernel == old_kernel and dt == old_dt
    for name in sorted(files.keys() | old_files.keys()):
        if files.get(name) == old_files.get(name):
            continue
        print("Changed", name)
        assert (name in ("etc/rcS", "sbin/j2-display", "sbin/j2-keyboard", "sbin/j2-bluetooth",
                         "etc/j2-bt", "usr/share/licenses", "usr/share/licenses/j2-keyboard")
                or name.startswith(("etc/j2-bt/", "usr/share/licenses/j2-keyboard/"))), name
print("Keyboard recovery checks passed")

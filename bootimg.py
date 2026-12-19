"""Handle the legacy Android boot header and Samsung DTBH table on j2lte."""

import gzip
import hashlib
import stat
import struct
from pathlib import Path


PAGE = 2048
RECOVERY_SIZE = 15360 * 1024


def digest(kernel, ramdisk, dt):
    checksum = hashlib.sha1()
    for part in (kernel, ramdisk, b"", dt):
        checksum.update(part)
        checksum.update(struct.pack("<I", len(part)))
    return checksum.digest()


def parse(image):
    if image[:8] != b"ANDROID!" or len(image) > RECOVERY_SIZE:
        raise ValueError("Invalid J2 recovery image")
    ksize, kaddr, rsize, raddr, second, _, tags, page, dsize = struct.unpack_from("<9I", image, 8)
    if (kaddr, raddr, second, tags, page) != (0x10008000, 0x11000000, 0, 0x10000100, PAGE):
        raise ValueError("Unexpected boot layout")
    offset = PAGE
    parts = []
    for size in (ksize, rsize, dsize):
        parts.append(image[offset:offset + size])
        offset += size + (-size % PAGE)
    if offset != len(image) or digest(*parts) != image[576:596]:
        raise ValueError("Invalid boot image size or component hash")
    dt = parts[2]
    if struct.unpack_from("<4sII", dt) != (b"DTBH", 2, 5):
        raise ValueError("Unexpected Samsung device tree table")
    # The attached SM-J200G is board revision 4.
    for i in range(5):
        chip, _, _, first, last, start, length, _ = struct.unpack_from("<8I", dt, 12 + i * 32)
        if chip == 3475 and first <= 4 <= last and start + length <= len(dt):
            if dt[start:start + 4] == b"\xd0\x0d\xfe\xed" and b"samsung,exynos3475" in dt[start:start + length]:
                break
    else:
        raise ValueError("Missing Exynos 3475 rev 4 device tree")
    return parts


def repack(template, ramdisk):
    kernel, _, dt = parse(template)
    header = bytearray(template[:PAGE])
    struct.pack_into("<I", header, 16, len(ramdisk))
    header[576:596] = digest(kernel, ramdisk, dt)
    result = bytes(header)
    for part in (kernel, ramdisk, dt):
        result += part + bytes(-len(part) % PAGE)
    if parse(result) != [kernel, ramdisk, dt]:
        raise ValueError("Repacked image did not round trip")
    return result


def initramfs(root):
    """Write root-owned newc entries, including early devices, without host root."""
    data = bytearray()

    def add(name, mode, content=b"", device=(0, 0)):
        path = name.encode() + b"\0"
        fields = (len(data) + 1, mode, 0, 0, 1, 0, len(content), 0, 0,
                  *device, len(path), 0)
        data.extend(b"070701" + b"".join(b"%08x" % n for n in fields))
        data.extend(path)
        data.extend(bytes(-len(data) % 4))
        data.extend(content)
        data.extend(bytes(-len(data) % 4))

    for file in sorted(Path(root).rglob("*")):
        mode = file.lstat().st_mode
        if file.is_symlink():
            content = str(file.readlink()).encode()
        elif file.is_file():
            content = file.read_bytes()
        elif file.is_dir():
            content = b""
        else:
            raise ValueError(f"Unexpected special file {file}")
        add(str(file.relative_to(root)), mode, content)
    add("dev/console", stat.S_IFCHR | 0o600, device=(5, 1))
    add("dev/null", stat.S_IFCHR | 0o666, device=(1, 3))
    add("TRAILER!!!", 0)
    return gzip.compress(bytes(data), compresslevel=9, mtime=0)

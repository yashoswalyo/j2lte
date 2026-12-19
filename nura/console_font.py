"""Build the 6x12 font in the same slot order as the J2 Linux console."""
import gzip
from pathlib import Path
import struct
import tarfile


def read_font(repo, package, name, width, height):
    # The image builder caches the pinned packages before preparing /custom.
    manifest = Path(__file__).with_name("repo.sha256").read_text().splitlines()
    path = next(line.split()[1] for line in manifest
                if line.split()[1].startswith("main/armv7/" + package + "-"))
    with tarfile.open(repo / path, ignore_zeros=True) as apk:
        data = gzip.decompress(apk.extractfile("usr/share/consolefonts/" + name).read())
    magic, _, start, flags, count, size, h, w = struct.unpack_from("<8I", data)
    if (magic, flags, size, h, w) != (0x864AB572, 1, height, height, width):
        raise ValueError(f"Unexpected PSF2 font format for {name}")
    table = data[start + count * size:].split(b"\xff")
    for index in range(count):
        # PSF2 uses 0xfe to introduce multi-codepoint sequences.
        aliases = table[index].split(b"\xfe", 1)[0].decode("utf-8")
        offset = start + index * size
        yield aliases, data[offset:offset + size]


def reduce_glyph(bitmap):
    """Keep a recognizable fallback for glyphs absent from Terminus."""
    for y in range(12):
        row = bitmap[(2 * y + 1) * 16 // 24]
        yield sum(0x80 >> x for x in range(6) if row & (0x80 >> ((2 * x + 1) * 8 // 12)))


def compact_font(repo):
    small = {}
    for aliases, bitmap in read_font(repo, "font-terminus", "ter-u12n.psf.gz", 6, 12):
        for char in aliases:
            small.setdefault(char, bitmap)

    # /dev/vcsa1 reports glyph slots, not UTF-8. In particular, the line
    # drawing glyphs have different slot numbers in the two fonts.
    result = bytearray()
    for aliases, bitmap in read_font(repo, "kbd-misc", "default8x16.psfu.gz", 8, 16):
        glyph = next((small[c] for c in aliases if c in small), None)
        result.extend(glyph if glyph is not None else reduce_glyph(bitmap))
    return result

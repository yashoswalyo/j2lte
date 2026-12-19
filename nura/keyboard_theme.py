"""Make a J2-specific Buffyboard with the console's colors.

Buffyboard 3.6.0 only exposes preset names in its configuration. Its ARMv7
build stores shared/themes.c's bbx_theme.keyboard as 31 little-endian words.
Replace just that palette in a private copy of the pinned package's program.
"""
import hashlib
from pathlib import Path
import struct
import tarfile


def keyboard(background, border, letter, special, active, pressed):
    # Frame, key geometry, then the normal/pressed colors of character,
    # non-character, active modifier and inactive modifier keys.
    values = [background, 1, border, 10, 10, 1, 5]
    for key in (letter, special, active, special):
        values.extend(key)
        values.extend(pressed)
    return struct.pack("<31I", *values)


# Each key uses (text, fill, outline). Keep the original size and spacing.
BREEZY_DARK = keyboard(
    0x232629, 0x7F8C8D,
    letter=(0xEFF0F1, 0x31363B, 0xBDC3C7),
    special=(0xEFF0F1, 0x232629, 0x7F8C8D),
    active=(0xEFF0F1, 0x3DAEE9, 0x2980B9),
    pressed=(0xEFF0F1, 0x3DAEE9, 0x2980B9),
)
J2_DARK = keyboard(
    0x101923, 0x304457,
    letter=(0xF3F7FB, 0x20394B, 0x38556B),
    special=(0x64D9FA, 0x172B3B, 0x36576D),
    active=(0x101923, 0x74E3AA, 0x74E3AA),
    pressed=(0x101923, 0x64D9FA, 0x64D9FA),
)


def install_keyboard(repo, target):
    manifest = Path(__file__).with_name("repo.sha256").read_text().splitlines()
    digest, name = next(line.split() for line in manifest if "/buffyboard-" in line)
    package = repo / name
    if hashlib.sha256(package.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Unexpected package contents for {name}")
    with tarfile.open(package, ignore_zeros=True) as apk:
        original = apk.extractfile("usr/bin/buffyboard").read()
    if original.count(BREEZY_DARK) != 1:
        raise ValueError("Expected exactly one Buffyboard 3.6.0 Breezy Dark keyboard palette")

    target.mkdir(parents=True, exist_ok=True)
    program = target / "buffyboard"
    program.write_bytes(original.replace(BREEZY_DARK, J2_DARK))
    program.chmod(0o755)
    # If apk later updates the keyboard, prefer the new packaged program.
    (target / "buffyboard.sha256").write_text(
        hashlib.sha256(original).hexdigest() + "  /usr/bin/buffyboard\n"
    )

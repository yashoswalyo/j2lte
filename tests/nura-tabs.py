"""Exercise real VT hangups, gettys and tab taps in an isolated ARM VM."""
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

base = Path(__file__).resolve().parents[1]
os.chdir(base)
sys.path.insert(0, str(base))
import bootimg
import build

with tempfile.TemporaryDirectory(dir='build') as work:
    tmp = Path(work)
    root = tmp / 'guest'
    for folder in ('dev', 'proc', 'sys', 'bin', 'sbin', 'lib', 'run', 'etc'):
        (root / folder).mkdir(parents=True)
    sysroot = tmp / 'sysroot'
    for line in Path('armv7.sha256').read_text().splitlines():
        digest, name = line.split()
        if not name.startswith(('musl-', 'busybox-1', 'linux-headers-')):
            continue
        package = build.download(name, build.ALPINE + name, digest)
        with tarfile.open(package, ignore_zeros=True) as apk:
            if name.startswith(('musl-dev-', 'linux-headers-')):
                apk.extractall(sysroot, members=(m for m in apk if m.name.startswith('usr/')),
                               filter='data')
            else:
                name = 'bin/busybox' if name.startswith('busybox-') else 'lib/ld-musl-armhf.so.1'
                (root / name).write_bytes(apk.extractfile(name).read())
                (root / name).chmod(0o755)
    lib = sysroot / 'usr/lib'
    subprocess.run([
        'clang', '--target=armv7-alpine-linux-musleabihf', f'--sysroot={sysroot}',
        '-mcpu=cortex-a7', '-mfpu=vfpv3-d16', '-Oz', '-fuse-ld=lld', '-nostdlib',
        '-no-pie', '-Wl,--dynamic-linker=/lib/ld-musl-armhf.so.1', lib / 'crt1.o',
        lib / 'crti.o', 'tests/nura-tabs.c', root / 'lib/ld-musl-armhf.so.1',
        lib / 'crtn.o', '-o', root / 'tab-test'
    ], check=True)
    (root / 'init').write_text("""#!/bin/busybox sh
set -eu
export PATH=/bin
/bin/busybox --install -s /bin
trap 'poweroff -f' EXIT
mount -t devtmpfs devtmpfs /dev
mount -t proc proc /proc
mount -t sysfs sysfs /sys
ln -s /bin/busybox /sbin/getty
touch /isolated-tab-test
/tab-test
""")
    (root / 'init').chmod(0o755)
    image = tmp / 'test.gz'
    image.write_bytes(bootimg.initramfs(root))
    result = subprocess.run([
        'build/usr/bin/qemu-system-arm', '-M', 'virt', '-cpu', 'cortex-a15',
        '-m', '256M', '-nographic', '-nic', 'none', '-no-reboot',
        '-kernel', 'build/vmlinuz', '-initrd', image, '-append', 'console=ttyAMA0 quiet panic=1'
    ], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=25)
    print(result.stdout.decode(errors='replace')[-800:])
    sys.exit(result.returncode or int(b'Add and close survived repeated tty1 hangups' not in result.stdout))

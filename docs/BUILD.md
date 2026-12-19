# Build your own J2 images

Start with [the model and backup checks](INSTALL.md#1-check-the-phone). These steps run on the **laptop**. They do not flash the phone. Build in a fresh, private copy of the source for each device. Work from the project root, with Bash and one authorized Android phone attached.

## 1. Prepare the host

The reference host is x86-64 Fedora 44. Use Python 3.12 or newer, GNU tar, cpio, curl, gzip, unzip, OpenSSL, OpenSSH, Android platform tools, Heimdall (tested with 2.2.2), wpa_passphrase, Clang/LLD, static ARM user emulation, QEMU system ARM, util-linux and e2fsprogs. Allow 25 GiB or more of free space on a private filesystem with sparse file support and large files. Use your normal user for builds. Verify the tools before starting.

```bash
umask 077
mkdir -p build/{sbin,usr/bin} cache/nura local out
for tool in python3 tar cpio curl gzip unzip openssl ssh ssh-keygen adb heimdall \
  wpa_passphrase clang ld.lld qemu-arm-static qemu-system-arm sfdisk \
  mkfs.ext4 e2fsck sha256sum; do
  command -v "$tool" || echo "Missing $tool"
done
test -s ~/.android/adbkey.pub
```

Resolve missing tools first. The builder reads the public key for the user who runs it. Keep that user's Android key pair available. Do not copy anyone else's `local/`, `out/`, `build/` or stock backups. Keep your copy off public file shares and source control.

## 2. Supply the stock radio firmware

While stock Android is still running, copy these three files. They come from the matching J200GDCU2ARL1 build. If ADB cannot read a file, extract it from your verified stock SYSTEM image. Its filesystem root corresponds to Android's `/system`, including `vendor/firmware`. An AP sparse image needs conversion to raw ext4 before offline extraction.

```bash
adb pull /system/etc/wifi/bcmdhd_sta.bin local/bcmdhd_sta.bin
adb pull /system/etc/wifi/nvram_net.txt local/nvram_net.txt
adb pull /vendor/firmware/bcm43438A1_V0048.0199.hcd local/bcm43438A1.hcd
(cd local && sha256sum -c - <<'SUMS'
7c2716a1e3753b615f4cf058e40ed6085079623bc4739e0734cc3427dff80caa  bcmdhd_sta.bin
6215eb29e68bc32a8ed8c6b97691febffb4734ea75b8269b661a5837f0560d57  nvram_net.txt
c061e8650bd2ad98f41847537f5249f8ba4b773c0f0c64991e557db539c30208  bcm43438A1.hcd
SUMS
)
```

Stop on a mismatch. Include the Bluetooth firmware even without a keyboard. It triggers creation of a unique identity and the files expected by [the Nura setup](../nura/configure) and [the loader](../nura/enter). Leave `peer` and `bonds.tlv` absent on a new build.

## 3. Seed Wi-Fi and login

The loader requires a nonempty `local/wpa_supplicant.conf`. This example creates a WPA2 Personal profile. The PSK remains sensitive even after removing the plaintext comment. Keep the screen private. The phone can also start offline if the file contains only the two settings printed by `printf`. You will then need to configure a network over USB or on the device before installing packages.

```bash
(
  set -euo pipefail
  umask 077
  test ! -e local/wpa_supplicant.conf
  read -r -p 'Wi-Fi name: ' ssid
  read -r -s -p 'Wi-Fi passphrase: ' pass
  echo
  {
    printf 'ctrl_interface=/run/wpa_supplicant\nupdate_config=1\n'
    printf '%s\n' "$pass" | wpa_passphrase "$ssid" | sed '/^[[:space:]]*#psk=/d'
  } >local/wpa_supplicant.conf
  grep -q '^[[:space:]]*psk=' local/wpa_supplicant.conf
)
```

On first build, [build.py](../build.py) generates the console password and hash, an Ed25519 client key, the Dropbear host key and a pinned host entry. Store them privately. Read `local/console-password` on your laptop when first logging in. An existing `local/console-hash` takes precedence if you later edit the password file. Use `passwd` inside installed Nura to change the live password.

## 4. Prepare the pinned build dependencies

The [build-inputs-v1 manifest](https://github.com/yashoswalyo/j2lte/releases/download/build-inputs-v1/build-inputs-v1.tsv)
lists the SHA-256 digest, cache path and upstream URL for every dependency
in the reference build. It is a text inventory. There is no public binary
bundle or prebuilt phone image.

Run the block below to download and check the three bootstrap packages.
The [Alpine builder](../build.py) and [Nura builder](../nura/make-image.py)
fetch the remaining inputs from upstream in step 5 and check their digests.
This includes the [Bluetooth build](../bt/build_bt.py), which downloads
[BTstack directly from BlueKitchen](https://github.com/bluekitchen/btstack/tree/51e11ce3692abfe31b4ee3d66cffdeb1ae1626f2)
and builds the keyboard helper locally. Check the
[license conditions](CREDITS.md#package-credits-and-licenses) before using it.

Use the [Alpine v3.25 main archive](https://dl-cdn.alpinelinux.org/alpine/v3.25/main/) or an intact, verified snapshot. These are the exact filenames used by the builder on x86-64. Use a fresh workspace for the commands below. If you already have a verified snapshot, skip the three downloads and keep the hash checks.

```bash
(
  set -euo pipefail
  base=https://dl-cdn.alpinelinux.org/alpine/v3.25/main
  curl -fLSs "$base/x86_64/alpine-keys-2.6-r0.apk" -o cache/alpine-keys.apk
  curl -fLSs "$base/x86_64/apk-tools-static-3.0.12-r0.apk" -o cache/apk-tools-static.apk
  curl -fLSs "$base/armv7/linux-virt-7.3.9-r0.apk" -o cache/linux-virt-7.3.9-r0.apk
  sha256sum -c - <<'SUMS'
7da53029da16114e6879e074b59ef3f5a8aab42c01865b91c35f3715d3fd6afb  cache/alpine-keys.apk
0abcf82390dceba02437f7aab1b7aa0bc31569704452a594ce93e3fb3437398f  cache/apk-tools-static.apk
9e524c564d999876f899b415722351a717dffa6e415a7d3229595d3412c296a6  cache/linux-virt-7.3.9-r0.apk
SUMS
  tar --ignore-zeros -xOf cache/apk-tools-static.apk sbin/apk.static >build/sbin/apk.static
  chmod 700 build/sbin/apk.static
  tar --ignore-zeros -xOf cache/linux-virt-7.3.9-r0.apk boot/vmlinuz-virt >build/vmlinuz
  sha256sum -c - <<'SUMS'
45a313a83e21e161b6bdaf843cd65e81a9e5b4f7a3a51b3e1345e3e88c792132  build/sbin/apk.static
dfc9dc82b81434dfd1f7025dcff86d4ad64ed9d88d0cdb17896c7ebcc64e1ffc  build/vmlinuz
SUMS
  ln -s "$(command -v qemu-system-arm)" build/usr/bin/qemu-system-arm
  build/usr/bin/qemu-system-arm --version
)
```

The virt kernel runs **only in QEMU**. The phone uses the 3.10.9 kernel in the pinned [J2 LTE TWRP image](https://dl.twrp.me/j2lte/). The build extracts the kernel, device tree and adbd. You do not need to install TWRP separately.

**Reproducibility limit.** [The Alpine manifest](../armv7.sha256) and [the Nura manifest](../nura/repo.sha256) pin specific packages and three signed APKINDEX archives. Mirrors change over time. A 404 or hash mismatch can block a new build even with working Internet. Recover the matching snapshot, preserving paths under `cache/` and `cache/nura/`. Never disable signature checks or substitute the latest indexes. A new release needs a reviewed manifest and fresh testing. Keep a verified local copy of the dependencies for repeat builds.

## 5. Build and test

```bash
(
  set -eu
  (umask 022 && ./build.py)
  python3 nura/make-image.py --internal
  python3 nura/make-loader.py
  python3 nura/make-loader.py --combined
  (cd cache && sha256sum -c ../armv7.sha256)
  (cd cache/nura && sha256sum -c ../../nura/repo.sha256)
  e2fsck -fn out/j2-nura-2304.img
  python3 tests/nura-tabs.py
)
```

The builder installs the ARMv7 packages inside an offline VM. Inspect `build/nura-build.log` for `NURA COMPLETE`. Omitting `--internal` selects a different experimental image. The tabs test should report that add and close survived repeated tty1 hangups.

The two boot tests expect a keyboard that has already paired. For a **fresh unpaired build**, run these copies in `build/`. They check the identity and firmware permissions instead of expecting a saved bond. The first also checks that the two bond files are absent. This leaves the original tests intact.

```bash
(
  set -eu
  sed -e 's@/etc/j2-bt/peer; do@/etc/j2-bt/identity; do@' \
      -e 's@^test -s /etc/j2-bt/peer$@test ! -e /etc/j2-bt/peer@' \
      -e 's@^test -s /etc/j2-bt/bonds.tlv$@test ! -e /etc/j2-bt/bonds.tlv@' \
      tests/nura-boot.py >build/unpaired-boot.py
  sed 's@ /etc/j2-bt/bonds.tlv; do@ /etc/j2-bt/bcm43438A1.hcd; do@' \
      tests/nura-combined.py >build/unpaired-combined.py
  python3 build/unpaired-boot.py
  python3 build/unpaired-combined.py
)
```

For a build with your own saved bond, use `python3 tests/nura-boot.py` and `python3 tests/nura-combined.py` directly. Expect standalone boot, offline growth, separate cache, persistence and cache fallback to pass. A simulated bad CACHE mount is intentional on the final VM boot. Stop on any test failure.

## 6. Identify each output

| File under `out/` | Destination | When to use |
| --- | --- | --- |
| `j2lte-linux-recovery.img` | RECOVERY, p11 | Temporary Alpine RAM system, original BOOT still starts Android |
| `j2-nura-2304.img` | SYSTEM, p20 | Fresh install only, exactly 2,415,919,104 bytes of raw ext4 |
| `j2-nura-boot.img` | BOOT, p10 | Starts the SYSTEM-only installation |
| `j2-nura-combined-boot.img` | BOOT, p10 | Optional combined installation, enters Alpine until expanded |
| `j2-nura-7044.img` | **Never use another phone's copy** | Private snapshot of a whole mapped volume, outside this build |

The boot loaders contain your secrets. The compiled keyboard helper also contains BTstack code, even though the repository only contains the integration and download steps. Keep the original matching build set together. Never send these files to another user. Continue with [Download Mode](INSTALL.md#4-flash-only-the-alpine-recovery).

## Keep an offline dependency snapshot

After a successful build, you can preserve the pinned inputs for a later rebuild on your own machine. This selects only package files, public signing material, the upstream recovery template and build dependencies from the cache. It excludes the local device keys, firmware pulls and output images. Store this archive privately. Check redistribution rights before sharing third-party materials.

```bash
(
  set -euo pipefail
  umask 077
  test ! -e build/j2-dependencies.tar
  (cd cache && sha256sum -c ../armv7.sha256)
  (cd cache/nura && sha256sum -c ../../nura/repo.sha256)
  {
    awk '{print "cache/" $2}' armv7.sha256
    awk '{print "cache/nura/" $2}' nura/repo.sha256
    printf '%s\n' cache/{alpine-keys.apk,apk-tools-static.apk,linux-virt-7.3.9-r0.apk} \
      cache/{twrp.img,btstack-1.8.3.tar.gz,compiler-rt-23.1.6-r0.apk} \
      cache/nura/build.postmarketos.org.rsa.pub
  } | tar -cf build/j2-dependencies.tar -T -
  sha256sum build/j2-dependencies.tar >build/j2-dependencies.sha256
)
```

Preserve the checksum separately. On a fresh host, restore your own verified archive at the project root with `tar -xf build/j2-dependencies.tar` after checking the digest. Prepare your own firmware, access keys and Wi-Fi settings. In step 4 skip the three downloads. Run the normal build and tests to check the restored inputs.

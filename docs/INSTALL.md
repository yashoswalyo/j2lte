# Install Nura on the Samsung Galaxy J2 LTE SM-J200G

This guide is for a **stock, spare SM-J200G, board revision 4, 8 GB** with the exact layout below. It installs Nura v26.12 ARMv7 on internal storage. The result boots to a Linux login prompt with a touch keyboard, Wi-Fi, USB ADB and SSH. It cannot make calls, send SMS or use cellular data. There is no desktop.

**Already running Nura?** Use [the operating guide](../nura/README.md) or [maintenance notes](PORT.md). Repeating a fresh install can destroy your files. Never write the small image to an expanded installation.

## Choose a stopping point

| Finish through | Result | What changes |
| --- | --- | --- |
| Step 5 | Test Linux and USB access in RAM | RECOVERY is replaced. A normal boot still starts Android. |
| Step 8 | Boot Nura from internal storage | SYSTEM and BOOT are overwritten. Android can no longer boot. USERDATA is left alone. |
| [Optional expansion](EXPAND.md) | 7,044 MiB root and separate package cache | BOOT changes again. **All Android USERDATA is erased.** |
| Step 9 | Restore Samsung recovery | RECOVERY returns to stock. Normal boot still starts Nura. |

The reference J2 used both layouts and had its stock recovery restored before expansion. For a new phone, keep Alpine recovery available until your chosen layout works. The command blocks below reconstruct the procedure with fresh hashes. They have not been run end to end on a second handset. Read [recovery options](#if-something-goes-wrong) before starting.

## 1. Check the phone

**Risk starts at the first custom flash.** A custom kernel can permanently trip the [Samsung Knox warranty bit](https://docs.samsungknox.com/admin/fundamentals/whitepaper/samsung-knox-mobile-security/system-security/hw-backed-security/). Restoring stock firmware cannot reset it. A wrong image or interrupted write can leave the phone unbootable. Use a reliable data cable, direct USB port, stable power and a charged battery. Remove the microSD and SIM while powered off. Save photos, files, contacts and other data off the phone and check the copies.

On Android enable Developer options, USB debugging and authorize your laptop. Use **Bash on the laptop from the project root** for all blocks unless marked as phone commands. Connect only the target phone. Stop if any command fails, output differs or the bootloader blocks custom images.

```bash
adb devices -l
adb shell getprop ro.product.model
adb shell getprop ro.product.device
adb shell getprop ro.bootloader
adb shell getprop ro.build.display.id
adb shell 'grep Revision /proc/cpuinfo; cat /sys/class/block/mmcblk0/size'
```

Reference values are **SM-J200G**, **j2lte**, **J200GDCU2ARL1**, **LMY47X.J200GDCU2ARL1**, revision **0004** and **15269888** sectors. Confirm the hardware label as well. A different J2, J2 Prime, J2 Core, board revision or storage layout needs its own port. Do not guess from the marketing name or force a rejected flash.

## 2. Secure the stock recovery path

Obtain the exact stock firmware from a source you trust **before** flashing. Keep the full BL, AP, CP and CSC archive offline and know how to use Samsung Download Mode to restore it. The reference device used India INS, AP/BL J200GDCU2ARL1, CSC J200GODD2ARL1 and CP J200GDDU2ARK1. [The archived firmware listing](https://archive.org/details/fwatlas-samsung-sm-j200g-j200gdcu2arl1) records the reference package. These hashes identify the local copies. They do not independently establish the archive's provenance.

For the reference ZIP, put the file at `stock/J200GDCU2ARL1/SM-J200G_J200GDCU2ARL1_J200GODD2ARL1.zip`. Extract BOOT and RECOVERY separately, preserving the original ZIP.

```bash
(
  set -euo pipefail
  umask 077
  cd stock/J200GDCU2ARL1
  zip=SM-J200G_J200GDCU2ARL1_J200GODD2ARL1.zip
  echo "1f5a637ca0f5d1e574b7a25ef1a65e80bc328ac2c3698e0bb2068c065bb287c1  $zip" | sha256sum -c -
  mkdir extracted
  unzip -p "$zip" 'AP_*.tar.md5' >extracted/AP.tar.md5
  cd extracted
  tar -xf AP.tar.md5 boot.img recovery.img
  sha256sum -c - <<'SUMS'
b655dc95216d90e4153c5734f866650b636a8bb12915f29299bc00d0f004c44b  boot.img
4ee435ec9f30d4caecc88ad5fa399ab4196160f2f4896c74ccea0a8a5657a88a  recovery.img
SUMS
)
```

The AP file also contains Android SYSTEM. A copy of recovery alone cannot restore Android. The matching firmware supplies a factory recovery image because stock Android normally cannot read raw RECOVERY via unprivileged ADB. If the original recovery was customized, stop and back it up separately first.

## 3. Build and verify your images

Complete [the build guide](BUILD.md) **while stock Android is still available**. It covers firmware extraction, personal access keys, Wi-Fi, pinned packages, ARM emulation and tests. Do not flash a downloaded copy of someone else's personal images. Leave the output files unchanged throughout this install. Save the following manifest.

```bash
(
  set -eu
  umask 077
  mkdir -m 700 build/install
  sha256sum out/j2lte-linux-recovery.img out/j2-nura-{2304,boot,combined-boot}.img >build/install/images.sha256
  sha256sum -c build/install/images.sha256
)
```

Use a new directory for each installation. If it exists already, stop and preserve the earlier work.

## 4. Flash only the Alpine recovery

1. Power off. Hold **Volume Down + Home + Power**, then confirm the Download Mode warning with **Volume Up**. Alternatively use `adb reboot download` from authorized stock Android. The green “Downloading… Do not turn off target” screen is expected.
2. Check the model again. Stop if FRP or Reactivation Lock is on, custom binaries are blocked, or the device is managed by another owner. The absence of a label does not prove the loader will accept a custom kernel.
3. Check USB access and save the PIT, Samsung's partition table. Use Heimdall only with this device connected. Download Mode uses a different USB device from ADB. Use your distribution's device access rules if necessary. Do not reuse a bus address or numeric user ID from another machine.

```bash
heimdall detect
heimdall download-pit --output build/install/phone.pit --no-reboot
heimdall print-pit --file build/install/phone.pit
```

Compare the partition names, **Block Size/Offset** and **Block Count** against this table. Units are 512-byte sectors. The reference live PIT shows zero for USERDATA, which extends to the end of usable space. Verify its real size in Linux in step 6.

| Name | Linux partition | Start | Linux sector count | Size |
| --- | --- | ---: | ---: | ---: |
| BOOT | mmcblk0p10 | 131072 | 26624 | 13 MiB |
| RECOVERY | mmcblk0p11 | 157696 | 30720 | 15 MiB |
| SYSTEM | mmcblk0p20 | 344064 | 4718592 | 2,304 MiB |
| CACHE | mmcblk0p21 | 5062656 | 409600 | 200 MiB |
| HIDDEN | mmcblk0p22 | 5472256 | 81920 | 40 MiB |
| USERDATA | mmcblk0p23 | 5554176 | 9707520 | 4,740 MiB |

**Stop on any mismatch. Never repartition, upload a PIT or skip a size check.** The previous USB command left the Download Mode session open. The offline print command does not change it. Use `--resume` only in that same session. After leaving and re-entering Download Mode, repeat the PIT check with a fresh output filename.

Hold **Volume Up + physical Home** during the restart. A helper at the laptop makes this easier. The next command writes only RECOVERY and automatically restarts the phone. Check `heimdall help` if your installed command syntax differs.

```bash
sha256sum -c build/install/images.sha256 &&
  heimdall flash --resume --RECOVERY out/j2lte-linux-recovery.img
```

Keep holding through the black screen and for a few seconds after the Samsung logo. Release when recovery starts. A red “RECOVERY IS NOT SEANDROID ENFORCING” warning appeared on the reference J2. The success signal is **J2 Linux 3.10.9** followed by **j2lte login**. An Android recovery menu, “Installing system update” or “verifying dmverity hash tree” means you have not reached Alpine. Do not select a wipe option. Android can reinstall its stock recovery on boot. See [troubleshooting](#if-something-goes-wrong).

## 5. Verify the RAM system

Alpine has no touch keyboard. Use the paired laptop over USB. The Wi-Fi router can be offline.

```bash
adb -s j2lte-linux shell id
./check-j2 usb
./ssh-j2 usb 'id; hostname; uname -rm; cat /proc/mounts; cat /sys/class/power_supply/battery/capacity'
./check-j2 radio
```

Expect UID 2000 from ADB, UID 0 from SSH, hostname `j2lte`, kernel `3.10.9 armv7l` and a RAM root. When Wi-Fi is available, try `./check-j2 wifi-idle`. Keep USB connected. Stop here if you only want to try Linux. Rebooting normally at this stage returns to Android and may replace the custom recovery.

## 6. Verify the layout and save raw backups

These steps apply **only to the first install from stock Android**. Keep working over USB. The first block uses the project's [partition checks](../nura/combined) and also checks for a RAM boot, battery power and the exact stock BOOT. The entire partition hash includes the trailing bytes. If it differs, investigate before proceeding.

```bash
cat >build/install/preflight <<'PHONE'
set -eu -o pipefail
test "$(id -u)" = 0
test "$(hostname)" = j2lte
test "$(uname -rm)" = '3.10.9 armv7l'
grep -Eq '^Revision[[:space:]]*:[[:space:]]*0004$' /proc/cpuinfo
grep -qx 'rootfs / rootfs rw 0 0' /proc/mounts
if grep -q ' / ext4 ' /proc/mounts; then exit 1; fi
test "$(cat /sys/class/block/mmcblk0/size)" = 15269888
test "$(cat /sys/class/power_supply/battery/capacity)" -ge 70
grep -Eq '^(Charging|Full)$' /sys/class/power_supply/battery/status
test ! -e /dev/mapper/j2-root
j2_part mmcblk0p10 BOOT 131072 26624
j2_part mmcblk0p11 RECOVERY 157696 30720
j2_part mmcblk0p21 CACHE 5062656 409600
j2_part mmcblk0p22 HIDDEN 5472256 81920
j2_extents
echo 'RAM boot, power and partition checks passed'
PHONE

cat nura/combined build/install/preflight >build/install/check-ram
cat >build/install/check-stock <<'PHONE'
echo '8b0cc1327188fe8f2e80a81fc1c3ac3c367c8116b5a962ce21e7552325516b9c  /dev/mmcblk0p10' | sha256sum -c -
PHONE
(set -eo pipefail; cat build/install/check-ram build/install/check-stock | ./ssh-j2 usb 'sh -s')
```

Only continue after both success messages. Allow several minutes for the reads. These are uncompressed copies of BOOT, SYSTEM, CACHE and USERDATA. The script checks each size and compares the laptop copy to a second read on the phone. RECOVERY is already Alpine at this point. Keep the original stock file from step 2.

```bash
(
  set -euo pipefail
  umask 077
  cat build/install/check-ram build/install/check-stock | ./ssh-j2 usb 'sh -s'
  dir=build/install/stock
  mkdir "$dir"
  for spec in 10:26624 20:4718592 21:409600 23:9707520; do
    p=${spec%:*}
    sectors=${spec#*:}
    file="$dir/p$p.img"
    ./ssh-j2 usb "dd if=/dev/mmcblk0p$p bs=131072" >"$file"
    test "$(stat -c %s "$file")" -eq "$((sectors * 512))"
    hash=$(./ssh-j2 usb "sha256sum /dev/mmcblk0p$p" | cut -d' ' -f1)
    echo "$hash  $file" | sha256sum -c -
  done
  sha256sum "$dir"/p*.img >"$dir/SHA256SUMS"
  sha256sum -c "$dir/SHA256SUMS"
)
```

Confirm all four files passed. Copy the backups, manifest, PIT, stock firmware and your own keys to separate encrypted storage. Do not share raw images. Keep the verified local files for the next step. The hash manifest uses paths relative to the project root.

## 7. Replace Android SYSTEM and BOOT

**This removes the Android operating system.** Keep the phone and laptop powered, disable laptop sleep and avoid moving the cable. Leave RECOVERY in place. The staging block compresses the root image for RAM and pads a copy of BOOT to its partition size. It does not write a partition.

```bash
(
  set -euo pipefail
  umask 077
  sha256sum -c build/install/images.sha256
  sha256sum -c build/install/stock/SHA256SUMS
  d=build/install/stage
  mkdir "$d"
  test "$(stat -c %s out/j2-nura-2304.img)" = 2415919104
  test "$(stat -c %s out/j2-nura-boot.img)" -le 13631488
  e2fsck -fn out/j2-nura-2304.img
  gzip -1c out/j2-nura-2304.img >"$d/system.gz"
  cp out/j2-nura-boot.img "$d/boot.img"
  truncate -s 13631488 "$d/boot.img"
  cat build/install/check-ram build/install/check-stock >"$d/check"
  sha256sum out/j2-nura-2304.img "$d/boot.img" |
    sed -e '1s@  .*@  /dev/mmcblk0p20@' -e '2s@  .*@  /dev/mmcblk0p10@' >"$d/expected"
  (cd "$d" && sha256sum check system.gz boot.img expected >SHA256SUMS)
  tar -C "$d" -cf - check system.gz boot.img expected SHA256SUMS |
    ./ssh-j2 usb 'set -eu; umask 077; mkdir /run/install; cd /run/install; tar -xf -; sha256sum -c SHA256SUMS; sh check'
)
```

Confirm the checks passed. Run the following block **once**. It verifies the original BOOT and the staged data again. It writes SYSTEM first, verifies its full readback, then writes BOOT. Both hashing and writing can take several minutes without progress output. Do not reboot unless both partitions verify.

```bash
./ssh-j2 usb 'sh -s' <<'PHONE'
set -eu -o pipefail
cd /run/install
sha256sum -c SHA256SUMS
. ./check
test ! -e started
test "$(stat -c %s boot.img)" = 13631488
test "$(gzip -dc system.gz | sha256sum | cut -d' ' -f1)" = "$(head -1 expected | cut -d' ' -f1)"
touch started
gzip -dc system.gz | dd of=/dev/mmcblk0p20 bs=262144 iflag=fullblock conv=notrunc,fsync
sync
head -1 expected | sha256sum -c -
j2_part mmcblk0p10 BOOT 131072 26624
dd if=boot.img of=/dev/mmcblk0p10 bs=65536 conv=notrunc,fsync
sync
tail -1 expected | sha256sum -c -
echo 'SYSTEM and BOOT verified'
PHONE
```

## 8. Boot and verify Nura

After **SYSTEM and BOOT verified**, run `./ssh-j2 usb 'sync; reboot'` and leave the buttons alone. A dropped SSH connection is expected. When the login prompt and keyboard appear, type `root`, press Enter, then type your own generated password. Password characters do not echo. Run `passwd` on the phone to set a new password.

```bash
./check-j2 usb
./ssh-j2 usb 'set -e
grep -x "j2-nura-v1" /etc/j2-image
head -4 /etc/os-release
grep "^/dev/mmcblk0p20 / ext4 rw" /proc/mounts
test ! -e /run/j2-persist.error
test ! -L /etc/shadow
for task in j2-console j2-touch j2-buttons; do pidof "$task"; done
df -h /'
```

Expect Nura on writable p20. Reboot once after saving work and verify the new password. Test the touch keyboard, tabs and Wi-Fi using [everyday controls](../nura/README.md#everyday-use). The checks above work without a Bluetooth bond. See [check prerequisites](PORT.md#verification) before using the stricter checks.

You can keep this layout permanently. To reclaim USERDATA, follow [the optional expansion guide](EXPAND.md) before continuing. It requires its own backup and an offline resize.

## 9. Optional return to Samsung recovery

Keep the Alpine recovery image, keys and working Download Mode available for repair. Only after successful normal boots, verify the stock recovery checksum again. Shut down Nura cleanly with `poweroff`, enter a **fresh** Download Mode session and check the model. The following writes RECOVERY only. Allow a normal restart.

```bash
(
  set -eu
  file=stock/J200GDCU2ARL1/extracted/recovery.img
  echo "4ee435ec9f30d4caecc88ad5fa399ab4196160f2f4896c74ccea0a8a5657a88a  $file" | sha256sum -c -
  heimdall detect
  heimdall flash --RECOVERY "$file"
)
```

Once Nura is running, verify the factory payload length and compare its hash to step 2.

```bash
./ssh-j2 usb 'head -c 8497440 /dev/mmcblk0p11 | sha256sum'
```

Never use Samsung's factory reset, wipe, repair or update options on the combined layout. Stock recovery does not understand the mapping.

## If something goes wrong

| Symptom | Next action |
| --- | --- |
| Heimdall cannot detect the device | Check Download Mode, cable, USB permissions and the current session. Never force a size override. |
| Android starts after the RECOVERY flash | Let it finish booting. Re-enter Download Mode, verify PIT and repeat step 4, holding Volume Up and Home through restart. |
| ADB unauthorized or SSH host key mismatch | Use the same laptop account and keys that built the images. Check the pinned host key. Do not disable authentication or accept an unknown key. |
| Preflight, write or readback fails | Stay in the running RAM system. Preserve the logs and backups. Identify the failed operation before any further write. Never blindly retry or reboot into a partial SYSTEM. |
| Normal boot shows Alpine | The loader did not accept or mount the expected root. Check `/proc/mounts`, partition names, sizes and the loader choice. RAM changes disappear on restart. |
| No Linux boot | Return to Download Mode. Reflash your own tested Alpine recovery to regain a RAM shell. Do not flash the small SYSTEM image to a combined root. |

**Returning to Android** requires a consistent stock installation. For a complete factory restore use the exact verified model and bootloader-compatible BL, AP, CP and CSC package with the corresponding Samsung firmware restore procedure. Expect data loss. Keep the PIT unchanged. If retaining personal data matters, stop before a factory restore and work from copies of the original backups. After expansion the original USERDATA filesystem is gone. Restoring BOOT or RECOVERY alone cannot bring it back.

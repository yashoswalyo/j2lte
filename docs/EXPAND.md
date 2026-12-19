# Optional expansion to 7,044 MiB

Use this only after [a successful SYSTEM-only install](INSTALL.md#8-boot-and-verify-nura) on the verified SM-J200G. **Every file in Android USERDATA will be destroyed.** There is no in-place undo. Stop here if you want to preserve USERDATA. A fresh SYSTEM-only install already persists files and settings.

BOOT will concatenate SYSTEM and USERDATA with device-mapper. The intervening CACHE and HIDDEN partitions stay outside the mapping. The partition table never changes. The old 2,304 MiB root occupies the first extent. We enlarge it only while it is offline.

| Logical sectors | Physical backing |
| --- | --- |
| 0 through 4718591 | SYSTEM, p20 |
| 4718592 through 14426111 | USERDATA, p23 |

Keep USB attached, the battery charging above 70% and the verified backups offline. Use Bash on the laptop. These steps depend on the exact files generated in the fresh-install guide. If you already have a mapping, a different kernel, an older image without persistence or an unrelated installation, **stop**.

## 1. Check the current installation

```bash
sha256sum -c build/install/images.sha256
sha256sum -c build/install/stock/SHA256SUMS
./ssh-j2 usb 'set -eu
grep "^/dev/mmcblk0p20 / ext4 rw" /proc/mounts
grep -x j2-nura-v1 /etc/j2-image
test ! -e /dev/mapper/j2-root
test -x /sbin/j2-cache
test -x /sbin/j2-persist
test ! -e /run/j2-persist.error
test ! -L /etc/shadow
df -h /'
```

Save all work. Keep `build/install/stage/boot.img`, the verified SYSTEM-only loader, for rollback. The next step replaces BOOT, leaving both root and USERDATA untouched. The new loader should enter its Alpine fallback because SYSTEM is still small.

## 2. Stage and verify the combined loader

```bash
(
  set -euo pipefail
  umask 077
  d=build/install/expand
  mkdir "$d"
  sha256sum -c build/install/images.sha256
  (cd build/install/stage && sha256sum -c SHA256SUMS)
  test "$(stat -c %s out/j2-nura-combined-boot.img)" -le 13631488
  cp out/j2-nura-combined-boot.img "$d/new.img"
  truncate -s 13631488 "$d/new.img"
  cp nura/combined "$d/combined"
  sha256sum build/install/stage/boot.img "$d/new.img" |
    sed 's@  .*@  /dev/mmcblk0p10@' >"$d/boot-hashes"
  (cd "$d" && sha256sum new.img combined boot-hashes >SHA256SUMS)
  tar -C "$d" -cf - new.img combined boot-hashes SHA256SUMS |
    ./ssh-j2 usb 'set -eu; umask 077; mkdir /run/expand; cd /run/expand; tar -xf -; sha256sum -c SHA256SUMS'
)
```

Run once after all hashes pass. This changes **only BOOT**. If verification fails, keep the current session alive and use your verified previous loader for recovery.

```bash
./ssh-j2 usb 'sh -s' <<'PHONE'
set -eu -o pipefail
cd /run/expand
sha256sum -c SHA256SUMS
. ./combined
grep -q '^/dev/mmcblk0p20 / ext4 rw' /proc/mounts
grep -qx j2-nura-v1 /etc/j2-image
test "$(cat /sys/class/block/mmcblk0/size)" = 15269888
test "$(cat /sys/class/power_supply/battery/capacity)" -ge 70
grep -Eq '^(Charging|Full)$' /sys/class/power_supply/battery/status
test "$(j2_blocks /dev/mmcblk0p20)" = 589824
j2_part mmcblk0p10 BOOT 131072 26624
j2_part mmcblk0p23 USERDATA 5554176 9707520
test "$(stat -c %s new.img)" = 13631488
head -1 boot-hashes | sha256sum -c -
dd if=new.img of=/dev/mmcblk0p10 bs=65536 conv=notrunc,fsync
sync
tail -1 boot-hashes | sha256sum -c -
echo 'Combined BOOT verified'
PHONE
```

After success run `./ssh-j2 usb 'sync; reboot'`. Let the phone boot normally without holding any buttons. Expect Alpine and no touch keyboard. Do not boot the original RECOVERY image for this step. Only the combined loader includes the extra storage tools and `/nura-combined`.

## 3. Save the offline Nura installation

Recheck the RAM environment, confirm the new loader and make a second copy of SYSTEM containing your **installed Nura**. Compare USERDATA to the verified Android backup. If it changed, stop and back up the new contents before proceeding.

```bash
(
  set -euo pipefail
  umask 077
  d=build/install/expand
  test ! -e "$d/nura-small.img"
  ./ssh-j2 usb 'sh -s' <build/install/check-ram
  ./ssh-j2 usb 'test -r /nura-combined && command -v resize2fs && command -v dmsetup'
  tail -1 "$d/boot-hashes" >"$d/offline"
  sha256sum build/install/stock/p23.img | sed 's@  .*@  /dev/mmcblk0p23@' >>"$d/offline"
  ./ssh-j2 usb 'dd if=/dev/mmcblk0p20 bs=131072' >"$d/nura-small.img"
  test "$(stat -c %s "$d/nura-small.img")" = 2415919104
  sha256sum "$d/nura-small.img" | sed 's@  .*@  /dev/mmcblk0p20@' >>"$d/offline"
  ./ssh-j2 usb 'umask 077; cat >/run/offline && sha256sum -c /run/offline' <"$d/offline"
  sha256sum "$d/nura-small.img" build/install/stage/boot.img >"$d/pre-expansion.sha256"
)
```

Copy the new backup and its checksums to separate encrypted storage. Before the next step you can still return to the verified SYSTEM-only loader. After the next step, restoring that loader alone is unsafe.

## 4. Erase USERDATA and grow the unmounted filesystem

**Final decision point.** Verify all three offline hashes passed. This operation writes 4,740 MiB of zeros to p23, then grows ext4 across the verified mapping. It may be quiet for several minutes. Never interrupt it, even if an SSH session appears slow. Do not repeat the block after any failure. The loader never performs these destructive steps by itself.

```bash
(
  set -euo pipefail
  sha256sum -c build/install/expand/pre-expansion.sha256
  ./ssh-j2 usb 'sh -s' <build/install/check-ram
  ./ssh-j2 usb 'sh -s' <<'PHONE'
set -eu -o pipefail
. /nura-combined
test ! -e /run/expansion-started
test ! -e /dev/mapper/j2-root
j2_extents
sha256sum -c /run/offline
test "$(j2_blocks /dev/mmcblk0p20)" = 589824
mkdir /run/small
mount -t ext4 -o ro,noload /dev/mmcblk0p20 /run/small
grep -qx j2-nura-v1 /run/small/etc/j2-image
test -x /run/small/sbin/j2-cache
test -x /run/small/sbin/j2-persist
umount /run/small
touch /run/expansion-started
rc=0
e2fsck -fp /dev/mmcblk0p20 || rc=$?
test "$rc" -le 1
j2_extents
dd if=/dev/zero of=/dev/mmcblk0p23 bs=1048576 count=4740 conv=notrunc,fsync
sync
j2_map
vol=/dev/mapper/j2-root
dmsetup table j2-root
e2fsck -fn "$vol"
resize2fs "$vol" 1803264
sync
test "$(j2_blocks "$vol")" = 1803264
e2fsck -fn "$vol"
dmsetup --noudevsync --noudevrules remove j2-root
sync
echo 'Offline growth verified'
PHONE
)
```

Proceed only after **Offline growth verified**. If the resize or filesystem check fails, stay in maintenance mode. Record the output, check `dmsetup table` and recover from a consistent backup. Once expansion has started, never repair or mount p20 or p23 alone.

## 5. Verify normal boot and persistence

Run `./ssh-j2 usb 'sync; reboot'` and reconnect. Use these checks with or without Bluetooth.

```bash
./check-j2 usb
./ssh-j2 usb 'set -eu
grep -E "^/dev/(mapper/j2-root|dm-[0-9]+) / ext4 rw" /proc/mounts
test "$(blockdev --getsz /dev/mapper/j2-root)" = 14426112
dmsetup table j2-root
test ! -e /run/j2-persist.error
cat /run/apk-cache.log
df -h / /var/cache/apk
grep "^/dev/mmcblk0p21 /var/cache/apk ext4 rw" /proc/mounts'
```

The mapped root has 1,803,264 blocks of 4 KiB each. On the reference J2, roughly 6.74 GiB was available after installation. The 200 MiB CACHE filesystem holds disposable APK downloads. A failed CACHE mount uses space on the root instead. Check the log before troubleshooting packages.

Check that the console password and a harmless test file in your home directory survive another reboot. If desired, return to [stock recovery restoration](INSTALL.md#9-optional-return-to-samsung-recovery). Never use a Samsung factory reset on the combined layout.

For rollback to the pre-expansion Nura installation, restore the matching offline SYSTEM, original USERDATA and previous BOOT as one coordinated recovery while the mapping is inactive. Preserve CACHE separately. Do not boot between partial restores. Use the original stock set for a return to Android.

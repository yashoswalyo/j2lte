#!/bin/sh
set -eu
trap 'poweroff -f' EXIT
insmod /af_packet.ko
insmod /veth.ko
# Substitute the gadget control directory. The guest has no Android ADB
# device, so the real USB service will take its networking-only path.
mkdir -p /run/fake-usb/f_rndis
sed 's|^cd /sys/class/android_usb/android0|cd /run/fake-usb|' /sbin/j2-usb >/run/usb
pair() {
    ip link add rndis0 type veth
    ip link set veth0 up
}
check() {
    sleep 3
    ip -4 addr show dev rndis0 | grep 'inet 172.16.42.1/24'
    udhcpc -q -n -t 4 -T 1 -i veth0 -s /usr/share/udhcpc/default.script
    ip -4 addr show dev veth0 | grep 'inet 172.16.42.2/24'
}
pair
sh /run/usb &
check
echo "Initial DHCP passed"
ip link delete rndis0
pair
check
echo "USB reconnect passed"

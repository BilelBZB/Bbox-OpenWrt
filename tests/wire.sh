#!/bin/sh
exec >/dev/ttyS0 2>&1
set -ex
ip a
test -e /sys/class/net/eth1
mana-network apply router 198.18.0.2 local
mana-network confirm
sleep 3
ip a
echo ROUTER_READY
sleep 27
logread | grep -i dhcp | tail -10
mana-network apply bridge 198.18.0.2 external
mana-network confirm
/etc/init.d/dnsmasq restart
sleep 3
nft -f /usr/share/mana/guard.nft
ip a
echo BRIDGE_READY
sleep 19
nft list table netdev mana_guard || true
echo WIRE_END

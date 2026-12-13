#!/bin/sh
# Test-only override in a disposable ramdisk, no persistence disk attached.
exec >/dev/ttyS0 2>&1
set -e
test "$(cat /etc/mana-lab)" = x86-64
mana-network apply router 198.18.0.2 local
mana-network confirm
uci set dhcp.lan.dhcpv6=server
uci set dhcp.lan.dhcpv6_na=1
uci commit dhcp
nft insert rule inet fw4 input_lan ip6 nexthdr udp udp dport 547 counter accept
/etc/init.d/odhcpd restart
sleep 4
ip -6 a
netstat -lnu
echo V6_ACTIVE
sleep 15
logread | grep -i odhcp | tail -10
mana-network apply bridge 198.18.0.2 external
mana-network confirm
test "$(uci get dhcp.lan.ignore)" = 1
test "$(uci get dhcp.lan.dhcpv6)" = disabled
test "$(uci get dhcp.lan.ra)" = disabled
/etc/init.d/odhcpd restart
sleep 3
sha256sum /usr/share/mana/guard.nft
nft -f /usr/share/mana/guard.nft
ip -6 a
echo V6_BRIDGE
sleep 18
nft list table netdev mana_guard
echo V6_END

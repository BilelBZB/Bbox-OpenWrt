#!/bin/sh
exec >/dev/ttyS0 2>&1
set -ex
test "$(cat /etc/mana-lab)" = x86-64
cat /tests/network >>/etc/config/network
cat >>/etc/config/firewall <<'EOF'
config zone
    option name 'restricted'
    list network 'guest'
    list network 'iot'
    option input 'REJECT'
    option output 'ACCEPT'
    option forward 'REJECT'
config rule
    option name 'NDP'
    option src 'restricted'
    option proto 'icmp'
    option family 'ipv6'
    list icmp_type 'neighbour-solicitation'
    list icmp_type 'neighbour-advertisement'
    option target 'ACCEPT'
EOF
ubus call network reload
sleep 4
/etc/init.d/firewall restart
nft -f /tests/isolation.nft
ip a
ip -6 route
echo VLAN_READY
sleep 10
nft list table inet mana_isolation
echo VLAN_DONE

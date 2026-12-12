#!/bin/sh
# Execute ONLY inside a disposable QEMU guest with lab image.
set -eu
[ "$(cat /etc/mana-lab)" = x86-64 ] && [ "$(uname -m)" = x86_64 ] || exit 77
mana=/usr/sbin/mana-network
trap 'echo "backend exit=$? at step $step"' EXIT
step=boot
if ! kill -0 "$(cat /var/run/mana-network.pid 2>/dev/null)" 2>/dev/null; then
    /etc/init.d/mana-network restart
    sleep 2
fi
"$mana" status
if [ -f /etc/mana-state/pending ]; then "$mana" rollback; fi
deny() {
    if "$mana" "$@"; then
        echo "Unexpected acceptance at $step"
        exit 1
    fi
}
fingerprint() { sha256sum /etc/config/network /etc/config/dhcp /etc/config/mana; }
before=$(fingerprint)
step=T03
deny apply 'lab;touch /tmp/mana-injected' 198.18.0.2 off
deny apply bridge 198.18.0.2 local
deny apply lab 127.0.0.1 off
deny apply lab 198.18.0.2 unknown
[ ! -e /tmp/mana-injected ]
[ "$before" = "$(fingerprint)" ]
echo "PASS $step invalid requests"
step=T05
deny preview router 198.18.0.1 off
echo "PASS $step management address collision"
step=T17
for p in ap sta wds relay mesh easymesh; do
    deny apply "$p" 198.18.0.2 off
done
[ "$before" = "$(fingerprint)" ]
echo "PASS $step unknown capabilities"
step=T16
"$mana" preview bridge 198.18.0.3 external
[ "$before" = "$(fingerprint)" ]
"$mana" apply bridge 198.18.0.3 external
[ "$(uci get network.mana.ports)" = "eth0 eth1" ]
[ "$(uci get dhcp.lan.ignore)" = 1 ]
[ "$(uci get dhcp.mana.server)" = 198.18.0.3 ]
[ "$(uci get firewall.@zone[1].masq)" = 0 ]
deny apply router 198.18.0.2 local
"$mana" confirm
echo "PASS $step bridge UCI; no packet assertion"
step=T04
before=$(fingerprint)
pid=$(pidof dnsmasq)
"$mana" apply bridge 198.18.0.3 external
[ ! -f /etc/mana-state/pending ]
[ "$before" = "$(fingerprint)" ] && [ "$pid" = "$(pidof dnsmasq)" ] || exit 1
echo "PASS $step identical config and dnsmasq PID"
step=T13
"$mana" apply router 198.18.0.2 local
[ "$(uci get dhcp.lan.ignore)" = 0 ]
[ "$(uci get network.wan.ipaddr)" = 198.19.0.1 ]
# Simulate a lost client. Shorten only the deadline and restart the watchdog.
echo "$(cat /proc/sys/kernel/random/boot_id) 0" > /etc/mana-state/test-expiry
mv /etc/mana-state/test-expiry /etc/mana-state/pending
/etc/init.d/mana-network restart
for n in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15; do
    sleep 1
    [ -f /etc/mana-state/pending ] || break
done
[ ! -f /etc/mana-state/pending ]
[ "$before" = "$(fingerprint)" ]
echo "PASS $step accelerated expiry and watchdog restart"
step=T21
"$mana" apply lab 198.18.0.2 off
"$mana" confirm
"$mana" restore
[ "$(uci get mana.main.profile)" = bridge ]
"$mana" rollback
[ "$(uci get mana.main.profile)" = lab ]
[ "$(uci get dhcp.lan.ignore)" = 1 ]
[ "$(uci get dhcp.lan.ra)" = disabled ]
[ "$(uci get dhcp.lan.dhcpv6)" = disabled ]
[ "$(uci get mana.main.wps)" = 0 ]
[ "$(uci get mana.main.adoption)" = 0 ]
# Unknown version with a consistent digest must also be rejected.
(
    cd /etc/mana-state/before
    cp mana schema-original
    sed -i "s/schema '1'/schema '2'/" mana
    sha256sum mana network dhcp > sums
    deny restore
    mv schema-original mana
    sha256sum mana network dhcp > sums
)
echo "PASS $step restore, manual rollback and unknown schema rejection"
step=T20
ubus -v list mana.network
ubus call mana.network status | jsonfilter -e '@.ok' | grep -qx true
ubus call mana.network preview '{"profile":"lab;false","dns":"198.18.0.2","dhcp":"off"}' |
    jsonfilter -e '@.ok' | grep -qx false
echo "PASS $step local RPC dispatch and invalid request; ACL separate"
step=done

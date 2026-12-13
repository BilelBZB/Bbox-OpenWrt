#!/bin/sh
exec >/dev/ttyS0 2>&1
(
set -ex
caseid=$(sed -n 's/^.* mana_case=\([a-z]*\).*$/\1/p' /proc/cmdline)
echo BOOT=$(cat /proc/sys/kernel/random/boot_id)
mana-network status
deny() { if mana-network "$@"; then exit 1; fi; }
safe() {
    test "$(uci get dhcp.lan.ignore)" = 1
    test "$(uci get dhcp.lan.dhcpv4)" = disabled
    test "$(uci get mana.main.wps)" = 0
    test "$(uci get mana.main.adoption)" = 0
    ! uci -q get network.wan.proto || exit 1
    test "$(uci get firewall.@zone[1].masq)" = 0
}
bridge() {
    safe
    test "$(uci get mana.main.profile)" = bridge
    test "$(uci get network.mana.ports)" = "eth0 eth1"
    test "$(uci get dhcp.mana.server)" = 198.18.0.3
    test ! -f /etc/mana-state/pending
}
safe
case "$caseid" in
 confirm)
    test -b /dev/vda
    cat /sys/block/vda/serial
    mana-network apply bridge 198.18.0.3 external
    mana-network confirm & a=$!
    mana-network confirm & b=$!
    n=0
    if wait "$a"; then n=$((n+1)); fi
    if wait "$b"; then n=$((n+1)); fi
    test "$n" = 1
    deny confirm
    bridge ;;
 one|two)
    bridge
    deny apply bridge 198.18.0.2 local
    deny confirm
    bridge ;;
 pending)
    bridge
    mana-network apply router 198.18.0.2 local
    test "$(uci get dhcp.lan.ignore)" = 0
    test "$(cat /etc/mana-state/phase)" = PENDING ;;
 rollback|corrupt|cut|proposed)
    bridge
    test "$(cat /etc/mana-state/phase)" = ROLLED_BACK ;;
 absent|schema|inconsistent|duplicate|illegal|owner)
    test "$(uci get mana.main.profile)" = lab
    test "$(cat /etc/mana-state/phase)" = UNAVAILABLE
    deny apply router 198.18.0.2 local
    safe ;;
 *) exit 2 ;;
esac
)
echo T14_RC=$?
echo END_T14

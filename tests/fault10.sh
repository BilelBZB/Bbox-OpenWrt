#!/bin/sh
exec >/dev/ttyS0 2>&1
set -eu
step=boot
trap 'echo FAULT_RC=$? STEP=$step; echo END_FAULT10' EXIT
test ! -e /sys/class/net/eth0
test ! -e /etc/mana-observe
service=/etc/init.d/mana-events
policy=/etc/mana-events.policy
snapshot(){
    sha256sum /etc/config/mana /etc/config/network /etc/config/dhcp
    pidof netifd dnsmasq
    cat /var/run/mana-network.pid
}
management(){
    ubus call mana.network status | jsonfilter -e '@.ok' | grep -qx true
    test "$(uci get dhcp.lan.ignore)" = 1
    test "$(uci get mana.main.wps)" = 0
    test "$(uci get mana.main.adoption)" = 0
    test "$initial" = "$(snapshot)"
}
check(){
    step=$1
    sleep 3
    mana-engine-status | grep -q "active=$2 "
    ubus send mana.observation '{"group":"dhcp","reason":"conflict","code":13}'
    sleep 1
    mana-snapshot | jsonfilter -e '@.facts.urgent[*].code' | grep -qx 13
    management
    echo PASS "$step" "$2"
}
crash(){
    step=crash-$1
    old=$(ubus call service list '{"name":"mana-events"}' | jsonfilter -e '@.*.instances.*.pid')
    case "$old" in ''|*[!0-9]*) exit 1 ;; esac
    test "$old" -gt 1
    grep -aq '/usr/share/mana/' /proc/"$old"/cmdline
    kill -KILL "$old"
    sleep 1
    management
    sleep 5
    test ! -d /proc/"$old"
    check "$step" "$2"
}
sleep 3
initial=$(snapshot)
check default rust
crash first rust
crash second ucode
crash third ucode
$service rearm
check restored rust
printf 'schema=1\nengine=ucode\n' > "$policy"
$service rearm
check explicit ucode
printf 'schema=2\nengine=rust\n' > "$policy"
$service rearm
check bad-schema ucode
printf 'schema=1\nengine=rust\nengine=ucode\n' > "$policy"
$service rearm
check ambiguous ucode
printf 'schema=1\nengine=rust\n' > "$policy"
$service stop
lib=/usr/lib/ucode/mana_rust.so
mv "$lib" "$lib.fixture"
$service start
check missing ucode
# Only a disposable RAM guest. Keep the intact file and verify no native attempt.
printf 'invalid ELF' > "$lib"
$service rearm
check corrupt ucode
test "$(cat /var/run/mana-events-attempt)" = 0
mv "$lib" "$lib.invalid"
mv "$lib.fixture" "$lib"
$service rearm
check final rust
echo PASS_FAULT10

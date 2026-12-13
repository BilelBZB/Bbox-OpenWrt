#!/bin/sh
exec >/dev/ttyS0 2>&1
set -eu
trap 'echo R8_RC=$?; echo END_R8' EXIT
read -r boot unused </proc/uptime
echo READY_TIME "$boot"
test ! -e /sys/class/net/eth0
test "$(uci get dhcp.lan.ignore)" = 1
test "$(uci get mana.main.wps)" = 0
test "$(uci get mana.main.adoption)" = 0
before=$(sha256sum /etc/config/mana /etc/config/network /etc/config/dhcp)
pid=$(ubus call service list '{"name":"mana-events"}' | jsonfilter -e '@.*.instances.*.pid')
test -n "$pid"
sleep 4
mem() { grep -E '^(VmRSS|VmHWM):' /proc/"$pid"/status; }
sample() {
    grep '^cpu ' /proc/stat
    awk '{print "WORKER " $14+$15}' /proc/"$pid"/stat
}
mem
sample
for i in 1 2 3 4 5; do sleep 2; sample; done
ucode /tests/profile.uc
sample
dd if=/dev/zero of=/tmp/load bs=1M count=16
ucode /tests/storm.uc 1000
sample
mem
mana-snapshot >/tmp/incident
test "$(jsonfilter -i /tmp/incident -e '@.facts.schema')" = 1
printf 'SNAPSHOT '
cat /tmp/incident
echo
test "$before" = "$(sha256sum /etc/config/mana /etc/config/network /etc/config/dhcp)"
test ! -f /etc/mana-state/pending
test "$(ubus call service list '{"name":"mana-events"}' | jsonfilter -e '@.*.instances.*.pid')" = "$pid"
echo CHECKED_R8

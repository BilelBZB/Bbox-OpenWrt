#!/bin/sh
exec >/dev/ttyS0 2>&1
set -eu
trap 'echo WAKE_RC=$?; echo END_WAKE' EXIT
test ! -e /sys/class/net/eth0
pid=$(ubus call service list '{"name":"mana-events"}' | jsonfilter -e '@.*.instances.*.pid')
test -n "$pid"
sleep 2
if grep -qw tracefs /proc/filesystems; then echo TRACEFS_AVAILABLE; fi
sample(){
    awk '/^State:/{print "STATE",$2} /ctxt_switches/{print "SW",$2}' /proc/$pid/status
    echo STATS $(cat /proc/$pid/schedstat)
    if test -r /proc/$pid/sched; then awk '$1=="se.statistics.nr_wakeups"{print "WAKE",$3}' /proc/$pid/sched; fi
}
sample
sleep 5
sample
for i in 1 2 3 4 5 6 7 8 9 10; do
    ubus send mana.observation '{"group":"dhcp","reason":"timeout","code":1}'
    sleep 1
done
sample
ubus call mana.events status | jsonfilter -e '@.received' | grep -qx 10
for i in 1 2 3 4 5 6 7 8 9; do
    ubus call mana.events status | jsonfilter -e '@.pending' | grep -qx 0
done
sleep 1
sample
test "$(ubus call service list '{"name":"mana-events"}' | jsonfilter -e '@.*.instances.*.pid')" = "$pid"
echo WAKE_OK

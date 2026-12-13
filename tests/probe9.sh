#!/bin/sh
exec >/dev/ttyS0 2>&1
set -eu
trap 'echo TRACE_RC=$?; echo END_PROFILE9' EXIT
test ! -e /sys/class/net/eth0
test ! -e /etc/mana-observe
sample(){
    grep -E '^Vm(RSS|HWM)|ctxt_switches' /proc/$pid/status
    if test -r /proc/$pid/schedstat; then echo SCHED $(cat /proc/$pid/schedstat); fi
    if test -r /proc/$pid/sched; then grep '^se.statistics.nr_wakeups ' /proc/$pid/sched || true; fi
    awk '{print "TICKS " $14+$15}' /proc/$pid/stat
}
for k in plain marked marked plain; do
    echo BLOCK9 "$k"
    ucode -c -s -o /tmp/$k.ucb /tests/$k.uc
    ucode /tmp/$k.ucb &
    pid=$!
    sleep 1
    sample
    ucode /tests/client.uc "$k"
    sample
    kill "$pid"
    wait "$pid" || true
done

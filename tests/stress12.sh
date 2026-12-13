#!/bin/sh
exec >/dev/ttyS0 2>&1
set -eu
trap 'echo STRESS_RC=$?; echo END_STRESS' EXIT
test ! -e /etc/mana-observe
test ! -e /sys/class/net/eth0
initial=$(mana-engine-status)
echo "$initial" | grep -q active=rust
pid=${initial##*=}
fingerprint(){ sha256sum /etc/config/mana /etc/config/network /etc/config/dhcp /etc/mana-events.policy; }
before=$(fingerprint)
dd if=/dev/zero of=/tmp/pressure bs=1M count=48
for n in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20; do
    ucode /tests/stress.uc 1000
    test "$initial" = "$(mana-engine-status)"
    grep -E '^VmRSS|^VmHWM' /proc/"$pid"/status
    mana-snapshot > /tmp/observer
    test "$(wc -c </tmp/observer)" -le 16500
    jsonfilter -i /tmp/observer -e '@.facts.pending' | grep -qx 0
    ubus call mana.network status | jsonfilter -e '@.ok' | grep -qx true
    test "$before" = "$(fingerprint)"
done
test ! -f /etc/mana-state/pending
echo PASS_STRESS

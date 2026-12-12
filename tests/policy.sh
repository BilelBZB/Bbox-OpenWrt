#!/bin/sh
set -eu
policy() { ucode /usr/share/mana/policy.ucb "$1"; }
check() { [ "$(policy "$1" | jsonfilter -e "@.$2")" = "$3" ]; }
for item in timeout:timeout refused:refused unreachable:network servfail:resolver-failure upstream_refused:upstream-refused policy_block:filtered answer:healthy; do
    check "{\"dns\":\"${item%:*}\"}" dns "${item#*:}"
    check "{\"dns\":\"${item%:*}\"}" bypass_filter false
done
echo PASS T10 synthetic-resolver-events
n=0
for wait in 1 2 4 8 16 32; do
    check "{\"link\":\"lost\",\"attempt\":$n}" next_retry_seconds "$wait"
    n=$((n+1))
done
check '{"link":"lost","attempt":6}' exhausted true
echo PASS T18 synthetic-link
check '{"device":"eth1","mode":"router","offload":false,"kbit":50000}' cake_kbit 50000
for invalid in '{"device":"eth1","mode":"router","offload":true,"kbit":50000}' '{"device":"eth1","mode":"router","offload":false,"kbit":-10}' '{"device":"eth0","mode":"router","offload":false,"kbit":50000}'; do
    policy "$invalid" | grep -Eq '"cake_kbit": *null'
done
echo PASS T19 policy-only
mana-report

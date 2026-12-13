#!/bin/sh
exec >/dev/ttyS0 2>&1
set -eu
trap 'echo AB_RC=$?; echo END_AB' EXIT
test -f /etc/mana-lab
test ! -e /sys/class/net/eth0
test ! -e /etc/mana-observe
if test -f /etc/mana-events.policy; then
    mana-engine-status | grep -q active=rust
else
    if ubus list | grep -qx mana.events; then exit 1; fi
    touch /etc/mana-observe
fi
sleep 3
initial=$(sha256sum /etc/config/mana /etc/config/dhcp /etc/config/network)
for mode in off on on off off on on off off on; do
    if test "$mode" = on; then
        if test -f /etc/mana-events.policy; then
            /etc/init.d/mana-events rearm
        else
            /etc/init.d/mana-events start
        fi
    else
        /etc/init.d/mana-events stop
    fi
    sleep 2
    if test "$mode" = on; then
        if test -f /etc/mana-events.policy; then mana-engine-status | grep -q active=rust; fi
        ubus call mana.events status | jsonfilter -e '@.mode' | grep -qx observe
    elif ubus list | grep -qx mana.events; then exit 1; fi
    echo BEGIN_SAMPLE "$mode"
    grep '^cpu ' /proc/stat
    ucode /tests/profile.uc
    grep '^cpu ' /proc/stat
    echo STOP_SAMPLE
done
# Synthetic messages on native subscriptions, no link or service state mutation.
ubus send network.interface '{"action":"ifdown","interface":"wan"}'
ubus send instance.fail '{"service":"dnsmasq","instance":"fixture"}'
ubus send network.interface '{"action":"ifup","interface":"wan"}'
sleep 1
ubus call mana.events status >/tmp/status
grep -q '"wan:down"' /tmp/status
grep -q '"wan:ok"' /tmp/status
grep -q '"service:failed"' /tmp/status
test "$initial" = "$(sha256sum /etc/config/mana /etc/config/dhcp /etc/config/network)"
echo PASS_NATIVE_TOPICS

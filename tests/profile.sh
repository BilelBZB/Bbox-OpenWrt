#!/bin/sh
exec >/dev/ttyS0 2>&1
set -e
echo READY_TIME "$(cut -d' ' -f1 /proc/uptime)"
test "$(uci get dhcp.lan.ignore)" = 1
test "$(uci get mana.main.wps)" = 0
ucode /tests/profile.uc
for i in 1 2 3 4 5; do
    grep '^cpu ' /proc/stat
    grep '^MemAvailable:' /proc/meminfo
    sleep 2
done
grep '^cpu ' /proc/stat
echo PROFILE_OK

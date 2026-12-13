#!/bin/sh
# Two disposable guests. Only eth0 reaches the other end of the QEMU datagram pair.
exec </dev/ttyS0 >/dev/ttyS0 2>&1
set -e
trap 'echo CAKE_ERROR CAKE_READY CAKE_DONE' EXIT
set -x
echo 1 >/proc/sys/kernel/printk
case "$(cat /proc/cmdline)" in
    *mana_case=left*) me=198.19.88.1; peer=198.19.88.2;;
    *mana_case=right*) me=198.19.88.2; peer=198.19.88.1;;
    *) exit 1;;
esac
apk --no-network --repositories-file /repo/feeds add tc-tiny kmod-sched-cake
kmodloader
ip link set eth0 up
ip route
ip addr add "$me/30" dev eth0
if ip route | grep -q "^default"; then exit 1; fi
nft insert rule inet fw4 input iifname eth0 ip saddr "$peer" tcp dport 8080 accept
nft insert rule inet fw4 input iifname eth0 ip saddr "$peer" ip protocol icmp accept
mkdir /tmp/bench
dd if=/dev/zero of=/tmp/bench/file bs=65536 count=16
uhttpd -p "$me:8080" -h /tmp/bench
ip route
clock_cs() { read -r u _ </proc/uptime; echo "$u" | tr -d '.'; }
tcp() { grep '^Tcp:' /proc/net/snmp; }
stats() { tc -s qdisc show dev eth0; }
fetch() {
    ping -c 3 -i 1 -s 56 "$peer"
    echo LOAD
    ping -i 1 -s 56 "$peer" >/tmp/loaded &
    pid=$!
    n=0
    start=$(clock_cs)
    while :; do
        wget -q -O /tmp/rx "http://$peer:8080/file"
        test "$(wc -c </tmp/rx)" = 1048576
        n=$((n+1))
        dt=$(($(clock_cs)-start))
        test "$dt" -lt 400 || break
    done
    kill -INT "$pid"
    wait "$pid" || true
    cat /tmp/loaded
    echo RESULT "$n" "$dt"
}
set +x
echo CAKE_READY
while read -r cmd; do
    case "$cmd" in
        none) tc qdisc del dev eth0 root 2>/dev/null || true; stats; tcp;;
        2|4) tc qdisc replace dev eth0 root cake bandwidth "$cmd"mbit; stats; tcp;;
        sample) stats;;
        final) stats; tcp;;
        run) fetch;;
        *) exit 1;;
    esac
    echo CAKE_DONE
done

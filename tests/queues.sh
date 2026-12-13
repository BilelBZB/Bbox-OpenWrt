#!/bin/sh
# Two disposable guests. Only eth0 reaches the other end of the QEMU datagram pair.
exec </dev/ttyS0 >/dev/ttyS0 2>&1
set -e
trap 'echo QUEUE_ERROR QUEUE_READY QUEUE_DONE' EXIT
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
cpu() { head -n 1 /proc/stat; }
if nft list ruleset | grep -q 'flowtable'; then exit 1; fi
if command -v qosify; then echo QOSIFY_PRESENT; else echo QOSIFY_ABSENT; fi
ping_once() {
    ping -c 1 -W 1 -s 56 "$peer" || test "$?" -eq 1
}
fetch() {
    : >/tmp/probing
    (
        while test -e /tmp/probing; do
            ping_once
        done
    ) >/tmp/loaded &
    pid=$!
    n=0
    start=$(clock_cs)
    while :; do
        wget -q -O /tmp/rx "http://$peer:8080/file"
        test "$(wc -c </tmp/rx)" = 1048576
        n=$((n+1))
        dt=$(($(clock_cs)-start))
        test "$dt" -lt 200 || break
    done
    mv /tmp/probing /tmp/probed
    wait "$pid"
    echo RESULT "$n" "$dt"
}
limited() {
    tc qdisc replace dev eth0 root handle 1: tbf rate 4mbit burst 8192 limit 100000
    tc qdisc replace dev eth0 parent 1:1 handle 10: "$@"
    stats
}
set +x
echo QUEUE_READY
while read -r cmd; do
    case "$cmd" in
        native) stats;;
        clear) tc qdisc del dev eth0 root; stats;;
        pfifo) limited pfifo limit 64;;
        fq) limited fq_codel limit 64;;
        cake) limited cake unlimited;;
        idle) for i in 1 2 3 4 5; do ping_once; done;;
        start) stats; tcp; cpu;;
        final) cpu; tcp; stats;;
        run) fetch;;
        probes) grep -E 'time[<=]|packets transmitted' /tmp/loaded;;
        *) exit 1;;
    esac
    echo QUEUE_DONE
done

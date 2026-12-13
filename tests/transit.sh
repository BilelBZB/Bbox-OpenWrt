#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
exec </dev/ttyS0 >/dev/ttyS0 2>&1
set -eu
trap 'echo QUEUE_ERROR QUEUE_READY QUEUE_DONE' EXIT
set -x
test -e /etc/mana-lab
echo 1 >/proc/sys/kernel/printk
case "$(cat /proc/cmdline)" in
 *mana_case=left*) a=18; b=19 ;;
 *mana_case=right*) a=19; b=18 ;;
 *mana_case=router*) a=0 ;;
 *) exit 1 ;;
esac
link() {
    ip link set "$1" up
    ip addr add "198.$2.88.$3/24" dev "$1"
    ip -6 addr add "fd77:$2::$3/64" dev "$1"
}
if test "$a" = 0; then
    apk --no-network --repositories-file /repo/feeds add tc-tiny kmod-sched-cake
    kmodloader
    link eth0 18 1
    link eth1 19 1
    echo 1 >/proc/sys/net/ipv4/ip_forward
    echo 1 >/proc/sys/net/ipv6/conf/all/forwarding
    for port in eth0 eth1; do
        for kind in nd-neighbor-solicit nd-neighbor-advert; do
            nft insert rule inet fw4 input iifname "$port" ip6 hoplimit 255 icmpv6 type "$kind" counter accept
        done
    done
    nft -f /usr/share/mana/guard.nft
    nft insert rule netdev mana_guard clients ip saddr 198.18.88.2 tcp sport 8080 counter
    nft insert rule netdev mana_guard upstream ip saddr 198.19.88.2 tcp sport 8080 counter
    nft -f - <<'EOF'
table ip labnat {
 chain source {
  type nat hook postrouting priority srcnat; policy accept;
  ip saddr 198.18.88.3 oifname "eth1" counter snat to 198.19.88.1
 }
}
table inet audit {
 chain transit {
  type filter hook forward priority -10; policy drop;
  ip saddr { 198.18.88.2, 198.18.88.3, 198.19.88.2 } ip protocol icmp counter accept
  ip6 saddr { fd77:18::2, fd77:19::2 } meta l4proto ipv6-icmp counter accept
  tcp sport 8080 counter accept
  tcp dport 8080 counter accept
 }
}
EOF
    nft insert rule inet fw4 forward iifname eth0 oifname eth1 accept
    nft insert rule inet fw4 forward iifname eth1 oifname eth0 accept
    dev=eth1
else
    link eth0 "$a" 2
    sleep 3
    ip route add "198.$b.88.0/24" via "198.$a.88.1" dev eth0
    ip -6 route add "fd77:$b::/64" via "fd77:$a::1" dev eth0
    if test "$a" = 18; then ip addr add 198.18.88.3/32 dev eth0; fi
    peer="198.$b.88.2"
    nft insert rule inet fw4 input iifname eth0 tcp dport 8080 accept
    nft insert rule inet fw4 input iifname eth0 ip protocol icmp accept
    nft insert rule inet fw4 input iifname eth0 meta l4proto ipv6-icmp accept
    mkdir /tmp/bench
    dd if=/dev/zero of=/tmp/bench/file bs=65536 count=8
    uhttpd -p "198.$a.88.2:8080" -h /tmp/bench
fi
if ip route | grep -q '^default'; then exit 1; fi
sleep 3
stats() {
    head -n 1 /proc/stat
    grep '^Tcp:' /proc/net/snmp
    grep '^MemAvailable:' /proc/meminfo
    for p in $(pidof netifd rpcd uhttpd); do grep VmRSS /proc/$p/status; done
    if test "$a" = 0; then
        tc -s qdisc show dev "$dev"
        nft list table netdev mana_guard
        nft list table inet audit
        nft list table ip labnat
    fi
}
clock_cs() { read -r u rest </proc/uptime; echo "$u" | tr -d '.'; }
once() { ping -c 1 -W 1 -s 56 "$peer" || test "$?" -eq 1; }
fetch() {
    : >/tmp/probing
    (while test -e /tmp/probing; do once; done) >/tmp/loaded &
    pid=$!
    start=$(clock_cs)
    jobs=""
    for i in 1 2 3 4; do
        wget -q -O "/tmp/rx$i" "http://$peer:8080/file" &
        jobs="$jobs $!"
    done
    for p in $jobs; do wait "$p"; done
    echo RESULT $(($(clock_cs)-start))
    mv /tmp/probing /tmp/probed
    wait "$pid"
    for i in 1 2 3 4; do test "$(wc -c </tmp/rx$i)" = 524288; done
}
if nft list ruleset | grep -q flowtable; then exit 1; fi
if command -v qosify; then exit 1; fi
set +x
echo QUEUE_READY
while read -r cmd; do
    case "$cmd" in
      ipv4) ping -c 2 -W 2 "$peer";;
      ipv6) ping6 -c 2 -W 2 "fd77:$b::2";;
      nat) ping -I 198.18.88.3 -c 2 -W 2 "$peer";;
      up) dev=eth1;;
      down) dev=eth0;;
      stats) stats;;
      clear) tc qdisc del dev "$dev" root;;
      pfifo|cake|fq)
        tc qdisc replace dev "$dev" root handle 1: tbf rate 4mbit burst 8192 limit 100000
        case "$cmd" in pfifo) set -- pfifo limit 64;; fq) set -- fq_codel limit 64;; cake) set -- cake unlimited;; esac
        tc qdisc replace dev "$dev" parent 1:1 handle 10: "$@";;
      idle) for i in 1 2 3 4 5; do once; done;;
      run) fetch;;
      probes) grep -E 'time[<=]|packets transmitted' /tmp/loaded;;
      flow)
        if nft -f - <<'EOF'
add flowtable inet audit fast { hook ingress priority -100; devices = { eth0, eth1 }; counter; }
insert rule inet audit transit meta l4proto tcp ct state established counter flow add @fast
EOF
        then echo FLOW_READY; else echo FLOW_BLOCKED; fi;;
      *) exit 1;;
    esac
    echo QUEUE_DONE
done

#!/bin/sh
# Runs only in the volatile test VM. No administration transport or external peer.
exec >/dev/ttyS0 2>&1
set -eu
trap 'echo PATH_ERROR' EXIT
test "$(cat /etc/mana-lab)" = x86-64
mana-network apply bridge 198.18.0.2 external
mana-network confirm
sleep 3
test "$(uci get firewall.@defaults[0].flow_offloading)" = 0
test "$(uci get firewall.@defaults[0].flow_offloading_hw)" = 0
nft list ruleset > /tmp/path-rules
if grep -q 'flowtable' /tmp/path-rules; then exit 1; fi
guard=/usr/share/mana/guard.nft
sha256sum "$guard"
nft -c -f "$guard"
nft -f "$guard"
# A rejected batch must not change the live guard.
before="$(nft list table netdev mana_guard)"
cat >/tmp/path-invalid <<'EOF'
add table inet path_sentinel
add rule inet path_sentinel absent_chain counter
EOF
if nft -c -f /tmp/path-invalid; then exit 1; else echo CHECK_RC=$?; fi
if nft -f /tmp/path-invalid; then exit 1; else echo APPLY_RC=$?; fi
if nft list table inet path_sentinel 2>/dev/null; then exit 1; fi
test "$before" = "$(nft list table netdev mana_guard)"

if test -e /etc/bridge-test; then
    apk --no-network --repositories-file /repo/feeds add kmod-nft-bridge
    kmodloader
fi
nft -f - <<'EOF'
table inet path_audit {
 chain transit {
  type filter hook forward priority -310; policy accept;
  udp dport { 68, 546 } counter
 }
}
EOF
if nft -f - <<'EOF'
table bridge path_audit {
 chain transit {
  type filter hook forward priority -310; policy accept;
  udp dport { 68, 546 } counter
 }
}
EOF
then
    bridge=1
else
    bridge=0
fi
echo BRIDGE_HOOK=$bridge
# Stand-in event subscriber. Only the test event can enter its volatile file.
ubus listen mana.pathbench >/tmp/path-events &
listener=$!
sleep 1
ubus send mana.pathbench '{"run":1}'
sleep 1
kill -0 "$listener"
if test -e /etc/mana-observe || test -e /etc/mana-events.policy; then
    ubus call mana.events status | jsonfilter -e '@.mode' | grep -qx observe
fi
echo PATH_LISTEN
sleep 4
kill "$listener"
wait "$listener" || true
if kill -0 "$listener" 2>/dev/null; then exit 1; fi
if test -e /etc/mana-observe || test -e /etc/mana-events.policy; then
    if test -e /etc/bridge-test; then
        fingerprint() {
            sha256sum /etc/config/network /etc/config/dhcp /etc/config/mana
            pidof netifd dnsmasq
            nft -s list table netdev mana_guard
        }
        original=$(fingerprint)
        observer_pid() {
            ubus call service list '{"name":"mana-events"}' | jsonfilter -e '@["mana-events"].instances.*.pid'
        }
        initial=$(observer_pid)
        case "$initial" in ""|*[!0-9]*) exit 1 ;; esac
        test "$initial" -gt 1
        grep -aq '/usr/share/mana/events.ucb' /proc/"$initial"/cmdline
        kill -KILL "$initial"
        sleep 1
        if ubus list | grep -qx mana.events; then exit 1; fi
        echo PATH_CRASHED
        sleep 2
        if ubus list | grep -qx mana.events; then exit 1; fi
        echo PATH_DOWN_END
        sleep 5
        test "$(observer_pid)" != "$initial"
        ubus call mana.events status | jsonfilter -e '@.mode' | grep -qx observe
        test "$original" = "$(fingerprint)"
        if test -f /etc/mana-events.policy; then mana-engine-status | grep -q active=rust; fi
        echo PASS_RESPAWN
    fi
    /etc/init.d/mana-events stop
    sleep 1
    if ubus list | grep -qx mana.events; then exit 1; fi
fi
echo PATH_REMOVED
sleep 4
nft list table netdev mana_guard
nft list table inet path_audit
nft delete table inet path_audit
if test "$bridge" = 1; then
    nft list table bridge path_audit
    nft delete table bridge path_audit
fi
nft delete table netdev mana_guard
# Paired AB, BA order. No subscriber, no witness rules in the timed series.
i=0
for mode in off on on off off on on off off on; do
    i=$((i + 1))
    if test "$mode" = on; then
        nft -f "$guard"
    elif nft list table netdev mana_guard 2>/dev/null; then
        exit 1
    fi
    echo PATH_START_"$i"_"$mode"
    sleep 4
    if test "$mode" = on; then
        nft list table netdev mana_guard
        nft delete table netdev mana_guard
    fi
    echo PATH_END_"$i"
    sleep 1
done
trap - EXIT
echo PATH_DONE

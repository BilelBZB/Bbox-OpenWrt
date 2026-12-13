#!/bin/sh
# Disposable OpenWrt VM. No test accounts on the host. Never log session IDs.
set +x
set -eu
umask 077
step=boot
trap 'rc=$?; echo "RESULT $step $rc"; echo SECURITY_END' EXIT
[ -f /etc/security-fixture ] && [ "$(cat /etc/mana-lab)" = x86-64 ] || exit 77
[ ! -e /sys/class/net/eth0 ]
[ ! -e /dev/vda ]
grep -q '^root:!:' /etc/shadow
for i in 1 2 3 4 5 6 7 8 9 10; do
    if pidof dnsmasq >/dev/null && ubus call mana.network status >/dev/null 2>&1; then break; fi
    sleep 1
done

surface() {
    [ "$(uci get dhcp.lan.ignore)" = 1 ]
    [ "$(uci get dhcp.lan.ra)" = disabled ]
    [ "$(uci get dhcp.lan.dhcpv6)" = disabled ]
    [ "$(uci get mana.main.wps)" = 0 ]
    [ "$(uci get mana.main.adoption)" = 0 ]
    [ "$(uci get mana.main.profile)" = lab ]
    [ ! -e /etc/mana-state/pending ]
    [ "$(cat /etc/mana-state/phase)" = CONFIRMED ]
    ! pidof dropbear >/dev/null || return 1
    netstat -lntp > /tmp/ports
    [ "$(grep -c uhttpd /tmp/ports)" -eq 1 ]
    grep -q '127.0.0.1:80 .*uhttpd' /tmp/ports
    nft list chain inet fw4 input | grep -q 'policy drop'
    nft list chain inet fw4 forward | grep -q 'policy drop'
}
step=surface
surface
fw4 check >/dev/null
echo 'PASS surface'

# Temporary test principals. The password verifier exists only in guest RAM.
make_user() {
    printf '%s:x:%s:%s:fixture:/tmp:/bin/false\n' "$1" "$2" "$2" >>/etc/passwd
    printf '%s:!:0:0:99999:7:::\n' "$1" >>/etc/shadow
    printf '%s\n%s\n' "$3" "$3" | passwd "$1" >/dev/null 2>&1
    cat >> /etc/config/rpcd <<EOF

config login
    option username '$1'
    option password '\$p\$$1'
    list read 'mana-network'
    list write '$4'
EOF
}
login() {
    ubus call session login "{\"username\":\"$1\",\"password\":\"$2\"}" | jsonfilter -e '@.ubus_rpc_session'
}
access() {
    result=$(ubus call session access "{\"ubus_rpc_session\":\"$1\",\"scope\":\"ubus\",\"object\":\"$2\",\"function\":\"$3\"}" | jsonfilter -e '@.access')
    [ "$result" = "$4" ]
}
step=accounts
r=$(hexdump -v -n 24 -e '1/1 "%02x"' /dev/urandom)
w=$(hexdump -v -n 24 -e '1/1 "%02x"' /dev/urandom)
[ "${#r}" = 48 ] && [ "${#w}" = 48 ] || exit 1
make_user viewer 2101 "$r" '!mana-network'
make_user manager 2102 "$w" mana-network
/etc/init.d/rpcd restart >/dev/null 2>&1
for i in 1 2 3 4 5 6 7 8 9 10; do
    if ubus call mana.network status >/dev/null 2>&1; then break; fi
    sleep 1
done
read_id=$(login viewer "$r")
write_id=$(login manager "$w")
unset r w
[ "${#read_id}" = 32 ] && [ "${#write_id}" = 32 ] && [ "$read_id" != "$write_id" ] || exit 1
for method in status preview apply confirm rollback restore; do
    step=anonymous-$method
    access 00000000000000000000000000000000 mana.network "$method" false
    step=reader-$method
    case "$method" in
        status|preview) access "$read_id" mana.network "$method" true ;;
        *) access "$read_id" mana.network "$method" false ;;
    esac
    step=operator-$method
    access "$write_id" mana.network "$method" true
done
step=minimal
for id in "$read_id" "$write_id"; do
    access "$id" mana.network recover false
    access "$id" mana.network watch false
    access "$id" uci set false
    access "$id" file exec false
done
unset id read_id write_id
echo 'PASS acl'

snapshot() {
    sha256sum /etc/config/mana /etc/config/dhcp /etc/config/network /etc/config/firewall /etc/mana-state/phase
    pidof rpcd dnsmasq netifd
    cat /var/run/mana-network.pid
}
step=baseline
before=$(snapshot)
kill -0 "$(cat /var/run/mana-network.pid)"
plugin=/usr/libexec/rpcd/mana.network
[ -x "$plugin" ]
for n in 1 2 3 4 5; do
    step=valid
    ubus call mana.network preview '{"profile":"lab","dns":"198.18.0.3","dhcp":"off"}' |
        jsonfilter -e '@.ok' | grep -qx true
    for input in /cases/*; do
        step=${input##*/}
        rc=0
        case "$step" in
            malformed-write-*) "$plugin" call "${step#malformed-write-}" <"$input" >/tmp/out 2>/dev/null || rc=$? ;;
            malformed*) "$plugin" call apply <"$input" > /tmp/out 2>/dev/null || rc=$? ;;
            *) ubus call mana.network apply "$(cat "$input")" > /tmp/out 2>/dev/null || rc=$? ;;
        esac
        if test -e /etc/hardened; then
            case "$step" in
                malformed-write-*|malformed-extra-key|malformed-session) test "$(jsonfilter -i /tmp/out -e '@.error')" = E_FIELD ;;
                malformed-size) test "$(jsonfilter -i /tmp/out -e '@.error')" = E_SIZE ;;
                malformed-list|malformed-number) test "$(jsonfilter -i /tmp/out -e '@.error')" = E_TYPE ;;
            esac
        fi
        ok=none
        if [ -s /tmp/out ]; then ok=$(jsonfilter -i /tmp/out -e '@.ok' 2>/dev/null || true); fi
        printf 'CASE %s %s %s %s\n' "$n" "$step" "$rc" "$ok"
        case "$step:$rc:$ok" in
            malformed*:2:none|*:0:false) ;;
            *) exit 1 ;;
        esac
        [ ! -f /etc/mana-state/pending ]
        [ "$(snapshot)" = "$before" ]
    done
    step=health
    ubus call mana.network status | jsonfilter -e '@.ok' | grep -qx true
    kill -0 "$(cat /var/run/mana-network.pid)"
    surface
    echo "PASS round$n"
done
step=done

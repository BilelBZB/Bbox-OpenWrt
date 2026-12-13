set +x
# No credentials or session IDs on serial.
request() {
    { printf 'GET /cgi-bin/luci/admin/network/mana HTTP/1.0\r\nHost: localhost\r\nConnection: close\r\n\r\n'; sleep 4; } | nc 127.0.0.1 80
}
request >/tmp/web
head -1 /tmp/web | cut -c1-32
wc -c </tmp/web
if grep -q 'luci_password' /tmp/web; then echo PASS Login; fi
anon=00000000000000000000000000000000
allowed() {
    ubus call session access "{\"ubus_rpc_session\":\"$1\",\"scope\":\"ubus\",\"object\":\"mana.network\",\"function\":\"$2\"}" | jsonfilter -e '@.access'
}
[ "$(allowed "$anon" apply)" = false ]
[ "$(allowed "$anon" status)" = false ]
echo PASS anonymous-denied
p=$(hexdump -v -n 24 -e '1/1 "%02x"' /dev/urandom)
[ "${#p}" -eq 48 ] || { echo BAD_RANDOM_LENGTH; exit 1; }
printf '%s\n%s\n' "$p" "$p" | passwd root >/dev/null 2>&1 || { echo PASSWORD_SETUP_FAILED; exit 1; }
id=$(ubus call session login "{\"username\":\"root\",\"password\":\"$p\"}" | jsonfilter -e '@.ubus_rpc_session')
unset p
[ "${#id}" = 32 ] || { echo LOGIN_FAILED; exit 1; }
[ "$(allowed "$id" apply)" = true ]
[ "$(allowed "$id" status)" = true ]
unset id
echo PASS authenticated-ACL
set -x
apk --no-network --repositories-file /repo/feeds add tc-tiny kmod-sched-cake
kmodloader
tc qdisc replace dev br-mana root cake bandwidth 20mbit
tc -s qdisc show dev br-mana
tc qdisc show dev br-mana | grep -q cake
echo PASS T19-CAKE

# Extract package-declared versions and licenses without contributor metadata.
awk '/^P:/{keep=($0 ~ /^P:(kmod-(sched-cake|sched-core|nft-netdev)|libbpf1|libelf1|tc-tiny)$/)} keep && /^[PVL]:/{print "LICENSE_META",$0}' /lib/apk/db/installed

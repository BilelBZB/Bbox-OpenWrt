#!/bin/sh
set -e
exec >/dev/ttyS0 2>&1
# Only a salted verifier in the disposable test image. Unique per boot.
sed -i 's|^root:[^:]*:|root:@CRYPT@:|' /etc/shadow
ip link set eth0 up
ip addr add 198.19.90.1/30 dev eth0
if ip route | grep -q '^default'; then exit 1; fi
nft insert rule inet fw4 input iifname eth0 ip saddr 198.19.90.2 ip daddr 198.19.90.1 tcp dport 80 accept
uci add_list uhttpd.main.listen_http=198.19.90.1:80
uci commit uhttpd
/etc/init.d/uhttpd restart
for n in 1 2 3 4 5 6 7 8 9 10; do
    if netstat -lnt | grep -q '198.19.90.1:80 ' && pidof dnsmasq && ubus call mana.network status; then
        echo BROWSER_READY
        exit 0
    fi
    sleep 1
done
echo BROWSER_FAILED

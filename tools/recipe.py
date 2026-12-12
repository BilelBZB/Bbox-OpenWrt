from build import *
def payload():
    extra={}
    checks=[]
    for n in names:
        f=pkg/(n+'-0.1.0-r2.apk')
        extra['mana/'+f.name]=b=f.read_bytes()
        checks.append(digest(b)+'  '+f.name)
    extra['mana/checks']=('\n'.join(checks)+'\n').encode()
    extra['etc/rc.d/S11mana-install']=b"""#!/bin/sh
set -e
cd /mana
sha256sum -c checks
apk --no-network --force-non-repository --allow-untrusted add /mana/*.apk
/etc/init.d/mana-network start
"""
    extra['etc/rc.local']=b"""#!/bin/sh
exec >/dev/ttyS0 2>&1
if ubus call mana.network status && pidof dnsmasq && test -s /var/run/mana-network.pid; then
    echo LAB_READY
else
    echo LAB_FAILED
fi
"""
    return extra

def test():
    extra=payload()
    image(extra)
    for n in ('policy','backend'):
        extra['tests/'+n+'.sh']=P('tests/'+n+'.sh').read_bytes()
    batch("""test -x /usr/sbin/mana-network
apk info | grep '^mana-'
ip a
netstat -lnpt
uci show network
ubus list | grep mana
kill -0 "$(cat /var/run/mana-network.pid)"
wget -qO- http://127.0.0.1/luci-static/resources/view/mana/network.js | sha256sum
test "$(uci get mana.main.wps)" = 0
test "$(uci get mana.main.adoption)" = 0
test "$(uci get dhcp.lan.ignore)" = 1
echo PASS T14 lab-defaults-cold-start
sh /tests/backend.sh || { ip a; ubus call network.interface.lan status; logread | grep -E 'dnsmasq|netifd|ujail' | tail -35; exit 1; }
sh -x /tests/policy.sh""",extra,'backend')
if __name__=='__main__': test()

from build import *
def payload():
    extra={}
    checks=[]
    for n in names:
        rev=edition if edition in ('r8','r9','r10') and n=='mana-events' else release
        version='0.1.1' if rev=='r10' else '0.1.0'
        if edition in ('r11','r12') and n in ('mana-events','mana-network'):
            version,rev='0.1.0',edition
        f=pkg/(n+'-'+version+'-'+rev+'.apk')
        extra['mana/'+f.name]=b=f.read_bytes()
        checks.append(digest(b)+'  '+f.name)
    extra['mana/checks']=('\n'.join(checks)+'\n').encode()
    extra['etc/rc.d/S11mana-install']=b"""#!/bin/sh
set -e
cd /mana
sha256sum -c checks
apk --no-network --force-non-repository --allow-untrusted add /mana/*.apk
/usr/sbin/mana-network recover || echo STATE_UNAVAILABLE >/dev/ttyS0
/etc/init.d/mana-network start
"""
    extra['etc/rc.local']=b"""#!/bin/sh
exec >/dev/ttyS0 2>&1
for n in 1 2 3 4 5 6 7 8 9 10; do
    if pidof dnsmasq && test -s /var/run/mana-network.pid && ubus call mana.network status; then
        echo LAB_READY
        exit 0
    fi
    sleep 1
done
logread | grep -E 'dnsmasq|ujail|netifd' | tail -20
echo LAB_FAILED
"""
    if edition in ('r10','r11','r12'):
        from build10 import policy
        extra['etc/mana-events.policy']=policy('rust')
        extra['etc/rc.d/S11mana-install']+=b'/etc/init.d/mana-events start || echo OBSERVER_UNAVAILABLE >/dev/ttyS0\n'
        extra['etc/rc.local']=extra['etc/rc.local'].replace(b'echo LAB_READY',b"""if /usr/sbin/mana-engine-status; then
            echo OBSERVER_READY
        else
            echo OBSERVER_UNAVAILABLE
        fi
        echo LAB_READY""")
        return extra
    if release in ('r6','r7'):
        # Read-only observer is opt-in. The main data path is independent of it.
        extra['etc/rc.d/S11mana-install']+=b'if test -f /etc/mana-observe; then /etc/init.d/mana-events start; fi\n'
    if edition in ('r8','r9') and os.getenv('MANA_R8_OBSERVE')=='1':
        extra['etc/mana-observe']=b'1'
    return extra

def test():
    extra=payload()
    image({**extra,"etc/mana-persistent":b"3"})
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

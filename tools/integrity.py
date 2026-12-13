"""Fault fixture in RAM only. Fail if any local package is installed."""
from recipe import *
def corrupt(component):
    data=payload()
    name=next(n for n in data if n.endswith('.apk') and component in n and 'luci-' not in n)
    pristine=data[name]
    data[name]=pristine[:-1]+bytes([pristine[-1]^1])
    data['etc/rc.local']=b"""#!/bin/sh
exec >/dev/ttyS0 2>&1
set -eu
trap 'echo INTEGRITY_RC=$?; echo END_INTEGRITY' EXIT
cd /mana
if sha256sum -c checks; then exit 1; fi
if apk info | grep -Eq '^(mana-events|mana-network|luci-app-mana-network|mana-diagnostics)$'; then exit 1; fi
test ! -x /usr/sbin/mana-network
test ! -e /usr/share/mana/events.ucb
test ! -e /usr/lib/ucode/mana_rust.so
test "$(uci get dhcp.lan.ignore)" = 1
test "$(uci get dhcp.lan.dhcpv6)" = disabled
test "$(uci get dhcp.lan.ra)" = disabled
grep -q '^root:!:' /etc/shadow
test ! -e /sys/class/net/eth0
echo PASS_INTEGRITY
"""
    f=P('build',f'integrity-{time.time_ns()}.gz')
    image(data,f)
    v=VM('integrity',target=f)
    try:out=v.wait(b'END_INTEGRITY',360)
    finally:v.close()
    print(out[-600:])
    assert 'INTEGRITY_RC=0' in out and 'PASS_INTEGRITY' in out
    assert digest((pkg/P(name).name).read_bytes())==digest(pristine)
    print(v.log.name,digest(P(v.log.name).read_bytes()))

if __name__=='__main__':
    corrupt('mana-network-')
    if edition in ('r8','r9','r10','r11','r12'):
        corrupt('mana-events-')

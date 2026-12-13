"""Same-boot ABBA BAAB mixed test. Replace rpcd wrapper and backend in volatile RAM."""
from build12 import *
from state_disk import new_disk,attach
from active10 import active
from profile_lab import summary
import subprocess
def main():
    assert edition in ('r11','r12') and __debug__
    src='packages/mana-network/files/usr/libexec/rpcd/mana.network'
    data=payload()
    data['etc/mana-persistent']=b'3'
    data['tests/A']=subprocess.check_output(['git','show','e9a39705ddcea7e61889f80f7e1c321f9fea1a45:'+src])
    pilot='--source' in sys.argv
    data['tests/B']=P('tests/source12.sh').read_bytes() if pilot else P('tests/exec12.sh').read_bytes()
    backend='packages/mana-network/files/usr/sbin/mana-network'
    data['tests/prior']=subprocess.check_output(['git','show','e9a39705ddcea7e61889f80f7e1c321f9fea1a45:'+backend])
    data['tests/new']=data['tests/prior'] if pilot else P('tests/backend12.sh').read_bytes()
    data['tests/client.uc']=P('tests/profile.uc').read_bytes().replace(b'i<11',b'i<35').replace(b'if (i)',b'if (i>=5)')
    data['tests/load.uc']=P('tests/storm.uc').read_bytes().replace(b'r<6',b'r<3').replace(b"]==1,'diagnostic",b"]>=1,'diagnostic")
    for test in ('load','client'):
        data['tests/'+test+'.uc']+=b"""let sched=require('fs').readfile('/proc/self/schedstat');
print('SCHED ',sched);
"""
    data['etc/rc.local']=b"""#!/bin/sh
exec >/dev/ttyS0 2>&1
set -eu
trap 'echo AB12_RC=$?; echo END_AB12' EXIT
sleep 4
test ! -e /sys/class/net/eth0
mana-engine-status | grep -q active=rust
dest=/usr/libexec/rpcd/mana.network
cmp "$dest" /tests/A || cmp "$dest" /tests/B
for mode in A B B A B A A B; do
    if test "$mode" = A; then cp /tests/prior /usr/sbin/mana-network; else cp /tests/new /usr/sbin/mana-network; fi
    cp /tests/$mode "$dest"
    echo BEGIN_$mode
    ucode /tests/load.uc 1000 >/tmp/series &
    g=$!
    ucode /tests/client.uc >/tmp/calls
    wait $g
    grep -q 'PASS storm' /tmp/series
    grep '^SCHED ' /tmp/series
    cat /tmp/calls
    echo END_BLOCK
done
# Read-only status contract and escaping with unknown data.
for phase in CONFIRMED ROLLED_BACK 'bad"phase'; do
    echo "$phase" >/etc/mana-state/phase
    for mode in A B; do
        if test "$mode" = A; then cp /tests/prior /usr/sbin/mana-network; else cp /tests/new /usr/sbin/mana-network; fi
    reply=$(/tests/$mode call status </dev/null)
        echo RESP "$reply"
    done
done
echo CONFIRMED >/etc/mana-state/phase
uci set 'mana.main.dns=bad"value'
for mode in A B; do
    if test "$mode" = A; then cp /tests/prior /usr/sbin/mana-network; else cp /tests/new /usr/sbin/mana-network; fi
    reply=$(/tests/$mode call status </dev/null)
        echo RESP "$reply"
done
uci revert mana
mana-engine-status | grep -q active=rust
echo PASS_AB12
"""
    target=P('build')/f'cross12-{time.time_ns()}.gz'
    image(data,target)
    from host12 import guard,Monitor
    guard()
    monitor=Monitor()
    v=VM('cross12',attach(new_disk()),target,monitor=monitor)
    try:
        verify(P(v.log.name).read_text().splitlines()[0])
        s=v.wait(b'END_AB12',900)
    finally:v.close()
    assert 'AB12_RC=0' in s and 'PASS_AB12' in s,s[-500:]
    blocks=re.findall(r'BEGIN_([AB])\n(.*?)END_BLOCK',s,re.S)
    assert ''.join(m for m,b in blocks)=='ABBABAAB'
    pairs=[json.loads(l[5:]) for l in s.splitlines() if l.startswith('RESP ')]
    assert len(pairs)==8
    for j,d in enumerate(pairs):
        assert d.pop('free_kb')>0
        assert d['ok']==(j<6)
        if j%2:assert d==pairs[j-1]
    result=dict(host=monitor.report(),base=edition,command='python tools/cross12.py'+(' --source' if pilot else ''),log=digest(P(v.log.name).read_bytes()),contracts=4,rows=[],stats={})
    for m,b in blocks:
        rpc=[int(t) for t in re.findall(r'^RPC (\d+)',b,re.M)]
        assert len(rpc)==30
        sched=[list(map(int,l.split())) for l in re.findall(r'^SCHED (.+)$',b,re.M)]
        assert len(sched)==2 and all(len(x)==3 for x in sched)
        result['rows'].append(dict(mode=m,rpc_us=rpc,generator=sched[0],client=sched[1]))
    for k in 'AB':
        result['stats'][k]=summary([t for row in result['rows'] if row['mode']==k for t in row['rpc_us']])
    print(result['stats'])
    P('docs/cross12.json' if edition=='r12' else 'docs/pilot12.json' if pilot else 'docs/exec12.json').write_text(json.dumps(result,indent=2)+'\n',newline='\n')
if __name__=='__main__':
    with active():main()

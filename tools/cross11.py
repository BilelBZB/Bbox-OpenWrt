"""Same-boot ABBA BAAB mixed test. Only replace the backend in volatile RAM."""
from build11 import *
from state_disk import new_disk,attach
from active10 import active
from profile_lab import summary
import subprocess
def main():
    assert edition=='r11' and __debug__
    src='packages/mana-network/files/usr/sbin/mana-network'
    data=payload()
    data['etc/mana-persistent']=b'3'
    data['tests/A']=subprocess.check_output(['git','show','fa90fb239d24e74254561b5c5ad2be83aa0a2647:'+src])
    data['tests/B']=P(src).read_bytes()
    data['tests/client.uc']=P('tests/profile.uc').read_bytes().replace(b'i<11',b'i<35').replace(b'if (i)',b'if (i>=5)')
    data['tests/load.uc']=P('tests/storm.uc').read_bytes().replace(b'r<6',b'r<3').replace(b"]==1,'diagnostic",b"]>=1,'diagnostic")
    for test in ('load','client'):
        data['tests/'+test+'.uc']+=b"""let sched=require('fs').readfile('/proc/self/schedstat');
print('SCHED ',sched);
"""
    data['etc/rc.local']=b"""#!/bin/sh
exec >/dev/ttyS0 2>&1
set -eu
trap 'echo AB11_RC=$?; echo END_AB11' EXIT
sleep 4
test ! -e /sys/class/net/eth0
mana-engine-status | grep -q active=rust
dest=/usr/sbin/mana-network
cmp "$dest" /tests/B
for mode in A B B A B A A B; do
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
        echo RESP "$(/tests/$mode status)"
    done
done
echo CONFIRMED >/etc/mana-state/phase
uci set 'mana.main.dns=bad"value'
for mode in A B; do
    echo RESP "$(/tests/$mode status)"
done
uci revert mana
mana-engine-status | grep -q active=rust
echo PASS_AB11
"""
    target=P('build')/f'cross11-{time.time_ns()}.gz'
    image(data,target)
    v=VM('cross11',attach(new_disk()),target)
    try:
        verify(P(v.log.name).read_text().splitlines()[0])
        s=v.wait(b'END_AB11',900)
    finally:v.close()
    assert 'AB11_RC=0' in s and 'PASS_AB11' in s,s[-500:]
    blocks=re.findall(r'BEGIN_([AB])\n(.*?)END_BLOCK',s,re.S)
    assert ''.join(m for m,b in blocks)=='ABBABAAB'
    pairs=[json.loads(l[5:]) for l in s.splitlines() if l.startswith('RESP ')]
    assert len(pairs)==8
    for j,d in enumerate(pairs):
        assert d.pop('free_kb')>0
        assert d['ok']==(j<6)
        if j%2:assert d==pairs[j-1]
    result=dict(command='python tools/cross11.py',log=digest(P(v.log.name).read_bytes()),contracts=4,rows=[],stats={})
    for m,b in blocks:
        rpc=[int(t) for t in re.findall(r'^RPC (\d+)',b,re.M)]
        assert len(rpc)==30
        sched=[list(map(int,l.split())) for l in re.findall(r'^SCHED (.+)$',b,re.M)]
        assert len(sched)==2 and all(len(x)==3 for x in sched)
        result['rows'].append(dict(mode=m,rpc_us=rpc,generator=sched[0],client=sched[1]))
    for k in 'AB':
        result['stats'][k]=summary([t for row in result['rows'] if row['mode']==k for t in row['rpc_us']])
    print(result['stats'])
    P('docs/cross11.json').write_text(json.dumps(result,indent=2)+'\n',newline='\n')
if __name__=='__main__':
    with active():main()

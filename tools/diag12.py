"""Separate diagnostic boots from ungauged qualification. R11 baseline, Rust."""
from recipe import payload,image,VM,digest,P,edition
from state_disk import attach,new_disk
from confinement import verify
from host12 import Monitor,stamp,log,guard
import time,subprocess,re,json,statistics
from profile_lab import summary

def prepare(enabled):
    data=payload()
    ref=json.loads(P('docs/r11.json').read_bytes())['components']
    for n,b in data.items():
        if n.endswith('.apk'):assert digest(b)==ref[P(n).name]['sha256']
    data['etc/mana-persistent']=b'3'
    client=P('tests/profile.uc').read_bytes().replace(b'i<11',b'i<51').replace(b'if (i)',b'if (i>=1)')
    data['tests/client.uc']=client
    data['tests/load.uc']=P('tests/storm.uc').read_bytes().replace(b'r<6',b'r<3')
    script=b"""#!/bin/sh
exec >/dev/ttyS0 2>&1
set -eu
trap 'echo DIAG_RC=$?; echo END_DIAG' EXIT
phase(){ read -r t rest </proc/uptime; echo PHASE "$1" "$t"; }
phase local
mana-engine-status | grep -q active=rust
phase observer
ubus call mana.network status | jsonfilter -e '@.ok' | grep -qx true
phase useful
sleep 4
stats(){
    for pid in $(pidof ubusd rpcd ucode); do
        echo SCHED $(awk '{print $2,$14+$15,$16+$17}' /proc/$pid/stat) $(cat /proc/$pid/schedstat)
    done
}
stats
: >/tmp/diag
ucode /tests/client.uc >/tmp/idle
echo IDLE
cat /tmp/idle
stats
ucode /tests/load.uc 1000 >/tmp/storm &
gen=$!
ucode /tests/client.uc >/tmp/busy
wait "$gen"
grep -q 'PASS storm' /tmp/storm
echo BUSY
cat /tmp/busy
stats
cat /tmp/diag
echo PASS_DIAG
"""
    data['etc/rc.local']=script
    if not enabled:return data
    path='etc/rc.d/S11mana-install'
    s=data[path].decode().replace('cd /mana','''phase(){ read -r t rest </proc/uptime; echo PHASE "$1" "$t" >/dev/ttyS0; }
phase install
cd /mana''').replace('apk --no-network','phase checked\napk --no-network').replace('/usr/sbin/mana-network recover','phase apk\n/usr/sbin/mana-network recover').replace('/etc/init.d/mana-events start','phase network\n/etc/init.d/mana-events start')
    # No extra polling. Record dispatch and first verified readiness separately.
    s=s.replace('phase network','''cp /tests/backend /usr/sbin/mana-network
cp /tests/front /usr/libexec/rpcd/mana.network
phase network''')
    data[path]=(s+'phase launched\n').encode()
    for dest,path,markers in [('front','libexec/rpcd/mana.network',['case "$1" in']),
             ('backend','sbin/mana-network',['umask 077','exec 9>','remaining\ncase "$1"','    values=$(uci','    # Fast path','                        printf','                        exit 0 ;;'])]:
        b=subprocess.check_output(['git','show','e9a39705ddcea7e61889f80f7e1c321f9fea1a45:packages/mana-network/files/usr/'+path]).decode()
        for mark in markers:
            assert b.count(mark)==1,mark
            b=b.replace(mark,'read -r stamp unused </proc/uptime; echo "$stamp" >>/tmp/diag\n'+mark)
        data['tests/'+dest]=b.encode()
    return data

def run(pin,on):
    load_before=guard()
    data=prepare(on)
    target=P('build')/f'diag12-{time.time_ns()}.gz'
    image(data,target)
    m=Monitor()
    if not pin:m.attach=lambda proc:setattr(m,'mask',None)
    utc=stamp()
    v=VM('diag12',attach(new_disk()),target,monitor=m)
    try:
        verify(P(v.log.name).read_text().splitlines()[0])
        s=v.wait(b'END_DIAG',360)
    finally:v.close()
    assert 'DIAG_RC=0' in s and 'PASS_DIAG' in s,s[-500:]
    phases={k:float(t) for k,t in re.findall(r'PHASE (\w+) (\d+\.\d+)',s)}
    phases['procd']=float(re.search(r'\[\s*([\d.]+)\] procd: - init',s)[1])
    row=dict(utc=utc,pinned=pin,instrumented=on,preflight=load_before,host=m.report(),
             image=digest(target.read_bytes()),log=digest(P(v.log.name).read_bytes()),phases=phases,
             sched=re.findall(r'^SCHED (.+)$',s,re.M))
    rpc=list(map(int,re.findall(r'^RPC (\d+)',s,re.M)))
    assert len(rpc)==100
    row.update(idle=rpc[:50],busy=rpc[50:])
    if on:
        ticks=[round(float(t)*100) for t in re.findall(r'^(\d+\.\d+)$',s,re.M)]
        assert len(ticks)==102*8,len(ticks)
        for group,offset in [('idle',0),('busy',408)]:
            row[group+'_10ms']=[[ticks[j+i+1]-ticks[j+i] for i in range(7)] for j in range(offset+8,offset+408,8)]
    log('diag',pinned=pin,probe=on,phases=phases,idle=summary(row['idle'])['p95'],busy=summary(row['busy'])['p95'])
    return row
if __name__=='__main__':
    assert edition=='r11' and __debug__
    dest=P('docs/diag12.json')
    rows=json.loads(dest.read_bytes()) if dest.exists() else []
    order=[(False,False),(True,False),(True,True),(False,True),(False,True),(True,True),(True,False),(False,False)]
    for pin,on in order[len(rows):]:
        rows.append(run(pin,on))
        dest.write_text(json.dumps(rows,indent=2)+'\n',newline='\n')

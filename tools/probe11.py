"""R10 diagnostics only. No instrumentation in the shipping image."""
from paired10 import *
from hybrid import cached,root,source,VM,re
from state_disk import attach,new_disk
from confinement import verify
from active10 import active
from profile_lab import summary
import statistics
def observer(rust):
    b=cached() if rust else (root/source).read_bytes()
    a,c=b.split(b'loop.init();')
    return a+b"""
let p={calls:0,usec:0,flushes:0,drain:0,reads:0,render:0};
function measured(x,t){
    let a=us(); let ok=observe(x,t);
    p.usec+=us()-a; p.calls++;
    return ok;
}
function drain(){let a=us();flush();p.drain+=us()-a;p.flushes++;}
function readstatus(){let a=us();let v=status();p.render+=us()-a;p.reads++;return v;}
loop.init();"""+c.replace(b'observe(',b'measured(').replace(b'-1,flush',b'-1,drain').replace(b'return status();',b'return readstatus();').replace(b'loop.run();',b"""if (!bus.publish('lab.probe',{status:{call:function(req){return p;}}})) die('probe');
loop.run();""")
def runprobe(mode,enabled):
    assert edition=='r10'
    data=payload()
    data['etc/mana-events.policy']=policy(mode)
    data['etc/mana-persistent']=b'3'
    data['tests/race.uc']=P('tests/storm.uc').read_bytes().replace(b'r<6',b'r<3')
    data['tests/client.uc']=P('tests/profile.uc').read_bytes().replace(b'i<11',b'i<41')
    if enabled:
        data['tests/probe.uc']=observer(mode=='rust')
        path='etc/rc.d/S11mana-install'
        name=b'events' if mode=='rust' else b'fallback'
        data[path]=data[path].replace(b'/etc/init.d/mana-events start',b'ucode -c -s -o /usr/share/mana/'+name+b'.ucb /tests/probe.uc\n/etc/init.d/mana-events start')
        for path,marks in [('usr/libexec/rpcd/mana.network',['case "$1" in']),('usr/sbin/mana-network',['umask 077','exec 9>','    . /usr/share/libubox/jshn.sh','    values=$(uci','    json_dump','    exit $((1 - $1))'])]:
            import subprocess
            body=subprocess.check_output(['git','show','fa90fb239d24e74254561b5c5ad2be83aa0a2647:packages/mana-network/files/'+path])
            for mark in marks:
                assert body.count(mark.encode())==1
                body=body.replace(mark.encode(),b'read -r ts rest </proc/uptime; echo "$ts" >>/tmp/stamps\n'+mark.encode())
            data['tests/'+P(path).name]=body
    data['etc/rc.local']=b"""#!/bin/sh
exec >/dev/ttyS0 2>&1
set -eu
trap 'echo TRACE_EXIT=$?; echo TRACE_END' EXIT
sleep 3
mana-engine-status | grep -q active=MODE
pid=$(ubus call service list '{"name":"mana-events"}'|jsonfilter -e '@.*.instances.*.pid')
if test -f /tests/probe.uc; then
    cp /tests/mana.network /usr/libexec/rpcd/mana.network
    cp /tests/mana-network /usr/sbin/mana-network
fi
sample(){
    for n in "$pid" $(pidof ubusd) $(pidof rpcd); do
        t=/proc/$n
        echo PROC $(awk '{print $2,$14+$15,$16+$17}' "$t/stat") $(awk '/ctxt_switches/{print $2}' "$t/status") $(cat "$t/schedstat" 2>/dev/null)
    done
}
: >/tmp/stamps
sample
ucode /tests/race.uc 1000 >/tmp/series &
g=$!
ucode /tests/client.uc >/tmp/calls
wait $g
sample
cat /tmp/calls /tmp/series
if test -f /tests/probe.uc; then
    ubus -S call lab.probe status
    cat /tmp/stamps
fi
echo TRACE_OK
""".replace(b'MODE',mode.encode())
    f=P('build')/f'probe11-{time.time_ns()}.gz'
    image(data,f)
    start=time.monotonic_ns()
    v=VM('probe11',attach(new_disk()),f)
    try:
        verify(P(v.log.name).read_text(errors='replace').splitlines()[0])
        s=v.wait(b'TRACE_END',360)
    finally:v.close()
    assert 'TRACE_OK' in s and 'TRACE_EXIT=0' in s and 'PASS storm' in s,s[-550:]
    row=dict(mode=mode,instrumented=enabled,start_ns=start,end_ns=time.monotonic_ns(),log=digest(P(v.log.name).read_bytes()))
    row['rpc']=list(map(int,re.findall(r'^RPC (\d+)',s,re.M)))
    row['processes']=re.findall(r'^PROC (.+)$',s,re.M)
    row['bursts']=[json.loads(l[6:]) for l in s.splitlines() if l.startswith('STORM ')]
    assert len(row['rpc'])==40 and len(row['processes'])==6 and len(row['bursts'])==3
    if enabled:
        row['observer']=json.loads(next(l for l in s.splitlines() if l.startswith('{') and '"calls"' in l))
        ticks=[round(float(t)*100) for t in re.findall(r'^(\d+\.\d+)$',s,re.M)]
        assert len(ticks)==41*7,len(ticks)
        row['segments_10ms']=[[ticks[j+i+1]-ticks[j+i] for i in range(6)] for j in range(7,len(ticks),7)]
        print(row['observer'],[statistics.mean(x)*10 for x in zip(*row['segments_10ms'])])
    print(mode,enabled,summary(row['rpc']),row['processes'])
    return row
if __name__=='__main__':
    with active():
        rows=[]
        for m,on in [('rust',True),('ucode',False),('ucode',True),('rust',False)]:
            rows.append(runprobe(m,on))
            P('docs/probe11.json').write_text(json.dumps(rows,indent=2)+'\n',newline='\n')

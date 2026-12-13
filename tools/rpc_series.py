"""Sequential paired cold boots, one warmup block excluded."""
import os,subprocess,sys,json,re,time
from pathlib import Path as P
from profile_lab import summary
from lab import release,image,VM,digest
from recipe import payload
from state_disk import new_disk,attach

def boot(path):
    x=payload()
    if release in ('r3','r6'):
        base=json.loads(P('reports/tests.json').read_bytes())['verified_outputs']
        final=json.loads(P('docs/r6.json').read_bytes())['components']
        for key,data in x.items():
            if key.endswith('.apk'):
                n=P(key).name
                assert digest(data)==(base[n] if release=='r3' else final[n]['sha256'])
    x['etc/mana-persistent']=b'3'
    x['tests/profile.uc']=P('tests/profile.uc').read_bytes().replace(b'i<11',b'i<110').replace(b'if (i)',b'if (i>=10)')
    x['etc/rc.local']=b"""#!/bin/sh
exec >/dev/ttyS0 2>&1
set -e
test "$(uci get dhcp.lan.ignore)" = 1
sleep 3
for phase in before after; do
    if test "$phase" = after; then ucode /tests/profile.uc; fi
    grep '^cpu ' /proc/stat
    grep VmRSS /proc/$(pidof rpcd)/status
done
echo SERIES_OK
"""
    target=P('build')/(path.stem+'.gz')
    image(x,target)
    v=VM('series-'+release,attach(new_disk()),target)
    try:s=v.wait(b'SERIES_OK',240)
    finally:v.close()
    rpc=list(map(int,re.findall(r'RPC (\d+)',s)))
    a,b=[list(map(int,l.split()[1:9])) for l in s.splitlines() if l.startswith('cpu ')]
    assert len(rpc)==100
    row=dict(stage=release,us=rpc,stats=summary(rpc),rss_rpcd_kib=list(map(int,re.findall(r'VmRSS:\s+(\d+)',s))),
             busy_ticks=sum(b)-sum(a)-b[3]+a[3],log_sha256=digest(P(v.log.name).read_bytes()),
             apks={n:digest(b) for n,b in x.items() if n.endswith('.apk')})
    path.write_text(json.dumps(row))
    print(release,row['stats'],flush=True)
if __name__=='__main__':
    if sys.argv[1]=='boot':boot(P(sys.argv[2]))
    else:
        sequence=sys.argv[1]
        assert set(sequence)<=set('367')
        rows=[]
        for i,k in enumerate(sequence):
            path=P(f'reports/series-{time.time_ns()}.json')
            subprocess.run([sys.executable,__file__,'boot',str(path)],check=True,env=dict(os.environ,MANA_RELEASE='r'+k,MANA_CANDIDATE='2'))
            rows.append(json.loads(path.read_bytes()))
        data=dict(order=sequence,warmup=10,rows=rows,us={k:summary([t for r in rows if r['stage']=='r'+k for t in r['us']]) for k in sorted(set(sequence))})
        print(data['us'])
        P('docs/rpc-'+sequence+'.json').write_text(json.dumps(data,indent=2)+'\n',newline='\n')

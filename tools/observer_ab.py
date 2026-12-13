from recipe import *
from profile_lab import summary
import json,re
def run():
    data=payload()
    data['etc/rc.local']=P('tests/observer-ab.sh').read_bytes()
    data['tests/profile.uc']=P('tests/profile.uc').read_bytes()
    f=P('build',f'ab-{time.time_ns()}.gz')
    image(data,f)
    v=VM('ab',target=f)
    try:s=v.wait(b'END_AB',340)
    finally:v.close()
    print(s[-550:])
    assert 'AB_RC=0' in s and 'PASS_NATIVE_TOPICS' in s
    obj=dict(command='python tools/observer_ab.py',exit_code=0,sha256=digest(P(v.log.name).read_bytes()))
    for mode in ('on','off'):
        samples=[]; ticks=[]
        for block in re.findall('BEGIN_SAMPLE '+mode+'(.*?)STOP_SAMPLE',s,re.S):
            samples.extend(map(int,re.findall('RPC ([0-9]+)',block)))
            a,b=[list(map(int,l.split()[1:9])) for l in block.splitlines() if l.startswith('cpu ')]
            ticks.append(sum(b)-sum(a)-b[3]+a[3])
        assert len(samples)==50 and len(ticks)==5
        obj[mode]=dict(rpc_us=summary(samples),samples=samples,busy_ticks=ticks)
        print(mode,summary(samples),ticks)
    P('docs/observer-ab-r12.json' if edition=='r12' else 'docs/observer-ab-r11.json' if edition=='r11' else 'docs/observer-ab-r10.json' if edition=='r10' else 'docs/observer-ab-r9.json' if edition=='r9' else 'docs/observer-ab-r8.json' if edition=='r8' else 'docs/observer-ab-r7.json' if release=='r7' else 'docs/observer-ab.json').write_text(json.dumps(obj,indent=2)+'\n',newline='\n')
if __name__=='__main__':run()

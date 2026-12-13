"""Five independent TCG boots. Preserve raw local timings."""
from recipe import payload,image,VM,P,time,digest
from state_disk import new_disk,attach
import statistics,json,sys,re,math
def summary(x):
    y=sorted(x)
    return dict(n=len(x),median=statistics.median(x),p95=y[math.ceil(.95*len(y))-1],p99=y[math.ceil(.99*len(y))-1],variance=statistics.pvariance(x))
def measure(stage):
    if stage not in ['r3','r4','r6','r7']:raise ValueError(stage)
    if stage in ['r3','r6','r7']:
        from recipe import payload as source
    else:
        from adaptive import extended as source
    extra=source()
    extra.update({'etc/mana-persistent':b'3','etc/rc.local':P('tests/profile.sh').read_bytes(),'tests/profile.uc':P('tests/profile.uc').read_bytes()})
    target=P(f'build/profile-{stage}-{time.time_ns()}.cpio.gz')
    image(extra,target)
    rows=[]
    for i in range(5):
        start=time.monotonic()
        vm=VM('profile-'+stage,attach(new_disk()),target)
        try:
            s=vm.wait(b'PROFILE_OK',320)
        finally:vm.close()
        cpu=[list(map(int,l.split()[1:9])) for l in s.splitlines() if l.startswith('cpu ')]
        rpc=list(map(int,re.findall(r'RPC (\d+)',s)))
        mem=list(map(int,re.findall(r'MemAvailable:\s+(\d+)',s)))
        assert len(cpu)==6 and len(mem)==5 and len(rpc)==10
        busy=[100*(1-(b[3]-a[3])/(sum(b)-sum(a))) for a,b in zip(cpu,cpu[1:])]
        rows.append(dict(ready_s=float(re.search(r'READY_TIME ([0-9.]+)',s)[1]),idle_cpu_pct=busy,available_kib=mem,ubus_us=rpc,sha256=digest(P(vm.log.name).read_bytes())))
        print(i,rows[-1],flush=True)
    out=dict(packages={n:digest(b) for n,b in extra.items() if n.endswith('.apk')},stage=stage,command='python tools/profile_lab.py '+stage,guest='OpenWrt 25.12.6 x86/64, TCG, 384 MiB, 1 vCPU, no NIC',boots=rows)
    for k in ('ready_s','idle_cpu_pct','available_kib','ubus_us'):
        out[k]=summary([v for row in rows for v in ([row[k]] if k=='ready_s' else row[k])])
    P('docs/profile-'+stage+'.json').write_text(json.dumps(out,indent=2)+'\n',newline='\n')
    print('PASS',stage)
if __name__=='__main__':measure(sys.argv[1])

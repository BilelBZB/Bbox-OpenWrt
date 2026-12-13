"""Cold ABBA BAAB pairs. No concurrent QEMU work during measurement."""
from hybrid import *
from state_disk import new_disk,attach
from profile_lab import summary
from confinement import verify
from statistics import mean,median
from datetime import datetime,timezone
import ctypes
def host():
    a,b,c=[ctypes.c_ulonglong() for _ in range(3)]
    if not ctypes.windll.kernel32.GetSystemTimes(*map(ctypes.byref,(a,b,c))):raise OSError()
    return a.value,b.value+c.value

def run(mode,extend=None,standard=False,preflight=None):
    if standard:
        from build10 import policy,edition
        assert edition in ('r10','r11','r12')
        data=payload()
        assert 'etc/mana-observe' not in data and data['etc/mana-events.policy']==policy('rust')
        if mode=='ucode':data['etc/mana-events.policy']=policy('ucode')
    else:
        data=variant(mode)
        data['etc/mana-observe']=b'1'
    data['etc/mana-persistent']=b'3'
    data['etc/rc.local']=P('tests/paired8.sh').read_bytes()
    data['tests/profile.uc']=P('tests/profile.uc').read_bytes().replace(b'i<11',b'i<110').replace(b'if (i)',b'if (i>=10)')
    data['tests/storm.uc']=P('tests/storm.uc').read_bytes()
    label='paired8' if extend is None else 'paired9'
    if extend:extend(data)
    if standard:
        label='paired'+edition[1:]
        check=b'test ! -e /etc/mana-observe\nmana-engine-status | grep -q "active='+mode.encode()+b' "'
        data['etc/rc.local']=data['etc/rc.local'].replace(b'sleep 4',check+b'\nsleep 4').replace(b'echo CHECKED_R8',check+b'\necho CHECKED_R8')
    target=P('build')/f'{label}-{mode}-{time.time_ns()}.gz'
    image(data,target)
    if standard and edition=='r12':
        from host12 import Performance
        perf=Performance()
    then=datetime.now(timezone.utc).isoformat()
    idle,total=host()
    start_ns=time.monotonic_ns()
    monitor=None
    if standard and edition=='r12':
        from host12 import Monitor
        monitor=Monitor()
    vm=VM(label+'-'+mode,attach(new_disk()),target,monitor=monitor)
    try:
        verify(P(vm.log.name).read_text(errors='replace').splitlines()[0])
        s=vm.wait(b'END_R8',420)
    finally:
        if standard and edition in ('r11','r12'):
            times=[ctypes.c_ulonglong() for _ in range(4)]
            cycles=ctypes.c_ulonglong()
            have_cycles=ctypes.windll.kernel32.QueryProcessCycleTime(ctypes.c_void_p(int(vm.p._handle)),ctypes.byref(cycles))
            ok=ctypes.windll.kernel32.GetProcessTimes(ctypes.c_void_p(int(vm.p._handle)),*map(ctypes.byref,times))
        vm.close()
    end_ns=time.monotonic_ns()
    end_idle,end_total=host()
    if monitor:
        report=monitor.report()
        try:processor=perf.sample()
        finally:perf.close()
    if 'CHECKED_R8' not in s or 'R8_RC=0' not in s:raise RuntimeError(s[-600:])
    cpu=[list(map(int,l.split()[1:9])) for l in s.splitlines() if l.startswith('cpu ')]
    worker=list(map(int,re.findall(r'WORKER (\d+)',s)))
    assert len(cpu)==len(worker)==8
    busy=[100*(1-(b[3]-a[3])/(sum(b)-sum(a))) for a,b in zip(cpu,cpu[1:])]
    rpc=list(map(int,re.findall(r'^RPC (\d+)',s,re.M)))
    assert len(rpc)==100
    storms=[json.loads(line[6:]) for line in s.splitlines() if line.startswith('STORM ')]
    assert len(storms)==6 and 'PASS storm' in s
    warmup=storms.pop(0)
    for r in storms:
        assert r['received']==1010 and r['critical']==len(r['latency_us'])==10 and r['pending']==0
    raw=next(l[9:] for l in s.splitlines() if l.startswith('SNAPSHOT '))
    assert len(raw.encode())<=16500 and json.loads(raw)['sha256']==digest(raw.split('"facts":',1)[1][:-1].encode())
    row=dict(mode=mode,utc=then,host_cpu_pct=100*(1-(end_idle-idle)/(end_total-total)),
        initramfs_sha256=digest(target.read_bytes()),log_sha256=digest(P(vm.log.name).read_bytes()),
        ready_s=float(re.search(r'READY_TIME ([0-9.]+)',s)[1]),idle_pct=busy[:5],worker_ticks=worker,
        load_cpu_pct=busy[-1],rss=list(map(int,re.findall(r'VmRSS:\s*(\d+)',s))),
        peak=list(map(int,re.findall(r'VmHWM:\s*(\d+)',s))),rpc_us=rpc,storms=storms,warmup=warmup,
        latency=summary([x for r in storms for x in r['latency_us']]),rpc=summary(rpc))
    if standard and edition in ('r11','r12'):
        assert ok
        row.update(qemu_kernel_us=times[2].value//10,qemu_user_us=times[3].value//10,
                   host_start_ns=start_ns,host_end_ns=end_ns)
    if monitor:
        row['preflight_pct']=preflight
        row['host']=report
        row['processor']=processor
        row['processor_status']=perf.status
        row['qemu_cycles']=cycles.value if have_cycles else None
        row['apks']={P(k).name:digest(v) for k,v in data.items() if k.endswith('.apk')}
        row['schedstat']=next([int(x) for x in l.split()] for l in s.splitlines() if re.fullmatch(r'\d+ +\d+ +\d+ *',l))
    if extend:extend(row,s)
    assert len(row['rss'])==len(row['peak'])==(3 if extend else 2)
    P(vm.log.name).with_suffix('.json').write_text(json.dumps(row))
    print(mode,row['latency'],row['rpc']['p95'],row['rss'],flush=True)
    return row

def aggregate(rows,modes=('ucode','rust')):
    out={}
    for mode in modes:
        group=[r for r in rows if r['mode']==mode]
        storms=[s for r in group for s in r['storms']]
        out[mode]=dict(boot=summary([r['ready_s'] for r in group]),
          host=summary([r['host_cpu_pct'] for r in group]),
          idle_mean=mean(x for r in group for x in r['idle_pct']),
          idle=summary([x for r in group for x in r['idle_pct']]),
          worker_ticks=summary([r['worker_ticks'][-1]-r['worker_ticks'][-2] for r in group]),
          rss=summary([r['rss'][-1] for r in group]),peak=summary([max(r['peak']) for r in group]),
          rpc=summary([x for r in group for x in r['rpc_us']]),
          latency=summary([x for s in storms for x in s['latency_us']]),
          throughput=summary([s['received']*1e6/s['duration_us'] for s in storms]),
          settle=summary([s['settle_us'] for s in storms]),
          received=sum(s['received'] for s in storms),critical=sum(s['critical'] for s in storms))
    return out
def main():
    if sys.argv[1:] not in ([],['--replica']):raise ValueError('usage: paired8.py [--replica]')
    repeat=sys.argv[1:]==['--replica']
    path=P('docs/paired8-replica.json' if repeat else 'docs/paired8.json')
    if path.exists():
        # Preserve the prior report before generating new measurements.
        with (P('reports')/f'previous-{time.time_ns()}-{path.name}').open('xb') as f:
            f.write(path.read_bytes())
    rows=[run('ucode' if mode=='A' else 'rust') for mode in 'ABBABAAB']
    obj=evaluate(rows)
    if repeat:obj['command']+=' --replica'
    with path.open('w',newline='\n') as f:f.write(json.dumps(obj,indent=2)+'\n')
    print('PASS accounting',obj['gates'])

def evaluate(rows):
    stats=aggregate(rows)
    a,b=stats['ucode'],stats['rust']
    wins=sum(all(pair['rust']['latency'][k]<pair['ucode']['latency'][k] for k in ('p95','p99'))
        for i in range(0,8,2) if (pair:={r['mode']:r for r in rows[i:i+2]}))
    gates=dict(critical=a['critical']==b['critical']==200,accounted=a['received']==b['received']==20200,
        latency=all(b['latency'][k]<a['latency'][k] for k in ('p95','p99')),repeatability=wins>=3,
        rpc=b['rpc']['p95']<=a['rpc']['p95'],idle=b['idle_mean']<=a['idle_mean']+.5,
        rss=b['rss']['median']<=a['rss']['median']*1.10,peak=b['peak']['median']<=a['peak']['median']*1.10)
    obj=dict(command='python tools/paired8.py',order='ABBABAAB',pair_wins=wins,stats=stats,gates=gates,
        candidate=digest(candidate.read_bytes()),rows=rows)
    return obj
if __name__=='__main__':main()

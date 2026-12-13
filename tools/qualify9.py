"""Link QEMU evidence, keep previous failures and reproduce the promotion decision."""
from qualify8 import load,sha,verify,P,dump,direct,native
from paired9 import evaluate,summary
from hybrid import candidate,optimized
import json,subprocess,sys
from statistics import median

BASE='ccd08181059582c4ecd8b669e002a9dc260e1b9a'
def samples(local=False):
    hashes=set()
    results=[]
    for i in range(2):
        data=load(f'docs/series9-{i}.json')
        assert evaluate(data['rows'],i)==data
        for row in data['rows']:
            assert len(row['rpc_us'])==len(row['READ'])==100 and len(row['BUSY'])==60
            assert len(row['storms'])==5 and len(row['mixed'])==6
            assert len(row['idle_pct'])==5 and len(row['rss'])==len(row['peak'])==3
            for event in row['storms']+row['mixed']:
                assert event['received']==1010 and event['pending']==0 and event['critical']==len(event['latency_us'])==10
            assert row['latency']==summary([x for r in row['storms'] for x in r['latency_us']])
            assert row['rpc']==summary(row['rpc_us'])
            hashes.add(row['log_sha256'])
        results.append(data['gates'])
    assert len(hashes)==24
    if local:
        logs={sha(p):p for p in P('reports').glob('paired9-*.log')}
        for h in hashes:
            p=logs[h]
            assert load(p.with_suffix('.json')) in load('docs/series9-0.json')['rows']+load('docs/series9-1.json')['rows']
            checklog(p,['CACHE_CHECKED','CHECKED_R8','R8_RC=0'])
    return results

def checklog(p,markers):
    b=p.read_bytes()
    verify(b.splitlines()[0].decode())
    assert all(m.encode() in b for m in markers),p

def profile(mode):
    rows=load(f'docs/probe9-{mode}.json')['blocks']
    assert len(rows)==4
    plain=[]; traced=[]; handlers=[]; delays=[]; renders=[]; ready=[]; cpu=[]; switches=[]
    for b in rows:
        m=b['marks']
        (traced if m else plain).extend(b['rpc'])
        proc=b['proc']
        a,z=[[int(n) for n in l.split()[1:]] for l in proc if l.startswith('SCHED ')]
        cpu.append([z[i]-a[i] for i in range(3)])
        switches.append([int(pair[1].split()[-1])-int(pair[0].split()[-1]) for key in ('voluntary','nonvoluntary') if (pair:=[l for l in proc if l.startswith(key)])])
        if not m:continue
        renders.extend([r[2]-m[i-1][2] for i,r in enumerate(m) if r[0]==5][-50:])
        assert len(b['events_us'])==48
        for j,r in enumerate(b['events_us']):
            assert r==sorted(r)
            delays.append(r[1]-r[0])
            handlers.append(r[2]-r[1])
            if j%2==0:ready.append(r[3]-r[2])
    return dict(delivery_us=median(delays),handler_us=median(handlers),drain_us=median(ready),stable_render_us=median(renders),
        plain_us=median(plain),traced_us=median(traced),trace_delta_us=median(traced)-median(plain),sched_ns_ns_slices=cpu,context=switches)

def main():
    if not __debug__:raise ValueError('enable assertions')
    local='--read' not in sys.argv
    gates=samples(local)
    verdict='eligible for review' if all(all(g.values()) for g in gates) else 'rejected'
    probes={m:profile(m) for m in ('ucode','rust','cached')}
    if not local:
        d=load('docs/r9.json')
        assert d['hardware_tested'] is False and d['flash_allowed'] is False
        assert len(d['checks'])==20 and all(c['exit_code']==0 and c['status']=='PASS' for c in d['checks'].values())
        assert len(d['r3_coverage'])==29 and set(d['r3_coverage'].values())<=set(d['checks'])
        assert d['events']==verdict and gates==d['gates'] and probes==d['profile']
        for n,h in d['manifest'].items():assert sha(n)==h,n
        print('PASS public consistency',verdict)
        return
    wakes=load('docs/wake9.json')
    assert set(wakes)==set(probes)
    for m,w in wakes.items():
        assert w['states']==['S']*4
        assert any(sha(p)==w['log'] for p in P('reports').glob('wake9-'+m+'-*.log'))
    ref=load('docs/r8.json')
    assert sha(native)==load('docs/elf8.json')['sha256']
    assert sha(candidate)==ref['components'][candidate.name]['sha256']
    checks,failed,coverage=direct(load('docs/control8.json'),optimized,'cached','9')
    builds=[]
    for log in P('reports').glob('build9-*.log'):
        if b'PASS_NATIVE' in log.read_bytes():
            checklog(log,['PASS_NATIVE','MANA_EXIT=0',sha(optimized)+'  events.apk'])
            builds.append(sha(log))
    assert len(set(builds))>=2
    transit=load('docs/transit9.json')
    assert len(transit['runs'])==24 and len(transit['warmup'])==6
    for path,h in transit['evidence'].items():assert sha(path)==h
    for mode in ('cake','pfifo','fq_codel','flow'):
        for direction in ('up','down'):
            subset=[r for r in transit['runs'] if r['mode']==mode and r['direction']==direction]
            assert len(subset)==3 and all(r['tx_bytes']>=2097152 for r in subset)
            if mode=='flow':assert all(r['bypass_observed'] for r in subset)
    diff=load('docs/diff9.json')
    assert diff['apk']==sha(optimized)
    for k in ('inputs','accepted','rejected','priority','overwritten','merged','barriers','fixture'):
        assert diff[k]==load('docs/diff8.json')[k]
    wrapper=load('docs/adapter9.json')
    assert wrapper['barriers']>diff['barriers']
    for k in ('inputs','accepted','rejected','priority','overwritten','merged','apk'):
        assert diff[k]==wrapper[k]
    for name in ['adapter9','diff9','probe9-rust','probe9-cached','probe9-ucode','abi9']:
        d=load('docs/'+name+'.json')
        assert any(sha(p)==d.get('log',d.get('log_sha256')) for p in P('reports').glob(name.replace('probe9','profile9')+'-*.log')),name
    paths=[*optimized.parent.glob('*.apk'),*P('artifacts/r9/lab').glob('*')]
    assert len(paths)==6
    for path in paths:
        if path!=optimized and not path.name.endswith('.gz'):
            assert sha(path)==ref['components'][path.name]['sha256']
    unchanged=['sources.lock','docs/r8.json','docs/r7.json','docs/elf8.json','docs/rust-dist.json','packages/mana-events-rust/src/lib.rs','packages/mana-events-rust/Cargo.lock','docs/control8.json']
    for path in unchanged:assert P(path).read_bytes()==subprocess.check_output(['git','show',BASE+':'+path]),path
    names=['wake9.json','adapter9.json','gates-r9.md','series9-0.json','series9-1.json','probe9-rust.json','probe9-ucode.json','probe9-cached.json','abi9.json','pathbench9.json','transit9.json','security9.json','cake9.json','diff9.json','observer-ab-r9.json','trust-r7.json','rootfs-licenses.json']
    files=unchanged+['docs/'+n for n in names]+['tools/'+n+'.py' for n in ('paired8','paired9','wake9','probe9','hybrid','abi9','safety8','qualify9','qualify8','recipe','lab','diff8','package8')]+[p.as_posix() for p in P('tests').glob('*9.*')]
    files+=['tools/replay9.ps1','tools/build8.ps1','tests/paired8.sh','tests/diff8.uc','tests/profile.uc','tests/storm.uc','tests/recovery.uc','packages/mana-events-rust/Cargo.toml','packages/mana-events/files/usr/share/mana/events.uc','packages/mana-events/files/etc/init.d/mana-events']
    dump('r9',dict(base=BASE,hardware_tested=False,flash_allowed=False,events=verdict,gates=gates,profile=probes,checks=checks,
        r3_coverage=coverage,previous_failures=failed,previous_r8_gates=[ref['events_gates'],ref['replica_gates']],
        limits=dict(bbox='BLOCKED',rpc_rewrite='SKIPPED',qosify='SKIPPED',hardware_offload='SKIPPED',exact_wakeups='unavailable',heap_bytes='unavailable'),
        builds=sorted(builds),components={p.name:dict(bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(paths)},
        manifest={p:sha(p) for p in sorted(files)},licenses='GPL-2.0-only for local packages, see rust-dist and rootfs-licenses for upstream'))
    print('PASS evidence',verdict,gates)
if __name__=='__main__':main()

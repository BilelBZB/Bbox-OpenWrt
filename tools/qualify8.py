"""Verify local evidence before exporting a redacted R8 summary."""
from pathlib import Path as P
from qualify import load,sha,evidence
from paired8 import evaluate
from confinement import verify
import json,re,hashlib
from hybrid import native,candidate
BASE='47ee84c012f7240a2d8487502965f64d290689a9'
REF=P('build/reference')

def dump(name,obj):
    P('docs/'+name+'.json').write_text(json.dumps(obj,indent=2)+'\n',newline='\n')

def checkref():
    baseline=load('docs/r7.json')
    replay=load(REF/'docs/r7.json')
    assert replay['checks']!=baseline['checks'] and len(replay['checks'])==23
    for name,row in replay['checks'].items():
        log=REF/row['local_log']
        assert row['exit_code']==0 and row['marker'] in log.read_text('utf8') and sha(log)==row['log_sha256'],name
    assert replay['components']==baseline['components']
    # The archived R7 harness reports the enclosing Git HEAD. Verify actual
    # archived source bytes against the specified commit instead.
    import subprocess
    entries=subprocess.check_output(['git','ls-tree','-rz',BASE]).split(b'\0')
    for line in entries:
        if not line:continue
        info,path=line.split(b'\t',1)
        if not path.startswith((b'tools/',b'tests/',b'packages/',b'profiles/',b'hardware/',b'sources.lock')):continue
        raw=(REF/path.decode()).read_bytes()
        assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==info.split()[-1].decode(),path
    return dict(commit=BASE,checks=replay['checks'],builds=replay['builds'],same_components=True,
        profile=load(REF/'docs/profile-r7.json'),storm=load(REF/'docs/storm-r7.json'))

def records(key,mode):
    return [d for p in sorted(P('reports').glob('run-'+key+'-[0-9]*.json')) if
            (d:=load(p))['candidate']==mode and d['release']=='r7']

def direct(ref,candidate,mode,rev):
    base=load('docs/r7.json')
    checks={}
    previous=[]
    for name,control in ref['checks'].items():
        if name in ['profile','storm','recovery']:continue
        history=records(name,mode)
        if not history:raise ValueError('missing '+name)
        previous.extend(r for r in history if r['exit_code'])
        row=history[-1]
        assert row['command']==control['command'],name
        if rev in ('10','11','12'):assert row['policy']=='rust'
        else:assert row['observe_requested']==(name not in 'fetch trust hardware state ui recipe smoke integrity observer_ab confinement'.split()),name
        text=evidence(name,row)
        assert control['marker'] in text,name
        if name=='integrity':assert text.count('PASS_INTEGRITY')==2
        if name=='browser':
            assert text.count('PASS UCI and netifd ROLLED_BACK')==2 and 'PASS browser end to end' in text
            assert len(re.findall(r'\.png [a-f0-9]{64}',text))==5
        if name=='persistence':assert text.count('PASS ')==15 and 'PASS owner' in text and 'PASS illegal' in text
        if name in ('pathbench','security'):
            src=re.search(r'reports[/\\][a-z]+-\d+\.json',text)[0]
            r=load(src)
            assert r['status']=='PASS' and r['exit_code']==0
            if name=='security':
                assert r['negatives']==245 and r['acl_decisions']==26
                assert r['packages']=={p.name:sha(p) for p in candidate.parent.glob('*.apk')}
            else:
                assert r['bridge_hook'] and r['pcap_verified']==3432 and r['forward_hits']['bridge']==18
                assert r['sha256'][candidate.as_posix()]==sha(candidate)
                for path,h in r['sha256'].items():assert sha(path)==h,path
            dump(name+rev,r)
        if name=='smoke':assert sha(f'artifacts/r{rev}/lab/NON-INSTALLABLE-SUR-BBOX.cpio.gz') in text
        if name=='cake':
            old=load('reports/'+re.search(r'PASS CAKE (cake-[0-9]+)',text)[1]+'.json')
            assert len(old['runs'])==12
            for path,h in old['evidence'].items():assert sha(path)==h
            dump('cake'+rev,old)
        proof={P(p).as_posix():sha(p) for p in re.findall(r'reports[/\\][a-zA-Z0-9_.-]+\.(?:pcap|log|png|json)',text)}
        checks[name]=dict(**row,status='PASS',marker=control['marker'],proof=proof)
    assert len(checks)==20
    assert checks['confinement']['start']>=max(v['finish'] for n,v in checks.items() if n!='confinement')
    coverage={key:obj['suite'] for key,obj in base['r3_coverage'].items()}
    assert len(coverage)==29 and all(name in checks for name in coverage.values())
    return checks,previous,coverage

def main():
    if not __debug__:raise ValueError('enable assertions')
    ref=checkref()
    base=load('docs/r7.json')
    checks,previous,coverage=direct(ref,candidate,'rust','8')
    diff=load('docs/diff8.json')
    pairs=load('docs/paired8.json')
    assert diff['apk']==pairs['candidate']==sha(candidate) and diff['inputs']>=20200
    assert len(pairs['rows'])==8 and evaluate(pairs['rows'])==pairs
    replica=load('docs/paired8-replica.json')
    assert len(replica['rows'])==8 and dict(evaluate(replica['rows']),command='python tools/paired8.py --replica')==replica
    combined=pairs['rows']+replica['rows']
    assert len({r['log_sha256'] for r in combined})==16
    assert [r['mode'] for r in pairs['rows']]==[r['mode'] for r in replica['rows']]
    assert ''.join({'ucode':'A','rust':'B'}[r['mode']] for r in pairs['rows'])==pairs['order']=='ABBABAAB'
    assert len({r['log_sha256'] for r in pairs['rows']})==8
    for key,rows in [('paired8',combined),('diff8',[diff])]:
        logs={sha(p):p for p in P('reports').glob(key+'-*.log')}
        for r in rows:
            log=logs[r['log_sha256']]
            verify(log.read_bytes().splitlines()[0].decode())
            if key=='paired8':
                assert load(log.with_suffix('.json'))==r
                assert len(r['storms'])==5 and len(r['rpc_us'])==100
                assert all(len(s['latency_us'])==s['critical']==10 and s['pending']==0 and s['received']==1010 for s in r['storms'])
    assert load('docs/elf8.json')['sha256']==sha(native)
    builds=[]
    for log in sorted(P('reports').glob('build-rust-*.log')):
        b=log.read_bytes()
        verify(b.splitlines()[0].decode())
        if b'PASS_NATIVE' in b and b'MANA_EXIT=0' in b and sha(candidate).encode()+b'  events.apk' in b:builds.append(sha(log))
    assert len(set(builds))>=2
    transit=load('docs/transit8.json')
    assert len(transit['runs'])==24
    for path,h in transit['evidence'].items():assert sha(path)==h
    assert all(r.get('bypass_observed') for r in transit['runs'] if r['mode']=='flow')
    assert len(transit['links'])==2 and len(transit['warmup'])==6
    for mode in ('cake','pfifo','fq_codel','flow'):
        for direction in ('up','down'):
            subset=[r for r in transit['runs'] if r['mode']==mode and r['direction']==direction]
            assert len(subset)==3 and all(r['tx_bytes']>=2097152 for r in subset)
    trust=load('docs/trust-r7.json')
    assert trust['negative_rejected'] and trust['alpine']['negative_rejected']
    assert sha('sources.lock')==base['sources_sha256']
    files=[*sorted(candidate.parent.glob('*.apk')),*sorted(P('artifacts/r8/lab').glob('*'))]
    assert len(files)==6
    for f in files:
        if f.suffix=='.apk' and f!=candidate:assert sha(f)==base['components'][f.name]['sha256']
    dump('control8',ref)
    gates=pairs['gates']
    report=dict(reference=BASE,hardware_tested=False,flash_allowed=False,environment='OpenWrt 25.12.6 x86/64, TCG 1 vCPU and 384 MiB each',
      rust_build_logs=builds,checks=checks,previous_failures=previous,r3_coverage=coverage,reference_suites=len(ref['checks']),
      replacements=dict(profile='paired8',storm='paired8',recovery='diff8'),events_gates=gates,replica_gates=replica['gates'],
      events='eligible for review' if all(gates.values()) and all(replica['gates'].values()) else 'rejected',
      rpc='SKIPPED: no isolated persistent policy hotspot in R7 trace',
      limits=dict(bbox='BLOCKED',qosify='SKIPPED',hardware_offload='SKIPPED'),
      components={f.name:dict(bytes=f.stat().st_size,sha256=sha(f)) for f in files},
      evidence={n:sha('docs/'+n+'.json') for n in ('paired8','paired8-replica','observer-ab-r8','trust-r7','control8','pathbench8','security8','transit8','cake8','elf8','diff8','rust-dist')})
    dump('r8',report)
    print('PASS 29 mapped, 20 direct, 3 differential/paired replacements',report['events'],gates)
if __name__=='__main__':main()

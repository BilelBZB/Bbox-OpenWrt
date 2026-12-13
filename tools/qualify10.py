"""R10 evidence checks. Public mode doesn't require guest artefacts."""
from qualify8 import load,sha,verify,P,dump,direct,native
from paired10 import evaluate
from build10 import apk,edition,pkg
from image10 import inspect,ram,kernel
import json,subprocess,sys
BASE='1c985733d9c9ed5796527d9dfb8c7e320a1ec34a'

def recorded(pattern,hashes,*markers):
    pending=set(hashes)
    assert len(pending)==len(hashes)
    for p in P('reports').glob(pattern+'-*.log'):
        h=sha(p)
        if h not in pending:continue
        b=p.read_bytes()
        verify(b.splitlines()[0].decode())
        assert all(m.encode() in b for m in markers),p
        pending.remove(h)
    assert not pending,(pattern,pending)

def series(local):
    results=[]
    rows=[]
    for i in range(2):
        data=load(f'docs/series10-{i}.json')
        assert evaluate(data['rows'],i)==data
        results.append(data['gates'])
        rows+=data['rows']
    hashes=[r['log_sha256'] for r in rows]
    assert len(set(hashes))==16
    if local:
        recorded('paired10',hashes,'CHECKED_R8','R8_RC=0','CACHE_CHECKED')
        for p in P('reports').glob('paired10-*.json'):
            if sha(p.with_suffix('.log')) in hashes:assert load(p) in rows
    return results

def common():
    d=load('docs/clean10.json')
    assert set(d['modes'])=={'ucode','rust'}
    fault=load('docs/fault10.json')
    assert fault['states']==[[n,v] for n,v in zip(
        'default crash-first crash-second crash-third restored explicit bad-schema ambiguous missing corrupt final'.split(),
        'rust rust ucode ucode rust ucode ucode ucode ucode ucode rust'.split())]
    stress=load('docs/stress10.json')
    assert len(stress['rows'])==64 and all(r['received']==1010 and r['critical']==len(r['latency_us'])==10 and r['pending']==0 for r in stress['rows'])
    assert max(stress['peak'])<4096 and stress['rss'][-1]<=stress['rss'][0]+256
    for name in ('diff','adapter'):
        ref=load('docs/'+name+'9.json')
        result=load('docs/'+name+'10.json')
        for key in ('inputs','accepted','rejected','priority','overwritten','merged','barriers','fixture'):
            assert result[key]==ref[key],(name,key)
        assert result['rc']==0 and result['apk']==stress['apk']==fault['apk']
    transit=load('docs/transit10.json')
    assert len(transit['runs'])==24 and len(transit['warmup'])==6 and len(transit['links'])==2
    for mode in ('cake','pfifo','fq_codel','flow'):
        for direction in ('up','down'):
            subset=[r for r in transit['runs'] if r['mode']==mode and r['direction']==direction]
            assert len(subset)==3 and all(r['tx_bytes']>=2097152 for r in subset)
            if mode=='flow':assert all(r['bypass_observed'] for r in subset)
    assert len(load('docs/cake10.json')['runs'])==12
    assert load('docs/security10.json')['negatives']==245
    assert load('docs/pathbench10.json')['pcap_verified']==3432

def main():
    if not __debug__:raise ValueError('enable assertions')
    local='--read' not in sys.argv
    previous=load('docs/rc1/r10.json')
    assert previous['verdict']=='candidate-only' and not previous['gates'][1]['rpc']
    for i in range(2):
        history=load(f'docs/rc1/series10-{i}.json')
        assert evaluate(history['rows'],i)==history
    gates=series(local)
    verdict='qualified-qemu' if all(all(g.values()) for g in gates) else 'candidate-only'
    if not local:
        d=load('docs/r10.json')
        assert d['hardware_tested'] is False and d['flash_allowed'] is False
        assert d['verdict']==verdict and gates==d['gates'] and d['default']=='rust'
        assert len(d['checks'])==20 and all(c['exit_code']==0 and c['status']=='PASS' for c in d['checks'].values())
        assert len(d['r3_coverage'])==29 and set(d['r3_coverage'].values())<=set(d['checks'])
        for n,h in d['manifest'].items():assert sha(n)==h,n
        common()
        print('PASS public evidence',verdict)
        return
    assert edition=='r10'
    checks,failed,coverage=direct(load('docs/control8.json'),apk,'default10','10')
    common()
    for path,h in load('docs/transit10.json')['evidence'].items():assert sha(path)==h
    assert 'active=rust pid=' in P(checks['smoke']['local_log']).read_text('utf8')
    for n in ('adapter','diff'):
        recorded(n+'10',[load('docs/'+n+'10.json')['log_sha256']],'PASS_RECOVERY','RC_DIFF=0')
    for n,marker in [('fault10','PASS_FAULT10'),('stress10','PASS_STRESS')]:
        d=load('docs/'+n+'.json')
        assert d['apk']==sha(apk)
        recorded(n,[d['log']],marker)
    report=load('docs/clean10.json')
    current,_,_=inspect()
    assert report['tree']==current['tree']
    for m,c in current['modes'].items():
        row=report['modes'][m]
        assert c['sha256']==row['sha256']
        recorded('clean10-'+m,[row['log']],f'active={m} pid=','LAB_READY')
    builds=[]
    for log in P('reports').glob('build10-*.log'):
        b=log.read_bytes()
        if sha(apk).encode()+b'  events.apk' in b and b'MANA_EXIT=0' in b:builds.append(sha(log))
    assert len(set(builds))>=2
    recorded('build10',builds,'PASS_NATIVE')
    assert sha(native)==load('docs/elf10.json')['sha256']
    ref=load('docs/r9.json')
    paths=[kernel,ram,*sorted(pkg.glob('*.apk'))]
    assert len(paths)==6
    for p in paths:
        if p not in [ram,apk]:assert sha(p)==ref['components'][p.name]['sha256']
    files=['sources.lock','docs/rust-dist.json','docs/rootfs-licenses.json','docs/r9.json','docs/r7.json','docs/control8.json','packages/mana-events-rust/Cargo.lock']
    for f in files:assert P(f).read_bytes()==subprocess.check_output(['git','show',BASE+':'+f]),f
    files+=['docs/resume10.json','docs/interrupted10.json','docs/rc1/r10.json','docs/rc1/series10-0.json','docs/rc1/series10-1.json']
    files+=['docs/'+n+'.json' for n in ('elf10','diff10','adapter10','fault10','stress10','clean10','series10-0','series10-1','pathbench10','transit10','cake10','observer-ab-r10','security10','trust-r7')]
    files+=['docs/gates-r10.md']+subprocess.check_output(['git','ls-files','--','packages','tools','tests','profiles/lab']).decode().splitlines()
    dump('r10',dict(previous_candidate='docs/rc1/r10.json',base=BASE,default='rust',fallback='ucode',hardware_tested=False,flash_allowed=False,verdict=verdict,
        environment='OpenWrt 25.12.6 x86/64, TCG 1 vCPU and 384 MiB per guest',
        gates=gates,checks=checks,r3_coverage=coverage,previous_failures=failed,builds=sorted(builds),
        limits=dict(bbox='BLOCKED',qosify='SKIPPED',hardware_offload='SKIPPED',local_signature='unsigned'),
        initial_build='Excluded before qualification, missing mana-snapshot',
        components={p.name:dict(bytes=p.stat().st_size,sha256=sha(p)) for p in paths},
        manifest={p:sha(p) for p in sorted(set(files))}))
    print('PASS direct 20, mapped 29',verdict)
if __name__=='__main__':main()

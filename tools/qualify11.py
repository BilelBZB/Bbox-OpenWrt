"""R11 evidence checks. Public mode doesn't require guest artefacts."""
from qualify8 import load,sha,verify,P,dump,direct,native
from paired10 import evaluate
from build11 import apk,edition,pkg
from image11 import inspect,ram,kernel
import json,subprocess,sys
BASE='fa90fb239d24e74254561b5c5ad2be83aa0a2647'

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
        data=load(f'docs/series11-{i}.json')
        assert evaluate(data['rows'],i)==data
        results.append(data['gates'])
        rows+=data['rows']
    hashes=[r['log_sha256'] for r in rows]
    assert len(set(hashes))==16
    for r in rows:
        assert r['host_end_ns']>r['host_start_ns'] and r['qemu_user_us']>0
        assert len(r['context'])==2

    if local:
        recorded('paired11',hashes,'CHECKED_R8','R8_RC=0','CACHE_CHECKED')
        for p in P('reports').glob('paired11-*.json'):
            if sha(p.with_suffix('.log')) in hashes:assert load(p) in rows
    return results

def common():
    from profile_lab import summary
    cross=load('docs/cross11.json')
    assert cross['contracts']==4 and ''.join(r['mode'] for r in cross['rows'])=='ABBABAAB'
    for mode in 'AB':
        times=[x for r in cross['rows'] if r['mode']==mode for x in r['rpc_us']]
        assert len(times)==120 and summary(times)==cross['stats'][mode]
    race=load('docs/race11.json')
    assert len(race['pairs'])==6 and all(a=='0' or b=='0' for _,a,b in race['pairs'])
    assert [r['log'] for r in load('docs/boot11.json')]==[r['log_sha256'] for i in range(2) for r in load(f'docs/series11-{i}.json')['rows']]
    d=load('docs/clean11.json')
    assert set(d['modes'])=={'ucode','rust'}
    fault=load('docs/fault11.json')
    assert fault['states']==[[n,v] for n,v in zip(
        'default crash-first crash-second crash-third restored explicit bad-schema ambiguous missing corrupt final'.split(),
        'rust rust ucode ucode rust ucode ucode ucode ucode ucode rust'.split())]
    stress=load('docs/stress11.json')
    assert len(stress['rows'])==192 and all(r['received']==1010 and r['critical']==len(r['latency_us'])==10 and r['pending']==0 for r in stress['rows'])
    assert len(stress['rss'])==len(stress['peak'])==12
    assert max(stress['peak'])<4096 and stress['rss'][-1]<=stress['rss'][0]+256
    for name in ('diff','adapter'):
        ref=load('docs/'+name+'9.json')
        result=load('docs/'+name+'11.json')
        for key in ('inputs','accepted','rejected','priority','overwritten','merged','barriers','fixture'):
            assert result[key]==ref[key],(name,key)
        assert result['rc']==0 and result['apk']==stress['apk']==fault['apk']
    transit=load('docs/transit11.json')
    assert len(transit['runs'])==24 and len(transit['warmup'])==6 and len(transit['links'])==2
    for mode in ('cake','pfifo','fq_codel','flow'):
        for direction in ('up','down'):
            subset=[r for r in transit['runs'] if r['mode']==mode and r['direction']==direction]
            assert len(subset)==3 and all(r['tx_bytes']>=2097152 for r in subset)
            if mode=='flow':assert all(r['bypass_observed'] for r in subset)
    assert len(load('docs/cake11.json')['runs'])==12
    assert load('docs/security11.json')['negatives']==245
    assert load('docs/pathbench11.json')['pcap_verified']==3432

def main():
    if not __debug__:raise ValueError('enable assertions')
    local='--read' not in sys.argv
    assert sha('docs/gates-r11.md')==sha('docs/gates-r10.md')
    assert load('docs/elf11.json')==load('docs/elf10.json')
    previous=load('docs/r10.json')
    assert previous['verdict']=='candidate-only' and not previous['gates'][1]['busy']
    for i in range(2):
        history=load(f'docs/series10-{i}.json')
        assert evaluate(history['rows'],i)==history
    gates=series(local)
    verdict='qualified-qemu' if all(all(g.values()) for g in gates) else 'candidate-only'
    if not local:
        d=load('docs/r11.json')
        assert d['hardware_tested'] is False and d['flash_allowed'] is False
        assert d['verdict']==verdict and gates==d['gates'] and d['default']=='rust'
        assert len(d['checks'])==20 and all(c['exit_code']==0 and c['status']=='PASS' for c in d['checks'].values())
        assert len(d['r3_coverage'])==29 and set(d['r3_coverage'].values())<=set(d['checks'])
        for n,h in d['manifest'].items():assert sha(n)==h,n
        common()
        print('PASS public evidence',verdict)
        return
    assert edition=='r11'
    checks,failed,coverage=direct(load('docs/control8.json'),apk,'default11','11')
    common()
    for path,h in load('docs/transit11.json')['evidence'].items():assert sha(path)==h
    assert 'active=rust pid=' in P(checks['smoke']['local_log']).read_text('utf8')
    for n in ('adapter','diff'):
        recorded(n+'11',[load('docs/'+n+'11.json')['log_sha256']],'PASS_RECOVERY','RC_DIFF=0')
    for n,marker in [('fault11','PASS_FAULT10'),('stress11','PASS_STRESS')]:
        d=load('docs/'+n+'.json')
        assert d['apk']==sha(apk)
        recorded(n,[d['log']],marker)
    recorded('cross11',[load('docs/cross11.json')['log']],'PASS_AB11','AB11_RC=0')
    recorded('race11',[load('docs/race11.json')['log']],'PASS_RACE11','FAULT_RC=0')
    report=load('docs/clean11.json')
    current,_,_=inspect()
    assert report['tree']==current['tree']
    for m,c in current['modes'].items():
        row=report['modes'][m]
        assert c['sha256']==row['sha256']
        recorded('clean11-'+m,[row['log']],f'active={m} pid=','LAB_READY')
    builds=[]
    for log in P('reports').glob('build11-*.log'):
        b=log.read_bytes()
        if sha(apk).encode()+b'  events.apk' in b and b'MANA_EXIT=0' in b:builds.append(sha(log))
    assert len(set(builds))>=2
    recorded('build11',builds,'PASS_NATIVE')
    network=pkg/'mana-network-0.1.0-r11.apk'
    netbuilds=[sha(p) for p in P('reports').glob('compile-r11-*.log')
               if (sha(network)+'  mana-network.apk').encode() in p.read_bytes() and b'MANA_EXIT=0' in p.read_bytes()]
    assert len(set(netbuilds))>=2
    recorded('compile-r11',netbuilds,'FIN-mana-network')
    assert sha(native)==load('docs/elf11.json')['sha256']
    ref=load('docs/r9.json')
    paths=[kernel,ram,*sorted(pkg.glob('*.apk'))]
    assert len(paths)==6
    for p in paths:
        if p not in [ram,apk] and not p.name.startswith('mana-network-'):assert sha(p)==ref['components'][p.name]['sha256']
    files=['docs/gates-r10.md','docs/elf10.json','sources.lock','docs/rust-dist.json','docs/rootfs-licenses.json','docs/r9.json','docs/r7.json','docs/control8.json','packages/mana-events-rust/Cargo.lock']
    for f in files:assert P(f).read_bytes()==subprocess.check_output(['git','show',BASE+':'+f]),f
    files+=['docs/boot11.json','docs/cross11.json','docs/race11.json','docs/baseline11.json','docs/probe11.json','docs/r10.json','docs/series10-0.json','docs/series10-1.json']
    files+=['docs/'+n+'.json' for n in ('elf11','diff11','adapter11','fault11','stress11','clean11','series11-0','series11-1','pathbench11','transit11','cake11','observer-ab-r11','security11','trust-r7')]
    files+=['docs/gates-r11.md']+subprocess.check_output(['git','ls-files','--','packages','tools','tests','profiles/lab']).decode().splitlines()
    dump('r11',dict(previous_candidate='docs/r10.json',base=BASE,default='rust',fallback='ucode',hardware_tested=False,flash_allowed=False,verdict=verdict,
        environment='OpenWrt 25.12.6 x86/64, TCG 1 vCPU and 384 MiB per guest',
        gates=gates,checks=checks,r3_coverage=coverage,previous_failures=failed,builds=sorted(builds),network_builds=sorted(netbuilds),
        limits=dict(bbox='BLOCKED',qosify='SKIPPED',hardware_offload='SKIPPED',local_signature='unsigned'),
        initial_build='R11',
        components={p.name:dict(bytes=p.stat().st_size,sha256=sha(p)) for p in paths},
        manifest={p:sha(p) for p in sorted(set(files))}))
    print('PASS direct 20, mapped 29',verdict)
if __name__=='__main__':main()

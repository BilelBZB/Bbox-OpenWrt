"""R12 evidence checks. Public mode doesn't require guest artefacts."""
from qualify8 import load,sha,verify,P,dump,direct,native
from paired10 import evaluate
from build12 import apk,edition,pkg
from image12 import inspect,ram,kernel
import json,subprocess,sys
BASE='e9a39705ddcea7e61889f80f7e1c321f9fea1a45'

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
    from campaign12 import validate,tails
    results=[]
    rows=[]
    for i in range(2):
        data=load(f'docs/series12-{i}.json')
        reference=load('docs/r12.json')['components'] if not local else None
        apks={k:v['sha256'] for k,v in reference.items() if k.endswith('.apk')} if reference else {p.name:sha(p) for p in pkg.glob('*.apk')}
        validate(data['rows'],i,apks)
        assert load(f'docs/tails12-{i}.json')==tails(data['rows'])
        assert evaluate(data['rows'],i)==data
        results.append(data['gates'])
        rows+=data['rows']
    hashes=[r['log_sha256'] for r in rows]
    assert len(set(hashes))==16
    assert len({r['host']['mask'] for r in rows})==1
    assert len({r['initramfs_sha256'] for r in rows})==2
    for m in ['rust','ucode']:
        assert len({r['initramfs_sha256'] for r in rows if r['mode']==m})==1
    for r in rows:
        assert r['host_end_ns']>r['host_start_ns'] and r['qemu_user_us']>0
        assert len(r['context'])==2

    if local:
        from proof12 import check
        check(rows)
        recorded('paired12',hashes,'CHECKED_R8','R8_RC=0','CACHE_CHECKED')
        for p in P('reports').glob('paired12-*.json'):
            if sha(p.with_suffix('.log')) in hashes:assert load(p) in rows
    return results

def common():
    from profile_lab import summary
    probes=load('docs/diag12.json')
    assert len(probes)==8 and all(len(r['idle'])==len(r['busy'])==50 for r in probes)
    for probe in (True,False):
        assert len({r['image'] for r in probes if r['instrumented']==probe})==1
    cross=load('docs/cross12.json')
    assert cross['contracts']==4 and ''.join(r['mode'] for r in cross['rows'])=='ABBABAAB'
    for mode in 'AB':
        times=[x for r in cross['rows'] if r['mode']==mode for x in r['rpc_us']]
        assert len(times)==120 and summary(times)==cross['stats'][mode]
    race=load('docs/race12.json')
    assert len(race['pairs'])==6 and all(a=='0' or b=='0' for _,a,b in race['pairs'])
    assert [r['log'] for r in load('docs/boot12.json')]==[r['log_sha256'] for i in range(2) for r in load(f'docs/series12-{i}.json')['rows']]
    d=load('docs/clean12.json')
    assert set(d['modes'])=={'ucode','rust'}
    fault=load('docs/fault12.json')
    assert fault['states']==[[n,v] for n,v in zip(
        'default crash-first crash-second crash-third restored explicit bad-schema ambiguous missing corrupt final'.split(),
        'rust rust ucode ucode rust ucode ucode ucode ucode ucode rust'.split())]
    stress=load('docs/stress12.json')
    assert len(stress['rows'])==320 and all(r['received']==1010 and r['critical']==len(r['latency_us'])==10 and r['pending']==0 for r in stress['rows'])
    assert len(stress['rss'])==len(stress['peak'])==20
    assert max(stress['peak'])<4096 and stress['rss'][-1]<=stress['rss'][0]+256
    for name in ('diff','adapter'):
        ref=load('docs/'+name+'9.json')
        result=load('docs/'+name+'12.json')
        for key in ('inputs','accepted','rejected','priority','overwritten','merged','barriers','fixture'):
            assert result[key]==ref[key],(name,key)
        assert result['rc']==0 and result['apk']==stress['apk']==fault['apk']
    transit=load('docs/transit12.json')
    assert len(transit['runs'])==24 and len(transit['warmup'])==6 and len(transit['links'])==2
    for mode in ('cake','pfifo','fq_codel','flow'):
        for direction in ('up','down'):
            subset=[r for r in transit['runs'] if r['mode']==mode and r['direction']==direction]
            assert len(subset)==3 and all(r['tx_bytes']>=2097152 for r in subset)
            if mode=='flow':assert all(r['bypass_observed'] for r in subset)
    assert len(load('docs/cake12.json')['runs'])==12
    assert load('docs/security12.json')['negatives']==245
    assert load('docs/pathbench12.json')['pcap_verified']==3432

def main():
    if not __debug__:raise ValueError('enable assertions')
    local='--read' not in sys.argv
    assert sha('docs/gates-r11.md')==sha('docs/gates-r12.md')
    assert sha('docs/gates-r12.md')==sha('docs/gates-r10.md')
    assert load('docs/elf12.json')==load('docs/elf10.json')
    previous=load('docs/r11.json')
    assert previous['verdict']=='candidate-only' and not previous['gates'][1]['rpc']
    for i in range(2):
        history=load(f'docs/series11-{i}.json')
        assert evaluate(history['rows'],i)==history
    gates=series(local)
    campaigns=[load(f'docs/series12-{i}.json') for i in range(2)]
    review=dict(no_suspend=all(abs(r['host']['suspend_s'])<=1 for a in campaigns for r in a['rows']),
                tail_below_double=all(a['stats']['rust']['BUSY']['p99']<2*a['stats']['ucode']['BUSY']['p99'] for a in campaigns))
    verdict='qualified-qemu' if all(review.values()) and all(all(g.values()) for g in gates) else 'candidate-only'
    if not local:
        d=load('docs/r12.json')
        assert d['hardware_tested'] is False and d['flash_allowed'] is False
        assert d['review']==review and d['verdict']==verdict and gates==d['gates'] and d['default']=='rust'
        assert len(d['checks'])==20 and all(c['exit_code']==0 and c['status']=='PASS' for c in d['checks'].values())
        assert len(d['r3_coverage'])==29 and set(d['r3_coverage'].values())<=set(d['checks'])
        for n,h in d['manifest'].items():assert sha(n)==h,n
        common()
        print('PASS public evidence',verdict)
        return
    assert edition=='r12'
    checks,failed,coverage=direct(load('docs/control8.json'),apk,'default12','12')
    common()
    for path,h in load('docs/transit12.json')['evidence'].items():assert sha(path)==h
    assert 'active=rust pid=' in P(checks['smoke']['local_log']).read_text('utf8')
    for n in ('adapter','diff'):
        recorded(n+'12',[load('docs/'+n+'12.json')['log_sha256']],'PASS_RECOVERY','RC_DIFF=0')
    for n,marker in [('fault12','PASS_FAULT10'),('stress12','PASS_STRESS')]:
        d=load('docs/'+n+'.json')
        assert d['apk']==sha(apk)
        recorded(n,[d['log']],marker)
    recorded('diag12',[r['log'] for r in load('docs/diag12.json')],'PASS_DIAG','DIAG_RC=0')
    recorded('cross12',[load('docs/'+n+'12.json')['log'] for n in ('cross','pilot','exec')],'PASS_AB12','AB12_RC=0')
    recorded('race12',[load('docs/race12.json')['log']],'PASS_RACE12','FAULT_RC=0')
    report=load('docs/clean12.json')
    current,_,_=inspect()
    assert report['tree']==current['tree']
    for m,c in current['modes'].items():
        row=report['modes'][m]
        assert c['sha256']==row['sha256']
        recorded('clean12-'+m,[row['log']],f'active={m} pid=','LAB_READY')
    builds=[]
    for log in P('reports').glob('build12-*.log'):
        b=log.read_bytes()
        if sha(apk).encode()+b'  events.apk' in b and b'MANA_EXIT=0' in b:builds.append(sha(log))
    assert len(set(builds))>=2
    recorded('build12',builds,'PASS_NATIVE')
    network=pkg/'mana-network-0.1.0-r12.apk'
    netbuilds=[sha(p) for p in P('reports').glob('compile-r12-*.log')
               if (sha(network)+'  mana-network.apk').encode() in p.read_bytes() and b'MANA_EXIT=0' in p.read_bytes()]
    assert len(set(netbuilds))>=2
    recorded('compile-r12',netbuilds,'FIN-mana-network')
    assert sha(native)==load('docs/elf12.json')['sha256']
    ref=load('docs/r9.json')
    paths=[kernel,ram,*sorted(pkg.glob('*.apk'))]
    assert len(paths)==6
    for p in paths:
        if p not in [ram,apk] and not p.name.startswith('mana-network-'):assert sha(p)==ref['components'][p.name]['sha256']
    files=['packages/mana-network/files/usr/libexec/rpcd/mana.network','packages/mana-network/files/usr/sbin/mana-network','packages/mana-events-rust/src/lib.rs','docs/gates-r11.md','docs/gates-r10.md','docs/elf10.json','sources.lock','docs/rust-dist.json','docs/rootfs-licenses.json','docs/r9.json','docs/r7.json','docs/control8.json','packages/mana-events-rust/Cargo.lock']
    for f in files:assert P(f).read_bytes()==subprocess.check_output(['git','show',BASE+':'+f]),f
    files+=['docs/boot12.json','docs/cross12.json','docs/race12.json','docs/diag12.json','docs/pilot12.json','docs/exec12.json','docs/tails12-0.json','docs/tails12-1.json','docs/protocol12.md','docs/host12.json','docs/r11.json','docs/series11-0.json','docs/series11-1.json']
    files+=['docs/'+n+'.json' for n in ('elf12','diff12','adapter12','fault12','stress12','clean12','series12-0','series12-1','pathbench12','transit12','cake12','observer-ab-r12','security12','trust-r7')]
    files+=['docs/gates-r12.md']+subprocess.check_output(['git','ls-files','--','packages','tools','tests','profiles/lab']).decode().splitlines()
    dump('r12',dict(previous_candidate='docs/r11.json',base=BASE,default='rust',fallback='ucode',hardware_tested=False,flash_allowed=False,verdict=verdict,
        environment='OpenWrt 25.12.6 x86/64, TCG 1 vCPU and 384 MiB per guest',
        gates=gates,review=review,checks=checks,r3_coverage=coverage,previous_failures=failed,builds=sorted(builds),network_builds=sorted(netbuilds),
        limits=dict(bbox='BLOCKED',qosify='SKIPPED',hardware_offload='SKIPPED',local_signature='unsigned'),
        initial_build='R12',
        components={p.name:dict(bytes=p.stat().st_size,sha256=sha(p)) for p in paths},
        manifest={p:sha(p) for p in sorted(set(files))}))
    print('PASS direct 20, mapped 29',verdict)
if __name__=='__main__':main()

from qualify import P,sha,load,git,evidence,edition,ram,kernel,pkg
import json,re,os

def records(name):
    return [d for p in sorted(P('reports').glob('run-'+name+'-[0-9]*.json'))
            if (d:=load(p))['release']=='r7' and d['candidate']==os.environ['MANA_CANDIDATE']]

def check():
    if not __debug__ or edition!='r7':raise RuntimeError('use R7 without -O')
    old=load('docs/r6.json')
    three=load('reports/tests.json')
    assert sha('sources.lock')==old['sources_sha256']==three['sources_sha256']
    assert sha('docs/rootfs-licenses.json')==old['sbom_base_sha256']
    builds=records('build')[-2:]
    assert len(builds)==2
    for d in builds:assert 'MANA_EXIT=0' in evidence('build',d)
    binaries=[kernel,ram,*sorted(pkg.glob('*.apk'))]
    assert len(binaries)==6
    apk={}
    for f in binaries[2:]:
        assert sha(f)==sha(P('build/repro-seven')/f.name)
        apk[f.name]=sha(f)
    cases={key:row['expected_marker'] for key,row in old['checks'].items()}
    cases['profile']='PASS r7'
    assert len(cases)==20
    cases.update(cake='PASS CAKE',transit='PASS TRANSIT',trust='PASS signature')
    checks={}
    previous=[]
    for name,marker in cases.items():
        history=records(name)
        if not history:raise ValueError('missing '+name)
        for d in history:
            if d['exit_code']:previous.append(dict(name=name,**d))
        d=history[-1]
        text=evidence(name,d)
        if marker not in text or d['start']<builds[-1]['finish']:raise ValueError(name)
        if name=='persistence':
            assert text.count('PASS ')==15 and 'PASS illegal' in text and 'PASS owner' in text
        if name=='browser':
            assert text.count('PASS UCI and netifd ROLLED_BACK')==2 and 'PASS browser end to end' in text
            assert len(re.findall(r'\.png [a-f0-9]{64}',text))==5
        if name=='smoke':assert sha(ram) in text
        if name=='cake':
            stem=re.search(r'PASS CAKE (cake-[0-9]+)',text)[1]
            classic=load('reports/'+stem+'.json')
            assert len(classic['runs'])==12
            for path,h in classic['evidence'].items():assert sha(path)==h
            P('docs/cake-r7.json').write_text(json.dumps(classic,indent=2)+'\n',newline='\n')
        if name in ('security','pathbench'):
            src=re.search(r'reports[/\\][a-z]+-\d+\.json',text)[0]
            result=load(src)
            assert result['status']=='PASS' and result['exit_code']==0
            if name=='security':
                assert result['negatives']>=245 and result['packages']==apk
            else:
                assert result['pcap_verified']==3432 and result['bridge_hook']
            P('docs/'+name+'-r7.json').write_text(json.dumps(result,indent=2)+'\n',newline='\n')
        proof={P(p).as_posix():sha(p) for p in re.findall(r'reports[/\\][a-zA-Z0-9_.-]+\.(?:pcap|log|png|json)',text)}
        checks[name]=dict(status='PASS',marker=marker,proof=proof,**d)
    matrix={}
    for row in three['checks']:
        key=next(k for k,v in checks.items() if v['command'].replace(' -u ',' ')==row['command'].replace(' -u ',' '))
        matrix[row['id']]=dict(suite=key,objective=row['objective'],status=checks[key]['status'])
    assert len(matrix)==29
    assert load('docs/profile-r7.json')['packages']=={'mana/'+n:v for n,v in apk.items()}
    assert load('docs/storm-r7.json')['observer']==apk['mana-events-0.1.0-r7.apk']
    transit=load('docs/transit-r7.json')
    for path,h in transit['evidence'].items():assert sha(path)==h
    assert len(transit['links'])==2 and len(transit['warmup'])==6
    for mode in ('cake','pfifo','fq_codel','flow'):
        for direction in ('up','down'):
            subset=[r for r in transit['runs'] if r['mode']==mode and r['direction']==direction]
            assert len(subset)==3 and all(r['tx_bytes']>=2097152 for r in subset)
            if mode=='flow':assert all(r['bypass_observed'] for r in subset)
    assert load('docs/trust-r7.json')['alpine']['negative_rejected']
    assert load('docs/trust-r7.json')['negative_rejected']
    assert not load('docs/recovery-r7.json')['promoted']
    report=dict(stage='r7',reference='8c6eeb8c0b5f298fbb8de058ee59d661825c70ac',
        hardware_tested=False,flash_allowed=False,sources_sha256=sha('sources.lock'),
        sbom_base_sha256=sha('docs/rootfs-licenses.json'),builds=builds,
        firmware_commit=git('log','-1','--format=%H','--','packages'),
        components={f.name:dict(bytes=f.stat().st_size,sha256=sha(f),license='GPL-2.0-only' if f.suffix=='.apk' else 'see docs/provenance.md') for f in binaries},
        environment='Windows x64, OpenWrt 25.12.6, QEMU TCG 384 MiB 1 vCPU per guest',
        r3_coverage=matrix,r6_suites=list(old['checks']),checks=checks,previous_failures=previous,
        limitations=['unsigned local APKs','QEMU signing certificate validity unresolved','7-Zip MSI unsigned',
                     'idle CPU and priority event latency require longer controlled trials'],
        exceptions=dict(physical='BLOCKED',qosify='SKIPPED',hardware_offload='SKIPPED',adaptive_delay='FAIL'))
    P('docs/r7.json').write_text(json.dumps(report,indent=2)+'\n',newline='\n')
    print('PASS 29 mapped scenarios, 20 baseline suites, 3 additional checks')
if __name__=='__main__':check()

"""Verify the second R6 candidate and link local proof hashes to the public report."""
import hashlib,json,re,subprocess
from pathlib import Path as P
from statistics import mean
from lab import release,edition,ram,kernel
from build import names,pkg

def sha(path):
    with P(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def load(path):return json.loads(P(path).read_bytes())
def git(*args):return subprocess.check_output(['git',*args]).decode().strip()
def rows(case):
    return [d for f in sorted(P('reports').glob('run-'+case+'-[0-9]*.json'))
            if (d:=load(f)).get('candidate')=='2' and d['release']=='r6']
def evidence(case,d):
    if d['exit_code'] or sha(d['local_log'])!=d['log_sha256']:raise ValueError(case)
    return P(d['local_log']).read_text('utf8')
def main():
    if not __debug__ or edition!='r6-final':raise ValueError('use R6 candidate 2, no -O')
    checks={}
    outputs=[kernel,ram,*sorted(pkg.glob('*.apk'))]
    assert len(outputs)==6 and len(names)==4
    for f in outputs[2:]:
        assert sha(f)==sha(P('build/repro-six-b')/f.name)
    pinned=load('sources.lock')
    assert sha('sources.lock')==load('reports/tests.json')['sources_sha256']
    for name,obj in pinned['files'].items():assert sha(P('cache')/name)==obj['sha256']
    markers=dict(observer_ab='PASS_NATIVE_TOPICS',integrity='PASS_INTEGRITY',hardware='Ran 10 tests',state='Ran 2 tests',ui='# pass 7',fetch='OK version.buildinfo',
                 recipe='MANA_EXIT=0',smoke='LAB_READY',persistence='PASS T14',
                 wire='PASS T08',segments='PASS VLAN DHCP',dhcp6='PASS both PCAPs 60',extra='PASS T19-CAKE',
                 storm='PASS_detach',security='PASS R4.3',recovery='RECOVERY_RC=0',
                 browser='Chrome closed',profile='PASS r6',pathbench='PASS R5.2',confinement='PASS T24')
    builds=rows('build')[-2:]
    assert len(builds)==2
    for d in builds:assert 'MANA_EXIT=0' in evidence('build',d)
    proof={}
    for key,marker in markers.items():
        matches=rows(key)
        if not matches:raise RuntimeError('missing '+key)
        d=matches[-1]
        text=evidence(key,d)
        if d['start']<builds[1]['finish'] or marker not in text:raise ValueError(key)
        if key=='smoke':assert sha(ram) in text
        if key=='browser':
            assert text.count('PASS UCI and netifd ROLLED_BACK')==2 and 'PASS browser end to end' in text
            assert len(re.findall(r'\.png [a-f0-9]{64}',text))==5
        if key=='persistence':assert 'PASS proposed' in text and text.count('PASS ')==13
        for path in re.findall(r'reports[/\\][a-zA-Z0-9_.-]+\.(?:pcap|log|png|json)',text):
            proof[P(path).as_posix()]=sha(path)
        if key in ['security','pathbench']:
            report=re.search(r'reports[/\\][a-z]+-\d+\.json',text)[0]
            raw=load(report)
            assert raw['exit_code']==0 and raw['status']=='PASS'
            if key=='security':
                assert raw['negatives']==110
                assert raw['packages']=={f.name:sha(f) for f in outputs[2:]}
            else:assert raw['pcap_verified']==3408
            P('docs/'+key+'-r6.json').write_text(json.dumps(raw,indent=2)+'\n',newline='\n')
        checks[key]=dict(status='PASS',expected_marker=marker,**d)
    profile=load('docs/profile-r6.json')
    assert profile['packages']=={'mana/'+f.name:sha(f) for f in outputs[2:]}
    event=load('docs/storm-r6.json')
    assert event['observer']==sha(pkg/'mana-events-0.1.0-r6.apk')
    assert sum(x['critical'] for x in event['rows'])==50
    assert len(event['rss_kib'])==2 and event['snapshot_bytes']<16384
    shadow=load('docs/recovery.json')
    assert not shadow['promoted'] and shadow['runtime_sha256']==sha('packages/mana-events/files/usr/share/mana/events.uc')
    summary={}
    for stage in ['r3','r4','r6']:
        p=load('docs/profile-'+stage+'.json')
        assert len(p['boots'])==5
        summary[stage]=dict(mean_cpu_pct=mean(i for row in p['boots'] for i in row['idle_cpu_pct']),
                            median_available_kib=p['available_kib']['median'],p95_rpc_us=p['ubus_us']['p95'],
                            median_ready_s=p['ready_s']['median'])
    prior=[]
    for case in markers:
        for record in rows(case):
            if record['exit_code']:
                prior.append(dict(suite=case,exit_code=record['exit_code'],log_sha256=record['log_sha256'],start=record['start']))
    report=dict(prior_attempts=prior,stage='R6 candidate 2',reference='9f2d6c9d57cba95e01249ae1fe4245f494c2ed41',
        firmware_commit=git('log','-1','--format=%H','--','packages'),hardware_tested=False,flash_allowed=False,
        environment='Windows x64, OpenWrt 25.12.6 x86/64, TCG 384 MiB 1 vCPU, MANA_RELEASE=r6 MANA_CANDIDATE=2',
        sources_sha256=sha('sources.lock'),sbom_base_sha256=sha('docs/rootfs-licenses.json'),
        components={f.name:dict(bytes=f.stat().st_size,sha256=sha(f),license='GPL-2.0-only' if f.suffix=='.apk' else 'see docs/provenance.md') for f in outputs},
        builds=builds,checks=checks,profiles=summary,proof_sha256=proof,
        decisions=dict(adaptive='FAIL',qosify='SKIPPED',offload='SKIPPED',bridge_hook='BLOCKED',hardware='BLOCKED',native_rewrite='SKIPPED',learning='SKIPPED'))
    P('docs/r6.json').write_text(json.dumps(report,indent=2)+'\n',newline='\n')
    print(len(checks),'suites verified',summary)
if __name__=='__main__':main()

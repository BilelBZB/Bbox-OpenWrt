"""Generate per-file lab manifests without copying any private data."""
from pathlib import Path as P
import hashlib,json
def hashfile(f):
    with f.open('rb') as fd:return hashlib.file_digest(fd,'sha256').hexdigest()
summary=json.loads(P('reports/tests.json').read_text(encoding='utf8'))
lock=json.loads(P('sources.lock').read_text())
items=list(P('artifacts/r3/lab').glob('*.gz'))+[P('artifacts/r3/lab/kernel.bin')]+list(P('artifacts/r3/packages').glob('*-r3.apk'))
if len(items)!=5:raise ValueError('expected kernel, ramdisk and three r3 packages')
if {p.name:hashfile(p) for p in items}!=summary['verified_outputs'] or hashfile(P('sources.lock'))!=summary['sources_sha256']:
    raise ValueError('This build differs from the recorded test run. Re-test and issue a new report.')
for p in items:
    obj=dict(schema=1,target='x86/64',architecture='noarch' if p.suffix=='.apk' else 'x86_64',revision='r33311-981c978eff',release=lock['release'],source_commit=summary['firmware_commit'],source_lock=hashfile(P('sources.lock')),file=p.name,size=p.stat().st_size,sha256=hashfile(p),options=['TCG','384MiB','rdinit=/init','no physical NIC','tmpfs','dedicated virtual state disk 1 MiB'],test_report=hashfile(P('reports/tests.json')),tests=[t['id'] for t in summary['checks'] if t['status']=='PASS'],hardware_tested=False,flash_allowed=False,warning='NON INSTALLABLE SUR BBOX')
    out=p.with_name(p.name+'.manifest.json')
    out.write_text(json.dumps(obj,indent=2)+'\n',newline='\n')
    assert json.loads(out.read_bytes())['sha256']==hashfile(p)
    print(p,obj['sha256'])

"""Verify the original local R3 evidence without exposing raw traces."""
from pathlib import Path
import collections
import hashlib
import json

def load(path):
    return json.loads(Path(path).read_bytes())

def verify(path, expected):
    with Path(path).open('rb') as fd:
        if hashlib.file_digest(fd,'sha256').hexdigest()!=expected:
            raise ValueError(f'checksum mismatch: {path}')

def check():
    report=load('reports/tests.json')
    if report['hardware_tested'] is not False or report['flash_allowed'] is not False:
        raise ValueError('lab only')
    checks=report['checks']
    if [x['id'] for x in checks]!=[f'T{i:02}' for i in range(1,30)]:
        raise ValueError('unexpected coverage')
    counts=collections.Counter(x['status'] for x in checks)
    if counts!=collections.Counter(report['counts']):
        raise ValueError('status totals')
    for test in checks:
        if not all(test[k] for k in ('environment','objective','command','expected','observed','limits')):
            raise ValueError(test['id'])
    for row in [*checks,*report['assembly'],report['inputs']]:
        if row.get('status','PASS')=='PASS' and row['exit_code']!=0:
            raise ValueError('nonzero exit code')
        verify(row['local_log'],row['log_sha256'])
    for path,sha in report['local_evidence_sha256'].items():
        verify(path,sha)
    cake=load('docs/cake-r3.json')
    verify('tests/cake.sh',cake['method']['script_sha256'])
    for path,sha in cake['evidence'].items():
        verify(path,sha)
    expected={(side,rate,rep) for side in ['up','down'] for rate in ['none','2','4'] for rep in [1,2]}
    rows=cake['runs']
    if len(rows)!=len(expected) or {(r['direction'],r['rate_mbit'],r['repetition']) for r in rows}!=expected:
        raise ValueError('incomplete CAKE comparison')
    verify('sources.lock',report['sources_sha256'])
    for name,entry in load('sources.lock')['files'].items():
        verify(Path('cache')/name,entry['sha256'])
    print('Local R3 evidence verified',dict(counts))

if __name__=='__main__':
    check()

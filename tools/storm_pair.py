"""Repeat storm probes after throughput tests, preserving release reports."""
import json,os,subprocess,sys,time
from pathlib import Path
from profile_lab import summary
def run():
    data=[]
    for stage,folder in [('6','r6-final'),('7','r7')]:
        inventory=json.loads(Path('docs/profile-r'+stage+'.json').read_bytes())['packages']
        import hashlib
        for key,digest in inventory.items():
            package=Path('artifacts',folder,'packages',Path(key).name)
            if hashlib.sha256(package.read_bytes()).hexdigest()!=digest:raise ValueError(package)
    for stage in '6776':
        path=Path(f'reports/paired-storm-{time.time_ns()}.json')
        subprocess.run([sys.executable,'tools/storm.py'],check=True,
                       env=dict(os.environ,MANA_RELEASE='r'+stage,MANA_CANDIDATE='2',MANA_STORM_PAIR=path.stem))
        row=json.loads(path.read_bytes())
        assert row['observer']==json.loads(Path('docs/storm-r'+stage+'.json').read_bytes())['observer']
        data.append(dict(version=stage,**row))
    result=dict(order='6776',boots=data,stats={k:summary([t for boot in data if boot['version']==k
        for row in boot['rows'] for t in row['latency_us']]) for k in '67'})
    Path('docs/paired-storm.json').write_text(json.dumps(result,indent=2)+'\n',newline='\n')
    print('PASS paired storms',result['stats'])
if __name__=='__main__':run()

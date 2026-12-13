"""R12. Restart at a named incomplete step after checking the journal."""
import os,subprocess,sys,time,json
from pathlib import Path as P
from host12 import log,topology,selected,guard
from active10 import active
STEPS=[
 ('elf8','--r12'),('build12',),('build12',),('run_case','recipe','smoke'),
 ('default12',),('fault12',),('race12',),('diff8','--cached'),('diff8','--adapter'),
 ('safety12',),('stress12',),('cross12',),('campaign12',),('boot12',),
 ('qualify12',),('qualify12','--read'),('package12','--check')]
def main():
    if not __debug__ or os.getenv('MANA_CANDIDATE')!='default12':raise ValueError('use release12.ps1')
    start=int(sys.argv[1]) if len(sys.argv)==2 else 1
    assert 1<=start<=len(STEPS)
    if start==1 and P('artifacts/r12/packages/mana-events-0.1.0-r12.apk').exists():
        raise ValueError('Read reports/night12.jsonl and resume with the incomplete step')
    for num,(name,*args) in enumerate(STEPS,1):
        if num<start:continue
        if num==14:
            events=[json.loads(line) for line in P('reports/night12.jsonl').read_text('utf8').splitlines()]
            P('docs/host12.json').write_text(json.dumps(dict(topology=topology(),cores=selected(),events=events),indent=2)+'\n',newline='\n')
        log('begin',step=num,name=name,args=args)
        code=subprocess.call([sys.executable,'-u','tools/'+name+'.py',*args])
        log('end',step=num,rc=code)
        if code:raise SystemExit(code)
if __name__=='__main__':
    with active():main()

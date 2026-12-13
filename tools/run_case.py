"""Record commands, output and exit codes locally. Run from repository root."""
import os,hashlib,json,subprocess,sys,time
from pathlib import Path
from datetime import datetime,timezone

def run(name,cmd):
    prefix=Path("reports")/f"run-{name}-{time.time_ns()}"
    prefix.parent.mkdir(exist_ok=True)
    start=datetime.now(timezone.utc).isoformat()
    print(prefix,flush=True)
    with prefix.with_suffix(".txt").open("xb") as f:
        result=subprocess.run([sys.executable if cmd[0]=='python' else cmd[0],*cmd[1:]],stdout=f,stderr=subprocess.STDOUT)
    b=prefix.with_suffix(".txt").read_bytes()
    record=dict(candidate=os.getenv('MANA_CANDIDATE','1'),release=os.getenv('MANA_RELEASE','r3'),command=' '.join(cmd),start=start,finish=datetime.now(timezone.utc).isoformat(),
                exit_code=result.returncode,local_log=prefix.with_suffix(".txt").as_posix(),log_sha256=hashlib.sha256(b).hexdigest())
    if record["candidate"] in ("rust","cached"):record["observe_requested"]=os.getenv("MANA_R8_OBSERVE")=="1"
    if record["candidate"] in ("default10","default11","default12"):record["policy"]="rust"
    prefix.with_suffix(".json").write_text(json.dumps(record,indent=2)+'\n')
    print(name,result.returncode,b[-200:],flush=True)
    return result.returncode

if __name__=="__main__":
    cases=dict(hardware='python -B -m unittest discover -s hardware -v', state='python -B -m unittest discover -s tests -p state_test.py -v',
               ui='node --test tests/ui.test.js')
    for key in ('trust','transit','observer_ab','integrity','pathbench','recovery','storm','build','recipe','extra','wire','segments','smoke','persistence','dhcp6','cake','browser','confinement','fetch'):
        cases[key]=f'python -u tools/{key}.py'
    cases['security']='python -B tools/security.py '+os.getenv('MANA_RELEASE','r3')
    cases['profile']='python -u tools/profile_lab.py '+os.getenv('MANA_RELEASE','r3')
    failures=[]
    for name in sys.argv[1:]:
        if run(name,cases[name].split()):
            failures.append(name)
            if name=='build':break
    if failures:sys.exit('Failed '+', '.join(failures))

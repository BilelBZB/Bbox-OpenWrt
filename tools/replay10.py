"""R10 fresh local campaign. Run after the verified Rust build."""
import os,subprocess,sys,time
from pathlib import Path
from active10 import active

def run(name,*args):
    print('Running',name,*args,flush=True)
    subprocess.run([sys.executable,'-u','tools/'+name+'.py',*args],check=True)

def main():
    if not __debug__ or os.getenv('MANA_CANDIDATE')!='default10':raise ValueError('use release10.ps1')
    if Path('artifacts/r10/packages/mana-events-0.1.1-r10.apk').exists():raise ValueError('resume with individual steps')
    run('elf8','--r10')
    run('build10')
    run('build10')
    run('run_case','recipe','smoke')
    run('default10')
    run('fault10')
    run('diff8','--cached')
    run('diff8','--adapter')
    run('safety10')
    run('stress10')
    print('Quiet interval before the two independent campaigns',flush=True)
    time.sleep(60)
    run('paired10')
    run('qualify10')
    run('qualify10','--read')
    run('package10','--check')
if __name__=='__main__':
    with active():main()

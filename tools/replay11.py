"""R11 fresh local campaign. Run after the verified Rust build."""
import os,subprocess,sys,time
from pathlib import Path
from active10 import active

def run(name,*args):
    print('Running',name,*args,flush=True)
    subprocess.run([sys.executable,'-u','tools/'+name+'.py',*args],check=True)

def main():
    if not __debug__ or os.getenv('MANA_CANDIDATE')!='default11':raise ValueError('use release11.ps1')
    if Path('artifacts/r11/packages/mana-events-0.1.0-r11.apk').exists():raise ValueError('resume with individual steps')
    run('elf8','--r11')
    run('build11')
    run('build11')
    run('run_case','recipe','smoke')
    run('default11')
    run('fault11')
    run('diff8','--cached')
    run('diff8','--adapter')
    run('safety11')
    run('stress11')
    print('Quiet interval before the two independent campaigns',flush=True)
    time.sleep(60)
    run('paired10')
    run('cross11')
    run('boot11')
    run('race11')
    run('qualify11')
    run('qualify11','--read')
    run('package11','--check')
if __name__=='__main__':
    with active():main()

"""One standard policy. Guest-only functional groups precede serial transit."""
import subprocess,sys,os
from concurrent.futures import ThreadPoolExecutor
from lab import edition
def run(group):
    return subprocess.call([sys.executable,'tools/run_case.py',*group.split()])
def main():
    if not __debug__ or edition!='r11':raise ValueError('use R11')
    failures=[run('fetch trust hardware state ui integrity')]
    with ThreadPoolExecutor(4) as pool:
        failures+=list(pool.map(run,['persistence','security browser','pathbench wire','segments dhcp6 extra']))
    for group in ('observer_ab','transit','cake','confinement'):
        failures.append(run(group))
    if any(failures):sys.exit('inspect failures '+str(failures))
if __name__=='__main__':
    from active10 import active
    with active():main()

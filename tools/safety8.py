"""Run safety scenarios on the opt-in R8 observer and keep R7 tests unchanged."""
import subprocess,os,sys
from concurrent.futures import ThreadPoolExecutor
from hybrid import P,candidate,optimized,variant,release
mode="cached" if sys.argv[1:]==["--cached"] else "rust"
def run(group,observe=True):
    env=dict(os.environ,MANA_CANDIDATE=mode,MANA_R8_OBSERVE=str(int(observe)))
    return subprocess.call([sys.executable,'tools/run_case.py',*group.split()],env=env)
def main():
    if not __debug__ or release!='r7' or os.getenv('MANA_CANDIDATE') in ('rust','cached'):raise ValueError('use R7 base')
    for key,b in variant(mode).items():
        if not key.endswith('.apk'):continue
        f=(optimized if mode=='cached' else candidate).parent/P(key).name
        if not f.exists():f.write_bytes(b)
        if f.read_bytes()!=b:raise ValueError(f)
    # Default image remains dormant. R8 functional probes explicitly enable it.
    if run('fetch trust hardware state ui recipe smoke integrity',False):raise RuntimeError('base')
    with ThreadPoolExecutor(4) as pool:
        groups=['persistence','security browser','pathbench wire','segments dhcp6 extra']
        status=list(pool.map(run,groups))
    for group in ('observer_ab','transit','cake','confinement'):
        status.append(run(group,group not in ('observer_ab','confinement')))
    if any(status):sys.exit('inspect failures '+str(status))
if __name__=='__main__':main()

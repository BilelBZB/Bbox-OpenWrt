"""Rebuild twice, then replay on isolated guests. Keep all failed records."""
from run_case import Path,subprocess,sys,os
from concurrent.futures import ThreadPoolExecutor
import shutil
def execute(group):
    return subprocess.call([sys.executable,'tools/run_case.py',*group.split()])
def main():
    if os.environ.get('MANA_RELEASE')!='r7' or not __debug__:raise ValueError('R7 only')
    if execute('fetch trust'):raise RuntimeError('upstream verification')
    if execute('build'):raise RuntimeError('build')
    copy=Path('build/repro-seven')
    if not copy.exists():shutil.copytree('artifacts/r7/packages',copy)
    for p in Path('artifacts/r7/packages').glob('*.apk'):
        if (copy/p.name).read_bytes()!=p.read_bytes():raise ValueError(p)
    if execute('build'):raise RuntimeError('second build')
    for p in Path('artifacts/r7/packages').glob('*.apk'):
        if (copy/p.name).read_bytes()!=p.read_bytes():raise ValueError(p)
    # No measurement of throughput or paired RPC latency during these jobs.
    groups=['persistence','hardware state ui fetch trust security recovery observer_ab',
            'recipe smoke integrity browser','pathbench wire segments dhcp6 extra']
    with ThreadPoolExecutor(4) as pool:
        status=list(pool.map(execute,groups))
    print('functional groups',status,flush=True)
    for group in ('transit','cake','profile storm','confinement'):
        status.append(execute(group))
    if any(status):sys.exit('Review failed groups '+str(status))
if __name__=='__main__':main()

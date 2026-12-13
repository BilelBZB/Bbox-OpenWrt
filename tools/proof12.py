"""Bind published measurements to the exact initramfs, APKs and serial logs."""
from image12 import entries,ram,sha,digest,P,policy,load
from confinement import verify
import re,json

def check(rows):
    logs={sha(f):f for f in P('reports').glob('paired12-*.log')}
    shipped=entries(ram)
    seen=set()
    for r in rows:
        path=logs[r['log_sha256']]
        text=path.read_text(errors='replace')
        command=text.splitlines()[0]
        verify(command)
        args=command.split()
        assert args[args.index('-kernel')+1].replace('\\','/')==ram.with_name('kernel.bin').as_posix()
        disk=args[args.index('-drive')+1]
        assert disk not in seen
        seen.add(disk)
        image=P(args[args.index('-initrd')+1])
        assert sha(image)==r['initramfs_sha256']
        tree=entries(image)
        assert tree['etc/mana-events.policy'][1]==policy(r['mode'])
        assert 'etc/mana-observe' not in tree
        for key in shipped:
            if key not in ('etc/mana-events.policy','etc/rc.local'):
                assert tree[key]==shipped[key],key
        assert all(k=='tests' or k.startswith('tests/') for k in tree.keys()-shipped.keys())
        assert {P(k).name:digest(b) for k,(mode,b) in tree.items() if k.endswith('.apk')}==r['apks']
        assert tree['etc/rc.local'][1].count(('active='+r['mode']+' ').encode())==2
        for key,tag in [('rpc_us','RPC'),('BUSY','BUSY'),('READ','READ')]:
            assert list(map(int,re.findall('^'+tag+r' (\d+)',text,re.M)))==r[key]
        for tag,group in [('STORM',[r['warmup']]+r['storms']),('MIXED',r['mixed'])]:
            assert [json.loads(l[len(tag)+1:]) for l in text.splitlines() if l.startswith(tag+' ')]==group
        assert float(re.search(r'^READY_TIME ([0-9.]+)',text,re.M)[1])==r['ready_s']
        assert len(r['host']['serial'])>=4
    assert len(seen)==16
    print('PASS 16 serial records, distinct disks and APK equivalence')
if __name__=='__main__':
    check([r for i in range(2) for r in load(f'docs/series12-{i}.json')['rows']])

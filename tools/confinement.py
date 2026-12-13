"""Check recorded QEMU invocations and the latest guest management listener."""
from pathlib import Path
import re
def verify(cmd):
    args=cmd.strip().split()
    if args.count('-nic')!=1 or args[args.index('-nic')+1]!='none':
        raise ValueError('default NIC')
    if set(args)&{'-net','-redir','-incoming','-chardev','-readconfig','-drive','-hda','-fsdev','-virtfs'}:
        raise ValueError('external backend')
    for i,a in enumerate(args):
        if a=='-netdev' and not re.fullmatch(r'dgram,id=p[01],local.type=inet,local.host=127\.0\.0\.1,local.port=\d+,remote.type=inet,remote.host=127\.0\.0\.1,remote.port=\d+',args[i+1]):
            raise ValueError('unconfined datagram backend')
        if a=='-device' and not args[i+1].startswith('virtio-net-pci,netdev=p'):
            raise ValueError('unexpected device')
        if a in ('-monitor','-serial','-display') and args[i+1]!=('-serial'==a and 'stdio' or 'none'):
            raise ValueError('unexpected control transport')

if __name__=='__main__':
    for bad in ['-nic user','-nic none -netdev tap','-nic none -netdev dgram,local.host=0.0.0.0','-nic none -monitor tcp:localhost:1234']:
        try:verify(bad)
        except ValueError:continue
        raise AssertionError('unsafe argument accepted')
    for kind in ('compile','backend','extra','smoke','wire','segments'):
        log=sorted(Path('reports').glob(kind+'-*.log'))[-1]
        data=log.read_text(errors='replace')
        verify(data.splitlines()[0])
        if kind=='backend':
            rows=[l for l in data.splitlines() if 'LISTEN' in l and 'uhttpd' in l]
            if len(rows)!=1 or '127.0.0.1:80 ' not in rows[0]:raise ValueError('management listener')
        print(kind,'verified')
    print('PASS T24 recorded guest and QEMU settings')

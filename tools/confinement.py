"""Check recorded QEMU invocations and the latest guest management listener."""
from pathlib import Path
import re
def verify(cmd):
    args=cmd.strip().split()
    if args.count('-nic')!=1 or args[args.index('-nic')+1]!='none':
        raise ValueError('default NIC')
    if set(args)&{'-net','-redir','-incoming','-chardev','-readconfig','-hda','-fsdev','-virtfs'}:
        raise ValueError('external backend')
    if args.count('-drive')>1:raise ValueError('multiple disks')
    for i,a in enumerate(args):
        if a=='-drive' and not re.fullmatch(r'if=none,file=persistent/mana-\d+\.raw,format=raw,id=state,cache=writethrough',args[i+1]):
            raise ValueError('unexpected drive')
        if a=='-device' and args[i+1]=='virtio-blk-pci,drive=state,serial=MANA-R3' and '-drive' in args:continue
        if a=='-netdev' and not re.fullmatch(r'dgram,id=p[01],local.type=inet,local.host=127\.0\.0\.1,local.port=\d+,remote.type=inet,remote.host=127\.0\.0\.1,remote.port=\d+',args[i+1]):
            raise ValueError('unconfined datagram backend')
        if a=='-device' and not args[i+1].startswith('virtio-net-pci,netdev=p'):
            raise ValueError('unexpected device')
        if a in ('-monitor','-serial','-display') and args[i+1]!=('-serial'==a and 'stdio' or 'none'):
            raise ValueError('unexpected control transport')

if __name__=='__main__':
    for bad in ['-nic none -drive file=bad','-nic user','-nic none -netdev tap','-nic none -netdev dgram,local.host=0.0.0.0','-nic none -monitor tcp:localhost:1234']:
        try:verify(bad)
        except ValueError:continue
        raise AssertionError('unsafe argument accepted')
    from lab import edition,release
    kernel='-kernel artifacts/'+edition+'/lab/kernel.bin '
    checked=0
    for log in Path('reports').glob('*.log'):
        with log.open('rb') as fd:
            first=fd.readline(8192)
        if first.startswith(b'cache/qemu/qemu-system-x86_64.exe ') and kernel.encode() in first.replace(b'\\',b'/'):
            verify(first.decode())
            checked+=1
    print('Recorded '+edition+' kernel launch checks',checked)
    kinds=['backend','extra','smoke','wire','segments','t14-confirm','dhcp6','browser']
    kinds+=['compile','cake-left','cake-right'] if edition=='r3' else ['compile-'+release,'security','profile-'+release,'storm','pathbench','recovery','ab','integrity']
    if edition in ('r8','r9','r10','r11','r12'):
        kinds=['backend','extra','smoke','wire','segments','t14-confirm','dhcp6','browser','security','pathbench','ab','integrity']
    if edition in ('r7','r8','r9','r10','r11','r12'):
        kinds.extend(['cake-left','cake-right','transit-router','transit-left','transit-right'])
    for kind in kinds:
        log=sorted(Path('reports').glob(kind+'-[0-9]*.log'))[-1]
        data=log.read_text(errors='replace')
        command=data.splitlines()[0]
        if kernel not in command.replace('\\','/'):
            raise ValueError('wrong guest version: '+kind)
        verify(command)
        if kind=='backend':
            rows=[l for l in data.splitlines() if 'LISTEN' in l and 'uhttpd' in l]
            if len(rows)!=1 or '127.0.0.1:80 ' not in rows[0]:raise ValueError('management listener')
        print(kind,'verified')
    print('PASS T24 recorded guest and QEMU settings')

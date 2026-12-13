"""Verify the shipped initramfs independently of its assembler."""
from build10 import *
from lab import ram,kernel
from qualify import load,sha
import gzip,stat
def entries(path):
    buf=gzip.decompress(path.read_bytes())
    pos=0
    files={}
    while pos<len(buf):
        assert buf[pos:pos+6]==b'070701'
        fields=[int(buf[pos+6+j:pos+14+j],16) for j in range(0,104,8)]
        mode,size,n=fields[1],fields[6],fields[11]
        pos+=110
        assert n and buf[pos+n-1]==0
        name=buf[pos:pos+n-1].decode()
        pos=(pos+n+3)&~3
        b=buf[pos:pos+size]
        pos=(pos+size+3)&~3
        if name=='TRAILER!!!':
            assert not size and pos==len(buf)
            return files
        assert name not in files and not name.startswith('/') and '..' not in name.split('/')
        assert len(b)==size
        files[name]=(mode,b)
    raise ValueError('missing trailer')

def inspect():
    assert edition=='r10'
    d=payload()
    assert d['etc/mana-events.policy']==policy('rust')
    d['etc/mana-persistent']=b'3'
    copies={}
    for m in ['rust','ucode']:
        p=P('build')/f'clean10-{m}-{time.time_ns()}.gz'
        image({**d,'etc/mana-events.policy':policy(m)},p)
        copies[m]=p
    assert sha(copies['rust'])==sha(ram)
    f=entries(ram)
    spare=entries(copies['ucode'])
    assert f.keys()==spare.keys()
    assert [k for k in f if f[k]!=spare[k]]==['etc/mana-events.policy']
    assert spare['etc/mana-events.policy'][1]==policy('ucode')
    assert all(f[k][1]==v for k,v in d.items())
    assert len([n for n in f if n.startswith('mana/') and n.endswith('.apk')])==4
    for name,(mode,body) in f.items():
        assert not name.startswith(('tests/','builder/','root/.ssh/','lib/firmware/','etc/dropbear/dropbear_'))
        assert name not in ('etc/mana-observe','etc/security-fixture','etc/bridge-test','etc/rc.d/S19dropbear','etc/rc.d/S98sysntpd')
        if not stat.S_ISREG(mode):continue
        for match in re.finditer(rb'-----BEGIN (?:OPENSSH |RSA |EC |DSA |ENCRYPTED )?PRIVATE KEY-----|github_pat_[A-Za-z0-9_]{30,}|gh[pousr]_[A-Za-z0-9]{28,}',body):
            # The pinned upstream parser contains seven standalone PEM labels.
            # Accept only those exact offsets, bytes and C string boundaries.
            assert name=='usr/lib/libmbedcrypto.so.3.6.7' and digest(body)=='87f9ae10d87fcfd05c3fe58b02879e214b6df83b06eb93c88d37e226c6af213f',name
            assert match.start() in (335774,335994,365584,365616,365688,365792,365832)
            assert match.group().startswith(b'-----BEGIN') and body[match.end():].startswith((b'\x00',b'\n\x00'))
        assert not re.search(rb'(?i)C:\\Users\\|/home/[^/\s]{2,}/\.ssh/',body),name
    assert f['etc/shadow'][0]&0o777==0o600
    assert all(row.split(b':')[1] in (b'!',b'*',b'!!',b'x') for row in f['etc/shadow'][1].splitlines() if row)
    assert not [r for r in f['etc/ppp/chap-secrets'][1].splitlines() if r.strip() and not r.lstrip().startswith(b'#')]
    assert b"127.0.0.1:80" in f['etc/config/uhttpd'][1]
    assert b'mana-observe' not in f['etc/rc.d/S11mana-install'][1]
    assert b'mana-engine-status' in f['etc/rc.local'][1]
    assert sha(kernel)==load('sources.lock')['files']['kernel.bin']['sha256']
    inventory={k:dict(mode=oct(mode),size=len(b),sha256=digest(b)) for k,(mode,b) in f.items()}
    manifest=P('reports')/('cpio10-'+str(time.time_ns())+'.json')
    manifest.write_text(json.dumps(inventory,sort_keys=True))
    result=dict(files=len(f),tree=sha(manifest),modes={k:dict(bytes=v.stat().st_size,sha256=sha(v)) for k,v in copies.items()})
    print(result)
    return result,manifest,copies
if __name__=='__main__':inspect()

from recipe import *
from state_disk import new_disk, attach, sector
import concurrent.futures, json
from pathlib import Path
BOOT=Path('build/t14.cpio.gz')
def launch(f,case):
    v=VM('t14-'+case,attach(f) if f else [],BOOT,case=case)
    try:
        log=v.wait(b'END_T14',240)
        if 'T14_RC=0' not in log:raise RuntimeError(log[-1000:])
        boot=re.search(r'BOOT=([0-9a-f-]{36})',log)[1]
        print('PASS',case,v.log.name,boot,flush=True)
        return boot
    finally:v.close()
def slots(data):
    records=[]
    for i in [4096,8192]:
        body,sha=data[i:i+512].split(b'\n')[0].rsplit(b' ',1)
        if digest(body+b'\n').encode()!=sha:raise ValueError('checksum')
        records.append((int(body.split()[1]),i,body.decode().split()))
    return sorted(records)
def run():
    image({**payload(),'etc/mana-persistent':b'3','etc/rc.local':P('tests/t14.sh').read_bytes()},BOOT)
    f=new_disk()
    print('state',f,flush=True)
    ids=[launch(f,'confirm')]
    original=f.read_bytes()
    assert slots(original)[1][2][2]=='CONFIRMED'
    for case in ('one','two'):
        ids.append(launch(f,case))
        assert f.read_bytes()==original
    assert len(set(ids))==3
    launch(f,'pending')
    temp=f.read_bytes()
    assert slots(temp)[1][2][2]=='PENDING' and b'router' not in temp
    launch(f,'rollback')
    assert slots(f.read_bytes())[1][2][2]=='ROLLED_BACK'
    # Test isolated copies, never alter the reference disk.
    # Replay the precise boundary after PROPOSED and before PENDING.
    proposed=bytearray(original)
    _,offset,fields=slots(temp)[0]
    assert fields[2]=='PROPOSED'
    proposed[offset:offset+512]=temp[offset:offset+512]
    assert slots(proposed)[1][2][2]=='PROPOSED'
    corrupt=bytearray(temp)
    corrupt[slots(temp)[1][1]+50]^=1
    interrupted=bytearray(temp)
    pos=slots(temp)[0][1]
    interrupted[pos:pos+28]=b'MANA3 8 CONFIRMED incomplete'
    duplicate=bytearray(original)
    broken=bytearray(original)
    foreign=bytearray(original)
    for _,pos,fields in slots(original):
        foreign[pos:pos+512]=sector('MANA4 '+' '.join(fields[1:]))
        duplicate[pos:pos+512]=sector('MANA3 999 PENDING '+' '.join(fields[3:]))
        broken[pos:pos+512]=sector(('MANA3 2 PENDING ' if pos==4096 else 'MANA3 999 PENDING ')+' '.join(fields[3:]))
    # Recompute valid checksums over invalid transitions and wrong owner.
    illegal=bytearray(temp)
    mismatch=bytearray(temp)
    _,offset,fields=slots(temp)[1]
    fields[2]='CONFIRMED'
    illegal[offset:offset+512]=sector(' '.join(fields))
    fields[2]='PENDING'
    fields[3]='00000000-0000-0000-0000-000000000000'
    mismatch[offset:offset+512]=sector(' '.join(fields))
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        jobs=[pool.submit(launch,new_disk(data) if data else None,k) for k,data in
              [('proposed',proposed),('corrupt',corrupt),('cut',interrupted),('schema',foreign),('absent',None),('inconsistent',broken),('duplicate',duplicate),('illegal',illegal),('owner',mismatch)]]
        for j in jobs:j.result()
    print('PASS T14')
if __name__=='__main__':run()

"""Allocate only new local regular files. No device or path parameter on CLI."""
import hashlib, os, re, time
from pathlib import Path
ROOT=Path('persistent')
SIZE=1<<20
def sector(body):
    return (body+' '+hashlib.sha256((body+'\n').encode()).hexdigest()+'\n').encode().ljust(512,b'\0')
def blank():
    disk=bytearray(SIZE)
    disk[:12]=b'MANA-R3-DISK'
    for i in (1,2):
        pos=(8+8*(i%2))*512
        disk[pos:pos+512]=sector(f'MANA3 {i} CONFIRMED 00000000-0000-0000-0000-000000000000 0 lab 198.18.0.2 off lab 198.18.0.2 off')
    return disk
def new_disk(data=None):
    ROOT.mkdir(exist_ok=True)
    if ROOT.resolve()!=Path.cwd()/ROOT:raise ValueError('state directory')
    f=ROOT/f'mana-{time.time_ns()}.raw'
    with f.open('xb') as fd:
        fd.write(blank() if data is None else data)
        fd.flush();os.fsync(fd.fileno())
    return f
def attach(f):
    if (f.parent!=ROOT or not re.fullmatch(r'mana-\d+\.raw',f.name) or
        f.resolve()!=Path.cwd()/f or not f.is_file() or f.stat().st_nlink!=1 or f.stat().st_size!=SIZE):
        raise ValueError('not an isolated state file')
    with f.open('rb') as fd:
        if fd.read(12)!=b'MANA-R3-DISK':raise ValueError('state header')
    return ['-drive',f'if=none,file={f.as_posix()},format=raw,id=state,cache=writethrough',
            '-device','virtio-blk-pci,drive=state,serial=MANA-R3']

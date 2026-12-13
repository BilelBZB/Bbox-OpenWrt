"""Inspect the actual stripped ELF and check its imported ABI against the guest."""
import struct,tarfile,json,hashlib
from pathlib import Path as P

def inspect(data):
    if data[:6]!=b'\x7fELF\x02\x01':raise ValueError('ELF64 little endian required')
    etype,arch=struct.unpack_from('<HH',data,16)
    if (etype,arch)!=(3,62):raise ValueError('wrong ELF')
    ph,sh=struct.unpack_from('<QQ',data,32)
    plen,pnum,slen,snum=struct.unpack_from('<HHHH',data,54)
    heads=[struct.unpack_from('<IIQQQQQQ',data,ph+i*plen) for i in range(pnum)]
    sections=[struct.unpack_from('<IIQQQQIIQQ',data,sh+i*slen) for i in range(snum)]
    if not sections:
        # OpenWrt sstrip removes section headers. Recover dynsym via DT_HASH
        # and the program headers, which must remain for the runtime loader.
        dyn=next(h for h in heads if h[0]==2)
        tags=dict(struct.unpack_from('<QQ',data,i) for i in range(dyn[2],dyn[2]+dyn[5],16))
        def offset_of(addr):
            seg=next(h for h in heads if h[0]==1 and h[3]<=addr<h[3]+h[5])
            return seg[2]+addr-seg[3]
        count=struct.unpack_from('<I',data,offset_of(tags[4])+4)[0]
        sections=[(0,3,0,0,offset_of(tags[5]),tags[10],0,0,0,1),
                  (0,11,0,0,offset_of(tags[6]),count*tags[11],0,0,0,tags[11])]
    def string(idx,pos):
        start=sections[idx][4]+pos
        return data[start:data.index(b'\x00',start)].decode()
    imports,exports,needed=[],[],[]
    bind=False
    for _,kind,_,_,offset,size,link,_,_,step in sections:
        if kind==11:
            for i in range(offset,offset+size,step):
                name,info,vis,idx=struct.unpack_from('<IBBH',data,i)
                if name and info>>4 in (1,2) and vis==0:
                    (exports if idx else imports).append(string(link,name))
        if kind==6:
            for i in range(offset,offset+size,step):
                tag,value=struct.unpack_from('<QQ',data,i)
                if tag==1:needed.append(string(link,value))
                if tag==30 and value&8:bind=True
    return dict(imports=sorted(imports),exports=sorted(exports),needed=needed,bind_now=bind,
                relro=any(h[0]==0x6474e552 for h in heads),
                non_executable_stack=any(h[0]==0x6474e551 and not h[1]&1 for h in heads),
                wx=any(h[0]==1 and h[1]&3==3 for h in heads))
def run():
    lib=P('build/native/x86_64-unknown-linux-gnu/release/libmana_rust.so')
    b=lib.read_bytes()
    if b!=P(str(lib).replace('native','native-repro')).read_bytes():raise ValueError('build mismatch')
    info=inspect(b)
    print(info)
    assert info['bind_now'] and info['relro'] and info['non_executable_stack'] and not info['wx']
    assert info['exports']==['uc_module_entry'] and not info['needed']
    with tarfile.open('cache/root.tar.gz') as root:
        item=next(f for f in root if f.isfile() and 'libucode.so' in f.name)
        abi=root.extractfile(item).read()
    allowed=set(inspect(abi)['exports'])|{'memcpy','memmove','memset','memcmp','bcmp','abort','strlen'}
    assert set(info['imports'])<=allowed
    info.update(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),
                libucode_sha256=hashlib.sha256(abi).hexdigest(),reproduced=True)
    P('docs/elf12.json' if '--r12' in __import__('sys').argv else 'docs/elf11.json' if '--r11' in __import__('sys').argv else 'docs/elf10.json' if '--r10' in __import__('sys').argv else 'docs/elf8.json').write_text(json.dumps(info,indent=2)+'\n',newline='\n')
if __name__=='__main__':run()

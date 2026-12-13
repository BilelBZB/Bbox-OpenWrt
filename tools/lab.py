"""Assemble a newc ramdisk and boot it without host networking."""
from pathlib import Path as P
import tarfile, gzip, stat, subprocess, threading, time, sys, re, hashlib, queue
import os
release=os.environ.get('MANA_RELEASE','r3')
if release not in ('r3','r6','r7'):raise ValueError('unsupported lab release')
edition='r6-final' if release=='r6' and os.getenv('MANA_CANDIDATE')=='2' else release
if release=='r7' and os.getenv('MANA_CANDIDATE')=='rust':edition='r8'
if release=='r7' and os.getenv('MANA_CANDIDATE')=='cached':edition='r9'
if release=='r7' and os.getenv('MANA_CANDIDATE')=='default10':edition='r10'
if release=='r7' and os.getenv('MANA_CANDIDATE')=='default11':edition='r11'
if release=='r7' and os.getenv('MANA_CANDIDATE')=='default12':edition='r12'
out=P("artifacts",edition,"lab")
out.mkdir(parents=True,exist_ok=True)
ram=out/"NON-INSTALLABLE-SUR-BBOX.cpio.gz"
kernel=out/"kernel.bin"
def digest(data):
    return hashlib.sha256(data).hexdigest()

def image(extra, target=ram):
    target.parent.mkdir(exist_ok=True,parents=True)
    files={}
    def add(name,mode,data=b''):
        if '/' in name:
            parent=name.rsplit('/',1)[0]
            if parent not in files: add(parent,stat.S_IFDIR|0o755)
        files[name]=(mode,data)
    def link(name,dest): add(name,stat.S_IFLNK|0o777,dest.encode())
    for name,h in [('kernel.bin','8f70595f3a6eec3112e007450a1a600153904deffa52ab368712342583cb387c'),('root.tar.gz','55e52bb34de582a1ebe56bd50f94ff54ac7c77f5bca9cae807656d1930456da4')]:
        data=P('cache',name).read_bytes()
        if digest(data)!=h: raise ValueError(name)
        if name=='kernel.bin': kernel.write_bytes(data) if not kernel.exists() or digest(kernel.read_bytes())!=h else None
    with tarfile.open('cache/root.tar.gz') as t:
        for x in t:
            n=x.name.removeprefix('./').rstrip('/')
            if not n or n=='.' or n in ('etc/rc.d/S19dropbear','etc/rc.d/S98sysntpd'): continue
            if x.isdir(): add(n,stat.S_IFDIR|x.mode)
            elif x.issym(): link(n,x.linkname)
            elif x.isfile() or x.islnk(): add(n,stat.S_IFREG|x.mode,t.extractfile(x).read())
    add('init',stat.S_IFREG|0o755,P('tools/init').read_bytes())
    def file(n,b,exe=False): add(n,stat.S_IFREG|(0o755 if exe else 0o644),b)
    file('etc/mana-lab',b'x86-64\n')
    file('etc/config/uhttpd',b"config uhttpd main\n list listen_http '127.0.0.1:80'\n option home '/www'\n option cgi_prefix '/cgi-bin'\n option ubus_prefix '/ubus'\n list lua_prefix '/cgi-bin/luci=/usr/lib/lua/luci/sgi/uhttpd.lua'\n")
    for p in sorted(P('profiles/lab').rglob('*')):
        if p.is_file(): file(p.relative_to('profiles/lab').as_posix(),p.read_bytes())
    file('etc/shadow',files['etc/shadow'][1].replace(b'root::',b'root:!:'))
    add('etc/shadow',stat.S_IFREG|0o600,files['etc/shadow'][1])
    for n,b in extra.items(): file(n,b,b.startswith(b'#!') or n=='builder/apk')
    buf=bytearray()
    for i,(name,(mode,b)) in enumerate([*files.items(),('TRAILER!!!',(0,b''))],1):
        nb=name.encode()+b'\0'
        buf.extend(b'070701'+b''.join(b'%08x'%v for v in (i,mode,0,0,1,1,len(b),0,0,0,0,len(nb),0))+nb)
        buf.extend(bytes(-len(buf)%4));buf.extend(b);buf.extend(bytes(-len(buf)%4))
    target.write_bytes(gzip.compress(buf,compresslevel=3,mtime=0))

class VM:
    def __init__(self,label='boot',net=None, target=ram,case='',monitor=None):
        if case and not re.fullmatch('[a-z]+',case): raise ValueError(case)
        P('reports').mkdir(exist_ok=True)
        self.log=open('reports/'+label+'-'+str(time.time_ns())+'.log','wb')
        args=['cache/qemu/qemu-system-x86_64.exe','-L','cache/qemu/share','-accel','tcg','-m','384','-display','none','-monitor','none','-serial','stdio','-no-reboot','-nic','none','-kernel',str(kernel),'-initrd',str(target),'-append','console=ttyS0 rdinit=/init panic=1'+(' mana_case='+case if case else '')]+(net or [])
        self.log.write((' '.join(args)+'\n').encode())
        self.q=queue.Queue()
        self.log.flush()
        self.p=subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        if monitor:
            try:monitor.attach(self.p)
            except Exception:
                self.close()
                raise
        def collect():
            while b:=self.p.stdout.read1(8192):
                if monitor:monitor.observe(b)
                self.log.write(b);self.log.flush();self.q.put(b)
            self.q.put(None)
        threading.Thread(target=collect,daemon=True).start()
    def wait(self,s,timeout=60):
        end=time.monotonic()+timeout
        b=b''
        while s not in b:
            try: part=self.q.get(timeout=max(0,end-time.monotonic()))
            except queue.Empty: part=None
            if not part: raise RuntimeError(b[-900:])
            b+=part
            if b"LAB_FAILED" in b and s==b"LAB_READY":raise RuntimeError(b[-1300:])
        return b.decode(errors='replace').replace('\r','')
    def close(self):
        if self.p.poll() is None: self.p.terminate()
        self.p.wait()

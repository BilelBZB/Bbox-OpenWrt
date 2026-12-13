"""Synthetic Ethernet frames over two strictly local QEMU datagram channels."""
from recipe import *
from struct import pack,unpack
import socket,select
ip=socket.inet_aton
broadcast=b'\xff'*6
clients=[bytes.fromhex('0200000000a1'),bytes.fromhex('0200000000a2')]
server=ip('198.18.0.1')
authority=ip('198.18.0.2')
zero=bytes(4)
allip=b'\xff'*4

def udp(mac,source,dest,sport,dport,data,to=broadcast):
    u=pack('!HHHH',sport,dport,len(data)+8,0)+data
    h=pack('!BBHHHBBH4s4s',69,0,20+len(u),12,0,64,17,0,source,dest)
    n=sum(unpack('!10H',h))
    while n>65535: n=(n>>16)+(n&65535)
    return to+mac+b'\x08\x00'+h[:10]+pack('!H',65535-n)+h[12:]+u

def dhcp(mac,kind,lease=zero,renew=False,src=authority,to=broadcast):
    reply=kind in (2,5,6)
    ci=lease if renew else zero
    yi=lease if reply else zero
    options=bytes([53,1,kind])
    if reply: options+=b'\x36\x04'+src+b'\x33\x04'+pack('!I',600)
    elif kind==3 and not renew: options+=b'\x32\x04'+lease+b'\x36\x04'+server
    data=pack('!BBBBIHH4s4s4s4s16s192xI',1+reply,1,6,0,0x3100+mac[-1]+(256 if renew else 0),0,0 if renew and to!=broadcast else 0x8000,ci,yi,zero,zero,mac,0x63825363)+options+b'\xff'
    return udp(b'\x02\x00\x00\x00\x00\x33' if reply else mac,src if reply else ci,allip if to==broadcast else server,67 if reply else 68,68 if reply else 67,data.ljust(300,b'\0'),to)

def tagged(frame,vid):
    return frame[:12]+pack('!HH',0x8100,vid)+frame[12:]

def typ(f):
    if len(f)>284 and f[34:38]==pack('!HH',67,68) and f[282:284]==b'5\x01': return f[284]

def port():
    s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
    s.bind(('127.0.0.1',0))
    return s
class Wire:
    def __init__(self):
        self.args=[]
        self.s=[]
        for i in range(2):
            s=port(); peer=port()
            a=s.getsockname()[1]; b=peer.getsockname()[1]
            peer.close()
            s.connect(('127.0.0.1',b))
            self.s.append(s)
            self.args+=['-netdev',f'dgram,id=p{i},local.type=inet,local.host=127.0.0.1,local.port={b},remote.type=inet,remote.host=127.0.0.1,remote.port={a}','-device',f'virtio-net-pci,netdev=p{i},mac=52:54:00:18:00:0{i+1}','-object',f'filter-dump,id=d{i},netdev=p{i},file=reports/port{i}-{time.time_ns()}.pcap']
    def frames(self,seconds):
        end=time.monotonic()+seconds
        while time.monotonic()<end:
            for s in select.select(self.s,[],[],max(0,end-time.monotonic()))[0]:
                yield self.s.index(s),s.recv(65535)
    def exchange(self,frame,kind):
        self.s[0].send(frame)
        for i,f in self.frames(6):
            if i==0 and f[12:14]==b'\x08\x06' and f[38:42]==frame[26:30]:
                mac=frame[6:12]
                self.s[0].send(f[6:12]+mac+f[12:20]+b'\0\x02'+mac+f[38:42]+f[22:32]+bytes(18))
            if i==0 and typ(f)==kind and f[46:50]==frame[46:50]: return f
        raise RuntimeError('missing DHCP '+str(kind))
    def dns(self,mac,lease,router):
        # The synthetic resolver answers only the expected test question.
        client=self.s[0]
        resolver=bytes.fromhex('0200000000f0')
        name=b'\x04mana\x07example\x03org\0\0\x10\0\1'
        q=pack('!6H',1234,256,1,0,0,0)+name
        client.send(udp(mac,lease,server,5050,53,q,router))
        forwarded=False
        for i,f in self.frames(6):
            if i: continue
            if f[12:14]==b'\x08\x06' and f[38:42]==authority:
                client.send(f[6:12]+resolver+f[12:20]+b'\0\x02'+resolver+authority+f[22:32]+bytes(18))
            if f[30:34]==authority and f[36:38]==b'\0\x35' and name in f[54:].lower():
                forwarded=True
                data=f[42:44]+pack('!5H',0x8180,1,1,0,0)+f[54:54+len(name)]+bytes.fromhex('c00c001000010000003c0004')+b'\x03lab'
                client.send(udp(resolver,authority,server,53,unpack('!H',f[34:36])[0],data,router))
            if f[30:34]==lease and f[36:38]==pack('!H',5050) and f[42:44]==q[:2] and b'\x03lab' in f[54:] and forwarded:
                print('PASS T09 upstream DNS via synthetic resolver',flush=True)
                return
        raise RuntimeError('DNS forwarding or answer missing')

    def run(self):
        extra=payload()
        extra['etc/rc.local']=P('tests/wire.sh').read_text().encode()
        target=P('build/wire-r3.cpio.gz')
        image(extra,target)
        v=VM('wire',self.args,target)
        try:
            print(v.wait(b'ROUTER_READY',250)[-600:],flush=True)
            a,b=self.s
            for mac in clients:
                offer=self.exchange(dhcp(mac,1),2)
                lease=offer[58:62]
                assert lease[:3]==server[:3] and offer[26:30]==server
                ack=self.exchange(dhcp(mac,3,lease),5)
                assert ack[58:62]==lease
                arp=broadcast+mac+bytes.fromhex('08060001080006040001')+mac+lease+bytes(6)+server+bytes(18)
                a.send(arp)
                list(self.frames(.3))
                self.exchange(dhcp(mac,3,lease,True,to=ack[6:12]),5)
                rebound=self.exchange(dhcp(mac,3,lease,True),5)
                assert rebound[58:62]==lease and rebound[26:30]==server
                print('lease renewed and rebound',socket.inet_ntoa(lease),flush=True)
            print('PASS T07 local DORA and renewal',flush=True)
            self.dns(mac,lease,ack[6:12])
            print(v.wait(b'BRIDGE_READY',90)[-450:],flush=True)
            list(self.frames(.2))
            tests=[dhcp(mac,1),dhcp(mac,3,lease),dhcp(mac,3,lease,True),dhcp(mac,3,lease,True,to=ack[6:12]),dhcp(clients[0],1)]
            for f in tests:a.send(f)
            seen=list(self.frames(3))
            assert not any(f[34:38]==pack('!HH',67,68) for i,f in seen)
            assert not any(f[12:14]==b'\x86\xdd' and ((f[20]==58 and f[54]==134) or (f[20]==17 and f[54:56]==pack('!H',547))) for i,f in seen)
            assert all(any(i==1 and f==q for i,f in seen) for q in (tests[0],tests[-1]))
            print('PASS T06 OFF, T15 two MACs forwarded',flush=True)
            # Label every probe by transaction id to distinguish both ingress paths in PCAP.
            index=0
            def probe(i,f,allow):
                nonlocal index
                index+=1
                frame=wrap(f[:46]+pack('!I',0x72000000+index)+f[50:])
                (allowed if allow else denied).append((1-i,frame))
                self.s[i].send(frame)
            allowed=[]
            denied=[]
            for vid in (0,20,30):
                wrap=lambda f:tagged(f,vid) if vid else f
                for kind in (2,5,6):
                    good=dhcp(mac,kind,lease if kind!=6 else zero)
                    bad=dhcp(mac,kind,lease if kind!=6 else zero,src=ip('198.18.0.99'))
                    probe(1,good,True)
                    probe(1,bad,False)
                    probe(0,bad,False)
                    probe(0,good,False)
                for i in (0,1):
                    for req in tests[:3]:
                        probe(i,req,True)
            result=list(self.frames(3))
            missing=[j for j,q in enumerate(allowed) if q not in result]
            leak=[j for j,q in enumerate(denied) if q in result]
            stats=v.wait(b'WIRE_END',100)
            print(stats[-1600:])
            print('missing',missing,'leaked',leak)
            assert not missing and not leak
            for chain,expected in zip(stats.split('chain ')[1:],(18,9),strict=True):
                assert sum(map(int,re.findall(r'packets (\d+) bytes \d+ drop',chain)))==expected
            assert 'packets 9 bytes' in stats

        finally:
            v.close()
            for s in self.s:s.close()
        captures=[capture(P(a.split('file=')[1])) for a in self.args if 'file=reports/' in a]
        for group,passed in [(allowed,1),(denied,0)]:
            for i,f in group:
                assert captures[1-i].count(f)==1 and captures[i].count(f)==passed
        print('PASS T08 27 authorized frames, 27 blocked, native and VLAN 20/30, PCAP verified')

def capture(path):
    data=path.read_bytes()
    print(path,digest(data))
    assert data[:4]==bytes.fromhex('d4c3b2a1')
    pos=24
    frames=[]
    while pos<len(data):
        size=unpack('<I',data[pos+8:pos+12])[0]
        pos+=16
        frames.append(data[pos:pos+size])
        pos+=size
    assert pos==len(data)
    return frames

if __name__=='__main__': Wire().run()

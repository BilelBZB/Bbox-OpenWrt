from wire import *
def v6(addr):return socket.inet_pton(socket.AF_INET6,addr)
def vlan(f,vid):return f[:12]+pack('!HH',0x8100,vid)+f[12:]
def ip6(mac,to,src,dst,proto,data):
    pseudo=src+dst+pack('!II',len(data),proto)+data
    n=sum(unpack('!%dH'%(len(pseudo)//2),pseudo))
    while n>65535:n=(n>>16)+(n&65535)
    k=2 if proto==58 else 6
    data=data[:k]+pack('!H',65535-n)+data[k+2:]
    return to+mac+b'\x86\xdd'+pack('!IHBB',6<<28,len(data),proto,255)+src+dst+data
def test():
    w=Wire()
    extra=payload()
    for name in ('isolation.nft','network'):
        extra['tests/'+name]=P('profiles/segments',name).read_text().encode()
    extra['etc/rc.local']=P('tests/segments.sh').read_text().encode()
    f=P('build/segments-r3.cpio.gz')
    image(extra,f)
    v=VM('segments',w.args,f)
    try:
        print(v.wait(b'VLAN_READY',300)[-1000:],flush=True)
        list(w.frames(.2))
        probes=[]
        for i,vid in enumerate([20,30]):
            m=clients[i]
            r=bytes.fromhex('52540018000'+str(i+1))
            peer=50-vid
            src=v6(f'fd42:{vid}::2')
            w.s[i].send(vlan(udp(m,ip(f'198.18.{vid}.2'),ip(f'198.18.{peer}.2'),4000,4001,b'mana-test-v4',r),vid))
            w.s[i].send(vlan(ip6(m,r,src,v6(f'fd42:{peer}::2'),17,pack('!HHHH',4000,4001,20,0)+b'mana-test-v6'),vid))
            # Negative tests have a positive control on each link (NDP).
            solicit=bytes.fromhex('010001020001000a00030001')+m
            for probe in (dhcp(m,1),dhcp(m,5,ip(f'198.18.{vid}.3')),
                          ip6(m,bytes.fromhex('333300010002'),v6(f'fe80::{vid}'),v6('ff02::1:2'),
                              17,pack('!HHHH',546,547,len(solicit)+8,0)+solicit)):
                probes.append((i,probe[18:]))
                w.s[i].send(vlan(probe,vid))
            ns=bytes.fromhex('8700000000000000')+v6(f'fd42:{vid}::1')+b'\x01\x01'+m
            w.s[i].send(vlan(ip6(m,bytes.fromhex('3333ff000001'),src,v6('ff02::1:ff00:1'),58,ns),vid))
            w.s[i].send(vlan(ip6(m,bytes.fromhex('333300000002'),v6('::'),v6('ff02::2'),58,bytes.fromhex('8500000000000000')),vid))
        frames=list(w.frames(4))
        assert not any(b'mana-test-' in f for _,f in frames)
        assert not any(i!=j and body in f for i,body in probes for j,f in frames)
        assert not any(len(f)>61 and f[12:14]==b'\x81\x00' and
                       (f[38:42]==pack('!HH',67,68) or f[58:62]==pack('!HH',547,546)) for _,f in frames)
        stats=v.wait(b'VLAN_DONE',50)
        print(stats)
        for family in ['ipv4','ipv6']:
            assert re.search(family+r' counter packets 2 bytes \d+ drop',stats)
        print('PASS T12 VLAN 20 and 30 both directions')
        types=[(i,f[58]) for i,f in frames if len(f)>58 and f[12:16]==pack('!HH',0x8100,20+10*i) and f[16:18]==b'\x86\xdd' and f[24]==58]
        print('ICMPv6',types)
        assert all((i,136) in types and (i,134) not in types for i in (0,1))
        print('PASS T11 NDP and no RA after RS')
    finally:
        v.close()
        for s in w.s:s.close()
    caps=[capture(P(a.split('file=')[1])) for a in w.args if 'file=reports/' in a]
    for i,body in probes:
        assert any(body in f for f in caps[i]) and not any(body in f for f in caps[1-i])
    print('PASS VLAN DHCP probes verified in both captures')
if __name__=='__main__':test()

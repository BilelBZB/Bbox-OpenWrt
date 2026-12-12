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
    f=P('build/segments.cpio.gz')
    image(extra,f)
    v=VM('segments',w.args,f)
    try:
        print(v.wait(b'VLAN_READY',150)[-1000:],flush=True)
        list(w.frames(.2))
        for i,vid in enumerate([20,30]):
            m=clients[i]
            r=bytes.fromhex('52540018000'+str(i+1))
            peer=50-vid
            src=v6(f'fd42:{vid}::2')
            w.s[i].send(vlan(udp(m,ip(f'198.18.{vid}.2'),ip(f'198.18.{peer}.2'),4000,4001,b'mana-test-v4',r),vid))
            w.s[i].send(vlan(ip6(m,r,src,v6(f'fd42:{peer}::2'),17,pack('!HHHH',4000,4001,20,0)+b'mana-test-v6'),vid))
            ns=bytes.fromhex('8700000000000000')+v6(f'fd42:{vid}::1')+b'\x01\x01'+m
            w.s[i].send(vlan(ip6(m,bytes.fromhex('3333ff000001'),src,v6('ff02::1:ff00:1'),58,ns),vid))
            w.s[i].send(vlan(ip6(m,bytes.fromhex('333300000002'),v6('::'),v6('ff02::2'),58,bytes.fromhex('8500000000000000')),vid))
        frames=list(w.frames(4))
        assert not any(b'mana-test-' in f for _,f in frames)
        stats=v.wait(b'VLAN_DONE',50)
        print(stats)
        for family in ['ipv4','ipv6']:
            assert re.search(family+r' counter packets 2 bytes \d+ drop',stats)
        print('PASS T12 VLAN 20 and 30 both directions')
        types=[(i,f[58]) for i,f in frames if len(f)>58 and f[16:18]==b'\x86\xdd' and f[24]==58]
        print('ICMPv6',types)
        assert all((i,136) in types and (i,134) not in types for i in (0,1))
        print('PASS T11 NDP and no RA after RS')
    finally:
        v.close()
        for s in w.s:s.close()
if __name__=='__main__':test()

"""R7 isolated two-link router. Four concurrent HTTP transfers, no host uplink."""
from queues import (port,command,cpu,counters,distribution,qdisc,rtt,image,VM,
                    feeds,payload,verify,Path,digest,time,re,json,datetime,timezone)
from wire import capture
from collections import Counter
import socket,sys
from lab import release,edition

def delta(before,after):
    ticks=[y-x for x,y in zip(cpu(before),cpu(after))]
    return dict(cpu_pct=round(100*(1-sum(ticks[3:5])/sum(ticks)),3),
                rss_services_kib=sum(map(int,re.findall(r'VmRSS:\s*(\d+)',after))),
                available_kib=int(re.search(r'MemAvailable:\s*(\d+)',after)[1]),
                retrans=counters(after)['RetransSegs']-counters(before)['RetransSegs'])

def hits(log):
    return list(map(int,re.findall(r'tcp sport 8080 counter packets (\d+)',log)))

def measure(router,sender,receiver,mode,direction,rep):
    start=datetime.now(timezone.utc).isoformat()
    command(router,direction)
    queue='fq_codel' if mode=='flow' else mode
    command(router,queue)
    idle=rtt(command(receiver,'idle'))
    a=command(sender,'stats')
    b=command(router,'stats')
    data=command(receiver,'run')
    c=command(router,'stats')
    d=command(sender,'stats')
    loaded=rtt(command(receiver,'probes'))
    cs=int(re.search(r'RESULT (\d+)',data)[1])
    guards=[y-x for x,y in zip(hits(b),hits(c))]
    assert len(guards)==3 and sum(guards[:2])>0,guards
    row=dict(mode=mode,direction=direction,rep=rep,utc=start,
             mbps=round(8*2097152/(cs*10000),4),duration_s=cs/100,
             sender=delta(a,d),router=delta(b,c),guard=guards[:2],forward=guards[2],
             idle=distribution(idle['samples_ms']),loaded=distribution(loaded['samples_ms']),
             lost=loaded['lost'],sent=loaded['sent'])
    if mode!='flow':
        assert sum(guards[:2])==guards[2],guards
    else:
        row['bypass_observed']=0<guards[2]<sum(guards[:2])
    tx,dr=qdisc(b,queue)
    tx2,dr2=qdisc(c,queue)
    assert tx2-tx>=2097152
    row.update(drops=dr2-dr,tx_bytes=tx2-tx)
    command(router,'clear')
    print(mode,direction,rep,row['mbps'],row['loaded']['p95'],guards,flush=True)
    return row

def net(index,src,dst,name,files):
    path=Path('reports',name+'.pcap')
    files.append(path)
    return ['-netdev',f'dgram,id=p{index},local.type=inet,local.host=127.0.0.1,local.port={src},remote.type=inet,remote.host=127.0.0.1,remote.port={dst}',
        '-device',f'virtio-net-pci,netdev=p{index},mac=52:54:00:18:89:{len(files):02d},csum=off,gso=off',
        '-object',f'filter-dump,id=d{index},netdev=p{index},file={path.as_posix()},maxlen=96']

def evidence(path):
    counts=Counter()
    for f in capture(path):
        if f[12:14]==b'\x86\xdd' and f[20]==58 and f[54] in (128,129):counts['icmp6']+=1
        if f[12:14]!=b'\x08\x00':continue
        if f[23]==1 and f[34]==8:counts[socket.inet_ntoa(f[26:30])]+=1
        if f[23]==6 and int.from_bytes(f[34:36],'big')==8080:
            counts['tcp']+=1
            if f[47]&2:counts['synack']+=1
    return counts

def reconcile(files,router_log,rows):
    """Match both ends of each link, then account for Linux TCP GRO at ingress."""
    frames=[capture(f) for f in files]
    report=[]
    for i in [0,1]:
        def stream(index,source):
            return Counter(f for f in frames[index] if f[12:14]==b'\x08\x00' and
                           f[23]==6 and f[27]==source and f[34:36]==b'\x1f\x90')
        sent=stream(i+2,18+i)
        seen=stream(i,18+i)
        egress=stream(i,19-i)
        delivered=stream(i+2,19-i)
        # No packet at the receiver may lack a corresponding transmission.
        assert not (seen-sent) and not (delivered-egress)
        wire=sum(seen.values())
        counts=re.findall(r'ip saddr 198\.'+str(i+18)+r'\.88\.2 tcp sport 8080 counter packets (\d+) bytes (\d+)',router_log)
        pkts,octets=map(int,counts[-1])
        assert sum(r['guard'][i] for r in rows)==pkts
        assert wire>=pkts and all(f[14]==69 and (int.from_bytes(f[16:18],'big')==20+4*(f[46]>>4) or (f[46]>>4)==8) for f in seen)
        # Every coalesced non-SYN segment saves one 20-byte IP and 32-byte TCP header.
        ip_bytes=sum(int.from_bytes(f[16:18],'big')*n for f,n in seen.items())
        assert ip_bytes-(wire-pkts)*52==octets,(wire,pkts,ip_bytes,octets)
        report.append(dict(side=['left','right'][i],wire_rx=wire,wire_ip_bytes=ip_bytes,
                           netdev_rx=pkts,netdev_bytes=octets,coalesced=wire-pkts,
                           datagram_loss_ingress=sum((sent-seen).values()),
                           datagram_loss_egress=sum((egress-delivered).values())))
    return report

def run(probe=False):
    assert release=='r7' and __debug__
    ident='transit-'+str(time.time_ns())
    boot=Path('build',ident+'.gz')
    image({**payload(),**feeds(),'etc/rc.local':Path('tests/transit.sh').read_bytes(),
           'etc/inittab':b'::sysinit:/etc/init.d/rcS S boot\n::shutdown:/etc/init.d/rcS K shutdown\n'},boot)
    ports=[port() for _ in range(4)]
    a,b,c,d=[p.getsockname()[1] for p in ports]
    for p in ports:p.close()
    guests,files,rows=[],[],[]
    try:
        for name,args in [('router',net(0,b,a,ident+'-in',files)+net(1,c,d,ident+'-out',files)),
                          ('left',net(0,a,b,ident+'-left',files)),('right',net(0,d,c,ident+'-right',files))]:
            verify('-nic none '+' '.join(args))
            guests.append(VM('transit-'+name,args,boot,name))
        router,left,right=guests
        for v in guests:
            s=v.wait(b'QUEUE_READY',300)
            if 'QUEUE_ERROR' in s:raise RuntimeError(s[-700:])
        for action in ('ipv4','ipv6','nat'):
            assert '2 packets received' in command(left,action),action
        state=command(router,'stats')
        assert re.search(r'counter packets [1-9]\d* bytes \d+ snat',state),state[-800:]
        assert re.search(r'ipv6-icmp counter packets [1-9]',state)
        modes=['pfifo','fq_codel','cake']
        for rep in range(1 if probe else 4):
            for mode in modes[rep:]+modes[:rep]:
                for i in [rep%2,1-rep%2]:
                    rows.append(measure(router,guests[i+1],guests[2-i],mode,['up','down'][i],rep))
        if 'FLOW_READY' in command(router,'flow'):
            for trial in range(1,2 if probe else 4):
                for i in [trial%2,1-trial%2]:
                    rows.append(measure(router,guests[i+1],guests[2-i],'flow',['up','down'][i],trial))
    finally:
        for v in guests:v.close()
        Path('reports',ident+'.json').write_text(json.dumps(rows))
    caps=[evidence(f) for f in files]
    print(caps)
    assert caps[0]['198.18.88.3']==caps[1]['198.19.88.1']==2
    assert caps[0]['icmp6']==caps[1]['icmp6']==4
    assert all(c['synack']>=4*len(rows) for c in caps)
    links=reconcile(files,Path(router.log.name).read_text(errors='replace'),rows)
    assert caps[0]['tcp']+caps[1]['tcp']>=sum(sum(r['guard']) for r in rows)
    files.extend([Path(v.log.name) for v in guests])
    files.extend([boot,Path('tests/transit.sh'),Path('tools/transit.py'),Path('tools/queues.py')])
    out=dict(command='python tools/transit.py',warmup=rows[:6],runs=rows[6:],captures=caps,links=links,
             evidence={p.as_posix():digest(p.read_bytes()) for p in files},exit_code=0)
    (Path('reports',ident+'-probe.json') if probe else Path('docs/transit12.json' if edition=='r12' else 'docs/transit11.json' if edition=='r11' else 'docs/transit10.json' if edition=='r10' else 'docs/transit9.json' if edition=='r9' else 'docs/transit8.json' if edition=='r8' else 'docs/transit-r7.json')).write_text(json.dumps(out,indent=2)+'\n',newline='\n')
    print('PASS TRANSIT')
if __name__=='__main__':run('--probe' in sys.argv)

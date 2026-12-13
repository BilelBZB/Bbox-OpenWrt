"""R10 paired clean start policy comparison, one QEMU at a time."""
from paired9 import run,extend,aggregate,summary,median,pstdev,json,P,time
from build10 import edition,apk,digest,policy,image,payload
ORDERS=['ABBABAAB','BAABABBA']
def evaluate(rows,i):
    assert [r['mode'] for r in rows]==['ucode' if key=='A' else 'rust' for key in ORDERS[i]]
    stats=aggregate(rows)
    for r in rows:
        assert len(r['rpc_us'])==len(r['READ'])==100 and len(r['BUSY'])==60
        assert r['rpc']==summary(r['rpc_us'])
        assert len(r['storms'])==len(r['idle_pct'])==5 and len(r['mixed'])==6
        assert r['latency']==summary([x for s in r['storms'] for x in s['latency_us']])
        for s in r['storms']+r['mixed']+[r['warmup']]:
            assert s['received']==1010 and s['critical']==len(s['latency_us'])==10 and s['pending']==0
            assert s['ring']<=32 and s['priority']<=16
    for m,d in stats.items():
        group=[r for r in rows if r['mode']==m]
        for field in ('BUSY','READ'):
            d[field]=summary([x for r in group for x in r[field]])
        d['load']=summary([r['load_cpu_pct'] for r in group])
        d['mixed']=summary([x for r in group for s in r['mixed'][1:] for x in s['latency_us']])
        d['sd_boot_p95_us']={k:pstdev(r[k]['p95'] for r in group) for k in ('latency','rpc')}
    a,b=stats.values()
    qs=('p95','p99')
    pairs=[{r['mode']:r for r in rows[j:j+2]} for j in range(0,8,2)]
    wins=sum(all(p['rust']['latency'][k]<p['ucode']['latency'][k] for k in qs) for p in pairs)
    gates=dict(events=all(b['latency'][k]<=a['latency'][k]*.8 for k in qs),repeatability=wins>=3,
        accounting=all(d['received']==20200 and d['critical']==d['mixed']['n']==200 for d in stats.values()),
        rpc=all(b['rpc'][k]<=a['rpc'][k]*1.1 for k in qs),busy=b['BUSY']['p95']<=a['BUSY']['p95']*1.1,
        idle=b['idle_mean']<=a['idle_mean']+.5,load=b['load']['median']<=a['load']['median']+2,
        rate=b['throughput']['median']>=a['throughput']['median']*.95)
    for k in ('rss','peak','boot'):gates[k]=b[k]['median']<=a[k]['median']*1.1
    return dict(order=ORDERS[i],wins=wins,stats=stats,gates=gates,rows=rows)
def main():
    if not __debug__ or edition not in ('r10','r11'):raise ValueError('use R10 or R11')
    import sys
    if sys.argv[1:] not in ([],['--second']):raise ValueError('usage: paired10.py [--second]')
    if sys.argv[1:]:
        first=json.loads(P(f'docs/series{edition[1:]}-0.json').read_bytes())
        assert first==evaluate(first['rows'],0)
    for i,order in enumerate(ORDERS):
        if i==0 and sys.argv[1:]:continue
        archive=P('reports')/f'cycle{edition[1:]}-{i}-{time.time_ns()}.json'
        rows=[]
        for key in order:
            rows.append(run('ucode' if key=='A' else 'rust',extend,standard=True))
            archive.write_text(json.dumps(rows))
        result=evaluate(rows,i)
        P(f'docs/series{edition[1:]}-{i}.json').write_text(json.dumps(result,separators=(',',':'))+'\n',newline='\n')
        print(i,result['gates'],flush=True)
if __name__=='__main__':main()

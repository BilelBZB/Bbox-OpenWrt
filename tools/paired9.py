"""Frozen triple crossover with a separate mixed workload."""
import json,re,sys,time
from pathlib import Path as P
from statistics import median,pstdev
from paired8 import run,aggregate,summary,digest
from hybrid import optimized,candidate
MODES=dict(A='ucode',B='rust',C='cached')
ORDERS=['ABCCBACBAABC','CBAABCABCCBA']

def extend(data,s=None):
    if s is None:
        storm=data['tests/storm.uc']
        data['tests/race.uc']=storm[:storm.index(b'let base=')]+storm[storm.index(b'let rate='):]
        data['tests/reads.uc']=P('tests/reads9.uc').read_bytes()
        data['tests/loaded.uc']=data['tests/profile.uc'].replace(b'i<110',b'i<70').replace(b'RPC ',b'BUSY ')
        data['etc/rc.local']=data['etc/rc.local'].replace(b'mana-snapshot',P('tests/mixed9.sh').read_bytes()+b'\nmana-snapshot')
        return
    assert 'CACHE_CHECKED' in s
    for name,n in [('READ',100),('BUSY',60)]:
        data[name]=list(map(int,re.findall('^'+name+r' (\d+)',s,re.M)))
        assert len(data[name])==n
    data['mixed']=[json.loads(l[6:]) for l in s.splitlines() if l.startswith('MIXED ')]
    assert len(data['mixed'])==6
    for r in data['mixed']:
        assert r['received']==1010 and r['critical']==len(r['latency_us'])==10 and r['pending']==0
    data['context']=list(map(int,re.findall(r'ctxt_switches:\s*(\d+)',s)))

def evaluate(rows,series):
    assert [r['mode'] for r in rows]==[MODES[k] for k in ORDERS[series]]
    stats=aggregate(rows,MODES.values())
    for m,d in stats.items():
        group=[r for r in rows if r['mode']==m]
        for field in ('BUSY','READ'):
            d[field]=summary([x for r in group for x in r[field]])
        d['load']=summary([r['load_cpu_pct'] for r in group])
        d['mixed']=summary([x for r in group for storm in r['mixed'][1:] for x in storm['latency_us']])
        d['sd_boot_p95_us']={k:pstdev(r[k]['p95'] for r in group) for k in ('latency','rpc')}
    a,b,c=stats.values()
    triples=[{r['mode']:r for r in rows[i:i+3]} for i in range(0,12,3)]
    wins=sum(all(t['cached']['latency'][k]<t['ucode']['latency'][k] for k in ('p95','p99')) for t in triples)
    gates=dict(events=all(c['latency'][k]<a['latency'][k] for k in ('p95','p99')),repeatability=wins>=3,
        retention=all(c['latency'][k]<=1.25*b['latency'][k] for k in ('p95','p99')),
        rpc=c['rpc']['p95']<=a['rpc']['p95'],busy=c['BUSY']['p95']<=a['BUSY']['p95'],
        reads=c['READ']['p95']<b['READ']['p95'],idle=c['idle_mean']<=a['idle_mean']+.5,
        load=c['load']['median']<=a['load']['median']+2,
        accounting=all(d['received']==20200 and d['critical']==200 and d['mixed']['n']==200 for d in stats.values()))
    for k in ('rss','peak'):gates[k]=c[k]['median']<=1.1*a[k]['median']
    gates['rate']=c['throughput']['median']>=.95*a['throughput']['median']
    return dict(order=ORDERS[series],wins=wins,stats=stats,gates=gates,rows=rows)

def main():
    if not __debug__:raise ValueError('enable assertions')
    ref=json.loads(P('docs/r8.json').read_bytes())
    assert digest(candidate.read_bytes())==ref['components'][candidate.name]['sha256']
    assert optimized.is_file()
    for series in range(2):
        evidence=P('reports')/f'cycle9-{series}-{time.time_ns()}.json'
        rows=[]
        for key in ORDERS[series]:
            rows.append(run(MODES[key],extend))
            evidence.write_text(json.dumps(rows))
        result=evaluate(rows,series)
        P(f'docs/series9-{series}.json').write_text(json.dumps(result,separators=(',',':'))+'\n',newline='\n')
        print(series,result['gates'],flush=True)
if __name__=='__main__':main()

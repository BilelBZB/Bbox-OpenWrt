"""Independent, read-only review of the published samples, no VM or APK required."""
import hashlib
import json
import math
from pathlib import Path
from statistics import median, mean

def read(name):
    return json.loads(Path('docs', name+'.json').read_bytes())

def quantile(values, q):
    return sorted(values)[math.ceil(len(values)*q/100)-1]

def review(data):
    rows=data['rows']
    assert len(rows)==len({r['log_sha256'] for r in rows})==8
    times={}
    stats={}
    for mode in ('ucode','rust'):
        group=[r for r in rows if r['mode']==mode]
        assert len(group)==4
        latencies=[]
        rpc=[]
        for r in group:
            assert len(r['storms'])==len(r['idle_pct'])==5 and len(r['rpc_us'])==100
            rpc.extend(r['rpc_us'])
            latency=[]
            for sample in r['storms']:
                assert sample['received']==1010 and sample['pending']==0
                assert len(sample['latency_us'])==sample['critical']==10
                latency.extend(sample['latency_us'])
            latencies.extend(latency)
            times[r['log_sha256']]=[quantile(latency,q) for q in (95,99)]
        s=data['stats'][mode]
        for values,key in [(latencies,'latency'),(rpc,'rpc')]:
            assert median(values)==s[key]['median']
            for q in (95,99):
                assert quantile(values,q)==s[key]['p'+str(q)]
        assert mean(x for r in group for x in r['idle_pct'])==s['idle_mean']
        assert median(r['rss'][-1] for r in group)==s['rss']['median']
        assert median(max(r['peak']) for r in group)==s['peak']['median']
        assert s['critical']==200 and s['received']==20200
        assert median(r['ready_s'] for r in group)==s['boot']['median']
        stats[mode]=s
    assert [r['mode'] for r in rows]==['ucode' if m=='A' else 'rust' for m in 'ABBABAAB']
    wins=0
    for i in range(0,8,2):
        pair={r['mode']:times[r['log_sha256']] for r in rows[i:i+2]}
        wins+=all(b<a for a,b in zip(pair['ucode'],pair['rust']))
    assert wins==data['pair_wins']
    a,b=stats['ucode'],stats['rust']
    expected=dict(critical=True,accounted=True,repeatability=wins>=3,
        latency=all(a['latency'][k]>b['latency'][k] for k in ('p95','p99')),
        rpc=b['rpc']['p95']<=a['rpc']['p95'],idle=b['idle_mean']<=a['idle_mean']+.5,
        rss=b['rss']['median']<=a['rss']['median']*1.1,peak=b['peak']['median']<=a['peak']['median']*1.1)
    assert expected==data['gates']
    return expected

def main():
    report=read('r8')
    assert report['hardware_tested'] is False and report['flash_allowed'] is False
    assert len(report['checks'])==20 and len(report['r3_coverage'])==29
    assert all(v['exit_code']==0 for v in report['checks'].values())
    for name,digest in report['evidence'].items():
        assert hashlib.sha256(Path('docs',name+'.json').read_bytes()).hexdigest()==digest,name
    eligible=True
    for name,key in [('paired8','events_gates'),('paired8-replica','replica_gates')]:
        data=read(name)
        assert data['candidate']==report['components']['mana-events-0.1.0-r8.apk']['sha256']
        gates=review(data)
        assert gates==report[key]
        print(name,'failed gates',[k for k,v in gates.items() if not v])
        eligible &= all(gates.values())
    assert report['events']==('eligible for review' if eligible else 'rejected')
    print('PASS public report consistency',report['events'])

if not __debug__:raise ValueError('run without -O')
if __name__=='__main__':main()

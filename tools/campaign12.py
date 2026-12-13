"""Frozen ABBA BAAB and BAAB ABBA. Resume only an exact prefix of each."""
from paired10 import ORDERS,evaluate,run,extend,summary,json,P,time
from build12 import apk,edition,pkg,digest

from qualify8 import sha,load,dump
from statistics import pstdev
import os
def current():
    return {p.name:sha(p) for p in pkg.glob('*.apk')}
def validate(rows,i,apks):
    assert len(apks)==4 and len(rows)<=8
    for j,r in enumerate(rows):
        assert r['mode']==('ucode' if ORDERS[i][j]=='A' else 'rust')
        assert r['apks']==apks
        assert r['host']['mask']==rows[0]['host']['mask']
        assert len(r['schedstat'])==3
        assert r['preflight_pct']<=30
        assert r['host_start_ns']<r['host_end_ns']
        if j:assert rows[j-1]['utc']<r['utc']
def tails(rows):
    out=[]
    for r in rows:
        rec=dict(mode=r['mode'],utc=r['utc'],log_sha256=r['log_sha256'])
        for key in ('rpc_us','BUSY'):
            seq=r[key]
            rec[key]=dict(**summary(seq),sd_us=pstdev(seq),
                          over250=sum(t>250000 for t in seq),over500=sum(t>500000 for t in seq),
                          maximum=max(seq))
        out.append(rec)
    return out
def campaign():
    from host12 import guard,log,selected
    assert __debug__ and edition=='r12'
    apks=current()
    for i,order in enumerate(ORDERS):
        path=P(f'reports/checkpoint12-{i}.json')
        rows=load(path) if path.exists() else []
        validate(rows,i,apks)
        if not rows:
            log('quiet',series=i+1,cores=selected())
            time.sleep(60)
        for key in order[len(rows):]:
            pre=guard()
            log('boot',series=i+1,position=len(rows)+1,key=key)
            assert apks==current()
            row=run('ucode' if key=='A' else 'rust',extend,standard=True,preflight=pre)
            rows.append(row)
            validate(rows,i,apks)
            tmp=path.with_suffix(f'.{time.time_ns()}.tmp')
            with tmp.open('x') as f:
                json.dump(rows,f)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp,path)
            log('measured',series=i+1,position=len(rows),sha=row['log_sha256'],gap=row['host']['suspend_s'])
        result=evaluate(rows,i)
        dest=P(f'docs/series12-{i}.json')
        if dest.exists() and load(dest)!=result:raise ValueError('preserve completed series')
        dest.write_text(json.dumps(result,separators=(',',':'))+'\n',newline='\n')
        dump('tails12-'+str(i),tails(rows))
        log('gates',series=i+1,gates=result['gates'])
if __name__=='__main__':
    import msvcrt
    with open('reports/measure12.lock','a+b') as f:
        f.seek(0)
        msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        campaign()

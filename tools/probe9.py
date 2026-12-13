"""One disposable VM per policy, fresh worker per trace block."""
from hybrid import *
from confinement import verify
from profile_lab import summary

def instrument(b):
    return (b.replace(b'function flush() {',b'function flush(){')
      .replace(b'function flush(){',b'let marks=[]; function mark(a,b){push(marks,[a,b,us()]);} function flush(){mark(2,0);')
      .replace(b'timer=loop.timer(-1,flush);',b'timer=loop.timer(-1,function(){flush();mark(3,0);});')
      .replace(b'observe(msg,us());',b'{mark(0,msg.code);observe(msg,us());mark(1,msg.code);}')
      .replace(b'return status();',b'mark(4,0);let v=status();mark(5,0);return v;')
      .replace(b'loop.run();',b"bus.publish('lab.marks',{get:{call:function(req){return {m:marks};}}});loop.run();"))

def profile(mode,data,b):
    data['tests/plain.uc']=b
    data['tests/marked.uc']=instrument(b)
    data['tests/client.uc']=P('tests/probe9.uc').read_bytes()
    data['etc/rc.local']=P('tests/probe9.sh').read_bytes()
    target=P('build')/f'profile9-{mode}-{time.time_ns()}.gz'
    image(data,target)
    v=VM('profile9-'+mode,target=target)
    try:
        verify(P(v.log.name).read_text().splitlines()[0])
        log=v.wait(b'END_PROFILE9',360)
    finally:v.close()
    if 'TRACE_RC=0' not in log:raise ValueError(log[-800:])
    rows=[]
    for block in log.split('BLOCK9 ')[1:]:
        kind=block.splitlines()[0]
        record=json.loads(re.search('^DATA9 (.+)',block,re.M)[1])
        record['proc']=[l for l in block.splitlines() if l.startswith(('Vm','voluntary','nonvoluntary','SCHED','TICKS','se.statistics.nr_wakeups '))]
        if kind=='marked':
            m=record['marks']
            assert len([r for r in m if r[0]==0])==48
            events=[]
            for i,t in enumerate(record['sent']):
                a=next(j for j,r in enumerate(m) if r[:2]==[0,i])
                assert m[a+1][:2]==[1,i]
                drained=m[a+1][2] if i%2 else next(r[2] for r in m[a+2:] if r[0]==3)
                paint=next(j for j in range(a+2,len(m)) if m[j][0]==4 and m[j][2]>=drained)
                events.append([t,m[a][2],m[a+1][2],drained,m[paint][2],m[paint+1][2]])
            record['events_us']=events
            print(mode,kind,'delay/handler/render',*[summary([r[j]-r[i] for r in events])['median'] for i,j in [(0,1),(1,2),(4,5)]])
        print(mode,kind,summary(record['rpc'])['median'],flush=True)
        rows.append(record)
    assert len(rows)==4
    P(f'docs/probe9-{mode}.json').write_text(json.dumps(dict(mode=mode,blocks=rows,log=digest(P(v.log.name).read_bytes())),separators=(',',':'))+'\n',newline='\n')

if __name__=='__main__':
    for m in sys.argv[1:] or ['ucode','rust']:
        profile(m,variant(m),cached() if m=='cached' else adapter() if m=='rust' else (root/source).read_bytes())

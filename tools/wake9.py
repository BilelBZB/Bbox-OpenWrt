"""Observe scheduler counters at sleep boundaries in a separate guest."""
from hybrid import *
from confinement import verify
def main():
    report={}
    for mode in ('ucode','rust','cached'):
        data=variant(mode)
        data['etc/mana-observe']=b'1'
        data['etc/rc.local']=P('tests/wake9.sh').read_bytes()
        path=P('build')/f'wake9-{mode}-{time.time_ns()}.gz'
        image(data,path)
        vm=VM('wake9-'+mode,target=path)
        try:
            verify(P(vm.log.name).read_text().splitlines()[0])
            log=vm.wait(b'END_WAKE',360)
        finally:vm.close()
        if 'WAKE_RC=0' not in log or 'WAKE_OK' not in log:raise ValueError(log[-600:])
        states=re.findall('^STATE (.)',log,re.M)
        switches=list(map(int,re.findall('^SW (\\d+)',log,re.M)))
        sched=[list(map(int,l.split()[1:])) for l in log.splitlines() if l.startswith('STATS ')]
        wake=list(map(int,re.findall('^WAKE (\\d+)',log,re.M)))
        assert len(states)==len(sched)==4 and len(switches)==8
        report[mode]=dict(states=states,voluntary=switches[::2],preempt=switches[1::2],
            scheduler=sched,wakeups=wake,tracefs='TRACEFS_AVAILABLE' in log,log=digest(P(vm.log.name).read_bytes()))
        print(mode,report[mode],flush=True)
    P('docs/wake9.json').write_text(json.dumps(report,indent=2)+'\n',newline='\n')
if __name__=='__main__':main()

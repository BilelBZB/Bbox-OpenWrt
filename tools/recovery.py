"""Replay the firmware policy without invoking a live recovery action."""
from recipe import *
import json,re
def run():
    runtime=P('packages/mana-events/files/usr/share/mana/events.uc').read_bytes()
    prefix=runtime.split(b'let bus=ubus.connect();')[0]
    assert b'function observe(' in prefix and len(prefix)<len(runtime)
    fixture=prefix+b'\ntimer=loop.timer(-1,flush);\n'+P('tests/recovery.uc').read_bytes()
    extra=payload()
    extra['tests/recovery.uc']=fixture
    extra['etc/rc.local']=b"""#!/bin/sh
exec >/dev/ttyS0 2>&1
set -e
trap 'echo RECOVERY_RC=$?; echo END_RECOVERY' EXIT
before=$(sha256sum /etc/config/mana /etc/config/network /etc/config/dhcp)
ucode /tests/recovery.uc
test "$before" = "$(sha256sum /etc/config/mana /etc/config/network /etc/config/dhcp)"
test ! -e /etc/mana-state/pending
"""
    f=P('build/recovery-'+str(time.time_ns())+'.gz')
    image(extra,f)
    v=VM('recovery',target=f)
    try:out=v.wait(b'END_RECOVERY',300)
    finally:v.close()
    print(out[-1100:])
    assert 'RECOVERY_RC=0' in out and 'PASS_RECOVERY' in out
    parts=out.split('END_PAIRS')
    assert len(parts)==3
    trials=[]
    for part,size in zip(parts,[8,12]):
        rows=[list(map(int,p)) for p in re.findall(r'PAIR (\d+) (\d+) (\d+) (\d+)',part)]
        assert len(rows)==size
        for d,a,b,t in rows:
            assert 3<=t<=5 and a==(3 if d>3 else 0) and b==(t if d>t else 0)
        trials.append(dict(rows=rows,missed=sum(a>0 and b==0 for d,a,b,t in rows),
                           delayed=sum(b>a for d,a,b,t in rows)))
    print(trials)
    result=dict(command='python tools/recovery.py',exit_code=0,mode='offline shadow',runtime_sha256=digest(runtime),
                fixture_sha256=digest(fixture),proof=digest(P(v.log.name).read_bytes()),
                fields=['duration_s','fixed_first_s','adaptive_first_s','threshold_s'],
                development=trials[0],held_out=trials[1],promoted=False)
    P('docs/recovery-r7.json' if release=='r7' else 'docs/recovery.json').write_text(json.dumps(result,indent=2)+'\n',newline='\n')
if __name__=='__main__':run()

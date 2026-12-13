"""Concurrent administrative rearm in a disposable, disconnected guest."""
from build12 import *
from active10 import active
def main():
    assert edition=='r12' and __debug__
    data=payload()
    pre=P('tests/fault10.sh').read_bytes().split(b'crash first rust')[0]
    pre=pre.replace(b'step=settle',b"""step=settle
for i in 1 2 3 4 5 6 7 8 9 10; do
    if snapshot >/dev/null; then break; fi
    echo WAIT_SERVICES
    sleep 2
done""")
    data['etc/rc.local']=pre.replace(b'END_FAULT10',b'END_RACE12')+b"""
for i in 1 2 3 4 5 6; do
    step=race$i
    "$service" rearm >/tmp/rearm1 2>&1 &
    a=$!
    "$service" rearm >/tmp/rearm2 2>&1 &
    b=$!
    management
    x=0; y=0
    wait "$a" || x=$?
    wait "$b" || y=$?
    echo RESULT $i $x $y
    test "$x" = 0 || test "$y" = 0
    check "$step" rust
    count=0
    for n in $(pidof ucode); do
        if grep -aq '/usr/share/mana/.*ucb' /proc/"$n"/cmdline 2>/dev/null; then count=$((count+1)); fi
    done
    test "$count" = 1 || { echo COUNT "$count"; exit 1; }
done
echo PASS_RACE12
"""
    f=P('build')/f'race12-{time.time_ns()}.gz'
    image(data,f)
    v=VM('race12',target=f)
    try:
        verify(P(v.log.name).read_text().splitlines()[0])
        s=v.wait(b'END_RACE12',480)
    finally:v.close()
    print(s[-550:])
    assert 'PASS_RACE12' in s and 'FAULT_RC=0' in s
    rows=re.findall(r'^RESULT (\d+) (\d+) (\d+)$',s,re.M)
    assert len(rows)==6
    P('docs/race12.json').write_text(json.dumps(dict(command='python tools/race12.py',log=digest(P(v.log.name).read_bytes()),pairs=rows),indent=2)+'\n',newline='\n')
if __name__=='__main__':
    with active():main()

from build11 import *
def main():
    assert edition=='r11'
    data=payload()
    data['etc/rc.local']=P('tests/stress11.sh').read_bytes()
    # Existing diagnostics accumulate across blocks in the same process.
    test=P('tests/storm.uc').read_bytes().replace(b'r<6',b'r<16').replace(b']==1,\'diagnostic',b']>=1,\'diagnostic')
    assert b'r<16' in test and b"]>=1,'diagnostic" in test
    data['tests/stress.uc']=test
    target=P('build')/f'stress11-{time.time_ns()}.gz'
    image(data,target)
    v=VM('stress11',target=target)
    start=time.monotonic()
    try:
        verify(P(v.log.name).read_text().splitlines()[0])
        s=v.wait(b'END_STRESS',2400)
    finally:v.close()
    print(s[-480:])
    assert 'STRESS_RC=0' in s and 'PASS_STRESS' in s
    rows=[json.loads(line[6:]) for line in s.splitlines() if line.startswith('STORM ')]
    assert len(rows)==192 and all(r['received']==1010 and r['critical']==len(r['latency_us'])==10 and r['pending']==0 for r in rows)
    rss=list(map(int,re.findall(r'VmRSS:\s*(\d+)',s)))
    peak=list(map(int,re.findall(r'VmHWM:\s*(\d+)',s)))
    assert len(rss)==len(peak)==12 and max(peak)<4096 and rss[-1]<=rss[0]+256
    result=dict(command='python tools/stress11.py',apk=digest(apk.read_bytes()),log=digest(P(v.log.name).read_bytes()),rss=rss,peak=peak,wall_s=time.monotonic()-start,rows=rows)
    P('docs/stress11.json').write_text(json.dumps(result,separators=(',',':'))+'\n',newline='\n')
if __name__=='__main__':
    from active10 import active
    with active():main()

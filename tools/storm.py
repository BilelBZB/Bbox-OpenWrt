from adaptive import *
from profile_lab import summary
import re,os
def run():
    x=payload() if release in ('r6','r7') else extended()
    x['etc/mana-observe']=b'1'
    x['tests/storm.uc']=P('tests/storm.uc').read_bytes()
    x['etc/rc.local']=b"""#!/bin/sh
exec >/dev/ttyS0 2>&1
set -e
trap 'echo STORM_EXIT=$?; echo END_STORM' EXIT
set -x
pid=$(ubus call service list '{"name":"mana-events"}' | jsonfilter -e '@.*.instances.*.pid')
test -n "$pid"
grep VmRSS /proc/$pid/status
for i in 1 2 3 4 5 6 7 8 9 10; do pidof dnsmasq && break; sleep 1; done
before=$(pidof dnsmasq)
if test -x /usr/sbin/mana-snapshot; then dd if=/dev/zero of=/tmp/load bs=1M count=16; fi
ucode /tests/storm.uc 1000
grep VmRSS /proc/$pid/status
if test -x /usr/sbin/mana-snapshot; then
    set +x
    mana-snapshot >/tmp/incident
    test "$(jsonfilter -i /tmp/incident -e '@.facts.schema')" = 1
    printf 'SNAPSHOT '
    cat /tmp/incident
fi
/etc/init.d/mana-events stop
sleep 1
if ubus list | grep -qx mana.events; then exit 1; fi
test "$before" = "$(pidof dnsmasq)"
ubus call mana.network status | jsonfilter -e '@.ok' | grep -qx true
echo PASS_detach
"""
    target=P('build',f'storm-{time.time_ns()}.gz')
    image(x,target)
    v=VM('pair-'+release if os.getenv('MANA_STORM_PAIR') else 'storm',target=target)
    try:log=v.wait(b'END_STORM',420)
    finally:v.close()
    print(log[-2200:])
    assert 'STORM_EXIT=0' in log and 'PASS_detach' in log
    rows=[json.loads(line[6:]) for line in log.splitlines() if line.startswith('STORM ')][1:]
    assert len(rows)==5
    output=dict(command='python tools/storm.py',exit_code=0,sha256=digest(P(v.log.name).read_bytes()),observer=digest((pkg/f'mana-events-0.1.0-{release}.apk' if release in ('r6','r7') else apk).read_bytes()),
                guest='TCG x86/64 384 MiB 1 vCPU',warmup=1,requested_rate=1000,rows=rows,
                rss_kib=list(map(int,re.findall(r'VmRSS:\s*(\d+)',log))),
                latency_us=summary([t for row in rows for t in row['latency_us']]))
    if release in ('r6','r7'):
        raw=next(l[9:] for l in log.splitlines() if l.startswith('SNAPSHOT '))
        evidence=json.loads(raw)
        body=raw.split('"facts":',1)[1][:-1].encode()
        assert evidence['sha256']==digest(body)
        assert digest(body+b'!')!=evidence['sha256']
        output['snapshot_bytes']=len(body)
    target=P(f'docs/storm-{release}.json' if release in ('r6','r7') else 'docs/storm.json')
    pair=os.getenv('MANA_STORM_PAIR')
    if pair:
        if not re.fullmatch('paired-storm-[0-9]+',pair):raise ValueError('output name')
        target=P('reports',pair+'.json')
    target.write_text(json.dumps(output,indent=2)+'\n',newline='\n')
    print(output['latency_us'])
if __name__=='__main__':run()

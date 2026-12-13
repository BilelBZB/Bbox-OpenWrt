from adaptive import *
from profile_lab import summary
import re
def run():
    x=extended()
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
ucode /tests/storm.uc 1000
grep VmRSS /proc/$pid/status
/etc/init.d/mana-events stop
sleep 1
if ubus list | grep -qx mana.events; then exit 1; fi
test "$before" = "$(pidof dnsmasq)"
ubus call mana.network status | jsonfilter -e '@.ok' | grep -qx true
echo PASS_detach
"""
    target=P('build',f'storm-{time.time_ns()}.gz')
    image(x,target)
    v=VM('storm',target=target)
    try:log=v.wait(b'END_STORM',420)
    finally:v.close()
    print(log[-2200:])
    assert 'STORM_EXIT=0' in log and 'PASS_detach' in log
    rows=[json.loads(line[6:]) for line in log.splitlines() if line.startswith('STORM ')][1:]
    assert len(rows)==5
    output=dict(command='python tools/storm.py',exit_code=0,sha256=digest(P(v.log.name).read_bytes()),observer=digest(apk.read_bytes()),
                guest='TCG x86/64 384 MiB 1 vCPU',warmup=1,requested_rate=1000,rows=rows,
                rss_kib=list(map(int,re.findall(r'VmRSS:\s*(\d+)',log))),
                latency_us=summary([t for row in rows for t in row['latency_us']]))
    P('docs/storm.json').write_text(json.dumps(output,indent=2)+'\n',newline='\n')
    print(output['latency_us'])
if __name__=='__main__':run()

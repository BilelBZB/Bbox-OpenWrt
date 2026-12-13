"""Differential replay in one ephemeral R7 VM with the optional native APK."""
from hybrid import *
from confinement import verify
def run():
    replay=P('tests/recovery.uc').read_text('utf8').split('// A/B experiment')[0]
    replay=replay.replace('observe(','both(').replace('flush();','drain_both();')
    script=(root/source).read_text('utf8').split('loop.init();')[0]
    script+=P('tests/diff8.uc').read_text('utf8').replace('@RECOVERY@',replay)
    fast=sys.argv[1:]==['--cached']
    data=variant('cached' if fast else 'rust')
    data['tests/diff.uc']=script.encode()
    data['etc/rc.local']=b"""#!/bin/sh
exec >/dev/ttyS0 2>&1
set -eu
trap 'echo RC_DIFF=$?; echo END_DIFF' EXIT
test ! -e /sys/class/net/eth0
test ! -e /etc/mana-observe
if ubus list | grep -qx mana.events; then exit 1; fi
before=$(sha256sum /etc/config/mana /etc/config/dhcp /etc/config/network)
dd if=/dev/zero of=/tmp/load bs=1M count=16
ucode /tests/diff.uc
test "$before" = "$(sha256sum /etc/config/mana /etc/config/dhcp /etc/config/network)"
test ! -e /etc/mana-state/pending
"""
    target=P('build',f'diff8-{time.time_ns()}.gz')
    image(data,target)
    v=VM('diff9' if fast else 'diff8',target=target)
    print(v.log.name,flush=True)
    try:
        verify(P(v.log.name).read_text(errors='replace').splitlines()[0])
        log=v.wait(b'END_DIFF',420)
    finally:v.close()
    print(log[-550:])
    assert 'RC_DIFF=0' in log and 'PASS_RECOVERY' in log
    row=json.loads(re.search('^DIFF (.+)',log,re.M)[1])
    assert row['inputs']>20200 and row['rejected'] and row['barriers']>=404
    P('docs/diff9.json' if fast else 'docs/diff8.json').write_text(json.dumps(dict(command='python tools/diff8.py'+(' --cached' if fast else ''),rc=0,
        apk=digest((optimized if fast else candidate).read_bytes()),fixture=digest(script.encode()),log_sha256=digest(P(v.log.name).read_bytes()),**row),indent=2)+'\n',newline='\n')
if __name__=='__main__':run()

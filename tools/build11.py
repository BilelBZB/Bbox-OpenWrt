"""Single APK with a shared observer contract and deterministic selection."""
from hybrid import *
from lab import edition
from build import names,pkg
from confinement import verify
from pathlib import Path
dist=P('packages/mana-events-distribution')
apk=pkg/'mana-events-0.1.0-r11.apk'
def policy(engine):
    assert engine in ('rust','ucode')
    return ('schema=1\nengine='+engine+'\n').encode()

def main():
    if not __debug__ or edition!='r11':raise ValueError('R11 required')
    from build import build
    build(['mana-network'],'r11')
    refs=json.loads(P('docs/r7.json').read_bytes())['components']
    for name in names:
        if name in ('mana-events','mana-network'):continue
        f=P('artifacts/r7/packages')/(name+'-0.1.0-r7.apk')
        assert digest(f.read_bytes())==refs[f.name]['sha256']
        dest=pkg/f.name
        if not dest.exists():dest.write_bytes(f.read_bytes())
        assert dest.read_bytes()==f.read_bytes()
    assert digest(native.read_bytes())==json.loads(P('docs/elf11.json').read_bytes())['sha256']
    selector=(dist/'select-engine').read_bytes()
    selector=selector.replace(b'@NATIVE@',digest(native.read_bytes()).encode())
    for mode in ('rust','ucode'):
        selector=selector.replace(('@'+mode.upper()+'@').encode(),digest(policy(mode)).encode())
    extra={'builder/apk':compiler(),'builder/events/usr/lib/ucode/mana_rust.so':native.read_bytes(),
        'builder/events/usr/share/mana/events.uc':cached(),
        'builder/events/usr/share/mana/fallback.uc':(root/source).read_bytes(),
        'builder/events/usr/share/mana/select-engine':selector,
        'builder/events/usr/sbin/mana-snapshot':(root/'usr/sbin/mana-snapshot').read_bytes(),
        'builder/events/usr/sbin/mana-engine-status':(dist/'status').read_bytes(),
        'builder/events/etc/init.d/mana-events':(dist/'init').read_bytes(),
        'etc/mana-events.policy':policy('rust')}
    log=batch("""export SOURCE_DATE_EPOCH=1797120000
cd /builder
sh -n events/etc/init.d/mana-events
sh -n events/usr/share/mana/select-engine
for n in events fallback; do
    ucode -c -s -o events/usr/share/mana/$n.ucb events/usr/share/mana/$n.uc
done
./apk mkpkg --info name:mana-events --info version:0.1.0-r11 --info arch:x86_64 --info license:GPL-2.0-only --info 'depends:ucode ucode-mod-ubus ucode-mod-uloop' --files events -o events.apk
sha256sum events.apk
set +x
echo APK_START
hexdump -v -e '1/1 "%02x"' events.apk
echo
echo APK_END
apk --no-network --force-non-repository --allow-untrusted add /builder/events.apk
test ! -e /etc/mana-observe
ucode -e 'let m=require("mana_rust"); print(m.status(),"\\\\n");'
/etc/init.d/mana-events start
sleep 3
pid=$(ubus call service list '{"name":"mana-events"}' | jsonfilter -e '@.*.instances.*.pid')
grep -q mana_rust.so /proc/$pid/maps
ubus send mana.observation '{"group":"dns","reason":"timeout","code":-7}'
sleep 1
ubus call mana.events status | jsonfilter -e '@.history[0].code' | grep -qx -- -7
mana-engine-status | grep -q active=rust
mana-snapshot | jsonfilter -e '@.facts.received' | grep -qx 1
echo PASS_NATIVE""",extra,'build11')
    b=bytes.fromhex(log.split('APK_START\n')[1].split('APK_END')[0])
    assert digest(b)+'  events.apk' in log and 'PASS_NATIVE' in log
    if not apk.exists():apk.write_bytes(b)
    assert apk.read_bytes()==b
    print(apk,len(b),digest(b))

if __name__=='__main__':main()

"""Build the optional observer, keep all verified base APKs unchanged."""
from recipe import *
from state_disk import attach,new_disk
import json
folder=P('artifacts/r4/packages')
folder.mkdir(exist_ok=True,parents=True)
apk=folder/'mana-events-0.1.0-r4.apk'
def build_events():
    src=P('packages/mana-events/files')
    extra={'builder/apk':compiler()}
    for p in src.rglob('*'):
        if p.is_file():extra['builder/events/'+p.relative_to(src).as_posix()]=p.read_bytes()
    log=batch("""cd /builder
sh -n events/etc/init.d/mana-events
ucode -c -s -o events/usr/share/mana/events.ucb events/usr/share/mana/events.uc
./apk mkpkg --info name:mana-events --info version:0.1.0-r4 --info arch:noarch --info license:GPL-2.0-only --info 'depends:ucode ucode-mod-ubus ucode-mod-uloop ucode-mod-fs' --files events -o events.apk
sha256sum events.apk
set +x
echo APK_START
hexdump -v -e '1/1 "%02x"' events.apk
echo
echo APK_END
apk --no-network --force-non-repository --allow-untrusted add /builder/events.apk
touch /etc/mana-observe
/etc/init.d/mana-events start
sleep 2
logread | grep -i mana-events | tail
ubus send mana.observation '{"group":"dns","reason":"timeout","code":-7}'
sleep 1
ubus call mana.events status >/tmp/status || { /usr/bin/ucode /usr/share/mana/events.ucb; exit 1; }
cat /tmp/status
jsonfilter -i /tmp/status -e '@.received' | grep -qx 1
""",extra,'build-events')
    data=bytes.fromhex(log.split('APK_START\n')[1].split('APK_END')[0])
    if digest(data)+'  events.apk' not in log:raise ValueError('bad apk')
    apk.write_bytes(data)
    print(apk,len(data),digest(data))
def extended():
    base=payload()
    frozen=json.loads(P('reports/tests.json').read_bytes())['verified_outputs']
    for n,b in base.items():
        if n.endswith('.apk') and digest(b)!=frozen[P(n).name]:raise ValueError(n)
    old='mana-network-0.1.0-r3.apk'
    new=folder/'mana-network-0.1.0-r4.apk'
    base.pop('mana/'+old)
    base['mana/'+new.name]=new.read_bytes()
    base['mana/checks']=b''.join(line for line in base['mana/checks'].splitlines(True) if old.encode() not in line)
    base['mana/checks']+=(digest(new.read_bytes())+'  '+new.name+'\n').encode()
    data=apk.read_bytes()
    base['mana/'+apk.name]=data
    base['mana/checks']+=(digest(data)+'  '+apk.name+'\n').encode()
    base['etc/mana-observe']=b'1'
    base['etc/rc.d/S11mana-install']+=b'/etc/init.d/mana-events start\n'
    return base
if __name__=='__main__':build_events()

"""Build the mutually exclusive experimental APK. The ordinary recipe stays R7."""
from recipe import payload,release,batch,compiler,image,VM,digest,P,time
import json,re,sys,os
root=P('packages/mana-events/files')
native=P('build/native/x86_64-unknown-linux-gnu/release/libmana_rust.so')
candidate=P('artifacts/r8/packages/mana-events-0.1.0-r8.apk')
source='usr/share/mana/events.uc'
def adapter():
    base=(root/source).read_bytes()
    return (base.split(b'let groups =')[0]+b"""
let native=require('mana_rust');
let timer;
function flush(){ native.flush(); }
function observe(x,now){
    let result=native.observe(x,now);
    if (result==2) timer.set(50);
    return result>0;
}
function status(){return native.status();}
"""+base[base.index(b'loop.init();'):])

def build():
    if not __debug__ or release!='r7':raise RuntimeError('use MANA_RELEASE=r7')
    extra={'builder/apk':compiler(),'builder/events/usr/lib/ucode/mana_rust.so':native.read_bytes()}
    for p in sorted(root.rglob('*')):
        if p.is_file():extra['builder/events/'+p.relative_to(root).as_posix()]=p.read_bytes()
    extra['builder/events/'+source]=adapter()
    log=batch("""export SOURCE_DATE_EPOCH=1797120000
cd /builder
sh -n events/etc/init.d/mana-events
ucode -c -s -o events/usr/share/mana/events.ucb events/usr/share/mana/events.uc
./apk mkpkg --info name:mana-events --info version:0.1.0-r8 --info arch:x86_64 --info license:GPL-2.0-only --info 'depends:ucode ucode-mod-ubus ucode-mod-uloop' --files events -o events.apk
sha256sum events.apk
set +x
echo APK_START
hexdump -v -e '1/1 "%02x"' events.apk
echo
echo APK_END
apk --no-network --force-non-repository --allow-untrusted add /builder/events.apk
ucode -e 'let m=require("mana_rust"); print(m.status(),"\\n");'
test ! -e /etc/mana-observe
/etc/init.d/mana-events start
if ubus list | grep -qx mana.events; then exit 1; fi
touch /etc/mana-observe
/etc/init.d/mana-events start
sleep 3
ubus send mana.observation '{"group":"dns","reason":"timeout","code":-7}'
sleep 1
ubus call mana.events status | jsonfilter -e '@.history[0].code' | grep -qx -- -7
echo PASS_NATIVE""",extra,'build-rust')
    b=bytes.fromhex(log.split('APK_START\n')[1].split('APK_END')[0])
    assert digest(b)+'  events.apk' in log and 'PASS_NATIVE' in log
    candidate.parent.mkdir(exist_ok=True,parents=True)
    if candidate.exists() and candidate.read_bytes()!=b:raise ValueError('preserve previous candidate')
    if not candidate.exists():candidate.write_bytes(b)
    print(candidate,len(b),digest(b))

def variant(mode):
    if not __debug__ or release!='r7':raise ValueError('R7 required')
    d=payload()
    frozen=json.loads(P('docs/r7.json').read_bytes())['components']
    for path,b in d.items():
        if path.endswith('.apk'):assert digest(b)==frozen[P(path).name]['sha256']
    if mode=='rust':
        old='mana-events-0.1.0-r7.apk'
        b=candidate.read_bytes()
        del d['mana/'+old]
        d['mana/'+candidate.name]=b
        d['mana/checks']=b''.join(line for line in d['mana/checks'].splitlines(True) if old.encode() not in line)
        d['mana/checks']+=(digest(b)+'  '+candidate.name+'\n').encode()
    elif mode!='ucode':raise ValueError(mode)
    return d
if __name__=='__main__':build()

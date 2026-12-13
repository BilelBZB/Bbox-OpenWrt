from lab import *
import io,zlib,base64
pkg=P('artifacts',edition,'packages')
pkg.mkdir(exist_ok=True)
def compiler():
    data=P('cache/static.apk').read_bytes()
    if digest(data)!='fcae260cc4d023fa49bb1f525e9acfd784fdce79d1f32aaf2d794835ada02932': raise ValueError('static apk')
    parts=[]; streams=[]
    while data:
        z=zlib.decompressobj(31)
        parts.append(z.decompress(data));streams.append(data[:len(data)-len(z.unused_data)]);data=z.unused_data
    if base64.b64encode(hashlib.sha1(streams[1]).digest()) != b'Vmm7rXpM/F+Gmq4LdCt+jSynGkk=': raise ValueError('APKINDEX')
    t=tarfile.open(fileobj=io.BytesIO(parts[-1]))
    if b'datahash = '+digest(streams[2]).encode() not in parts[1]: raise ValueError('APK payload')
    return t.extractfile('sbin/apk.static').read()

def batch(script,extra,label):
    extra['etc/rc.local']=('exec >/dev/ttyS0 2>&1\necho MANA_START\n(\nset -ex\n'+script+'\n)\necho MANA_EXIT=$?\necho MANA_DONE\n').encode()
    tmp=P('build',label+'-'+release+'-'+str(time.time_ns())+'.cpio.gz')
    tmp.parent.mkdir(exist_ok=True)
    image(extra,tmp)
    v=VM(label,target=tmp)
    try:
        log=v.wait(b'MANA_DONE',360).split('MANA_START')[-1]
        print(re.sub('[a-f0-9]{100,}','...',log)[-2000:])
        if 'MANA_EXIT=0' not in log: raise RuntimeError(v.log.name)
        return log
    finally: v.close()

names={'mana-diagnostics':'ucode jsonfilter','mana-network':'uci rpcd dnsmasq firewall4','luci-app-mana-network':'luci-base mana-network'}
if release in ('r6','r7'):
    names['mana-events']='ucode ucode-mod-ubus ucode-mod-uloop'
def build(selected=None,revision=release):
    if revision not in ("r4","r6","r7","r11","r12"):raise ValueError(revision)
    dest=P("artifacts",edition if revision==release or revision in ("r11","r12") else revision,"packages")
    dest.mkdir(exist_ok=True,parents=True)
    targets=names if not selected else {name:names[name] for name in selected}
    extra={'builder/apk':compiler()}
    script="export SOURCE_DATE_EPOCH=1797120000\necho 1 >/proc/sys/kernel/printk\ncd /builder\n./apk --version\nucode -h || true\n"
    for name,deps in targets.items():
        src=P('packages',name,'files')
        for p in sorted(src.rglob('*')):
            if p.is_file():
                rel=p.relative_to(src).as_posix()
                b=p.read_bytes().replace(b'\r\n',b'\n')
                if b.startswith(b'#!'): script+='sh -n '+name+'/'+rel+'\n'
                extra['builder/'+name+'/'+rel]=b
        if name=='mana-events':
            script+='ucode -c -s -o mana-events/usr/share/mana/events.ucb mana-events/usr/share/mana/events.uc\n'
        if name=='mana-diagnostics':
            script+='ucode -c -s -o mana-diagnostics/usr/share/mana/policy.ucb mana-diagnostics/usr/share/mana/policy.uc\n'
        script+=f"""./apk mkpkg --info name:{name} --info version:0.1.0-{revision} --info arch:noarch --info license:GPL-2.0-only --info 'depends:{deps}' --files {name} -o {name}.apk
sha256sum {name}.apk
set +x
echo BEGIN-{name}
hexdump -v -e '1/1 "%02x"' {name}.apk
echo
echo FIN-{name}
set -x
"""
    log=batch(script,extra,'compile-'+revision)
    for n in targets:
        b=bytes.fromhex(log.split('BEGIN-'+n+'\n')[1].split('FIN-'+n)[0])
        if digest(b)+'  '+n+'.apk' not in log: raise ValueError(n)
        path=dest/(n+'-0.1.0-'+revision+'.apk')
        if revision in ('r11','r12') and path.exists():
            if path.read_bytes()!=b:raise ValueError('non-reproducible '+n)
        else:path.write_bytes(b)
if __name__=='__main__': build(sys.argv[1:])

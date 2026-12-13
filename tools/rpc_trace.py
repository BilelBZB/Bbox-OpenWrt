"""Instrument the installed status path only in a dedicated guest."""
from recipe import *
from state_disk import attach,new_disk
from profile_lab import summary
import json
root=P('packages/mana-network/files')
wrapper='usr/libexec/rpcd/mana.network'
backend='usr/sbin/mana-network'

def instrument(path,steps):
    data=(subprocess.check_output(['git','show','8c6eeb8:'+(root/path).as_posix()]).decode() if release=='r6' else (root/path).read_text('utf8'))
    if release=='r7':
        steps=[({'    json_add_string transaction':'    read -r phase_value','    json_add_int free_kb':'    available=0','    for k in profile':'    values=$(uci','mkdir -p "$state"':'[ -d "$state" ]'}.get(m,m),k) for m,k in steps]
    data=data.replace('#!/bin/sh\n','''#!/bin/sh
mark() { read -r t rest </proc/uptime; printf '%s %s\\n' "$1" "$t" >>/tmp/segments; }
''',1)
    for marker,key in steps:
        assert data.count(marker)==1,marker
        data=data.replace(marker,'mark '+key+'\n'+marker)
    return data.encode()
def run():
    data=payload()
    data.update({'etc/mana-persistent':b'3','trace/client.uc':P('tests/profile.uc').read_bytes().replace(b'i<11',b'i<61'),
        'trace/frontend':instrument(wrapper,[('case "$1" in','rpcd'),('                /usr/sbin/mana-network "$2" ;;','dispatch')]),
        'trace/backend':instrument(backend,[('umask 077','shell'),('mkdir -p "$state"','target'),('. /usr/share/mana/journal.sh','mkdir'),
            ('exec 9>','journal'),('remaining\ncase "$1"','lock'),('    . /usr/share/libubox/jshn.sh','pending'),
            ('    json_init','jshn'),('    json_add_string transaction','fields'),('    json_add_boolean pending','phase'),
            ('    json_add_int free_kb','state'),('    for k in profile','meminfo'),('    json_dump','uci'),('    exit $((1 - $1))','json')])})
    data['etc/rc.local']=f"""#!/bin/sh
exec >/dev/ttyS0 2>&1
set -e
cp /trace/backend /{backend}
cp /trace/frontend /{wrapper}
sleep 3
: >/tmp/segments
ucode /trace/client.uc
cat /tmp/segments
echo TRACE_OK
""".encode()
    target=P('build')/f'trace-{time.time_ns()}.gz'
    image(data,target)
    v=VM('trace-'+release,attach(new_disk()),target)
    try:s=v.wait(b'TRACE_OK',240)
    finally:v.close()
    rpc=list(map(int,re.findall(r'RPC (\d+)',s)))
    parts=s.split('\nrpcd ')[2:]
    assert len(parts)==len(rpc)==60
    spans={}
    for row,total in zip(parts,rpc):
        stamps=[(k,round(float(t)*1e6)) for k,t in re.findall(r'^(\w+) (\d+\.\d+)$','rpcd '+row,re.M)]
        assert len(stamps)==15,stamps
        for (k,t),(key,end) in zip(stamps,stamps[1:]):
            spans.setdefault(k+'-'+key,[]).append(end-t)
        spans.setdefault('external_residual',[]).append(total-stamps[-1][1]+stamps[0][1])
    out={k:dict(**summary(seq),mean=sum(seq)/len(seq)) for k,seq in spans.items()}
    print({k:round(obj['mean']) for k,obj in out.items()})
    P('docs/trace-'+release+'.json').write_text(json.dumps(dict(total_us=summary(rpc),segments_us=out,
        resolution_us=10000,log_sha256=digest(P(v.log.name).read_bytes())),indent=2)+'\n',newline='\n')
if __name__=='__main__':run()

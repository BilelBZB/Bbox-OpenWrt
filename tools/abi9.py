"""Only inject the instrumented module into an isolated test initramfs."""
from hybrid import *
from confinement import verify
import subprocess
def main():
    directory=P('build')/f'abi9-{time.time_ns()}'
    src=directory/'src'
    src.mkdir(parents=True)
    package=P('packages/mana-events-rust')
    for f in ('Cargo.toml','Cargo.lock'):
        (directory/f).write_bytes((package/f).read_bytes())
    code=(package/'src/lib.rs').read_text()
    code=code.replace('ucv_object_new(vm)','counted_object(vm)').replace('ucv_array_new(vm)','counted_array(vm)')
    code=code.replace('fn string(s: &str) -> V {','fn string(s: &str) -> V { STRINGS.fetch_add(1,Ordering::Relaxed);')
    code=code.replace('if BUSY.swap','CALLS.fetch_add(1,Ordering::Relaxed); if BUSY.swap')
    code=code.replace('(c"flush", flush),','(c"flush", flush),(c"empty",empty),(c"parsed",parsed),(c"locked",locked),(c"counters",counters),')
    (src/'lib.rs').write_text(code+'\n'+P('tests/abi9.rs').read_text(),newline='\n')
    target='x86_64-unknown-linux-gnu'
    subprocess.run(['cargo','build','--offline','--locked','--release','--target',target,'--manifest-path',str(directory/'Cargo.toml')],env=dict(os.environ,CARGO_TARGET_DIR=str(directory.resolve()/'target')),check=True)
    binary=(directory/'target'/target/'release/libmana_rust.so').read_bytes()
    image({'usr/lib/ucode/mana_abi9.so':binary,'tests/abi9.uc':P('tests/abi9.uc').read_bytes(),
           'etc/rc.local':b"""#!/bin/sh
exec >/dev/ttyS0 2>&1
set -eu
trap 'echo ABI_RC=$?; echo END_ABI' EXIT
test ! -e /sys/class/net/eth0
ucode /tests/abi9.uc
"""},directory/'abi.gz')
    vm=VM('abi9',target=directory/'abi.gz')
    try:
        verify(P(vm.log.name).read_text().splitlines()[0])
        s=vm.wait(b'END_ABI',480)
    finally:vm.close()
    if 'MICRO_OK' not in s or 'ABI_RC=0' not in s:raise RuntimeError(s[-600:])
    data={k:[json.loads(l[len(k)+1:]) for l in s.splitlines() if l.startswith(k+' ')] for k in ['MICRO','FULL','MEMO']}
    assert len(data['MICRO'])==13
    assert data['MEMO'][0][:2]==[50,2] and data['MEMO'][0][-1]==1
    assert [n*100 for n in data['MEMO'][0]]==data['FULL'][0]
    data.update(sha256=digest(binary),log=digest(P(vm.log.name).read_bytes()),calls=2000,warmup=1)
    P('docs/abi9.json').write_text(json.dumps(data,indent=2)+'\n',newline='\n')
    print(data['MEMO'],data['FULL'])
if __name__=='__main__':main()

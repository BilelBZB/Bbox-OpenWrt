"""Run from the R11 tree with the audited R10 APK set restored."""
from paired10 import *
from active10 import active
from build10 import pkg
def main():
    ref=json.loads(P('docs/r10.json').read_bytes())['components']
    assert edition=='r10'
    for f in pkg.glob('*.apk'):assert digest(f.read_bytes())==ref[f.name]['sha256']
    rows=[]
    for mode in ('ucode','rust','rust','ucode'):
        t=time.monotonic_ns()
        row=run(mode,extend,standard=True)
        row.update(host_start_ns=t,host_end_ns=time.monotonic_ns())
        rows.append(row)
        P('docs/baseline11.json').write_text(json.dumps(rows,separators=(',',':'))+'\n',newline='\n')
if __name__=='__main__':
    with active():main()

"""Only stop managed guest processes in disposable initramfs."""
from build11 import *
def main():
    assert edition=='r11'
    data=payload()
    data['etc/rc.local']=P('tests/fault10.sh').read_bytes()
    target=P('build')/f'fault11-{time.time_ns()}.gz'
    image(data,target)
    v=VM('fault11',target=target)
    try:
        verify(P(v.log.name).read_text().splitlines()[0])
        s=v.wait(b'END_FAULT10',480)
    finally:v.close()
    print(s[-650:])
    rows=re.findall(r'^PASS (\S+) (rust|ucode)$',s,re.M)
    assert 'FAULT_RC=0' in s and 'PASS_FAULT10' in s and len(rows)==11
    P('docs/fault11.json').write_text(json.dumps(dict(command='python tools/fault11.py',apk=digest(apk.read_bytes()),states=rows,log=digest(P(v.log.name).read_bytes())),indent=2)+'\n',newline='\n')
if __name__=='__main__':main()

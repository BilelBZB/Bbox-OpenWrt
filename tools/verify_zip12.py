"""Verify the exact distribution, then boot both archived initramfs files."""
from image12 import *
from state_disk import new_disk,attach
from active10 import active
import sys,zipfile,subprocess
def main():
    if not __debug__ or edition!='r12':raise ValueError('R12 only')
    path=P(sys.argv[1])
    report=load('docs/clean12.json')
    evidence=dict(zip_sha256=sha(path),boots={})
    with zipfile.ZipFile(path) as z:
        names=z.namelist()
        assert z.testzip() is None and len(set(names))==len(names)
        sums=dict(line.split('  ',1)[::-1] for line in z.read('SHA256SUMS').decode().splitlines())
        assert set(sums)==set(names)-{'SHA256SUMS'}
        for name,h in sums.items():assert digest(z.read(name))==h
        release=json.loads(z.read('release.json'))
        assert release['commit']==subprocess.check_output(['git','rev-parse','HEAD']).decode().strip()
        assert not release['flash_allowed'] and not release['hardware_tested']
        assert release['verdict']==load('docs/r12.json')['verdict'] and len(release['sbom'])==140
        assert kernel.read_bytes()==z.read('lab/kernel.bin')
        for mode,entry in [('rust','lab/NON-INSTALLABLE-SUR-BBOX.cpio.gz'),('ucode','recovery/ucode.cpio.gz')]:
            target=P('build')/f'archive12-{mode}-{time.time_ns()}.gz'
            with target.open('xb') as f:f.write(z.read(entry))
            assert sha(target)==report['modes'][mode]['sha256']
            v=VM('archive12-'+mode,attach(new_disk()),target)
            try:
                verify(P(v.log.name).read_text().splitlines()[0])
                s=v.wait(b'LAB_READY',360)
            finally:v.close()
            assert f'active={mode} pid=' in s and 'OBSERVER_READY' in s and '"dhcp": "off"' in s
            evidence['boots'][mode]=dict(log=sha(v.log.name),image=sha(target),status='PASS')
            print(mode,'PASS',flush=True)
    evidence['commit']=release['commit']
    out=path.with_suffix('.boots.json')
    out.write_text(json.dumps(evidence,indent=2)+'\n',newline='\n')
    print(out,sha(out))
if __name__=='__main__':
    with active():main()

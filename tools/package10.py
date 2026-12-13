"""Deterministic local QEMU archive. Release upload is a separate reviewed action."""
from image10 import *
from qualify import git
import io,subprocess,sys,zipfile
def main():
    if not __debug__ or edition!='r10':raise ValueError('R10 only')
    data=load('docs/r10.json')
    assert data['hardware_tested'] is False and data['flash_allowed'] is False
    assert data['default']=='rust'
    for k,h in data['manifest'].items():assert sha(k)==h,k
    image_info,tree,copies=inspect()
    assert image_info['tree']==load('docs/clean10.json')['tree']
    sbom=load('docs/rootfs-licenses.json')['packages']
    objects={}
    for path in [kernel,ram,*sorted(pkg.glob('*.apk'))]:
        meta=data['components'][path.name]
        assert sha(path)==meta['sha256']
        objects['lab/'+path.relative_to(ram.parent.parent).as_posix().removeprefix('lab/')]=path.read_bytes()
        if path.suffix=='.apk':
            name,version,rev=path.stem.rsplit('-',2)
            sbom.append(dict(name=name,version=version+'-'+rev,license='GPL-2.0-only',arch='x86_64',**meta))
    assert len(objects)==6 and len(sbom)==140
    assert objects['lab/'+ram.name]==copies['rust'].read_bytes()
    objects['recovery/ucode.cpio.gz']=copies['ucode'].read_bytes()
    assert digest(objects['recovery/ucode.cpio.gz'])==load('docs/clean10.json')['modes']['ucode']['sha256']
    print('PASS R10 rust image',sha(ram),'inventory',len(sbom))
    if '--check' in sys.argv:return
    if git('status','--porcelain'):raise RuntimeError('commit qualification first')
    head=git('rev-parse','HEAD')
    upstream=load('sources.lock')
    for f in ('config.buildinfo','feeds.buildinfo','version.buildinfo'):
        assert sha(P('cache')/f)==upstream['files'][f]['sha256']
        objects['openwrt/'+f]=(P('cache')/f).read_bytes()
    objects['cpio-inventory.json']=tree.read_bytes()
    objects['LAB.md']=P('docs/qualification-r10.md').read_bytes()
    source=subprocess.check_output(['git','archive','--format=zip',head])
    with zipfile.ZipFile(io.BytesIO(source)) as z:
        for f in z.infolist():
            if not f.is_dir():objects['source/'+f.filename]=z.read(f)
    objects['release.json']=json.dumps(dict(project='BilelBZB/Bbox-OpenWrt',commit=head,version='R10',
        target='QEMU lab x86/64 only',hardware_tested=False,flash_allowed=False,verdict=data['verdict'],
        engine='rust',fallback='ucode',signature='unsigned local build',components=data['components'],
        openwrt=upstream,upstream_source='https://git.openwrt.org/openwrt/openwrt.git',sources='https://sources.openwrt.org/',
        rust=load('docs/rust-dist.json'),module=load('docs/elf10.json'),sbom=sbom),indent=2).encode()
    objects['SHA256SUMS']=''.join(digest(b)+'  '+name+'\n' for name,b in sorted(objects.items())).encode()
    prefix='R10-QEMU-LAB' if data['verdict']=='qualified-qemu' else 'R10-UNQUALIFIED-CANDIDATE'
    dest=ram.parent.parent/(prefix+'-NON-INSTALLABLE-'+head[:12]+'.zip')
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w') as z:
        for name,b in sorted(objects.items()):
            assert not name.startswith('/') and '..' not in name.split('/')
            z.writestr(zipfile.ZipInfo(name,(2026,12,13,0,0,0)),b,zipfile.ZIP_DEFLATED)
    if not dest.exists():
        with dest.open('xb') as f:f.write(buf.getvalue())
    assert dest.read_bytes()==buf.getvalue()
    with zipfile.ZipFile(dest) as z:
        assert z.testzip() is None
        for name,b in objects.items():assert z.read(name)==b
    print(dest,dest.stat().st_size,sha(dest))
if __name__=='__main__':main()

"""Local-only experimental bundle. No credentials, captures or persistent disks."""
import io,json,subprocess,sys,zipfile
from qualify import load,git,sha
from recipe import P,ram,kernel,pkg,edition,payload,image,time
def main():
    if not __debug__ or edition not in ('r8','r9'):raise ValueError('MANA_RELEASE=r7 MANA_CANDIDATE=rust or cached')
    result=load(f'docs/{edition}.json')
    assert result['flash_allowed']==result['hardware_tested']==False
    assert len(result['checks'])==20 and all(row['status']=='PASS' for row in result['checks'].values())
    d=payload()
    if 'etc/mana-observe' in d:raise ValueError('refuse enabled service')
    copy=P('build')/f'candidate-only-{time.time_ns()}.gz'
    image({**d,'etc/mana-persistent':b'3'},copy)
    assert sha(copy)==sha(ram)
    objects={}
    sbom=load('docs/rootfs-licenses.json')['packages']
    for path in [kernel,ram,*sorted(pkg.glob('*.apk'))]:
        meta=result['components'][path.name]
        assert sha(path)==meta['sha256']
        objects['experimental/'+path.relative_to(ram.parent.parent).as_posix()]=path.read_bytes()
        if path.suffix=='.apk':
            name,version=path.stem.rsplit('-0.1.0-',1)
            sbom.append(dict(name=name,version='0.1.0-'+version,license='GPL-2.0-only',**meta))
    assert len(objects)==6 and len(sbom)==140
    print('PASS dormant image',sha(copy))
    if '--check' in sys.argv:return
    if git('status','--porcelain'):raise RuntimeError('commit qualification first')
    head=git('rev-parse','HEAD')
    objects['inventory.json']=json.dumps(dict(commit=head,target='QEMU lab x86/64 only',
        hardware_tested=False,flash_allowed=False,enabled=False,events=result['events'],packages=sbom),indent=2).encode()
    src=subprocess.check_output(['git','archive','--format=zip',head])
    with zipfile.ZipFile(io.BytesIO(src)) as archive:
        for obj in archive.infolist():
            if not obj.is_dir():objects['source/'+obj.filename]=archive.read(obj)
    dest=ram.parent.parent/(edition.upper()+'-EXPERIMENTAL-QEMU-NON-INSTALLABLE-'+head[:12]+'.zip')
    with zipfile.ZipFile(dest,'x') as out:
        for name,b in sorted(objects.items()):
            out.writestr(zipfile.ZipInfo(name,(2026,12,13,0,0,0)),b,zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(dest) as out:
        assert out.testzip() is None
        for name,b in objects.items():assert out.read(name)==b
    print(dest,dest.stat().st_size,sha(dest))
if __name__=='__main__':main()

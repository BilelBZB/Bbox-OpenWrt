"""Build the local QEMU archive from a clean, qualified commit."""
from qualify import P, git, sha, load, edition, ram, kernel, pkg
from recipe import image, payload
import subprocess, json, zipfile, io

def bundle(check_only=False):
    if edition not in ('r6-final','r7') or not __debug__:
        raise ValueError('R6 candidate 2 or R7 only')
    version='r7' if edition=='r7' else 'r6'
    data=load(f'docs/{version}.json')
    assert not data['flash_allowed'] and not data['hardware_tested']
    assert len(data['checks'])==(23 if version=='r7' else 20) and all(c['status']=='PASS' for c in data['checks'].values())
    assert sha('sources.lock')==data['sources_sha256']
    assert sha('docs/rootfs-licenses.json')==data['sbom_base_sha256']
    assert git('log','-1','--format=%H','--','packages')==data['firmware_commit']
    compare=P('build')/('reassembled-'+sha(ram)+'.gz')
    if compare.exists():
        import time
        compare=compare.with_name(f'reassembled-{time.time_ns()}.gz')
    image({**payload(),'etc/mana-persistent':b'3'},compare)
    assert sha(compare)==sha(ram)
    binaries=[kernel,ram,*sorted(pkg.glob('*.apk'))]
    assert len(binaries)==len(data['components'])==6
    items={}
    inventory=load('docs/rootfs-licenses.json')['packages']
    for path in binaries:
        entry=data['components'][path.name]
        assert sha(path)==entry['sha256']
        items[path.relative_to(ram.parent.parent).as_posix()]=path.read_bytes()
        if path.suffix=='.apk':
            inventory.append(dict(name=path.name.removesuffix(f'-0.1.0-{version}.apk'),version='0.1.0-'+version,**entry))
    print('Reassembled',sha(compare),'inventory',len(inventory))
    if check_only:return
    if git('status','--porcelain'):raise RuntimeError('commit qualification first')
    head=git('rev-parse','HEAD')
    items['inventory.json']=json.dumps(dict(commit=head,root_and_local_packages=inventory,
        hardware_tested=False,flash_allowed=False),indent=2).encode()
    archive=subprocess.check_output(['git','archive','--format=zip',head])
    with zipfile.ZipFile(io.BytesIO(archive)) as src:
        for obj in src.infolist():
            if not obj.is_dir():items['source/'+obj.filename]=src.read(obj)
    dest=ram.parent.parent/(version.upper()+'-QEMU-NON-INSTALLABLE-'+head[:12]+'.zip')
    with zipfile.ZipFile(dest,'x') as out:
        for name,content in sorted(items.items()):
            out.writestr(zipfile.ZipInfo(name,(2026,12,13,0,0,0)),content,zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(dest) as out:
        assert out.testzip() is None
        for name,content in items.items():assert out.read(name)==content
    print(dest,dest.stat().st_size,sha(dest))

if __name__=='__main__':
    import sys
    bundle('--check' in sys.argv)

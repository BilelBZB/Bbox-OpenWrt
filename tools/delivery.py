"""Assemble the local R3 lab bundle using an explicit allowlist."""
from pathlib import Path
import json
import hashlib
import zipfile
import subprocess
import sys

def sha(path):
    with path.open('rb') as fd:
        return hashlib.file_digest(fd,'sha256').hexdigest()

def main():
    report=Path('reports/tests.json')
    data=json.loads(report.read_bytes())
    if data['hardware_tested'] is not False or data['flash_allowed'] is not False:
        raise ValueError('lab only')
    if not data['checks'] or any(c['status']!='PASS' or c['exit_code']!=0 for c in data['checks']):
        raise ValueError('unverified run')
    subprocess.run([sys.executable,'tools/check_evidence.py'],check=True)
    subprocess.run([sys.executable,'tools/manifest.py'],check=True)
    root=Path('artifacts/r3')
    items=[report,Path('sources.lock'),Path('LICENSE'),Path('NEXT_SESSION.md'),Path('README.md'),Path('STATUS.md'),Path('reports/session.md'),Path('AGENTS.md')]
    for suffix in ('architecture.md','persistence.md','dhcp.md','cake.md','cake-r3.json','provenance.md','rootfs-licenses.json'):
        items.append(Path('docs',suffix))
    # Include the audited source files at HEAD. Fail on any local change.
    tracked=subprocess.check_output(['git','ls-files','-z','--','tools','tests','packages','profiles','hardware','openwrt']).decode().split(chr(0))
    if subprocess.run(['git','diff','--quiet','HEAD','--','tools','tests','packages','profiles','hardware','openwrt']).returncode:
        raise ValueError('uncommitted sources')
    for name in filter(None,tracked):
        file=Path(name)
        if file.is_symlink() or not file.is_file():
            raise ValueError('source differs from HEAD: '+name)
        items.append(file)
    for name in data['verified_outputs']:
        if Path(name).name!=name:
            raise ValueError('unexpected path')
        binary=root/('packages' if name.endswith('.apk') else 'lab')/name
        items.extend([binary,binary.with_name(name+'.manifest.json')])
    dst=root/('R3-QEMU-NON-INSTALLABLE-SUR-BBOX-'+sha(report)[:12]+'.zip')
    if not dst.exists():
        with zipfile.ZipFile(dst,'x',zipfile.ZIP_DEFLATED) as z:
            for file in items:
                z.write(file,file.as_posix())
    with zipfile.ZipFile(dst) as z:
        if z.namelist()!=[p.as_posix() for p in items] or z.testzip():
            raise ValueError('archive content')
        for p in items:
            if z.read(p.as_posix())!=p.read_bytes():
                raise ValueError(p)
    print(dst,dst.stat().st_size,sha(dst))

if __name__=='__main__':
    main()

"""Inventory licenses without names, addresses or private package metadata."""
from pathlib import Path
import hashlib, json, tarfile
lock=json.loads(Path('sources.lock').read_bytes())
for n,m in lock['files'].items():
    with Path('cache',n).open('rb') as fd:
        if hashlib.file_digest(fd,'sha256').hexdigest()!=m['sha256']:raise ValueError(n)
if lock['feeds']!=Path('cache/feeds.buildinfo').read_text().splitlines():raise ValueError('feeds')
if not Path('cache/version.buildinfo').read_text().strip().endswith(lock['revision'][:10]):raise ValueError('revision')
with tarfile.open('cache/root.tar.gz') as t:
    data=t.extractfile('./lib/apk/db/installed').read().decode()
items=[]
for block in data.strip().split('\n\n'):
    d={line[0]:line[2:] for line in block.splitlines() if line[:2] in ('P:','V:','L:','A:','C:')}
    if 'P' in d:
        items.append(dict(name=d['P'],version=d['V'],arch=d['A'],license=d.get('L') or 'UNKNOWN',apk_checksum=d.get('C')))
manifest=Path('cache/manifest').read_text().splitlines()
if sorted(i['name']+' - '+i['version'] for i in items)!=sorted(manifest):raise ValueError('rootfs manifest mismatch')
out={'source_sha256':lock['files']['root.tar.gz']['sha256'],'packages':items}
Path('docs/rootfs-licenses.json').write_text(json.dumps(out,indent=2)+'\n',newline='\n')
print(len(items),'manifest entries matched')

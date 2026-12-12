"""Download pinned public inputs only. No installation or guest networking."""
import json,subprocess,hashlib,shutil
from pathlib import Path as P
cache=P('cache')
cache.mkdir(exist_ok=True)
for name,meta in json.loads(P('sources.lock').read_text())['files'].items():
    f=cache/name
    if f.parent!=cache or not meta['url'].startswith('https://'): raise ValueError(name)
    if not f.exists():
        if shutil.disk_usage(cache).free<10*1024**3: raise OSError('low disk')
        subprocess.run(['curl.exe','--proto','=https','--proto-redir','=https','-fsSL',meta['url'],'-o',str(f)],check=True)
    with f.open('rb') as fd:
        if f.stat().st_size!=meta['size'] or hashlib.file_digest(fd,'sha256').hexdigest()!=meta['sha256']:
            raise ValueError('Mismatch, preserve file for diagnosis: '+name)
    print('OK',name)

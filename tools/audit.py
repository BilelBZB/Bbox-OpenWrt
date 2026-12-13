"""Read all reachable commit metadata, paths and blobs before publishing.
Use in conjunction with manual review. Never print matched secret values.
"""
import re, subprocess, sys, hashlib
def git(*a):
    return subprocess.check_output(['git',*a])
# Exact reviewed lines: input lookup and fictitious radio test name.
reviewed={
    ('hardware/radio.py','b4290411ba41ff97a23a109586f41059e9ffa75d1fe30ab4d7ec1c3582c48d99'),
    ('hardware/test_radio.py','aef57743e303ded7f98074d300900d409a0d626c188d3d7a560c17e74006a743')
}
issues=[]
seen=set()
patterns={
 'credential':r'(?:gh[pousr]_[A-Za-z0-9]{28,}|github_pat_\w{30,}|AKIA[A-Z0-9]{16}|-----BEGIN [\w ]*PRIVATE KEY|https?://[^/\s]+:[^/\s]+@|Bearer\s+[\w.-]{16,})',
 'local':r'(?:[a-z]:[\\/]users[\\/]|/home/[\w.-]+/|192\.168\.\d+\.|100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d+\.)',
 'email':r'[\w.+-]+@[\w-]+\.[\w.-]+',
 'sensitive':r'(?:password|passwd|secret|token|api_key|private_key|ssid)\s*=\s*["\x27]?[^\s"\x27]{5,}',
}
def scan(name,b):
    if b'\0' in b or len(b)>250000: issues.append((name,'binary/size'));return
    s=b.decode('utf-8-sig').replace('lab@mana.invalid','')
    for key,pat in patterns.items():
        for i,line in enumerate(s.splitlines(),1):
            if re.search(pat,line,re.I):
                if (name,hashlib.sha256(line.encode()).hexdigest()) in reviewed:continue
                issues.append((name,i,key))
commits=git('rev-list','--all').split()
blobs={}
for ref in commits:
    scan(ref[:10],git('cat-file','commit',ref))
    for row in git('ls-tree','-rz',ref).split(b'\0'):
        if not row:continue
        info,path=row.split(b'\t',1)
        mode,kind,oid=info.split()
        name=path.decode()
        if mode not in (b'100644',b'100755') or not re.match(r'^(?:tools/|docs/|tests/|profiles/lab/|profiles/segments/(?:network|isolation\.nft)$|packages/|hardware/|openwrt/|reports/(?:tests.json|session.md)$|[A-Z_]+\.md$|LICENSE$|sources.lock$|\.gitignore$|\.gitattributes$)',name):
            issues.append((name,'unexpected path'))
        if oid not in seen:
            blobs[oid]=name;seen.add(oid)
packed=subprocess.check_output(['git','cat-file','--batch'],input=b''.join(o+b'\n' for o in blobs))
pos=0
for oid,name in blobs.items():
    end=packed.index(b'\n',pos)
    actual,kind,size=packed[pos:end].split()
    if oid!=actual or kind!=b'blob':raise ValueError(name)
    pos=end+1
    scan(name,packed[pos:pos+int(size)])
    pos+=int(size)+1
print(len(commits),'commits',len(seen),'blobs',len(issues),'alerts')
for issue in issues:print(issue)
sys.exit(bool(issues))

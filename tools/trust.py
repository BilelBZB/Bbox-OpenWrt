"""Verify the target manifest against the OpenWrt keyring fingerprint."""
from pathlib import Path as P
import hashlib,json,subprocess
PRIMARY='8A8BC12F46B836C0F9CDB36F1D53D1877742E911'
SIGNER='92C561DE55AE6552F3C736B82B0151090606D1D9'
BASE='https://downloads.openwrt.org/releases/25.12.6/targets/x86/64/'
BRIDGE='kmods/6.12.112-1-b4125196ecec75391093e1e2edeba490/kmod-nft-bridge-6.12.112-r1.apk'
ROOT=P('build/keys')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def get(name,url):
    f=ROOT/name
    if not f.exists():
        data=subprocess.check_output(['curl.exe','--proto','=https','--proto-redir','=https','-fsSL',url])
        with f.open('xb') as fd:fd.write(data)
    return f

def check():
    ROOT.mkdir(parents=True,exist_ok=True)
    gpg=['gpg','--no-options','--batch','--homedir',str(ROOT),'--no-auto-key-retrieve']
    key=get('key.asc','https://keyserver.ubuntu.com/pks/lookup?op=get&search=0x'+SIGNER)
    sig=get('sums.asc',BASE+'sha256sums.asc')
    sums=ROOT/'sha256sums'
    if not sums.exists() and P('cache/sums').exists():sums=P('cache/sums')
    else:sums=get('sha256sums',BASE+'sha256sums')
    subprocess.run(gpg+['--import',str(key)],check=True,stderr=subprocess.PIPE)
    def verify(path):
        result=subprocess.run(gpg+['--status-fd','1','--verify',str(sig),str(path)],capture_output=True)
        return result.returncode==0 and any(line.startswith('[GNUPG:] VALIDSIG '+SIGNER+' ') and
            line.endswith(' '+PRIMARY) for line in result.stdout.decode().splitlines())
    if not verify(sums):raise ValueError('release signature')
    bad=ROOT/'negative'
    if not bad.exists():bad.write_bytes(sums.read_bytes()+b'!')
    if verify(bad):raise ValueError('negative signature')
    manifest={line[66:]:line[:64] for line in sums.read_text().splitlines()}
    covered={}
    for name,obj in json.loads(P('sources.lock').read_bytes())['files'].items():
        if sha(P('cache')/name)!=obj['sha256']:raise ValueError(name)
        if obj['url'].startswith(BASE):
            rel=obj['url'][len(BASE):]
            if rel in manifest:
                if manifest[rel]!=obj['sha256']:raise ValueError(rel)
                covered[name]=rel
    if not {'kernel.bin','root.tar.gz'}<=covered.keys():raise ValueError('coverage')
    bridge=get('bridge.apk',BASE+BRIDGE)
    if sha(bridge)!=manifest[BRIDGE]:raise ValueError('kmod')
    report=dict(primary=PRIMARY,signer=SIGNER,manifest_sha256=sha(sums),signature_sha256=sha(sig),
                covered=covered,negative_rejected=True,lab_only=dict(url=BASE+BRIDGE,sha256=sha(bridge)))
    print('PASS signature',sorted(covered))
    P('docs/trust-r7.json').write_text(json.dumps(report,indent=2)+'\n',newline='\n')
if __name__=='__main__':check()

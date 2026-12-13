"""Install the pinned cross compiler in build only (Python 3.12+)."""
import hashlib,tomllib,subprocess,tarfile,json
from pathlib import Path as P
HOST='x86_64-pc-windows-msvc'
TARGET='x86_64-unknown-linux-gnu'
BASE='https://static.rust-lang.org/dist/'
PIN='483bb8b271168ee654e3be4f111beefa23b9d0c8b7f4a563a8278978dbe982e5'
def get(url,path,sha):
    if not url.startswith(BASE):raise ValueError(url)
    if not path.exists():
        subprocess.run(['curl.exe','--proto','=https','--proto-redir','=https','-fsSL','--retry','3',url,'-o',str(path)],check=True)
    with path.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=sha:raise ValueError(path)
def main():
    out=P('build/rust')
    out.mkdir(parents=True,exist_ok=True)
    channel=P('build/channel.toml')
    get(BASE+'channel-rust-1.91.1.toml',channel,PIN)
    keys=P('build/rust-keys')
    keys.mkdir(exist_ok=True)
    for name,url in [('pub.asc','https://static.rust-lang.org/rust-key.gpg.ascii'),('channel.asc',BASE+'channel-rust-1.91.1.toml.asc')]:
        if not (keys/name).exists():
            b=subprocess.check_output(['curl.exe','--proto','=https','--proto-redir','=https','-fsSL',url])
            with (keys/name).open('xb') as f:f.write(b)
    gpg=['gpg','--no-options','--batch','--homedir',str(keys),'--no-auto-key-retrieve']
    subprocess.run(gpg+['--import',str(keys/'pub.asc')],check=True,capture_output=True)
    valid=subprocess.check_output(gpg+['--status-fd','1','--verify',str(keys/'channel.asc'),str(channel)],stderr=subprocess.PIPE)
    if b'[GNUPG:] VALIDSIG 108F66205EAEB0AAA8DD5E1C85AB96E6FA1BE5FE ' not in valid:raise ValueError('Rust channel signature')
    print('PASS Rust signature')
    pkgs=tomllib.loads(channel.read_text('utf8'))['pkg']
    record=[]
    for name,target in [('rustc',HOST),('cargo',HOST),('rust-std',TARGET),('rustfmt-preview',HOST)]:
        pkg=pkgs[name]['target'][target]
        url,sha=pkg['xz_url'],pkg['xz_hash']
        path=P('build')/url.split('/')[-1]
        print(path,flush=True)
        get(url,path,sha)
        record.append(dict(url=url,sha256=sha,license='MIT OR Apache-2.0, see distribution notices'))
        with tarfile.open(path,'r|xz') as tar:
            for entry in tar:
                if not entry.isfile():continue
                parts=P(entry.name).parts[2:]
                if not parts or parts[0] not in ('bin','lib','share'):continue
                dest=out.joinpath(*parts)
                if not dest.resolve().is_relative_to(out.resolve()):raise ValueError(dest)
                dest.parent.mkdir(exist_ok=True,parents=True)
                b=tar.extractfile(entry).read()
                if not dest.exists():
                    with dest.open('xb') as f:f.write(b)
                elif dest.read_bytes()!=b:raise ValueError(dest)
    P('docs/rust-dist.json').write_text(json.dumps(record,indent=2)+'\n',newline='\n')
    for exe in ['rustc','cargo','rustfmt']:subprocess.run([out/'bin'/(exe+'.exe'),'--version'],check=True)
if __name__=='__main__':main()

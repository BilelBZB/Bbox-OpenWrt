from recipe import *
import json
def feeds():
    extra={}
    for n,m in json.loads(P('sources.lock').read_text())['files'].items():
        if n.endswith('.adb'):
            key=n.split('.')[0]+'/packages.adb'
        elif n.endswith('.apk') and n!='static.apk':
            key=('kmods/' if n.startswith('kmod-') else 'base/')+n
        else:continue
        b=P('cache',n).read_bytes()
        if digest(b)!=m['sha256']:raise ValueError(n)
        extra['repo/'+key]=b
    extra['repo/feeds']=b'/repo/base/packages.adb\n/repo/kmods/packages.adb\n'
    return extra
if __name__=='__main__':
    batch(P('tests/extra.sh').read_text(),{**payload(),**feeds()},'extra')

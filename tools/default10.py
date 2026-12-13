from image10 import *
from state_disk import new_disk,attach
def main():
    report,_,copies=inspect()
    for mode,path in copies.items():
        v=VM('clean10-'+mode,attach(new_disk()),path)
        try:
            verify(P(v.log.name).read_text().splitlines()[0])
            log=v.wait(b'LAB_READY',360)
        finally:v.close()
        print(log[-340:],flush=True)
        assert f'mana-events active={mode} pid=' in log and 'OBSERVER_READY' in log
        assert '"transaction": "CONFIRMED"' in log and '"dhcp": "off"' in log
        assert 'OBSERVER_UNAVAILABLE' not in log
        report['modes'][mode]['log']=sha(v.log.name)
    P('docs/clean10.json').write_text(json.dumps(report,indent=2)+'\n',newline='\n')
if __name__=='__main__':
    from active10 import active
    with active():main()

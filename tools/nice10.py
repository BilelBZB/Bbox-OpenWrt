"""Diagnostic only. Isolated procd priority experiment, never in the release image."""
from paired10 import evaluate,run,extend,ORDERS,P,time,json
from active10 import active
def variant(data,s=None):
    extend(data,s)
    if s is not None:
        return
    rust=data['etc/mana-events.policy'].endswith(b'engine=rust\n')
    init='etc/rc.d/S11mana-install'
    start=b'/etc/init.d/mana-events start'
    assert data[init].count(start)==1
    if rust:
        data[init]=data[init].replace(start,b"""sed -i '/procd_open_instance/a procd_set_param nice 5' /etc/init.d/mana-events
"""+start)
    check=b"""test "$(awk '{print $19}' /proc/"$pid"/stat)" = """+(b'5' if rust else b'0')
    path='etc/rc.local'
    data[path]=data[path].replace(b'sleep 4',b'sleep 4\n'+check)
def main():
    if not __debug__:raise ValueError('enable assertions')
    rows=[]
    archive=P('reports')/f'nice10-{time.time_ns()}.json'
    for k in ORDERS[0]:
        rows.append(run('ucode' if k=='A' else 'rust',variant,standard=True))
        archive.write_text(json.dumps(rows))
    result=evaluate(rows,0)
    print(result['gates'])
    P('docs/nice10.json').write_text(json.dumps(result,separators=(',',':'))+'\n',newline='\n')
if __name__=='__main__':
    with active():main()

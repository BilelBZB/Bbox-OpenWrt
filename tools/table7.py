"""Summarize measured trials only. Keep direction and queue separate."""
import json,statistics
from pathlib import Path
def render(data):
    lines=['| File | Sens | Mbit/s | RTT p50 / p95 / p99 ms | CPU routeur % | RSS Kio | Drops | Retrans. | ICMP perdus / envoyés |',
           '|---|---|---:|---|---:|---:|---:|---:|---:|']
    for mode in ('pfifo','fq_codel','cake','flow'):
        for direction in ('up','down'):
            rows=[r for r in data['runs'] if r['mode']==mode and r['direction']==direction]
            assert len(rows)==3
            def med(f):return statistics.median(f(r) for r in rows)
            rtt=' / '.join(str(med(lambda r:r['loaded'][k])) for k in ('p50','p95','p99'))
            values=[mode,direction,med(lambda r:r['mbps']),rtt,med(lambda r:r['router']['cpu_pct']),
                med(lambda r:r['router']['rss_services_kib']),sum(r['drops'] for r in rows),
                sum(r['sender']['retrans'] for r in rows),
                str(sum(r['lost'] for r in rows))+' / '+str(sum(r['sent'] for r in rows))]
            lines.append('| '+' | '.join(str(v) for v in values)+' |')
    return '\n'.join(lines)
if __name__=='__main__':print(render(json.loads(Path('docs/transit-r7.json').read_bytes())))

from qualify8 import load,sha,verify,P,dump
import re
logs={sha(p):p for p in P('reports').glob('paired12-*.log')}
def profile(i,r):
    b=logs[r['log_sha256']].read_text(errors='replace')
    verify(b.splitlines()[0])
    def mark(name):return float(re.search(r'\[\s*([\d.]+)\] '+name,b)[1])
    pre=mark('init: - preinit')
    init=mark('procd: - init')
    ready=r['ready_s']
    samples=r['rpc_us']
    return dict(serial=r['host']['serial'],schedstat=r['schedstat'],series=i+1,mode=r['mode'],log=r['log_sha256'],preinit=pre,procd=init,
        after_procd_s=round(ready-init,3),ready_s=ready,host_pct=round(r['host_cpu_pct'],1),
        qemu_s=round((r['qemu_user_us']+r['qemu_kernel_us'])/1e6,2),
        wall_s=round((r['host_end_ns']-r['host_start_ns'])/1e9,2),
        rpc_p95_ms=r['rpc']['p95']/1000,above_80ms=sum(x>80000 for x in samples),
        worker_rpc_ticks=r['worker_ticks'][6]-r['worker_ticks'][5])
rows=[profile(i,r) for i in range(2) for r in load(f'docs/series12-{i}.json')['rows']]
for r in rows:print(*[v for k,v in r.items() if k!='log'])
dump('boot12',rows)

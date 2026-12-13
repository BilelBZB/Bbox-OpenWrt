"""R5.2. Compare transparent Ethernet forwarding with and without the R3 guard."""
import json
import math
import re
import statistics
import time
from collections import Counter
from datetime import datetime, timezone
from struct import pack

from confinement import verify
from dhcp6 import AUTH, fixture, packet, request, v6
from lab import VM, P, digest, image, release, edition
from recipe import payload
from wire import Wire, capture, clients, dhcp, ip, tagged, udp

GUARD = P("packages/mana-diagnostics/files/usr/share/mana/guard.nft")
ORDER = "off on on off off on on off off on".split()
BATCH, ROUNDS, SIZE = 12, 12, 1000


def probes(index):
    """Emit unique DHCP fixtures. Each response has a matched control without filtering."""
    for vid in (0, 20, 30):
        for family in (4, 6):
            for role, ingress in enumerate((0, 1, 1, 0)):
                xid = bytes([index, vid, 4 * family + role])
                if family == 4:
                    if role == 0:
                        frame = dhcp(clients[0], 1)
                    else:
                        src = ip('198.18.0.99' if role == 2 else '198.18.0.2')
                        frame = dhcp(clients[0], 2, ip('198.18.0.150'), src=src)
                    frame = frame[:46] + b'P' + xid + frame[50:]
                else:
                    if role == 0:
                        frame = packet(request(1, xid))
                    else:
                        src = v6('fe80::99') if role == 2 else AUTH
                        frame = packet(fixture(2, xid), src)
                if role == 2:
                    frame = frame[:6] + bytes.fromhex('020000000091') + frame[12:]
                if role == 3:
                    # Use an unknown unicast destination on the opposite side.
                    # Local FDB filtering would otherwise mask the guard outcome.
                    frame = bytes.fromhex('020000000093020000000092') + frame[12:]
                yield ingress, tagged(frame, vid) if vid else frame, role < 2


def exercise(w, index, enabled, expected):
    for i, frame, permitted in probes(index):
        assert frame not in expected
        expected[frame] = (i, permitted or not enabled)
        w.s[i].send(frame)
    seen = Counter(w.frames(.30))
    for i, frame, permitted in probes(index):
        assert seen[1-i, frame] == int(permitted or not enabled), (index, i, permitted)


def quantile(values, q):
    return sorted(values)[math.ceil(q*len(values))-1]


def measure(w, index, direction, expected):
    """Host monotonic clock, complete one bridge crossing, no guest clock correlation."""
    src, dst = clients[::1 if direction == 0 else -1]
    addrs = [ip('198.18.0.100'), ip('198.18.0.101')]
    frames = []
    for n in range(BATCH * (ROUNDS+1)):
        data = pack('!4sBBH', b'PATH', index, direction, n).ljust(SIZE, b'.')
        f = udp(src, addrs[direction], addrs[1-direction], 4020, 4030, data, dst)
        frames.append(tagged(f, 20))
    latencies = []
    for batch in range(ROUNDS+1):
        sent = {}
        if batch == 1:
            start = time.perf_counter_ns()
        for f in frames[batch*BATCH:(batch+1)*BATCH]:
            expected[f] = (direction, True)
            sent[f] = time.perf_counter_ns()
            w.s[direction].send(f)
        for j, reply in w.frames(1):
            if reply in sent:
                stamp = time.perf_counter_ns()
                assert j != direction
                elapsed = stamp-sent.pop(reply)
                if batch:
                    latencies.append(elapsed/1000)
                if not sent:
                    break
        if sent:
            raise TimeoutError((index, direction, len(sent)))
    duration = stamp-start
    assert len(latencies) == ROUNDS * BATCH
    return dict(direction=f'eth{direction}-eth{1-direction}', packets=len(latencies),
                duration_ms=duration/1e6, payload_mbps=SIZE*len(latencies)*8000/duration,
                p50_us=statistics.median(latencies), p95_us=quantile(latencies, .95),
                p99_us=quantile(latencies, .99), lost=0)


def summary(rows):
    out = {}
    for direction in ('eth0-eth1', 'eth1-eth0'):
        out[direction] = {}
        for mode in ('off', 'on'):
            samples = [r for r in rows if r['direction'] == direction and r['guard'] == mode]
            assert len(samples) == 5
            values = {}
            for key in ('payload_mbps', 'p50_us', 'p95_us', 'p99_us'):
                a = [r[key] for r in samples]
                values[key] = dict(median=statistics.median(a), p95=quantile(a, .95),
                                   sample_variance=statistics.variance(a))
            out[direction][mode] = values
    return out


class Console:
    def __init__(self, vm):
        self.vm = vm
        self.buffer = b''

    def until(self, text, timeout=40):
        end = time.monotonic()+timeout
        marker = text.encode()+b'\n'
        while marker not in self.buffer:
            chunk = self.vm.q.get(timeout=max(0, end-time.monotonic()))
            if chunk:
                self.buffer += chunk.replace(b'\r', b'')
            if not chunk or b'PATH_ERROR' in self.buffer:
                raise RuntimeError(self.buffer[-1200:])
        data, _, self.buffer = self.buffer.partition(marker)
        return data.decode(errors='replace')


def counters(log, times):
    guard = log.split('table netdev mana_guard {')[1].split('table inet')[0]
    hits = re.findall(r'udp sport (67|547) udp dport \d+ counter packets (\d+) bytes \d+ (accept|drop)', guard)
    for family in ('67', '547'):
        for action in ('accept', 'drop'):
            total = sum(int(n) for f, n, a in hits if f == family and a == action)
            assert total == times * (3 if action == 'accept' else 6), guard


def run(w, v):
    console = Console(v)
    info = console.until('PATH_LISTEN', 360)
    assert digest(GUARD.read_bytes()) in info
    refused = dict(re.findall(r'(CHECK_RC|APPLY_RC)=(\d+)', info))
    assert len(refused) == 2 and all(int(rc)>0 for rc in refused.values())
    bridge = re.search(r'BRIDGE_HOOK=([01])', info)[1] == '1'
    expected = {}
    if release=='r7':assert bridge
    exercise(w, 1, True, expected)
    if release=='r7':
        console.until('PATH_CRASHED')
        start=time.monotonic()
        exercise(w, 13, True, expected)
        assert time.monotonic()-start<1.8
        console.until('PATH_DOWN_END')
    removed=console.until('PATH_REMOVED')
    if release=='r7':assert 'PASS_RESPAWN' in removed
    exercise(w, 2, True, expected)
    rows = []
    for i, mode in enumerate(ORDER, 1):
        before = console.until(f'PATH_START_{i}_{mode}')
        if i == 1:
            counters(before, 3 if release=="r7" else 2)
            observed = {}
            for family in (['inet', 'bridge'] if bridge else ['inet']):
                table = before.split('table '+family+' path_audit {')[1]
                observed[family] = int(re.search(r'counter packets (\d+)', table)[1])
            print('forward hook counts', observed, flush=True)
            assert observed['inet'] == 0
            if release=='r7':assert observed['bridge']==18
        start = time.monotonic()
        exercise(w, i+2, mode == 'on', expected)
        for direction in ((0, 1) if i % 2 else (1, 0)):
            rows.append(dict(index=i, guard=mode, **measure(w, i, direction, expected)))
        assert time.monotonic()-start < 3, 'guest window too short for this host'
        after = console.until(f'PATH_END_{i}')
        if mode == 'on':
            counters(after, 1)
        print(i, mode, [round(x['payload_mbps'], 2) for x in rows[-2:]], flush=True)
    console.until('PATH_DONE')
    evidence = dict(refused=refused, bridge_hook=bridge, forward_hits=observed,
                    collector='crash, respawn, removal' if release=='r7' else 'test ubus listener removed after first matrix',
                    flow_offloading=False, flow_offloading_hw=False,
                    samples=rows, summary=summary(rows))
    return expected, evidence


def main():
    if not __debug__:
        raise RuntimeError('Assertions required')
    started = datetime.now(timezone.utc).isoformat()
    target = P('build/pathbench-'+str(time.time_ns())+'.cpio.gz')
    extra = payload()
    if edition not in ('r10','r11','r12') and release in ('r6','r7'):extra['etc/mana-observe']=b'1'
    extra['etc/rc.local'] = P('tests/pathbench.sh').read_bytes()
    if release=='r7':
        from extra import feeds
        from trust import check,BRIDGE,ROOT
        check()
        extra.update(feeds())
        extra['repo/kmods/'+P(BRIDGE).name]=(ROOT/'bridge.apk').read_bytes()
        extra['etc/bridge-test']=b'1'

    image(extra, target)
    w = Wire()
    w.args = [x.replace('file=reports/port', 'file=reports/pathbench-port') for x in w.args]
    paths = [P(x.split('file=')[1]) for x in w.args if 'file=reports/' in x]
    v = VM('pathbench', w.args, target)
    print(v.log.name, flush=True)
    try:
        verify(P(v.log.name).read_text(errors='replace').splitlines()[0])
        expected, report = run(w, v)
    finally:
        v.close()
        for sock in w.s:
            sock.close()
    captures = [Counter(capture(p)) for p in paths]
    for f, (i, passed) in expected.items():
        assert captures[i][f] == 1 and captures[1-i][f] == int(passed)
    assert len(expected) == (13 if release=="r7" else 12)*24 + 20*BATCH*(ROUNDS+1)
    files = [P('tools/pathbench.py'), P('tests/pathbench.sh'), GUARD, target, P(v.log.name),
             P('cache/kernel.bin'), P('cache/root.tar.gz'), P('cache/qemu/qemu-system-x86_64.exe'),
             *paths, *[P('artifacts',edition,'packages')/P(k).name for k in extra if k.startswith('mana/') and k.endswith('.apk')]]
    if release=='r7':files.append(ROOT/'bridge.apk')
    report.update(status='PASS', command='python -B tools/pathbench.py', started=started,
                  finished=datetime.now(timezone.utc).isoformat(), exit_code=0,
                  hardware_tested=False, flash_allowed=False, synthetic_dhcp=312 if release=="r7" else 288,
                  pcap_verified=len(expected), payload_bytes=SIZE, batch=BATCH, rounds=ROUNDS,
                  warmup_batches=1, repetitions_per_mode=5,
                  sha256={p.as_posix():digest(p.read_bytes()) for p in files})
    path = P('reports/pathbench-'+str(time.time_ns())+'.json')
    path.write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    print('PASS R5.2', path, digest(path.read_bytes()))


if __name__ == '__main__':
    main()

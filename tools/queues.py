"""QEMU experiment with a common TBF shaper and a distinct native baseline."""
import json
import re
import statistics
import math
import time
from pathlib import Path
from datetime import datetime, timezone

from confinement import verify
from extra import feeds
from lab import image, VM, digest
from recipe import payload
from wire import port


def call(vm, cmd):
    # Keep one write below the emulated UART FIFO threshold including newline.
    wire = 'fq' if cmd == 'fq_codel' else cmd
    if len(wire) > 6:
        raise ValueError(wire)
    vm.p.stdin.write((wire+'\n').encode())
    vm.p.stdin.flush()


def wait(vm):
    data = vm.wait(b'QUEUE_DONE', 120)
    if 'QUEUE_ERROR' in data:
        raise RuntimeError(data[-900:])
    return data


def command(vm, cmd):
    call(vm, cmd)
    return wait(vm)


def counters(log):
    names, values = re.findall(r'^Tcp: (.+)', log, re.M)
    return dict(zip(names.split(), map(int, values.split())))


def distribution(values):
    ordered = sorted(values)
    ranks = {f'p{q}': ordered[math.ceil(q*len(values)/100)-1] for q in (50, 95, 99)}
    return dict(n=len(values), **ranks, variance=round(statistics.pvariance(values), 5))


def rtt(text):
    counts = re.findall(r'(\d+) packets transmitted, (\d+) packets received', text)
    sent = sum(int(t) for t, _ in counts)
    received = sum(int(r) for _, r in counts)
    times = [float(t) for t in re.findall(r'time[<=]([\d.]+) ms', text)]
    if not times or len(times) != received:
        raise ValueError('incomplete ping output')
    jitter = [abs(b-a) for a, b in zip(times, times[1:])]
    return dict(sent=sent, lost=sent-received, samples_ms=times,
                jitter_ms=round(statistics.mean(jitter), 3) if jitter else None)


def cpu(log):
    line = re.search(r'^cpu +(.+)', log, re.M).group(1)
    return list(map(int, line.split()[:8]))


def qdisc(log, mode):
    heads = re.findall(r'^qdisc (\w+) (.+)', log, re.M)
    if mode == 'native':
        if [x[0] for x in heads] != ['fq_codel']:
            raise ValueError(heads)
    elif [x[0] for x in heads] != ['tbf', mode] or 'rate 4Mbit' not in heads[0][1]:
        raise ValueError(heads)
    return tuple(map(int, re.findall(r'Sent (\d+) bytes \d+ pkt \(dropped (\d+)', log)[-1]))


def measure(sender, receiver, mode):
    start = datetime.now(timezone.utc).isoformat()
    qdisc(command(sender, mode), mode)
    idle = rtt(command(receiver, 'idle'))
    first = command(sender, 'start')
    log = command(receiver, 'run')
    last = command(sender, 'final')
    probes = command(receiver, 'probes')
    if mode != 'native':
        qdisc(command(sender, 'clear'), 'native')
    flows, cs = map(int, re.search(r'RESULT (\d+) (\d+)', log).groups())
    before, dropped = qdisc(first, mode)
    after, total = qdisc(last, mode)
    if after-before < flows*1048576 or cs < 200:
        raise ValueError('missing TCP data on expected qdisc')
    ticks = [b-a for a, b in zip(cpu(first), cpu(last))]
    busy = 100*(1-(ticks[3]+ticks[4])/sum(ticks))
    rate = 8*1048576*flows/(cs*10000)
    return dict(utc=start, connections=flows, duration_s=cs/100, goodput_mbit_s=round(rate, 4),
                idle=idle, loaded=rtt(probes), sender_ticks=ticks, busy_pct=round(busy, 3),
                cpu_pct_per_mbit_s=round(busy/rate, 4), drops=total-dropped, tx_bytes=after-before,
                retransmissions=counters(last)['RetransSegs']-counters(first)['RetransSegs'])


def aggregate(rows):
    groups = []
    for mode in MODES:
        for direction in ['up', 'down']:
            runs = [r for r in rows if r['mode'] == mode and r['direction'] == direction]
            if len(runs) != 5:
                raise ValueError('incomplete series')
            summary = dict(mode=mode, direction=direction)
            for field in ['goodput_mbit_s', 'cpu_pct_per_mbit_s', 'busy_pct']:
                summary[field] = distribution([r[field] for r in runs])
            for phase in ['idle', 'loaded']:
                probes = [r[phase] for r in runs]
                summary[phase] = dict(rtt_ms=distribution([v for p in probes for v in p['samples_ms']]),
                                      sent=sum(p['sent'] for p in probes), lost=sum(p['lost'] for p in probes),
                                      jitter_ms=distribution([p['jitter_ms'] for p in probes if p['jitter_ms'] is not None]))
            for field in ['drops', 'retransmissions']:
                summary[field] = sum(r[field] for r in runs)
            groups.append(summary)
    return groups


MODES = ['native', 'pfifo', 'fq_codel', 'cake']


def run():
    ident = 'queues-'+str(time.time_ns())
    boot = Path('build', ident+'.cpio.gz')
    image({**payload(), **feeds(), 'etc/rc.local': Path('tests/queues.sh').read_bytes(),
           'etc/inittab': b'::sysinit:/etc/init.d/rcS S boot\n::shutdown:/etc/init.d/rcS K shutdown\n'}, boot)
    a, b = port(), port()
    x, y = a.getsockname()[1], b.getsockname()[1]
    a.close()
    b.close()
    guests, files, results = [], [], []
    try:
        for i, (name, src, dst) in enumerate([('left', x, y), ('right', y, x)]):
            capture = Path('reports', ident+'-'+name+'.pcap')
            args = ['-netdev', f'dgram,id=p0,local.type=inet,local.host=127.0.0.1,local.port={src},remote.type=inet,remote.host=127.0.0.1,remote.port={dst}',
                    '-device', f'virtio-net-pci,netdev=p0,mac=52:54:00:18:88:0{i+1}',
                    '-object', f'filter-dump,id=d0,netdev=p0,file={capture.as_posix()},maxlen=96']
            verify('-nic none '+' '.join(args))
            vm = VM('queues-'+name, args, boot, name)
            guests.append(vm)
            files.extend([Path(vm.log.name), capture])
        for vm in guests:
            data = vm.wait(b'QUEUE_READY', 300)
            if 'QUEUE_ERROR' in data:
                raise RuntimeError(data[-900:])
            if 'QOSIFY_ABSENT' not in data:
                raise RuntimeError('check qosify installation')
        for rep in range(6):
            order = MODES[rep%4:] + MODES[:rep%4]
            for mode in order:
                for i in ([0, 1] if rep%2 == 0 else [1, 0]):
                    direction = ['up', 'down'][i]
                    row = dict(direction=direction, repetition=rep, mode=mode,
                               **measure(guests[i], guests[1-i], mode))
                    results.append(row)
                    print(rep, mode, direction, row['goodput_mbit_s'], row['loaded']['sent'], flush=True)
        groups = aggregate(results[8:])
    finally:
        for vm in guests:
            vm.close()
        inputs = [Path(p) for p in ['tests/queues.sh', 'tools/queues.py', 'tools/lab.py',
                                    'tools/extra.py', 'tools/recipe.py', 'sources.lock', 'docs/cake-r3.json']]
        inputs.extend(Path('artifacts/r3/packages').glob('*-r3.apk'))
        record = dict(command='python -B tools/queues.py', warmup=results[:8], runs=results[8:],
                      sources={p.as_posix():digest(p.read_bytes()) for p in inputs},
                      evidence={f.as_posix():digest(f.read_bytes()) for f in [boot, *files] if f.exists()})
        if 'groups' in locals():
            record.update(groups=groups, result='PASS', rc=0)
        else:
            record.update(result='FAIL', rc=1)
        Path('reports', ident+'.json').write_text(json.dumps(record, separators=(',', ':'))+'\n')
    print('PASS QUEUES', ident)


if __name__ == '__main__':
    run()

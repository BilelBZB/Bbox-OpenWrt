"""TCP goodput and ICMP latency on a private pair of OpenWrt guests."""
import json
import re
import statistics
from concurrent.futures import ThreadPoolExecutor
import time
from pathlib import Path
from datetime import datetime, timezone

from confinement import verify
from extra import feeds, payload, image, VM, digest
from wire import port


def call(vm, cmd):
    vm.p.stdin.write((cmd+'\n').encode())
    vm.p.stdin.flush()


def wait(vm):
    data = vm.wait(b'CAKE_DONE', 120)
    if 'CAKE_ERROR' in data:
        raise RuntimeError(data[-900:])
    return data


def command(vm, cmd):
    call(vm, cmd)
    return wait(vm)


def counters(log):
    names, values = re.findall(r'^Tcp: (.+)', log, re.M)
    return dict(zip(names.split(), map(int, values.split())))


def rtt(text):
    sent, received = re.search(r'(\d+) packets transmitted, (\d+) packets received', text).groups()
    values = [float(t) for t in re.findall(r'time[<=]([\d.]+) ms', text)]
    assert len(values) == int(received) and values
    return dict(sent=int(sent), lost=int(sent)-len(values), mean_ms=round(statistics.mean(values), 3),
                max_ms=max(values), samples_ms=values)


def measure(sender, receiver, mode):
    start = datetime.now(timezone.utc).isoformat()
    first = command(sender, mode)
    assert ('qdisc cake' in first) == (mode != 'none'), first
    call(receiver, 'run')
    samples = []
    with ThreadPoolExecutor(1) as pool:
        future = pool.submit(wait, receiver)
        while not future.done():
            time.sleep(0.35)
            samples.append(command(sender, 'sample'))
        log = future.result()
    print(log[-900:], flush=True)
    last = command(sender, 'final')
    initial, final = counters(first), counters(last)
    before, during = log.split('LOAD')
    flows, cs = map(int, re.search(r'RESULT (\d+) (\d+)', during).groups())
    backlogs = [int(x) for sample in samples for x in re.findall(r'backlog \S+ (\d+)p', sample)]
    drops = re.findall(r'dropped (\d+)', last)
    assert backlogs and drops, last
    return dict(utc=start, rate_mbit=mode, consecutive_connections=flows, duration_s=cs/100,
                goodput_mbit_s=round(8*1048576*flows/(cs*10000), 3),
                idle=rtt(before), loaded=rtt(during),
                retransmissions=final['RetransSegs']-initial['RetransSegs'],
                drops=int(drops[0])-int(re.findall(r'dropped (\d+)', first)[0]), peak_backlog_packets=max(backlogs), samples=len(samples))


def run():
    ident = 'cake-'+str(time.time_ns())
    boot = Path('build', ident+'.cpio.gz')
    image({**payload(), **feeds(), 'etc/rc.local': Path('tests/cake.sh').read_bytes(),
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
            vm = VM('cake-'+name, args, boot, name)
            guests.append(vm)
            files.extend([Path(vm.log.name), capture])
        for vm in guests:
            data = vm.wait(b'CAKE_READY', 300)
            if 'CAKE_ERROR' in data:
                raise RuntimeError(data[-900:])
        for rep in [1, 2]:
            for mode in (['none','4','2'] if rep == 1 else ['2','4','none']):
                for i, direction in enumerate(['up','down']):
                    row = dict(direction=direction, repetition=rep, **measure(guests[i], guests[1-i], mode))
                    results.append(row)
                    print(row, flush=True)
                    command(guests[i], 'none')
    finally:
        for vm in guests:
            vm.close()
        Path('reports', ident+'.json').write_text(json.dumps(dict(
            method=dict(guest='OpenWrt 25.12.6 x86-64 QEMU TCG 384MiB each', mtu=1500,
                        traffic='wget from uhttpd via virtio QEMU loopback datagram',
                        direction='up left->right, down right->left', concurrent_tcp=1,
                        payload_bytes_per_connection=1048576, minimum_duration_s=4,
                        icmp_bytes=56, interval_s=1, snaplen=96,
                        script_sha256=digest(Path('tests/cake.sh').read_bytes())),
            runs=results, evidence={
            f.as_posix():digest(f.read_bytes()) for f in files if f.exists()}), indent=2))
    print('PASS CAKE', ident)


if __name__ == '__main__':
    run()

"""DHCPv6 IA_NA interoperability and netdev tests on two QEMU datagram links."""
import re
from struct import pack, unpack
from lab import P, VM, image, digest
from recipe import payload
from wire import Wire, clients, capture
from segments import v6, vlan, ip6

C, S = clients
CLIENT = v6('fe80::a1')
AUTH = v6('fe80::2')
GROUP = v6('ff02::1:2')
MULTI = bytes.fromhex('333300010002')
CID, SID = (pack('!HH', 3, 1) + m for m in clients)
IAID = pack('!I', 17)
NAMES = {1:'SOLICIT', 2:'ADVERTISE', 3:'REQUEST', 5:'RENEW', 6:'REBIND', 7:'REPLY'}


def opt(code, data):
    return pack('!HH', code, len(data)) + data


def options(data):
    out = {}
    while data:
        if len(data) < 4:
            raise ValueError('truncated DHCPv6 option header')
        code, size = unpack('!HH', data[:4])
        if size > len(data)-4 or code in out:
            raise ValueError('truncated or duplicate DHCPv6 option')
        out[code] = data[4:4+size]
        data = data[4+size:]
    return out


def request(kind, xid, sid=None, lease=None):
    msg = bytes([kind]) + xid + opt(1, CID) + opt(8, bytes(2))
    if kind in (3, 5):
        msg += opt(2, sid)
    ia = IAID + bytes(8)
    if lease is not None:
        ia += opt(5, lease[:16] + bytes(8))
    return msg + opt(3, ia)


def validate(data, kind, xid, sid=None, lease=None):
    if data[:4] != bytes([kind])+xid:
        raise ValueError('unexpected type or transaction')
    o = options(data[4:])
    if o.get(1) != CID or not o.get(2) or (sid and o[2] != sid):
        raise ValueError('wrong client or server')
    if 13 in o and o[13][:2] != bytes(2):
        raise ValueError('negative status')
    ia = o.get(3, b'')
    if ia[:4] != IAID or len(ia) < 12:
        raise ValueError('wrong IA_NA')
    sub = options(ia[12:])
    addr = sub.get(5, b'')
    if len(addr) < 24 or (lease and addr[:16] != lease[:16]):
        raise ValueError('missing or changed lease')
    preferred, valid = unpack('!II', addr[16:24])
    if not 0 < preferred <= valid or (13 in sub and sub[13][:2] != bytes(2)):
        raise ValueError('invalid lease')
    return o[2], addr


def packet(data, source=None):
    mac, to, src, dst, ports = (S, C, source, CLIENT, (547, 546)) if source else (C, MULTI, CLIENT, GROUP, (546, 547))
    return ip6(mac, to, src, dst, 17, pack('!HHHH', *ports, 8+len(data), 0)+data)


def active(w):
    sid = lease = None
    for kind in (1, 3, 5, 6):
        xid = bytes([0x41, 0x11, kind])
        w.s[0].send(packet(request(kind, xid, sid, lease)))
        for i, f in w.frames(6):
            if i or f[12:14] != b'\x86\xdd':
                continue
            if f[20] == 58 and f[54] == 135 and f[62:78] == CLIENT:
                na = bytes.fromhex('8800000060000000') + CLIENT + b'\x02\x01' + C
                w.s[0].send(ip6(C, f[6:12], CLIENT, f[22:38], 58, na))
            if f[20] == 17 and f[54:58] == pack('!HH', 547, 546):
                assert f[38:54] == CLIENT
                sid, lease = validate(f[62:], 2 if kind == 1 else 7, xid, sid, lease)
                assert lease[:8] == v6('fd42:18::')[:8]
                print('PASS odhcpd', NAMES[kind], NAMES[f[62]], flush=True)
                break
        else:
            raise TimeoutError(NAMES[kind])


def fixture(kind, xid, sid=SID, negative=False):
    data = bytes([kind]) + xid + opt(1, CID) + opt(2, sid)
    if negative:
        return data + opt(13, pack('!H', 2))  # NoAddrsAvail
    addr = v6('fd42:18::42') + pack('!II', 600, 900)
    return data + opt(3, IAID + pack('!II', 300, 450) + opt(5, addr))


def bridge(w):
    # The fixture and client exchange real frames via the guest's bridge.
    # No VLAN termination here. Segment routing is exercised by segments.py.
    list(w.frames(.2))
    probes = []
    for vid in (0, 20, 30):
        def send(i, frame, blocked=False):
            f = vlan(frame, vid) if vid else frame
            w.s[i].send(f)
            probes.append((i, f, blocked))
            for j, received in w.frames(.4 if blocked else 3):
                u = received[:12]+received[16:] if received[12:14] == b'\x81\x00' else received
                if u[12:14] != b'\x86\xdd':
                    continue
                if u == frame:
                    assert received == f and j != i and not blocked, ('wrong path', vid, j)
                    return u
                if (u[20] == 17 and u[54:56] == pack('!H', 547)) or (u[20] == 58 and u[54] == 134):
                    raise AssertionError('unexpected local DHCPv6 or RA')
            if not blocked:
                raise TimeoutError((i, vid, f.hex()))

        sid = lease = None
        for kind in (1, 3, 5, 6):
            xid = bytes([0x42, vid, kind])
            q = send(0, packet(request(kind, xid, sid, lease)))[62:]
            assert q[:4] == bytes([kind])+xid
            assert options(q[4:]).get(2) == (SID if kind in (3, 5) else None)
            reply = 2 if q[0] == 1 else 7
            answer = send(1, packet(fixture(reply, q[1:4]), AUTH))
            sid, lease = validate(answer[62:], reply, xid, sid, lease)
        # Client rejects invalid responses even on the approved path.
        xid = bytes([0x43, vid, 3])
        send(0, packet(request(3, xid, sid, lease)))
        for data in (fixture(7, xid, negative=True), fixture(7, bytes(3)),
                     fixture(2, xid), fixture(7, xid, CID)):
            received = send(1, packet(data, AUTH))
            try:
                validate(received[62:], 7, xid, sid, lease)
            except ValueError:
                continue
            raise AssertionError('invalid answer accepted')
        send(1, packet(fixture(7, xid), v6('fe80::99')), blocked=True)
        send(0, packet(fixture(7, xid), AUTH), blocked=True)
        # No upstream response for this SOLICIT. The local service must be silent.
        send(0, packet(request(1, bytes([0x44, vid, 1]))))
        for _, observed in w.frames(.8):
            u = observed[:12]+observed[16:] if observed[12:14] == b'\x81\x00' else observed
            if u[12:14] == b'\x86\xdd' and u[20] == 17 and u[54:56] == pack('!H', 547):
                raise AssertionError('DHCPv6 answered during 800 ms silent window')
        # Exercise ICMPv6 independently of the UDP guard.
        rs = bytes.fromhex('8500000000000000') + b'\x01\x01' + C
        send(0, ip6(C, bytes.fromhex('333300000002'), CLIENT, v6('ff02::2'), 58, rs))
        ra = bytes.fromhex('86000000400000000000000000000000') + b'\x01\x01' + S
        send(1, ip6(S, C, AUTH, CLIENT, 58, ra))
        ns = bytes.fromhex('8700000000000000') + AUTH + b'\x01\x01' + C
        send(0, ip6(C, bytes.fromhex('3333ff000002'), CLIENT, v6('ff02::1:ff00:2'), 58, ns))
        na = bytes.fromhex('8800000060000000') + AUTH + b'\x02\x01' + S
        send(1, ip6(S, C, AUTH, CLIENT, 58, na))
        print('PASS bridge', vid, 'SOLICIT/ADVERTISE/REQUEST/REPLY, renew, rebind, 4 rejects, 800ms timeout, 2 drops, RS/RA and NS/NA', flush=True)
    return probes


def counts(stats):
    for action, expected in [('accept', [24]), ('drop', [3, 3])]:
        hits = re.findall(r'udp sport 547 udp dport 546 counter packets (\d+) bytes \d+ '+action, stats)
        assert list(map(int, hits)) == expected, (action, hits)


def test():
    w = Wire()
    w.args = [x.replace('file=reports/port', 'file=reports/dhcp6-port') for x in w.args]
    extra = payload()
    extra['etc/rc.local'] = P('tests/dhcp6.sh').read_bytes()
    guard_hash = digest(P('packages/mana-diagnostics/files/usr/share/mana/guard.nft').read_bytes())
    print('guard sha256', guard_hash, flush=True)
    target = P('build/dhcp6-r3.cpio.gz')
    image(extra, target)
    v = VM('dhcp6', w.args, target)
    print(v.log.name, flush=True)
    try:
        v.wait(b'V6_ACTIVE', 360)
        active(w)
        info = v.wait(b'V6_BRIDGE', 180)
        assert guard_hash in info, 'stale guard package'
        probes = bridge(w)
        stats = v.wait(b'V6_END', 100)
        print(stats[-1400:])
        counts(stats)
    finally:
        v.close()
        for s in w.s:
            s.close()
    captures = [capture(P(x.split('file=')[1])) for x in w.args if 'file=reports/' in x]
    assert len(captures) == 2
    for i, f, blocked in probes:
        assert captures[i].count(f) == 1
        assert captures[1-i].count(f) == int(not blocked)
    print('PASS both PCAPs', len(probes), 'probes; counters and paths verified')


if __name__ == '__main__':
    test()

"""Run headless Chromium against uhttpd via a single isolated QEMU Ethernet port.

Only a connected UDP loopback socket is opened. No TAP, listener, host proxy,
user-mode networking or capture. Browser traffic reaches this helper by stdio.
"""
import base64
import http.client
import io
import json
import os
from pathlib import Path
import secrets
import socket
import struct
import subprocess
import time
from urllib.parse import urlsplit

from lab import VM, image
from recipe import payload
from state_disk import new_disk, attach
from confinement import verify

guest = socket.inet_aton('198.19.90.1')
client = socket.inet_aton('198.19.90.2')
dst = bytes.fromhex('525400180001')
src = bytes.fromhex('0200000000a1')


def checksum(data):
    data += bytes(len(data) % 2)
    value = sum(struct.unpack(f'!{len(data)//2}H', data))
    while value >> 16:
        value = (value & 65535) + (value >> 16)
    return 65535 - value


def local():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(('127.0.0.1', 0))
    return s


class Guest:
    def __init__(self, disk):
        self.channel = local()
        with local() as peer:
            port = peer.getsockname()[1]
        self.channel.connect(('127.0.0.1', port))
        self.channel.settimeout(35)
        self.sport = 20000
        link = ['-netdev', f'dgram,id=p0,local.type=inet,local.host=127.0.0.1,local.port={port},'
                f'remote.type=inet,remote.host=127.0.0.1,remote.port={self.channel.getsockname()[1]}',
                '-device', 'virtio-net-pci,netdev=p0,mac=52:54:00:18:00:01']
        self.pin = secrets.token_hex(24)
        hashed = subprocess.check_output(['openssl', 'passwd', '-6', '-stdin'],
                                         input=(self.pin+'\n').encode()).strip()
        assert hashed.startswith(b'$6$')
        extra = payload()
        extra['etc/mana-persistent'] = b'3'
        extra['etc/rc.local'] = Path('tests/browser.sh').read_bytes().replace(b'@CRYPT@', hashed)
        extra['www/cgi-bin/check'] = Path('tests/browser-check.sh').read_bytes()
        target = Path('build') / f'browser-{disk.stem}.cpio.gz'
        image(extra, target)
        self.vm = VM('browser', link + attach(disk), target)
        try:
            self.vm.wait(b'BROWSER_READY', 240)
            verify(Path(self.vm.log.name).read_bytes().splitlines()[0].decode())
            print('Ready', self.vm.log.name, flush=True)
        except BaseException:
            self.close()
            raise

    def close(self):
        self.vm.close()
        self.channel.close()

    def http(self, message):
        """One short HTTP/1.0 connection per request, no retransmission of POST."""
        self.sport += 1
        seq = secrets.randbelow(2**30)
        ack = 0

        def send(flags, data=b''):
            nonlocal seq
            tcp = struct.pack('!HHIIHHHH', self.sport, 80, seq, ack, 0x5000 | flags, 32768, 0, 0) + data
            check = checksum(client + guest + struct.pack('!HH', 6, len(tcp)) + tcp)
            tcp = tcp[:16] + struct.pack('!H', check) + tcp[18:]
            ip = struct.pack('!BBHHHBBH4s4s', 69, 0, 20 + len(tcp), self.sport, 0, 64, 6, 0, client, guest)
            ip = ip[:10] + struct.pack('!H', checksum(ip)) + ip[12:]
            self.channel.send(dst + src + b'\x08\x00' + ip + tcp)
            seq += len(data) + bool(flags & 3)

        send(2)
        buf = bytearray()
        end = time.monotonic() + 55
        while time.monotonic() < end:
            f = self.channel.recv(65535)
            if f[12:14] == b'\x08\x06' and f[38:42] == client:
                self.channel.send(dst + src + f[12:20] + b'\0\x02' + src + client + dst + guest + bytes(18))
                continue
            if (f[:12] != src + dst or f[23] != 6 or f[26:34] != guest + client or
                    f[34:38] != struct.pack('!HH', 80, self.sport)):
                continue
            n, corr = struct.unpack('!II', f[38:46])
            flags = f[47]
            if flags & 4:
                raise RuntimeError('uhttpd reset')
            if flags & 2:
                assert corr == seq and flags & 16 and ack == 0
                ack = n + 1
                for pos in range(0, len(message), 1200):
                    send(24, message[pos:pos+1200])
                continue
            if n != ack:
                send(16)
                continue
            body = f[34 + 4*(f[46] >> 4):14 + int.from_bytes(f[16:18], 'big')]
            if body or flags & 1:
                buf.extend(body)
                ack = (n + len(body) + (flags & 1)) & 0xffffffff
                send(16 | (flags & 1))
            if flags & 1:
                return bytes(buf)
        raise TimeoutError('Incomplete uhttpd response')

    def request(self, req):
        path = urlsplit(req['url'])
        assert path.scheme == 'http' and path.netloc == '198.19.90.1'
        method = req['method']
        assert method in ('GET', 'POST')
        uri = path.path + ('?' + path.query if path.query else '')
        body = base64.b64decode(req['data'])
        headers = [f'{method} {uri} HTTP/1.0', 'Host: 198.19.90.1', 'Connection: close']
        for k, v in req['headers'].items():
            if k.lower() in ('cookie', 'content-type', 'referer', 'origin', 'accept', 'x-requested-with'):
                headers.append(k + ': ' + v)
        if method == 'POST':
            headers.append(f'Content-Length: {len(body)}')
        message = ('\r\n'.join(headers) + '\r\n\r\n').encode() + body
        raw = self.http(message)

        class Response:
            def makefile(self, *args):
                return io.BytesIO(raw)

        reply = http.client.HTTPResponse(Response())
        reply.begin()
        result = reply.read()
        print(method, 'rpc' if path.path.startswith('/ubus') else 'web', reply.status, len(result), flush=True)
        return {'status': reply.status,
                'headers': {k: v for k, v in reply.getheaders() if k.lower() not in
                            ('content-length', 'transfer-encoding', 'connection')},
                'body': base64.b64encode(result).decode()}


def main():
    if not __debug__:
        raise RuntimeError('Assertions required')
    env = os.environ.copy()
    env['UV_THREADPOOL_SIZE'] = '16'
    if not env.get('NODE_PATH'):
        env['NODE_PATH'] = str(Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules')
    disk = new_disk()
    vm = Guest(disk)
    try:
        proc = subprocess.Popen(['node', 'tests/browser.js'], env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        try:
            for line in proc.stdout:
                req = json.loads(line)
                if req == 'done-http':
                    vm.close()
                    proc.stdin.close()  # release the pending Windows stdin read
                    break
                if req == 'reboot':
                    vm.close()
                    vm = Guest(disk)
                    req = 'login'
                reply = vm.pin if req == 'login' else vm.request(req)
                proc.stdin.write(json.dumps(reply).encode()+b'\n')
                proc.stdin.flush()
            if proc.wait(timeout=115):
                raise RuntimeError('Browser assertions failed')
        finally:
            proc.stdin.close()
            if proc.poll() is None:
                proc.terminate()
                proc.wait()
    finally:
        vm.close()


if __name__ == '__main__':
    main()

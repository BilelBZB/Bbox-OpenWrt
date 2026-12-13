"""Local contract suite for the frozen r3 mana.network package, QEMU -nic none."""
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import time

from confinement import verify
from lab import VM, digest, image
from recipe import payload


def corpus():
    valid = dict(profile="lab", dns="198.18.0.3", dhcp="off")
    cases = {"malformed-truncated": b'{"profile":', "malformed-brace": b'{',
             "malformed-key": b'{"dns",1}'}
    for key, fields in {
        "empty": {}, "missing": {"profile": "bridge", "dhcp": "off"},
        "whitespace": {**valid, "profile": "lab "},
        "radio": {**valid, "profile": "ap"},
        "dns-collision": {**valid, "dns": "198.18.0.1"},
        "dns-outside": {**valid, "dns": "198.18.0.4"},
        "dns-range": {**valid, "dns": "198.18.0.256"},
        "dns-v6": {**valid, "dns": "::1"},
        "local-role": {**valid, "dhcp": "local"},
        "external-role": {**valid, "dhcp": "external"},
        "role-range": {**valid, "dhcp": "other"},
        "long-profile": {**valid, "profile": "x"*4096},
        "long-dns": {**valid, "dns": "0"*8192},
        "long-role": {**valid, "dhcp": "a"*4096},
    }.items():
        cases[key] = json.dumps(fields, separators=(",", ":")).encode()
    return cases


def now():
    return datetime.now(timezone.utc).isoformat()


def main(stage="r3"):
    if not __debug__:
        raise RuntimeError("Enable assertions")
    baseline = json.loads(Path("reports/tests.json").read_bytes())["verified_outputs"]
    if stage=='r4':
        from adaptive import extended
        extra=extended()
    else:
        extra = payload()
    packages = {Path(k).name: digest(b) for k, b in extra.items() if k.endswith(".apk")}
    if stage=="r3" and (len(packages) != 3 or any(baseline[k] != v for k, v in packages.items())):
        raise RuntimeError("Expected the three reviewed r3 packages")
    acl = Path("packages/mana-network/files/usr/share/rpcd/acl.d/mana-network.json")
    schema = {"read": ["status", "preview"], "write": ["apply", "confirm", "rollback", "restore"]}
    data = json.loads(acl.read_bytes())
    assert set(data) == {"mana-network"}
    rules = data["mana-network"]
    assert set(rules) == {"description", "read", "write"}
    for mode, methods in schema.items():
        assert rules[mode] == {"ubus": {"mana.network": methods}}
    cases = corpus()
    if stage!='r3':
        extra['etc/hardened']=b'1'
        valid=dict(profile='bridge',dns='198.18.0.2',dhcp='off')
        for k,fields in [('extra-key',dict(valid,unexpected=True)),('list',dict(valid,dns=[])),('number',dict(valid,dhcp=1))]:
            cases['malformed-'+k]=json.dumps(fields).encode()
        if stage in ('r6','r7'):
            if stage=='r7':
                for i,value in enumerate([None,True,{},['off'],0,-1,' '*1025,'x'*1024]):
                    for field in ('profile','dns','dhcp'):
                        obj={**valid,field:value}
                        cases['malformed-fuzz-'+field+str(i)]=json.dumps(obj).encode()
                for i,method in enumerate(['confirm','rollback','restore']):
                    cases['malformed-write-'+method]=json.dumps(dict(profile='lab')).encode()
            cases['malformed-session']=json.dumps(dict(valid,ubus_rpc_session='invalid')).encode()
        cases['malformed-size']=json.dumps(dict(valid,profile='z'*2048)).encode()
    extra.update({"cases/" + k: v for k, v in cases.items()})
    extra["etc/security-fixture"] = b"1"
    extra["tests/security.sh"] = Path("tests/security.sh").read_bytes()
    extra["etc/rc.local"] = b"#!/bin/sh\nexec sh /tests/security.sh >/dev/ttyS0 2>&1\n"
    target = Path("build") / f"security-{time.time_ns()}.cpio.gz"
    image(extra, target)
    start = now()
    vm = VM("security", target=target)
    log = Path(vm.log.name)
    print(log, flush=True)
    try:
        verify(log.read_bytes().splitlines()[0].decode())
        result = vm.wait(b"SECURITY_END", 900)
    finally:
        vm.close()
    lines = result.splitlines()
    markers = [line for line in lines if line.startswith(("RESULT ", "PASS "))]
    print(markers, flush=True)
    assert markers == ["PASS surface", "PASS acl", *[f"PASS round{n}" for n in range(1, 6)], "RESULT done 0"]
    observations = {}
    for name in cases:
        rows = [re.fullmatch(r"CASE ([1-5]) "+re.escape(name)+r" (\d+) (false|none)", line)
                for line in lines]
        rows = [m.groups() for m in rows if m]
        assert [x[0] for x in rows] == list("12345"), name
        assert len({x[1:] for x in rows}) == 1, name
        observations[name] = dict(exit_code=int(rows[0][1]), application_ok=(
            False if rows[0][2] == "false" else None), input_bytes=len(cases[name]))
    report = dict(schema=1, status="PASS", command="python -B tools/security.py "+stage, start=start,
                  finish=now(), exit_code=0, repetitions=5, isolated="QEMU TCG 384 MiB -nic none, OpenWrt 25.12.6 x86/64",
                  acl_decisions=26, cases=observations, negatives=len(cases)*5, packages=packages,
                  local_log=log.as_posix(), log_sha256=digest(log.read_bytes()),
                  sources={f: digest(Path(f).read_bytes()) for f in [
                      "tests/security.sh", "tools/security.py", acl.as_posix(), "tools/lab.py", "tools/recipe.py"]},
                  hardware_tested=False, flash_allowed=False)
    out = log.with_suffix(".json")
    out.write_text(json.dumps(report, indent=2) + "\n", newline="\n")
    print("PASS R4.3", out, digest(out.read_bytes()))


if __name__ == "__main__":
    import sys
    main(sys.argv[1] if len(sys.argv)>1 else "r3")

"""V3. Offline, read-only inspection. No device I/O, extraction, execution or flashing."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import struct
import tarfile
import zlib

BASE = Path(__file__).parent
DENY = {"hardware_tested": False, "flash_allowed": False}
IDENTITY = ("model", "revision", "arch", "abi", "board_id")


def inventory():
    return json.loads((BASE / "inventory.json").read_text(encoding="utf-8"))


def block_reasons(inv, manifest):
    reasons = ["V3_NO_FLASH"]
    for name in IDENTITY:
        entry = inv.get("fields", {}).get(name, {})
        value = entry.get("value")
        if not value or entry.get("verified_on_unit") is not True:
            reasons.append("UNKNOWN_" + name)
        if not manifest.get(name) or (value and manifest[name] != value):
            reasons.append("MISMATCH_" + name)
    for name in ("soc", "partition_map", "recovery", "image_format", "secure_boot",
                 "signature", "anti_rollback", "calibration"):
        entry = inv.get("fields", {}).get(name, {})
        if entry.get("value") is None or entry.get("verified_on_unit") is not True:
            reasons.append("UNVERIFIED_" + name)
    return reasons


def check_lab(path, manifest, trusted):
    """trusted comes from a separately checked local lock, never the artifact."""
    for key in ("target", "revision", "origin", "sha256", "size"):
        if not trusted.get(key) or manifest.get(key) != trusted[key]:
            raise ValueError("untrusted " + key)
    if trusted["target"] != "x86/64" or manifest.get("schema") != 1:
        raise ValueError("target or schema")
    if any(manifest.get(k) is not False for k in DENY):
        raise ValueError("unsafe flags")
    report = inspect_file(path)
    for key in ("size", "sha256"):
        if report[key] != trusted[key]:
            raise ValueError("mismatch " + key)
    return report


def header(data, size):
    if data.startswith(b"\x27\x05\x19\x56"):
        if len(data) < 64:
            raise ValueError("short uImage")
        hcrc, stamp, payload = struct.unpack_from(">III", data, 4)
        if zlib.crc32(data[:4] + bytes(4) + data[8:64]) != hcrc or payload > size - 64:
            raise ValueError("bad uImage header")
        return dict(format="uImage", payload=payload, timestamp=stamp, arch_id=data[29])
    if data.startswith(b"\xd0\x0d\xfe\xed"):
        if len(data) < 40:
            raise ValueError("short FDT")
        total, tree, strings, reserve = struct.unpack_from(">IIII", data, 4)
        if not 40 <= total <= size or not all(40 <= x < total for x in (tree, strings, reserve)):
            raise ValueError("bad FDT offsets")
        return dict(format="FDT/FIT", total=total)
    if data.startswith(b"\x7fELF"):
        if len(data) < 20 or data[4] not in (1, 2) or data[5] not in (1, 2):
            raise ValueError("bad ELF identity")
        return dict(format="ELF", bits=32 * data[4],
                    machine=int.from_bytes(data[18:20], "little" if data[5] == 1 else "big"))
    for magic, fmt in ((b"hsqs", "SquashFS"), (b"UBI#", "UBI"),
                       (b"\x1f\x8b", "gzip"), (b"070701", "cpio-newc"),
                       (b"\xfd7zXZ\x00", "xz")):
        if data.startswith(magic):
            return dict(format=fmt)
    return dict(format=None)


def inspect_file(path, archive=False):
    if not path.is_file() or path.is_symlink():
        raise ValueError("local regular file required")
    with path.open("rb") as f:
        size = path.stat().st_size
        descriptor = header(f.read(64), size)
        f.seek(0)
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    result = dict(size=size, sha256=digest, header=descriptor, **DENY)
    if archive:
        members = {}
        total = 0
        # For known public tarballs only. No link resolution, filesystem writes or device files.
        with tarfile.open(path, "r|*") as t:
            for i, member in enumerate(t):
                name = PurePosixPath(member.name)
                if i >= 50000 or name.is_absolute() or ".." in name.parts or "\\" in member.name:
                    raise ValueError("unsafe archive")
                if not member.isfile():
                    continue
                total += member.size
                if total > 512 << 20 or str(name) in members or len(member.name) > 512:
                    raise ValueError("tar limit or duplicate")
                with t.extractfile(member) as f:
                    prefix = f.read(64)
                    h = hashlib.sha256(prefix)
                    while chunk := f.read(65536):
                        h.update(chunk)
                    members[str(name)] = dict(size=member.size, sha256=h.hexdigest(),
                                              header=header(prefix, member.size))
        result["files"] = members
    return result


def collect(folder):
    """Allowlisted numbers and enumerations only, from local exported evidence."""
    def read(name):
        p = folder / name
        try:
            if not p.is_file() or p.is_symlink():
                return ""
            with p.open("rb") as f:
                return f.read(65536).decode("ascii", "replace")
        except OSError:
            return ""

    def match(pattern, filename):
        m = re.search(pattern, read(filename), re.M)
        return m[1] if m else None

    arch = match(r"^(aarch64|armv[5-8]l|mips(?:el|64)?|x86_64|riscv64)\s*$", "uname-m.txt")
    kernel = match(r"^(\d{1,3}\.\d{1,3}(?:\.\d{1,4})?)\b", "uname-r.txt")
    ram = match(r"^MemTotal:\s+([0-9]{1,12}) kB\s*$", "meminfo.txt")
    mtd = [{"index": int(i), "bytes": int(n, 16), "erase_bytes": int(e, 16)}
           for i, n, e in re.findall(r"^mtd(\d{1,3}): ([a-fA-F0-9]{8,16}) ([a-fA-F0-9]{8,16}) ",
                                     read("mtd.txt"), re.M)]
    return dict(kernel_release_numeric=kernel, machine=arch, usable_kib=int(ram) if ram else None,
                mtd_geometry=mtd or None, **DENY)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cmd = cli.add_subparsers(dest="action", required=True)
    cmd.add_parser("collect").add_argument("folder", type=Path)
    cmd.add_parser("gate").add_argument("manifest", type=Path)
    for mode in ("inspect", "verify"):
        sub = cmd.add_parser(mode)
        sub.add_argument("file", type=Path)
        if mode == "inspect":
            sub.add_argument("--tar", action="store_true")
        else:
            sub.add_argument("manifest", type=Path)
            sub.add_argument("trusted", type=Path)
    args = cli.parse_args()
    if args.action == "collect":
        out = collect(args.folder)
    elif args.action == "inspect":
        out = inspect_file(args.file, args.tar)
    elif args.action == "gate":
        out = dict(reasons=block_reasons(inventory(), json.loads(args.manifest.read_bytes())), **DENY)
    else:
        out = check_lab(args.file, json.loads(args.manifest.read_bytes()), json.loads(args.trusted.read_bytes()))
    print(json.dumps(out, indent=2))
    raise SystemExit(2 if args.action == "gate" else 0)

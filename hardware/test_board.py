import json
import struct
import unittest
import zlib

import board

FIX = board.BASE / "fixtures"
LOCK = json.loads((board.BASE / "root.lock.json").read_bytes())
ROOT = board.BASE.parent / "cache/root.tar.gz"


class Hardware(unittest.TestCase):
    def test_T01_unknown_build_blocked(self):
        inv = board.inventory()
        self.assertIsNone(inv["fields"]["soc"]["value"])
        self.assertIsNone(inv["fields"]["arch"]["value"])
        reasons = board.block_reasons(inv, json.loads((FIX / "request.json").read_bytes()))
        self.assertIn("V3_NO_FLASH", reasons)
        self.assertIn("UNVERIFIED_partition_map", reasons)
        self.assertIn("UNKNOWN_model", reasons)

    def test_T01_passive_collect(self):
        sample = board.collect(FIX)
        self.assertEqual(sample["machine"], "aarch64")
        self.assertEqual(sample["kernel_release_numeric"], "6.12.1")
        self.assertEqual(sample["mtd_geometry"][0]["erase_bytes"], 65536)
        self.assertNotIn("synthetic", json.dumps(sample))
        self.assertIsNone(board.collect(FIX / "not_present")["mtd_geometry"])

    def test_T02_mismatch(self):
        inv = board.inventory()
        expected = {key: "synthetic-" + key for key in board.IDENTITY}
        for key in expected:
            inv["fields"][key].update(value=expected[key], verified_on_unit=True)
        for key in expected:
            with self.subTest(field=key):
                bad = dict(expected)
                bad[key] = "wrong"
                reasons = board.block_reasons(inv, bad)
                self.assertIn("MISMATCH_" + key, reasons)
                self.assertNotIn("MISMATCH_" + key, board.block_reasons(inv, expected))

    def test_T22_header(self):
        image = bytearray(64)
        struct.pack_into(">IIII", image, 0, 0x27051956, 0, 24, 42)
        struct.pack_into(">I", image, 4, zlib.crc32(image))
        self.assertEqual(board.header(image, 106)["payload"], 42)
        with self.assertRaises(ValueError):
            board.header(image, 105)
        image[29] = 100
        with self.assertRaises(ValueError):
            board.header(image, 106)
        with self.assertRaises(ValueError):
            board.header(b"\xd0\x0d\xfe\xed", 4)

    def test_T22_reject_forgery(self):
        manifest = dict(LOCK, schema=1, **board.DENY)
        for key in manifest:
            bad = dict(manifest)
            bad[key] = True if key in board.DENY else "wrong"
            with self.subTest(field=key), self.assertRaises(ValueError):
                board.check_lab(ROOT, bad, LOCK)
        with self.assertRaises(ValueError):
            board.check_lab(FIX / "request.json", manifest, LOCK)

    @unittest.skipUnless(ROOT.is_file(), "OpenWrt rootfs missing from cache")
    def test_T22_real_archive(self):
        manifest = dict(LOCK, schema=1, **board.DENY)
        self.assertEqual(board.check_lab(ROOT, manifest, LOCK)["header"]["format"], "gzip")
        files = board.inspect_file(ROOT, True)["files"]
        self.assertEqual(files["bin/busybox"]["header"], {"format":"ELF", "bits":64, "machine":62})
        self.assertIn("etc/openwrt_release", files)

# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""Unit tests for keys_job 0.1.1 and prep 0.1.0 (standard library only).

The first 9 tests are the 0.1.0 tests, unchanged. The rest cover the two 0.1.1 changes
(AMENDMENT-0.2.4): JSON output of NumPy-like scalars, and the chunked keys parts."""
import gzip
import hashlib
import json
import math
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import keys_job as kj  # noqa: E402
import prep  # noqa: E402

HALF_EDGE = math.pi / 2.0


class RegionAndShort(unittest.TestCase):
    def test_region_t_edges(self):
        self.assertTrue(kj.region_t_flag(0.0))
        self.assertTrue(kj.region_t_flag(249.9999))
        self.assertFalse(kj.region_t_flag(250.0))      # an edge goes to the upper bin
        self.assertFalse(kj.region_t_flag(1.0e6))      # overflow clipped into the last bin
        self.assertTrue(kj.region_t_flag(-3.0))        # clipped to 0
        self.assertFalse(kj.region_t_flag(float("nan")))

    def test_short_edges(self):
        self.assertTrue(kj.short_flag(0.0, HALF_EDGE))
        self.assertTrue(kj.short_flag(HALF_EDGE - 1e-12, HALF_EDGE))
        self.assertFalse(kj.short_flag(HALF_EDGE, HALF_EDGE))
        self.assertFalse(kj.short_flag(math.pi, HALF_EDGE))
        self.assertFalse(kj.short_flag(4.0, HALF_EDGE))  # clipped to pi

    def test_constants(self):
        self.assertEqual(kj.REGION_T_HI_BIN * 5.0, kj.REGION_T_HI_GEV)
        dS = kj.PRED_T["ph7"][0] - kj.PRED_T["nom"][0]
        dL = kj.PRED_T["ph7"][1] - kj.PRED_T["nom"][1]
        self.assertAlmostEqual(dS, -993.26, places=2)   # tsplit_core.REF_DS_PRED
        self.assertAlmostEqual(dL, -707.86, places=2)   # tsplit_core.REF_DL_PRED


class Rows(unittest.TestCase):
    def test_csv_row(self):
        r = kj.csv_row(410470, 284500, 18446744073709551615, "nom", 0.000678039338617127,
                       1.2345678, 199.99999, True)
        self.assertEqual(r, "410470,284500,18446744073709551615,nom,0.000678039338617,"
                            "1.234568,200.0000,1")
        self.assertEqual(len(r.split(",")), len(kj.CSV_HEADER.split(",")))

    def test_duplicates(self):
        n, d, rows = kj.count_duplicates([(1, 5), (1, 6), (1, 5), (2, 5), (1, 5)])
        self.assertEqual((n, d, rows), (5, 1, 3))
        self.assertEqual(kj.count_duplicates([]), (0, 0, 0))

    def test_bkg_and_close(self):
        self.assertEqual(kj.bkg_t((10.0, 20.0), (4.0, 5.0)), (6.0, 15.0))
        self.assertTrue(kj.rel_close(88766.364, 88766.364 * (1 + 5e-8)))
        self.assertFalse(kj.rel_close(88766.364, 88766.364 * (1 + 5e-6)))


class Prep(unittest.TestCase):
    def test_blob_sha1(self):
        self.assertEqual(prep.git_blob_sha1(b""), "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391")

    def test_pin(self):
        data = b"numpy\nuproot\nawkward\n"
        want = hashlib.sha256(data).hexdigest()
        self.assertTrue(prep.check_pin("x", data, want.upper()))
        self.assertFalse(prep.check_pin("x", data + b" ", want))

    def test_pinned_value(self):
        self.assertEqual(prep.PINNED["fix_ttthresh.py"][:8], "9c2bdd68")
        self.assertEqual(len(prep.PINNED["fix_ttthresh.py"]), 64)


# ----------------------------------------------------------------------------- 0.1.1 tests
class FakeBool:
    """Stands in for numpy 2's np.bool_ (not a Python bool subclass; has .item())."""

    def __init__(self, v):
        self.v = v

    def item(self):
        return bool(self.v)


class FakeArray:
    def __init__(self, xs):
        self.xs = xs

    def item(self):
        raise ValueError("can only convert an array of size 1")

    def tolist(self):
        return list(self.xs)


class JsonFix(unittest.TestCase):
    def test_version(self):
        self.assertEqual(kj.VERSION, "0.1.1")

    def test_plain_dump_fails_fixed_dump_works(self):
        summ = {"G0": {"checks": {"pass": FakeBool(True), "yield": FakeBool(1)}},
                "a": FakeArray([1, 2])}
        with self.assertRaises(TypeError):
            json.dumps(summ)                           # what 0.1.0 hit
        s = json.dumps(summ, sort_keys=True, default=kj.json_default)
        back = json.loads(s)
        self.assertIs(back["G0"]["checks"]["pass"], True)
        self.assertEqual(back["a"], [1, 2])

    def test_unknown_still_raises(self):
        with self.assertRaises(TypeError):
            json.dumps({"x": object()}, default=kj.json_default)


class KeysParts(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def _rows(self, n):
        return [kj.csv_row(410470, 284500, 1000 + i, "nom", 0.0006 * (i + 1), 0.1 * i,
                           100.0 + i, i % 2 == 0) for i in range(n)]

    def _read(self, name):
        with gzip.open(os.path.join(self.d, name), "rt", encoding="utf-8", newline="") as fh:
            return fh.read()

    def test_parts_rebuild_and_sha(self):
        rows = self._rows(5)
        kw = kj.KeysWriter(self.d, chunk_rows=2)
        for r in rows:
            kw.write_row(r)
        info = kw.close()
        full = kj.CSV_HEADER + "\n" + "".join(r + "\n" for r in rows)
        self.assertEqual(self._read("keys_T.csv.gz"), full)
        self.assertEqual(info["rows"], 5)
        self.assertEqual([p["rows"] for p in info["parts"]], [2, 2, 1])
        self.assertEqual([p["first_row"] for p in info["parts"]], [0, 2, 4])
        texts = [self._read(p["file"]) for p in info["parts"]]
        for t in texts:
            self.assertTrue(t.startswith(kj.CSV_HEADER + "\n"))
        self.assertEqual(kj.rebuild_from_parts(texts), full)
        self.assertEqual(info["text_sha256"], hashlib.sha256(full.encode("utf-8")).hexdigest())

    def test_exact_multiple_and_empty(self):
        kw = kj.KeysWriter(self.d, chunk_rows=2)
        for r in self._rows(4):
            kw.write_row(r)
        self.assertEqual([p["rows"] for p in kw.close()["parts"]], [2, 2])
        d2 = os.path.join(self.d, "e")
        os.makedirs(d2)
        info = kj.KeysWriter(d2, chunk_rows=2).close()
        self.assertEqual((info["rows"], info["parts"]), (0, []))

    def test_gzip_mtime_zero_reproducible(self):
        for sub in ("a", "b"):
            os.makedirs(os.path.join(self.d, sub))
            kw = kj.KeysWriter(os.path.join(self.d, sub), chunk_rows=3)
            for r in self._rows(4):
                kw.write_row(r)
            kw.close()
        with open(os.path.join(self.d, "a", "keys_T.csv.gz"), "rb") as fh:
            a = fh.read()
        with open(os.path.join(self.d, "b", "keys_T.csv.gz"), "rb") as fh:
            b = fh.read()
        self.assertEqual(a[4:8], b"\x00\x00\x00\x00")   # gzip MTIME field
        self.assertEqual(a, b)

    def test_chunk_size_under_commit_limit(self):
        widest = kj.csv_row(601497, 999999, 18446744073709551615, "pth1", -1.23456789012e-05,
                            3.141593, 1999.9999, False)
        self.assertLess((len(widest) + 1) * kj.CHUNK_ROWS + 64, 2000000)

    def test_rebuild_rejects_mixed_headers(self):
        with self.assertRaises(ValueError):
            kj.rebuild_from_parts(["h\n1\n", "x\n2\n"])


if __name__ == "__main__":
    unittest.main()

# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""Unit tests for match_job 0.1.3 (standard library; NumPy tests run when numpy is installed;
the uproot test runs when uproot is installed (inside the job); the tsplit_core tests run when
tsplit_core.py is found in ../ (repository layout) or ./tsplit (job layout)). The tests of 0.1.2
are kept (the version and METHODS tests now expect 0.1.3's values); the RangeReads class is new in
0.1.3 (AMENDMENT-0.2.7)."""
import gzip
import hashlib
import io
import json
import math
import os
import re
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import match_job as mj  # noqa: E402

TS = None
for _d in (os.path.join(HERE, "tsplit"), os.path.dirname(HERE)):
    if os.path.exists(os.path.join(_d, "tsplit_core.py")):
        sys.path.insert(0, _d)
        try:
            import tsplit_core as TS  # noqa: E402,N812
        except Exception:  # pragma: no cover
            TS = None
        break

try:
    import numpy as NP  # noqa: N812
except Exception:  # pragma: no cover
    NP = None

try:
    import uproot as UPROOT  # noqa: N812
except Exception:  # pragma: no cover
    UPROOT = None


def _inv_mass(a, b):
    m2 = (a[3] + b[3]) ** 2 - sum((a[i] + b[i]) ** 2 for i in range(3))
    return math.sqrt(m2) if m2 > 0 else 0.0


def _ent(pdg, bc, st, px, py, pz, e):
    return {"pdgId": pdg, "barcode": bc, "status": st, "px": px, "py": py, "pz": pz, "e": e}


E100 = math.sqrt(172500.0 ** 2 + 100000.0 ** 2)
EVENT = [_ent(6, 3, 22, 0.0, 0.0, 0.0, 172500.0), _ent(-6, 4, 22, 0.0, 0.0, 0.0, 172500.0),
         _ent(6, 10, 62, 100000.0, 0.0, 0.0, E100), _ent(-6, 11, 62, -100000.0, 0.0, 0.0, E100),
         _ent(5, 12, 23, 1.0, 2.0, 3.0, 50.0)]


class Index(unittest.TestCase):
    REC = {"metadata": {"_file_indices": [
        {"key": "mc20_13TeV_MC_PowhegHerwig7EvtGen_tt_hdamp258p75_713_SingleLep_file_index.json",
         "files": [{"uri": "root://x//eos/opendata/a/DAOD_PHYSLITE.1._000001.pool.root.1"}]},
        {"key": "mc20_13TeV_MC_PowhegHerwig7EvtGen_tt_hdamp258p75_713_dil_file_index.json",
         "files": [{"uri": "root://x//eos/opendata/a/DAOD_PHYSLITE.2._000002.pool.root.1"},
                   {"uri": "root://x//eos/opendata/a/DAOD_PHYSLITE.2._000001.pool.root.1"},
                   {"uri": "root://x//eos/opendata/a/notes.txt"}]},
        {"key": "mc20_13TeV_MC_PowhegHerwig7EvtGen_tt_hdamp258p75_713_dil_file_index.txt",
         "files": [{"uri": "root://x//eos/opendata/a/DAOD_PHYSLITE.2._000001.pool.root.1"}]}]}}

    def test_index_files_dil_only_sorted(self):
        keys, files = mj.index_files(self.REC, mj.SAMPLES["ph7"]["index"])
        self.assertEqual(len(keys), 1)
        self.assertEqual(len(files), 2)
        self.assertTrue(files[0]["uri"].endswith("DAOD_PHYSLITE.2._000001.pool.root.1"))
        self.assertTrue(files[1]["uri"].endswith("DAOD_PHYSLITE.2._000002.pool.root.1"))

    def test_regexes_distinct(self):
        self.assertIsNone(re.search(
            mj.SAMPLES["ph7"]["index"],
            "mc20_13TeV_MC_PowhegHerwig7EvtGen_tt_hdamp258p75_713_SingleLep_file_index.json"))
        self.assertIsNotNone(re.search(
            mj.SAMPLES["pth1"]["index"], "mc20_13TeV_MC_PhPy8EG_A14_ttbar_pThard1_dil_file_index.json"))
        self.assertIsNone(re.search(
            mj.SAMPLES["pth1"]["index"],
            "mc20_13TeV_MC_PhPy8EG_A14_ttbar_pThard1_singlelep_file_index.json"))
        self.assertIsNotNone(re.search(
            mj.SAMPLES["nom"]["index"],
            "mc20_13TeV_MC_PhPy8EG_A14_ttbar_hdamp258p75_nonallhad_file_index.json"))

    def test_part_files(self):
        fl = list(range(10))
        parts = [mj.part_files(fl, p, 4) for p in range(4)]
        self.assertEqual(parts[0], [0, 4, 8])
        self.assertEqual(sorted(sum(parts, [])), fl)
        with self.assertRaises(ValueError):
            mj.part_files(fl, 4, 4)

    def test_urls(self):
        u = mj.https_urls("root://eospublic.cern.ch//eos/opendata/atlas/rucio/mc20_13TeV/F.root.1")
        self.assertEqual(u[0], "https://opendata.cern.ch/eos/opendata/atlas/rucio/mc20_13TeV/F.root.1")
        self.assertEqual(len(u), 2)
        self.assertEqual(mj.https_urls("file.root"), [])


class Keys(unittest.TestCase):
    TEXT = ("dsid,run,event,group,w,dphi,mllbb,short\n"
            "411234,284500,334982429,ph7,0.5,1.0,200.0,1\n"
            "411233,284500,334982429,ph7,0.5,1.0,200.0,1\n"
            "411234,284500,18446744073709551615,ph7,0.5,2.0,100.0,0\n"
            "411234,284500,334982429,ph7,0.5,1.0,200.0,1\n")

    def test_load_keys(self):
        keys, n_dsid, n_all = mj.load_keys(self.TEXT, 411234)
        self.assertEqual(keys, {334982429, 18446744073709551615})
        self.assertEqual((n_dsid, n_all), (3, 4))

    def test_negative_event_rejected(self):
        with self.assertRaises(ValueError):
            mj.load_keys("dsid,run,event,group\n410470,1,-5,nom\n", 410470)

    def test_gzip_roundtrip(self):
        raw = gzip.compress(self.TEXT.encode("utf-8"))
        keys, _, _ = mj.load_keys(gzip.decompress(raw).decode("utf-8"), 411233)
        self.assertEqual(keys, {334982429})


def _split(text, chunk):
    """Parts the way keys_job 0.1.1 writes them: header on every part, <= chunk rows each."""
    head, body = text.split("\n", 1)
    rows = body.splitlines(True)
    parts = [rows[i:i + chunk] for i in range(0, len(rows), chunk)]
    return [head + "\n" + "".join(p) for p in parts]


def _summary(text, parts, sha=None, rows=None):
    plist, first = [], 0
    for k, p in enumerate(parts):
        n = p.count("\n") - 1
        plist.append({"file": "keys_T_part%d.csv.gz" % k, "first_row": first, "rows": n})
        first += n
    nrows = text.count("\n") - 1 if rows is None else rows
    return {"rows_keys_T": nrows,
            "keys_T": {"file": "keys_T.csv.gz", "rows": nrows, "chunk_rows": 2,
                       "text_sha256": sha or hashlib.sha256(text.encode("utf-8")).hexdigest(),
                       "parts": plist}}


class Parts(unittest.TestCase):
    TEXT = Keys.TEXT

    def test_rebuild_matches_and_keys_equal(self):
        parts = _split(self.TEXT, 2)
        self.assertEqual(len(parts), 2)
        summ = _summary(self.TEXT, parts)
        blobs = [gzip.compress(p.encode("utf-8"), mtime=0) for p in parts]
        full, checks = mj.keys_text_from_parts(summ, blobs)
        self.assertEqual(full, self.TEXT)
        self.assertTrue(all(checks.values()), checks)
        self.assertEqual(mj.load_keys(full, 411234), mj.load_keys(self.TEXT, 411234))

    def test_single_part_and_header_only(self):
        parts = _split(self.TEXT, 100)
        full, checks = mj.keys_text_from_parts(
            _summary(self.TEXT, parts), [gzip.compress(parts[0].encode("utf-8"))])
        self.assertEqual(full, self.TEXT)
        self.assertTrue(all(checks.values()))
        self.assertEqual(mj.rebuild_from_parts([]), "")

    def test_wrong_sha_is_caught(self):
        parts = _split(self.TEXT, 2)
        summ = _summary(self.TEXT, parts, sha="0" * 64)
        _, checks = mj.keys_text_from_parts(
            summ, [gzip.compress(p.encode("utf-8")) for p in parts])
        self.assertFalse(checks["text_sha256_match"])
        self.assertTrue(checks["rows_match"])

    def test_dropped_row_is_caught(self):
        parts = _split(self.TEXT, 2)
        summ = _summary(self.TEXT, parts)
        bad = parts[1].rsplit("\n", 2)[0] + "\n"
        _, checks = mj.keys_text_from_parts(
            summ, [gzip.compress(parts[0].encode("utf-8")), gzip.compress(bad.encode("utf-8"))])
        self.assertFalse(checks["part_rows_match"])
        self.assertFalse(checks["text_sha256_match"])
        self.assertFalse(checks["rows_match"])

    def test_plan_rejects_bad_summaries(self):
        parts = _split(self.TEXT, 2)
        s = _summary(self.TEXT, parts)
        s["keys_T"]["parts"][0]["file"] = "../evil.csv.gz"
        with self.assertRaises(ValueError):
            mj.parts_plan(s)
        s = _summary(self.TEXT, parts, rows=99)
        with self.assertRaises(ValueError):
            mj.parts_plan(s)
        s = _summary(self.TEXT, parts)
        s["keys_T"]["text_sha256"] = "xyz"
        with self.assertRaises(ValueError):
            mj.parts_plan(s)
        s = _summary(self.TEXT, parts)
        with self.assertRaises(ValueError):
            mj.keys_text_from_parts(s, [gzip.compress(parts[0].encode("utf-8"))])

    def test_header_mismatch(self):
        with self.assertRaises(ValueError):
            mj.rebuild_from_parts(["a,b\n1,2\n", "a,c\n3,4\n"])
        with self.assertRaises(ValueError):
            mj.rebuild_from_parts(["a,b\n1,2\n", "a,b"])


class Json(unittest.TestCase):
    def test_default_plain_objects(self):
        class Fake:
            def item(self):
                return True
        self.assertEqual(json.loads(json.dumps({"x": Fake()}, default=mj.json_default)),
                         {"x": True})
        with self.assertRaises(TypeError):
            json.dumps({"x": object()}, default=mj.json_default)

    @unittest.skipUnless(NP is not None, "numpy not installed")
    def test_numpy_values_and_write_summary(self):
        summ = {"gate": NP.bool_(True), "n": NP.int64(7), "x": NP.float64(0.5),
                "arr": NP.arange(3), "files": [{"rows": NP.uint64(2)}]}
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "match_nom_p0.json")
            mj.write_summary(p, summ)
            with open(p) as fh:
                back = json.load(fh)
        self.assertEqual(back, {"gate": True, "n": 7, "x": 0.5, "arr": [0, 1, 2],
                                "files": [{"rows": 2}]})
        self.assertIs(back["gate"], True)


class Rows(unittest.TestCase):
    def test_entries_and_mass(self):
        ents = mj.entries_from_lists([6, -6], [1, 2], [62, 62], [0, 0], [0, 0], [0, 0],
                                     [172500, 172500])
        self.assertEqual(ents[0]["pdgId"], 6)
        self.assertAlmostEqual(mj.mtt_from_pair((ents[0], ents[1]), _inv_mass), 345.0, places=9)
        self.assertTrue(math.isnan(mj.mtt_from_pair(None, _inv_mass)))

    def test_csv_row(self):
        tr = {"n_t": 2, "n_tbar": 2, "mtt_l": 398.77931, "mtt_s": float("nan"), "st_t": 62,
              "st_tbar": 62, "s62": 1}
        r = mj.csv_row(410470, 334982429, 284500, 17, 123, tr)
        self.assertEqual(r, "410470,334982429,284500,17,123,2,2,398.7793,nan,62,62,1")
        self.assertEqual(len(r.split(",")), len(mj.CSV_HEADER.split(",")))

    def test_hashes(self):
        self.assertEqual(mj.git_blob_sha1(b""), "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391")
        self.assertEqual(mj.sha256_hex(b"abc"), hashlib.sha256(b"abc").hexdigest())

    def test_raw_url_and_pin(self):
        self.assertTrue(mj.raw_url("a/b.gz").endswith("/ttbar-threshold-opendata/main/a/b.gz"))
        sha = "0123456789abcdef0123456789abcdef01234567"
        self.assertTrue(mj.raw_url("a/b.gz", sha).endswith("/ttbar-threshold-opendata/%s/a/b.gz"
                                                           % sha))
        with self.assertRaises(ValueError):
            mj.raw_url("a/b.gz", "0123abc")
        h = hashlib.sha256(b"x").hexdigest()
        self.assertTrue(mj.pin_ok(h, h.upper()))
        self.assertTrue(mj.pin_ok(h, "record"))
        self.assertFalse(mj.pin_ok(h, "0" * 64))

    def test_samples_and_paths(self):
        self.assertEqual(mj.VERSION, "0.1.3")
        self.assertEqual({k: v["dsid"] for k, v in mj.SAMPLES.items()},
                         {"nom": 410470, "ph7": 411234, "pth1": 601491})
        self.assertEqual({k: v["files"] for k, v in mj.SAMPLES.items()},
                         {"nom": 190, "ph7": 35, "pth1": 28})
        self.assertEqual(mj.KEYS_SUMMARY_PATH, "results/tsplit-keys-v1/keys_summary.json")
        self.assertTrue(re.fullmatch(mj.PART_RE, "keys_T_part12.csv.gz"))
        self.assertEqual(mj.STEP, 50000)
        self.assertEqual(mj.ATTEMPTS, 3)


class _Resp(io.BytesIO):
    """Fake urlopen response: a readable byte stream with a status and context manager."""
    status = 206


class _Resp200(io.BytesIO):
    status = 200


class Ladder(unittest.TestCase):
    """0.1.2 (AMENDMENT-0.2.6): read-method ladder, download and probe helpers."""

    def test_methods_fixed(self):
        self.assertEqual(mj.METHODS, ("fsspec-portal", "http-portal", "fsspec-eos", "http-eos",
                                      "download", "range-portal", "range-eos"))
        urls = mj.https_urls("root://e//eos/opendata/atlas/x/F.root.1")
        self.assertEqual(mj.method_url("http-portal", urls), urls[0])
        self.assertEqual(mj.method_url("fsspec-eos", urls), urls[1])
        self.assertEqual(mj.method_url("range-portal", urls), urls[0])
        self.assertEqual(mj.method_url("range-eos", urls), urls[1])
        with self.assertRaises(ValueError):
            mj.method_url("download", urls)

    def test_method_plan(self):
        self.assertEqual(mj.method_plan(0, 5), [0, 1, 2, 3, 4])
        self.assertEqual(mj.method_plan(3, 5), [3, 4, 0, 1, 2])
        self.assertEqual(sorted(mj.method_plan(4, 5)), list(range(5)))
        with self.assertRaises(ValueError):
            mj.method_plan(5, 5)

    def test_ladder_falls_through_in_order(self):
        tried = []

        def read(name):
            tried.append(name)
            if name in ("a", "b"):
                raise TypeError("'ClientResponseError' object is not subscriptable")
            return "rows-from-" + name
        i, res, errs = mj.read_ladder(("a", "b", "c", "d"), 0, read)
        self.assertEqual((i, res), (2, "rows-from-c"))
        self.assertEqual(tried, ["a", "b", "c"])
        self.assertEqual(len(errs), 2)
        self.assertTrue(errs[0].startswith("a: TypeError"))

    def test_ladder_sticky_start_and_all_fail(self):
        tried = []

        def read(name):
            tried.append(name)
            return name
        self.assertEqual(mj.read_ladder(("a", "b", "c"), 2, read)[:2], (2, "c"))
        self.assertEqual(tried, ["c"])

        def bad(name):
            raise IOError("down " + name)
        with self.assertRaises(mj.LadderError) as cm:
            mj.read_ladder(("a", "b"), 1, bad)
        self.assertEqual([e.split(":")[0] for e in cm.exception.errors], ["b", "a"])

    def test_describe_exc_chain(self):
        try:
            try:
                raise ValueError("inner")
            except ValueError as e:
                raise TypeError("outer") from e
        except TypeError as exc:
            txt = mj.describe_exc(exc)
        self.assertIn("TypeError('outer')", txt)
        self.assertIn("ValueError('inner')", txt)

    def test_download_ok_and_size_check(self):
        data = b"x" * 1000 + b"y" * 37
        with tempfile.TemporaryDirectory() as d:
            dest = os.path.join(d, "F.root.1")
            n = mj.download_to("https://h/F", dest, len(data),
                               opener=lambda req, timeout: _Resp(data), chunk=100)
            self.assertEqual(n, len(data))
            with open(dest, "rb") as fh:
                self.assertEqual(fh.read(), data)
            dest2 = os.path.join(d, "G.root.1")
            with self.assertRaises(IOError):
                mj.download_to("https://h/G", dest2, len(data) + 1,
                               opener=lambda req, timeout: _Resp(data))
            self.assertFalse(os.path.exists(dest2))
            self.assertFalse(os.path.exists(dest2 + ".part"))

    def test_download_error_leaves_nothing(self):
        def boom(req, timeout):
            raise IOError("reset")
        with tempfile.TemporaryDirectory() as d:
            dest = os.path.join(d, "H.root.1")
            with self.assertRaises(IOError):
                mj.download_to("https://h/H", dest, 10, opener=boom)
            self.assertEqual(os.listdir(d), [])

    def test_probe_range(self):
        seen = {}

        def op(req, timeout):
            seen["range"] = req.get_header("Range")
            return _Resp(b"z" * 1024)
        self.assertEqual(mj.probe_range("https://h/F", 2048, opener=op), "HTTP 206 1024 bytes")
        self.assertEqual(seen["range"], "bytes=2048-3071")

        class E(Exception):
            code = 429

        def op2(req, timeout):
            raise E("too many")
        self.assertTrue(mj.probe_range("https://h/F", 0, opener=op2).startswith("HTTP 429 "))


class RangeReads(unittest.TestCase):
    """0.1.3 (AMENDMENT-0.2.7): range-file transport, method choice, throttle, time budget."""

    DATA = bytes(bytearray((i * 7 + 3) % 256 for i in range(5000)))

    def _fetcher(self, log=None, fail_first=0):
        state = {"n": 0}

        def fetch(url, start, stop):
            state["n"] += 1
            if state["n"] <= fail_first:
                raise IOError("HTTP 503 try %d" % state["n"])
            if log is not None:
                log.append((start, stop))
            return self.DATA[start:stop]
        return fetch

    def test_parse_methods(self):
        self.assertEqual(mj.parse_methods(mj.DEFAULT_METHODS),
                         ("range-portal", "range-eos", "download"))
        self.assertEqual(mj.parse_methods(" download , range-eos "), ("download", "range-eos"))
        for bad in ("", " , ", "range-portal,ftp", "download,download"):
            with self.assertRaises(ValueError):
                mj.parse_methods(bad)

    def test_rangefile_matches_bytes_any_access(self):
        log = []
        rf = mj.RangeFile("https://h/F", len(self.DATA), fetch=self._fetcher(log), min_fetch=64,
                          sleep=lambda s: None)
        for start, stop in [(0, 403), (100, 200), (4990, 5000), (2500, 2501), (10, 4000),
                            (0, 5000)]:
            rf.seek(start)
            self.assertEqual(rf.read(stop - start), self.DATA[start:stop])
            self.assertEqual(rf.tell(), stop)
        rf.seek(-10, 2)
        self.assertEqual(rf.read(), self.DATA[-10:])
        rf.seek(4995)
        self.assertEqual(rf.read(100), self.DATA[4995:])
        self.assertEqual(rf.read(5), b"")
        rf.seek(5)
        rf.seek(5, 1)
        self.assertEqual(rf.read(3), self.DATA[10:13])
        self.assertTrue(all(0 <= a < b <= len(self.DATA) for a, b in log))
        self.assertEqual(rf.requests, len(log))
        self.assertEqual(rf.retries, 0)
        with self.assertRaises(ValueError):
            rf.seek(-1)

    def test_rangefile_readahead_serves_small_reads(self):
        log = []
        rf = mj.RangeFile("https://h/F", len(self.DATA), fetch=self._fetcher(log), min_fetch=1000)
        rf.seek(0)
        self.assertEqual(rf.read(10), self.DATA[:10])
        rf.seek(500)
        self.assertEqual(rf.read(400), self.DATA[500:900])
        self.assertEqual(log, [(0, 1000)])
        rf.seek(4500)
        self.assertEqual(rf.read(10), self.DATA[4500:4510])
        self.assertEqual(log, [(0, 1000), (4500, 5000)])

    def test_rangefile_retries_then_fails(self):
        sleeps = []
        rf = mj.RangeFile("https://h/F", len(self.DATA), fetch=self._fetcher(fail_first=2),
                          tries=3, sleep=sleeps.append)
        self.assertEqual(rf.read(50), self.DATA[:50])
        self.assertEqual((rf.retries, rf.requests, sleeps), (2, 1, [2, 4]))
        self.assertTrue(rf.errors[0].startswith("OSError('HTTP 503 try 1'"))
        rf2 = mj.RangeFile("https://h/F", len(self.DATA), fetch=self._fetcher(fail_first=9),
                           tries=3, sleep=lambda s: None)
        with self.assertRaises(IOError):
            rf2.read(10)
        self.assertEqual(rf2.stats()["retries"], 3)
        rf2.close()
        with self.assertRaises(ValueError):
            rf2.read(1)
        with self.assertRaises(ValueError):
            mj.RangeFile("https://h/F", -1)

    def test_merge_ranges(self):
        rs = [(1000, 1100), (100, 200), (150, 300), (5000, 6000), (7, 7)]
        self.assertEqual(mj.merge_ranges(rs, gap=500, max_block=10000),
                         [(100, 300), (1000, 1100), (5000, 6000)])
        self.assertEqual(mj.merge_ranges(rs, gap=800, max_block=10000),
                         [(100, 1100), (5000, 6000)])
        self.assertEqual(mj.merge_ranges(rs, gap=800, max_block=500),
                         [(100, 300), (1000, 1100), (5000, 6000)])
        self.assertEqual(mj.merge_ranges(rs, gap=0, max_block=10000, size=5500),
                         [(100, 300), (1000, 1100), (5000, 5500)])
        self.assertEqual(mj.merge_ranges([]), [])

    def test_prefetch_serves_reads(self):
        for workers in (1, 3):
            log = []
            rf = mj.RangeFile("https://h/F", len(self.DATA), fetch=self._fetcher(log),
                              min_fetch=16)
            n = rf.prefetch([(300, 400), (100, 200), (3000, 3100)], workers=workers, gap=150)
            self.assertEqual(n, 2)
            self.assertEqual(sorted(log), [(100, 400), (3000, 3100)])
            for a, b in [(150, 250), (100, 400), (3050, 3100), (300, 301)]:
                rf.seek(a)
                self.assertEqual(rf.read(b - a), self.DATA[a:b])
            self.assertEqual(len(log), 2)
            self.assertEqual(rf.block_hits, 4)
            rf.seek(390)
            self.assertEqual(rf.read(20), self.DATA[390:410])
            self.assertEqual(len(log), 3)
            self.assertEqual(rf.prefetch([]), 0)
            rf.seek(150)
            self.assertEqual(rf.read(10), self.DATA[150:160])
            self.assertEqual(rf.stats()["prefetched_blocks"], 2)

    def test_prefetch_hook_never_raises(self):
        rf = mj.RangeFile("https://h/F", len(self.DATA), fetch=self._fetcher())

        class BadTree(object):
            def __getitem__(self, k):
                raise KeyError(k)
        mj.prefetch_hook(rf)(BadTree(), ["a"], 0, 10)
        self.assertEqual(rf.prefetch_errors, 1)
        self.assertTrue(rf.errors[0].startswith("prefetch: KeyError"))
        self.assertEqual(rf.read(5), self.DATA[:5])

    def test_fetch_range_checks_status_and_length(self):
        seen = {}

        def op(req, timeout):
            seen["range"] = req.get_header("Range")
            return _Resp(self.DATA[100:200])
        self.assertEqual(mj.fetch_range("https://h/F", 100, 200, opener=op), self.DATA[100:200])
        self.assertEqual(seen["range"], "bytes=100-199")
        with self.assertRaises(IOError):
            mj.fetch_range("https://h/F", 100, 201, opener=op)
        with self.assertRaises(IOError):
            mj.fetch_range("https://h/F", 0, 10, opener=lambda req, timeout: _Resp200(b"x" * 10))
        with self.assertRaises(ValueError):
            mj.fetch_range("https://h/F", 5, 5, opener=op)

    def test_download_throttle(self):
        data = b"q" * 1037
        sleeps = []
        with tempfile.TemporaryDirectory() as d:
            n = mj.download_to("https://h/F", os.path.join(d, "F"), len(data),
                               opener=lambda req, timeout: _Resp(data), chunk=100,
                               max_rate=100.0, clock=lambda: 0.0, sleep=sleeps.append)
        self.assertEqual(n, 1037)
        self.assertEqual(len(sleeps), 11)
        self.assertAlmostEqual(sleeps[-1], 10.37)
        with tempfile.TemporaryDirectory() as d:
            sleeps2 = []
            mj.download_to("https://h/F", os.path.join(d, "F"), len(data),
                           opener=lambda req, timeout: _Resp(data), chunk=100,
                           clock=lambda: 0.0, sleep=sleeps2.append)
        self.assertEqual(sleeps2, [])

    def test_budget_and_peak_rss(self):
        self.assertFalse(mj.over_budget(0.0, 10_000.0, 0))
        self.assertFalse(mj.over_budget(0.0, 60.0, 1))
        self.assertTrue(mj.over_budget(0.0, 61.0, 1))
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "status")
            with open(p, "w") as fh:
                fh.write("Name:\tpython\nVmPeak:\t 999 kB\nVmHWM:\t  2048 kB\nVmRSS:\t 1024 kB\n")
            self.assertEqual(mj.peak_rss_mb(p), 2.0)
            self.assertEqual(mj.peak_rss_mb(os.path.join(d, "missing")), -1.0)

    @unittest.skipUnless(UPROOT is not None and NP is not None, "uproot/numpy not installed")
    def test_uproot_reads_through_rangefile(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "t.root")
            x = NP.arange(20000, dtype=NP.int64) * 3
            y = NP.arange(20000, dtype=NP.float64) * 0.5
            with UPROOT.recreate(p) as fout:
                fout["CollectionTree"] = {"x": x, "y": y}
            with open(p, "rb") as fh:
                data = fh.read()
            log = []

            def fetch(url, start, stop):
                log.append((start, stop))
                return data[start:stop]
            rf = mj.RangeFile("https://h/t.root", len(data), fetch=fetch, min_fetch=4096)
            with UPROOT.open(rf) as fh:
                t = fh["CollectionTree"]
                self.assertEqual(int(t.num_entries), 20000)
                got = t.arrays(["x", "y"], entry_start=5000, entry_stop=15000, library="np")
                rngs = mj.basket_ranges(t, ["x", "y"], 5000, 15000)
                mj.prefetch_hook(rf, workers=2)(t, ["x", "y"], 0, 20000)
                got2 = t.arrays(["x", "y"], entry_start=0, entry_stop=20000, library="np")
            self.assertTrue((got["x"] == x[5000:15000]).all())
            self.assertTrue((got["y"] == y[5000:15000]).all())
            self.assertTrue((got2["x"] == x).all())
            self.assertTrue((got2["y"] == y).all())
            self.assertGreater(rf.requests, 0)
            self.assertEqual(rf.requests, len(log))
            self.assertEqual(rf.prefetch_errors, 0, rf.errors)
            self.assertTrue(all(0 < a < b <= len(data) for a, b in rngs))
            # information only (not asserted): did uproot's basket reads hit the prefetched blocks?
            print("UPROOT_PREFETCH_TEST ranges=%d blocks=%d hits=%d requests=%d" % (
                len(rngs), rf.prefetched, rf.block_hits, rf.requests))


@unittest.skipUnless(TS is not None, "tsplit_core.py not found next to the tests")
class WithCore(unittest.TestCase):
    def test_truth_row_largest_and_smallest(self):
        tr = mj.truth_row(EVENT, TS)
        self.assertEqual((tr["n_t"], tr["n_tbar"]), (2, 2))
        self.assertAlmostEqual(tr["mtt_l"], 2.0 * E100 * 0.001, places=6)
        self.assertAlmostEqual(tr["mtt_s"], 345.0, places=6)
        self.assertEqual((tr["st_t"], tr["st_tbar"], tr["s62"]), (62, 62, 1))

    def test_truth_row_tie_and_missing(self):
        tie = EVENT + [_ent(6, 10, 62, 0.0, 0.0, 0.0, 172500.0)]
        tr = mj.truth_row(tie, TS)
        self.assertTrue(math.isnan(tr["mtt_l"]))
        self.assertEqual((tr["st_t"], tr["s62"]), (-1, 0))
        tr2 = mj.truth_row([_ent(6, 1, 62, 0.0, 0.0, 0.0, 172500.0)], TS)
        self.assertEqual((tr2["n_t"], tr2["n_tbar"], tr2["s62"]), (1, 0, 0))
        self.assertTrue(math.isnan(tr2["mtt_s"]))


if __name__ == "__main__":
    unittest.main()

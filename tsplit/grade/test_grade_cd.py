# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""Tests for grade_cd 0.1.0 (stdlib only). The pinned-module test runs when grade_job.py is
present (the job fetches it before the tests)."""
import os
import sys
import types
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grade_cd as cd  # noqa: E402

D = 411234
R = 284500


class FakeTs:
    UM = "um"

    @staticmethod
    def mass_bin(m):
        if m is None or m <= 0:
            return None
        return "lo" if m < 380 else "hi"


def edu(dsid, event, w=1.0, short=True, mllbb=300.0, run=R):
    return {"dsid": dsid, "run": run, "event": event, "group": "ph7", "w": w, "short": short,
            "mllbb": mllbb, "dphi": 1.0}


def phys(event, m=350.0, nt=1, ntb=1, s62=1, f=0, run=R, dsid=D):
    return {"dsid": dsid, "event": event, "run": run, "file": f, "entry": event, "n_t": nt,
            "n_tbar": ntb, "mtt_l": m, "mtt_s": m, "st_t": 62, "st_tbar": 62, "s62": s62}


class Classify(unittest.TestCase):
    def test_identical_repeat_collapses_to_match(self):
        out, ph, _ = cd.classify_cd([edu(D, 7)], [phys(7, 340.0, f=0), phys(7, 340.0, f=3)],
                                    D, FakeTs)
        self.assertEqual(out[0]["reason"], None)
        self.assertEqual(out[0]["bin"], "lo")
        self.assertEqual(len(ph[(R, 7)]), 1)
        self.assertAlmostEqual(out[0]["w"], 1.0)

    def test_distinct_repeat_is_excluded_and_rest_scaled(self):
        rows = [edu(D, 7, w=2.0), edu(D, 8, w=1.0), edu(D, 9, w=1.0)]
        pr = [phys(7, 340.0), phys(7, 600.0), phys(8, 500.0), phys(9, 360.0)]
        out, _, _ = cd.classify_cd(rows, pr, D, FakeTs)
        self.assertEqual([o["event"] for o in out], [8, 9])
        self.assertEqual([o["reason"] for o in out], [None, None])
        # k = 4 / (4 - 2) = 2 keeps the group total
        self.assertAlmostEqual(sum(o["w"] for o in out), 4.0)
        self.assertAlmostEqual(cd._DIAG[D]["k"], 2.0)
        self.assertEqual(cd._DIAG[D]["excluded_n"], 1)
        self.assertEqual(cd._DIAG[D]["phys"]["dup_distinct"], 1)

    def test_edu_dup_on_distinct_key_is_excluded_not_edu_dup(self):
        rows = [edu(D, 7), edu(D, 7), edu(D, 8)]
        pr = [phys(7, 340.0), phys(7, 600.0), phys(8, 500.0)]
        out, _, _ = cd.classify_cd(rows, pr, D, FakeTs)
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["reason"], None)
        self.assertAlmostEqual(out[0]["w"], 3.0)

    def test_edu_dup_on_single_key_stays_edu_dup(self):
        out, _, _ = cd.classify_cd([edu(D, 7), edu(D, 7)], [phys(7)], D, FakeTs)
        self.assertEqual([o["reason"] for o in out], ["edu_dup", "edu_dup"])

    def test_precedence_and_other_reasons(self):
        rows = [edu(411233, 1), edu(D, 2), edu(D, 3)]
        pr = [phys(3, m=-1.0), phys(2, dsid=999)]
        out, _, foreign = cd.classify_cd(rows, pr, D, FakeTs)
        self.assertEqual([o["reason"] for o in out], ["not_read", "phys_missing", "no_pair"])
        self.assertEqual(foreign, 1)

    def test_no_duplicates_is_identity(self):
        rows = [edu(D, 1, w=0.5), edu(D, 2, w=1.5)]
        out, _, _ = cd.classify_cd(rows, [phys(1), phys(2, 500.0)], D, FakeTs)
        self.assertEqual([o["w"] for o in out], [0.5, 1.5])
        self.assertEqual(cd._DIAG[D]["k"], 1.0)


class Stats(unittest.TestCase):
    def test_match_stats_on_collapsed_map(self):
        rows = [edu(D, 7), edu(D, 8), edu(D, 9)]
        pr = [phys(7), phys(7), phys(8, ntb=0), phys(9, 500.0), phys(9, 510.0)]
        out, ph, _ = cd.classify_cd(rows, pr, D, FakeTs)
        st = cd.match_stats_cd(out, ph, D)
        self.assertEqual(st["matched_n"], 2)
        self.assertAlmostEqual(st["g1_frac"], 1.0)
        self.assertEqual(st["g2_once_keys"], 2)
        self.assertEqual(st["g2_both_n"], 1)
        self.assertEqual(st["run_differ"], 0)

    def test_pearson(self):
        self.assertAlmostEqual(cd.pearson([(1, 2), (2, 4), (3, 6)]), 1.0)
        self.assertAlmostEqual(cd.pearson([(1, 3), (2, 2), (3, 1)]), -1.0)
        self.assertIsNone(cd.pearson([(1, 1), (1, 2), (1, 3)]))
        self.assertIsNone(cd.pearson([(1, 1)]))


class G4(unittest.TestCase):
    def _res(self):
        return {"gates": {"G0": "PASS"}, "gates_ok": True, "H1": "ANGULAR", "H1r": "RESOLVED"}

    def _gj(self):
        return types.SimpleNamespace(GROUPS={"nom": {"dsid": 410470}, "ph7": {"dsid": D}})

    def test_pass_and_fail(self):
        cd._DIAG.clear()
        cd._DIAG[410470] = {"r_mllbb_mtt": 0.70}
        cd._DIAG[D] = {"r_mllbb_mtt": 0.66}
        r = cd.add_g4(self._res(), self._gj(), FakeTs)
        self.assertEqual(r["gates"]["G4"], "PASS")
        self.assertEqual(r["H1"], "ANGULAR")
        cd._DIAG[D] = {"r_mllbb_mtt": 0.60}
        r = cd.add_g4(self._res(), self._gj(), FakeTs)
        self.assertEqual(r["gates"]["G4"], "FAIL")
        self.assertEqual((r["H1"], r["H1r"]), ("NOT GRADABLE", "NOT GRADABLE"))
        cd._DIAG[D] = {"r_mllbb_mtt": None}
        self.assertEqual(cd.add_g4(self._res(), self._gj(), FakeTs)["gates"]["G4"], "FAIL")


class ParseKeys(unittest.TestCase):
    def test_extra_columns(self):
        t = ("dsid,run,event,group,w,dphi,mllbb,short\n"
             "411234,284500,7,ph7,0.5,1.2,345.6,1\n410470,284500,8,nom,1.0,2.5,nan,0\n")
        rows = cd.parse_keys_cd(t)
        self.assertEqual(rows[0]["mllbb"], 345.6)
        self.assertTrue(rows[0]["short"])
        self.assertIsNone(rows[1]["mllbb"])
        with self.assertRaises(ValueError):
            cd.parse_keys_cd("dsid,run\n1,2\n")


class Install(unittest.TestCase):
    def test_install_on_stub(self):
        gj = types.SimpleNamespace(classify=None, match_stats=None, parse_keys=None,
                                   grade=lambda *a, **k: None, VERSION="0.1.2")
        cd.install(gj)
        self.assertIs(gj.classify, cd.classify_cd)
        self.assertIs(gj.match_stats, cd.match_stats_cd)
        self.assertIs(gj.parse_keys, cd.parse_keys_cd)
        self.assertEqual(gj.VERSION, "0.1.2+cd0.1.0")

    @unittest.skipUnless(os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                     "grade_job.py")), "grade_job.py not fetched")
    def test_install_on_pinned_grade_job(self):
        here = os.path.dirname(os.path.abspath(__file__))
        self.assertTrue(cd.file_sha_ok(os.path.join(here, "grade_job.py"), cd.GRADE_JOB_SHA256))
        import grade_job as gj
        self.assertEqual(gj.VERSION, "0.1.2")
        self.assertEqual(gj.REASONS, cd.REASONS)
        self.assertEqual(gj.KEYS_HEADER, "dsid,run,event,group,w,dphi,mllbb,short")
        self.assertEqual(gj.MATCH_HEADER.split(","),
                         ["dsid", "event", "run", "file", "entry"] + list(cd.CONTENT))
        cd.install(gj)
        self.assertIs(gj.classify, cd.classify_cd)


if __name__ == "__main__":
    unittest.main()

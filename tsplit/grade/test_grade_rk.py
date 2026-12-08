# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""Tests for grade_rk 0.1.0 (stdlib only). The install test runs when grade_job.py is present."""
import os
import sys
import types
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grade_rk as rk  # noqa: E402


class FakeTs:
    UM = "um"

    @staticmethod
    def mass_bin(m):
        if m is None or m <= 0:
            return None
        return "lo" if m < 380 else "hi"


def edu(dsid, run, event, w=1.0):
    return {"dsid": dsid, "run": run, "event": event, "group": "ph7", "w": w, "short": True}


def phys(dsid, run, event, m=350.0, nt=1, ntb=1, s62=0):
    return {"dsid": dsid, "event": event, "run": run, "file": 0, "entry": 0, "n_t": nt,
            "n_tbar": ntb, "mtt_l": m, "mtt_s": m, "st_t": 62, "st_tbar": 62, "s62": s62}


D = 411234


class ClassifyRk(unittest.TestCase):
    def test_cross_campaign_duplicate_is_resolved(self):
        rows = [edu(D, 300000, 7), edu(D, 310000, 7)]
        pr = [phys(D, 300000, 7, 340.0), phys(D, 310000, 7, 500.0)]
        out, ph, foreign = rk.classify_rk(rows, pr, D, FakeTs)
        self.assertEqual([o["reason"] for o in out], [None, None])
        self.assertEqual([o["bin"] for o in out], ["lo", "hi"])
        self.assertEqual(out[0]["m"]["mtt_l"], 340.0)
        self.assertEqual(out[1]["m"]["mtt_l"], 500.0)
        self.assertEqual(foreign, 0)

    def test_same_run_duplicate_stays_phys_dup(self):
        rows = [edu(D, 300000, 7)]
        pr = [phys(D, 300000, 7), phys(D, 300000, 7)]
        out, _, _ = rk.classify_rk(rows, pr, D, FakeTs)
        self.assertEqual(out[0]["reason"], "phys_dup")
        self.assertEqual(out[0]["bin"], "um")

    def test_edu_duplicate_same_run_stays_edu_dup(self):
        rows = [edu(D, 300000, 7), edu(D, 300000, 7)]
        out, _, _ = rk.classify_rk(rows, [phys(D, 300000, 7)], D, FakeTs)
        self.assertEqual([o["reason"] for o in out], ["edu_dup", "edu_dup"])

    def test_precedence_and_other_reasons(self):
        rows = [edu(411233, 300000, 1), edu(D, 300000, 2), edu(D, 300000, 3)]
        pr = [phys(D, 300000, 3, m=-1.0), phys(999, 300000, 2)]
        out, _, foreign = rk.classify_rk(rows, pr, D, FakeTs)
        self.assertEqual([o["reason"] for o in out], ["not_read", "phys_missing", "no_pair"])
        self.assertEqual(foreign, 1)

    def test_run_mismatch_is_missing_not_matched(self):
        out, _, _ = rk.classify_rk([edu(D, 284500, 9)], [phys(D, 300000, 9)], D, FakeTs)
        self.assertEqual(out[0]["reason"], "phys_missing")


class MatchStatsRk(unittest.TestCase):
    def test_fractions_and_once_keys(self):
        rows = [edu(D, 300000, 7, 2.0), edu(D, 310000, 7, 1.0), edu(D, 300000, 8, 1.0)]
        pr = [phys(D, 300000, 7), phys(D, 310000, 7, ntb=0), phys(D, 300000, 8),
              phys(D, 300000, 8)]
        out, ph, _ = rk.classify_rk(rows, pr, D, FakeTs)
        st = rk.match_stats_rk(out, ph, D)
        self.assertAlmostEqual(st["g1_frac"], 3.0 / 4.0)
        self.assertEqual(st["matched_n"], 2)
        self.assertEqual(st["g2_once_keys"], 2)
        self.assertEqual(st["g2_both_n"], 1)
        self.assertEqual(st["reasons"]["phys_dup"]["n"], 1)
        self.assertEqual(st["run_equal"], 2)
        self.assertEqual(st["run_differ"], 0)


class Diag(unittest.TestCase):
    def test_counts(self):
        rows = [edu(D, 300000, 7), edu(D, 310000, 7)]
        pr = [phys(D, 300000, 7), phys(D, 310000, 7), phys(D, 300000, 8), phys(D, 300000, 8)]
        d = rk.diag(rows, pr, D)
        self.assertEqual(d["phys_event_dup_keys"], 2)
        self.assertEqual(d["phys_event_dup_keys_runs_all_distinct"], 1)
        self.assertEqual(d["phys_event_dup_keys_same_run"], 1)
        self.assertEqual(d["edu_event_dup_keys"], 1)
        self.assertEqual(d["edu_runkey_dup_keys"], 0)
        self.assertEqual(d["phys_run_values"], {"300000": 3, "310000": 1})


class Install(unittest.TestCase):
    def test_install_on_stub(self):
        gj = types.SimpleNamespace(classify=None, match_stats=None, VERSION="0.1.2")
        rk.install(gj)
        self.assertIs(gj.classify, rk.classify_rk)
        self.assertIs(gj.match_stats, rk.match_stats_rk)
        self.assertEqual(gj.VERSION, "0.1.2+rk0.1.0")

    @unittest.skipUnless(os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                     "grade_job.py")), "grade_job.py not fetched")
    def test_install_on_pinned_grade_job(self):
        here = os.path.dirname(os.path.abspath(__file__))
        self.assertTrue(rk.file_sha_ok(os.path.join(here, "grade_job.py"), rk.GRADE_JOB_SHA256))
        import grade_job as gj
        self.assertEqual(gj.VERSION, "0.1.2")
        self.assertEqual(gj.REASONS, ("not_read", "edu_dup", "phys_missing", "phys_dup", "no_pair"))
        rk.install(gj)
        self.assertIs(gj.classify, rk.classify_rk)
        self.assertIs(gj.match_stats, rk.match_stats_rk)


if __name__ == "__main__":
    unittest.main()

# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""grade_rk 0.1.0 -- AMENDMENT-0.2.8 of ttbar-threshold-opendata (tsplit, PREREG-v0.2).

Runs grade_job 0.1.2 UNCHANGED (fetched from commit 4fefc13a and pinned by sha256) with ONE
change, the match key:

  grade_job 0.1.2 keyed PHYSLITE truth rows by eventNumber alone (the DSID is fixed per group)
  and the education keys by (dsid, eventNumber). In tsplit-grade-v2 the Herwig 7 sample (DSID
  411234) had 12,817 eventNumbers that occur more than once in PHYSLITE, so 58% of its region-T
  weight fell into 'phys_dup' and gates G1 and G3 failed.

  grade_rk keys PHYSLITE rows by (runNumber, eventNumber) and education keys by
  (dsid, runNumber, eventNumber). In ATLAS mc20 simulation runNumber names the campaign
  (mc20a/d/e), so the same eventNumber can legitimately occur once per campaign.

Everything else -- inputs at the same fixed commit, file checks, G0-G3 and their floors,
closure, the split, bootstrap seed and size, H1/H1r bands, information items -- is grade_job
0.1.2's own code. A (run, event) key that still has more than one PHYSLITE row stays 'phys_dup';
an education key that still occurs twice stays 'edu_dup'.

It also writes /out/rk_diag.json (information only): for each group, how many eventNumber-only
duplicate keys the 0.1.2 rule had, and how many of them the run-aware key separates.

    python grade_rk.py --out /out     (after fetch_pinned_rk.py put grade_job.py in this folder)
"""
import collections
import hashlib
import json
import os
import sys

VERSION = "0.1.0"
GRADE_JOB_SHA256 = "904c95baa143fa00121423016c0cf2f78771211546bc3c1d5c2f500100fd80b9"
REF = "1b3fa4db86e5f2105b19f542aee8e99db17c7854"          # same input commit as tsplit-grade-v2
TSPLIT_SHA256 = "5939aded4528a74c4d74f14c2535a4a9cabd9db61fbebe0fe8607a95794e85a0"
KEYS_SUMMARY_SHA256 = "fa26bebca42e22843664ed504c0294c1738f8ab68fee55f70c4e9bc1f50244df"

_DIAG = {}


def file_sha_ok(path, want):
    """sha256 of the raw bytes or of the bytes with CRLF -> LF equals want."""
    with open(path, "rb") as fh:
        data = fh.read()
    raw = hashlib.sha256(data).hexdigest()
    lf = hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()
    return raw == want or lf == want


def rkey(r):
    return (r["run"], r["event"])


def classify_rk(rows, phys_rows, phys_dsid, ts):
    """grade_job 0.1.2 classify() with the run-aware key (AMENDMENT-0.2.8 s2). Same reasons, same
    precedence (not_read, edu_dup, phys_missing, phys_dup, no_pair), same output fields."""
    edu = collections.Counter((r["dsid"], r["run"], r["event"]) for r in rows)
    phys = {}
    foreign = 0
    for m in phys_rows:
        if m["dsid"] != phys_dsid:
            foreign += 1
            continue
        phys.setdefault(rkey(m), []).append(m)
    out = []
    for r in rows:
        reason, m = None, None
        if r["dsid"] != phys_dsid:
            reason = "not_read"
        elif edu[(r["dsid"], r["run"], r["event"])] > 1:
            reason = "edu_dup"
        else:
            hits = phys.get(rkey(r), [])
            if not hits:
                reason = "phys_missing"
            elif len(hits) > 1:
                reason = "phys_dup"
            else:
                m = hits[0]
                if ts.mass_bin(m["mtt_l"]) is None:
                    reason = "no_pair"
        if reason is None:
            b = ts.mass_bin(m["mtt_l"])
            bs = ts.mass_bin(m["mtt_s"]) or ts.UM
        else:
            b = bs = ts.UM
        out.append({"dsid": r["dsid"], "event": r["event"], "run": r["run"], "w": r["w"],
                    "short": r["short"], "bin": b, "bin_s": bs, "reason": reason, "m": m})
    _DIAG[phys_dsid] = diag(rows, phys_rows, phys_dsid)
    return out, phys, foreign


def match_stats_rk(cls, phys, phys_dsid):
    """grade_job 0.1.2 match_stats() with phys keyed by (run, event)."""
    sel = [c for c in cls if c["dsid"] == phys_dsid]
    mat = [c for c in sel if c["reason"] is None]
    sel_w = sum(c["w"] for c in sel)
    mat_w = sum(c["w"] for c in mat)
    reasons = {k: {"n": 0, "w": 0.0} for k in
               ("not_read", "edu_dup", "phys_missing", "phys_dup", "no_pair")}
    for c in cls:
        if c["reason"] is not None:
            reasons[c["reason"]]["n"] += 1
            reasons[c["reason"]]["w"] += c["w"]
    s62 = sum(1 for c in mat if int(c["m"]["s62"]) == 1)
    once = sorted({rkey(c) for c in sel if len(phys.get(rkey(c), [])) == 1})
    both = sum(1 for k in once if phys[k][0]["n_t"] >= 1 and phys[k][0]["n_tbar"] >= 1)
    run_eq = sum(1 for c in mat if c["m"]["run"] == c["run"])
    run_none = sum(1 for c in mat if c["m"]["run"] == -1)
    return {"selected_n": len(sel), "selected_w": sel_w, "matched_n": len(mat),
            "matched_w": mat_w, "g1_frac": (mat_w / sel_w) if sel_w > 0 else None,
            "g1_frac_unweighted": (len(mat) / len(sel)) if sel else None,
            "reasons": reasons, "g2_s62_n": s62,
            "g2_s62_frac": (s62 / len(mat)) if mat else None,
            "g2_once_keys": len(once), "g2_both_n": both,
            "g2_both_frac": (both / len(once)) if once else None,
            "run_equal": run_eq, "run_absent": run_none,
            "run_differ": len(mat) - run_eq - run_none}


def diag(rows, phys_rows, phys_dsid):
    """Information only: the 0.1.2 duplicates and what the run-aware key does to them."""
    by_ev = collections.defaultdict(list)
    for m in phys_rows:
        if m["dsid"] == phys_dsid:
            by_ev[m["event"]].append(m)
    dup = {e: v for e, v in by_ev.items() if len(v) > 1}
    runs_all_distinct = sum(1 for v in dup.values() if len({m["run"] for m in v}) == len(v))
    same_run = sum(1 for v in dup.values() if len({m["run"] for m in v}) < len(v))
    run_values = collections.Counter(m["run"] for m in phys_rows if m["dsid"] == phys_dsid)
    edu_ev = collections.Counter((r["dsid"], r["event"]) for r in rows)
    edu_rk = collections.Counter((r["dsid"], r["run"], r["event"]) for r in rows)
    return {"phys_rows": sum(run_values.values()),
            "phys_event_keys": len(by_ev),
            "phys_event_dup_keys": len(dup),
            "phys_event_dup_keys_runs_all_distinct": runs_all_distinct,
            "phys_event_dup_keys_same_run": same_run,
            "phys_run_values": {str(k): v for k, v in sorted(run_values.items())},
            "edu_event_dup_keys": sum(1 for v in edu_ev.values() if v > 1),
            "edu_runkey_dup_keys": sum(1 for v in edu_rk.values() if v > 1)}


def install(gj):
    """Swap the two key-dependent functions in the imported grade_job module."""
    gj.classify = classify_rk
    gj.match_stats = match_stats_rk
    gj.VERSION = gj.VERSION + "+rk" + VERSION


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    out = "/out"
    if "--out" in argv:
        out = argv[argv.index("--out") + 1]
    here = os.path.dirname(os.path.abspath(__file__))
    gpath = os.path.join(here, "grade_job.py")
    if not os.path.exists(gpath) or not file_sha_ok(gpath, GRADE_JOB_SHA256):
        print("RK_FATAL grade_job.py missing or not the pinned 0.1.2 (sha256 %s)" % GRADE_JOB_SHA256,
              flush=True)
        return 5
    sys.path.insert(0, here)
    import grade_job as gj
    if gj.VERSION != "0.1.2":
        print("RK_FATAL grade_job version %s" % gj.VERSION, flush=True)
        return 5
    install(gj)
    print("RK_START grade_rk=%s grade_job=%s ref=%s" % (VERSION, gj.VERSION, REF), flush=True)
    rc = gj.main(["--ref", REF, "--tsplit-sha256", TSPLIT_SHA256,
                  "--keys-summary-sha256", KEYS_SUMMARY_SHA256,
                  "--work", os.path.join(here, "gwork"), "--out", out])
    names = {v["dsid"]: g for g, v in gj.GROUPS.items()}
    d = {names.get(k, str(k)): v for k, v in _DIAG.items()}
    with open(os.path.join(out, "rk_diag.json"), "w") as fh:
        json.dump({"grade_rk": VERSION, "diag": d}, fh, indent=1, sort_keys=True)
    for g, v in sorted(d.items()):
        print("RK_DIAG %s dup_keys=%d runs_distinct=%d same_run=%d edu_dup_event=%d "
              "edu_dup_runkey=%d runs=%s" % (
                  g, v["phys_event_dup_keys"], v["phys_event_dup_keys_runs_all_distinct"],
                  v["phys_event_dup_keys_same_run"], v["edu_event_dup_keys"],
                  v["edu_runkey_dup_keys"], json.dumps(v["phys_run_values"])), flush=True)
    print("RK_DONE rc=%s" % rc, flush=True)
    return rc


if __name__ == "__main__":
    sys.exit(main())

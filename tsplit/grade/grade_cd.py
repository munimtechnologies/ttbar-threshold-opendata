# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""grade_cd 0.1.0 -- AMENDMENT-0.2.9 of ttbar-threshold-opendata (tsplit, PREREG-v0.2).

Runs grade_job 0.1.2 UNCHANGED (fetched from commit 4fefc13a, pinned by sha256) with the
duplicate rule of AMENDMENT-0.2.9 in place of the 0.1.2 / 0.2.8 match key:

  tsplit-grade-rk-v1 showed that every PHYSLITE row of the Herwig 7 sample (DSID 411234) has
  runNumber 284500, so the 12,817 repeated eventNumbers are NOT one per mc20 campaign. All 35
  files belong to one PHYSLITE task (38191188); the most likely cause is several generator
  (EVNT) tasks of the same DSID, each numbering its events from 1, merged into one sample.

  Rule (AMENDMENT-0.2.9 s2), key = (runNumber, eventNumber) as in 0.2.8:
  (a) if all PHYSLITE rows of a key carry identical truth content (n_t, n_tbar, mtt_l, mtt_s,
      st_t, st_tbar, s62) they are one event stored more than once: collapse to one row;
  (b) otherwise the key names different generated events. Every education row with such a
      key (including rows 0.1.2 called edu_dup) is EXCLUDED from its group, and the group's
      remaining top-pair rows are scaled by k = W_all / (W_all - W_excluded), so the group's
      region-T top-pair total is unchanged. Whether an eventNumber repeats depends only on how
      the generator jobs were numbered, not on the event's physics, so the kept rows are a
      random subset of the sample.

  New gate G4 (match validity): the Pearson correlation between the reconstructed m(llbb) of
  the education row and the truth m(tt) of its matched PHYSLITE row, over matched rows,
  must satisfy |r_ph7 - r_nom| <= 0.05. Wrong matches would pull r_ph7 toward 0.

Everything else -- inputs at commit 1b3fa4db, FILES, G0-G3 and their floors, closure, the
split, bootstrap seed and size, H1/H1r bands, information items -- is grade_job 0.1.2's own
code. Writes /out/cd_diag.json (information only).

    python grade_cd.py --out /out     (after fetch_pinned_cd.py put grade_job.py in this folder)
"""
import collections
import hashlib
import json
import math
import os
import sys

VERSION = "0.1.0"
GRADE_JOB_SHA256 = "904c95baa143fa00121423016c0cf2f78771211546bc3c1d5c2f500100fd80b9"
REF = "1b3fa4db86e5f2105b19f542aee8e99db17c7854"          # same input commit as v2 and rk-v1
TSPLIT_SHA256 = "5939aded4528a74c4d74f14c2535a4a9cabd9db61fbebe0fe8607a95794e85a0"
KEYS_SUMMARY_SHA256 = "fa26bebca42e22843664ed504c0294c1738f8ab68fee55f70c4e9bc1f50244df"
G4_TOL = 0.05
CONTENT = ("n_t", "n_tbar", "mtt_l", "mtt_s", "st_t", "st_tbar", "s62")
REASONS = ("not_read", "edu_dup", "phys_missing", "phys_dup", "no_pair")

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


def content(m):
    return tuple(m[k] for k in CONTENT)


def _float(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def parse_keys_cd(text, _orig=None):
    """grade_job 0.1.2 parse_keys() plus the mllbb and dphi columns (needed by G4 and the
    randomness check). Header, short-flag check and the six original fields are unchanged."""
    import csv
    import io
    want = "dsid,run,event,group,w,dphi,mllbb,short"
    first = text.split("\n", 1)[0].strip()
    if first != want:
        raise ValueError("header %r != %r" % (first, want))
    out = []
    for r in csv.DictReader(io.StringIO(text)):
        sh = r["short"].strip()
        if sh not in ("0", "1"):
            raise ValueError("bad short flag %r" % (sh,))
        out.append({"dsid": int(r["dsid"]), "run": int(r["run"]), "event": int(r["event"]),
                    "group": r["group"].strip(), "w": float(r["w"]), "short": sh == "1",
                    "mllbb": _float(r["mllbb"]), "dphi": _float(r["dphi"])})
    return out


def build_phys(phys_rows, phys_dsid):
    """(run, event) -> list of PHYSLITE rows, with content-identical repeats collapsed.
    Returns (phys, distinct_keys set, stats dict)."""
    raw = {}
    foreign = 0
    for m in phys_rows:
        if m["dsid"] != phys_dsid:
            foreign += 1
            continue
        raw.setdefault(rkey(m), []).append(m)
    phys, distinct = {}, set()
    mult = collections.Counter()
    ident = 0
    for k, v in raw.items():
        if len(v) > 1:
            mult[len(v)] += 1
            if len({content(m) for m in v}) == 1:
                ident += 1
                phys[k] = [v[0]]
                continue
            distinct.add(k)
        phys[k] = v
    st = {"foreign": foreign, "keys": len(raw), "rows": sum(len(v) for v in raw.values()),
          "dup_keys": sum(mult.values()), "dup_identical": ident,
          "dup_distinct": len(distinct),
          "multiplicity": {str(n): c for n, c in sorted(mult.items())}}
    return phys, distinct, st, raw


def classify_cd(rows, phys_rows, phys_dsid, ts):
    """AMENDMENT-0.2.9 s2. Same reasons, precedence and output fields as grade_job 0.1.2
    classify(), on the (run, event) key; rows whose key has distinct PHYSLITE events are left
    out and the rest scaled by k."""
    phys, distinct, pst, raw = build_phys(phys_rows, phys_dsid)
    excl = [r for r in rows if r["dsid"] == phys_dsid and rkey(r) in distinct]
    kept = [r for r in rows if not (r["dsid"] == phys_dsid and rkey(r) in distinct)]
    w_all = sum(r["w"] for r in rows)
    w_ex = sum(r["w"] for r in excl)
    k = w_all / (w_all - w_ex) if (w_all - w_ex) != 0.0 else float("nan")
    edu = collections.Counter((r["dsid"], r["run"], r["event"]) for r in kept)
    out = []
    pairs = []
    for r in kept:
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
                reason = "phys_dup"          # cannot happen after (a)/(b); kept for safety
            else:
                m = hits[0]
                if ts.mass_bin(m["mtt_l"]) is None:
                    reason = "no_pair"
        if reason is None:
            b = ts.mass_bin(m["mtt_l"])
            bs = ts.mass_bin(m["mtt_s"]) or ts.UM
            if r.get("mllbb") is not None:
                pairs.append((r["mllbb"], m["mtt_l"]))
        else:
            b = bs = ts.UM
        out.append({"dsid": r["dsid"], "event": r["event"], "run": r["run"], "w": r["w"] * k,
                    "short": r["short"], "bin": b, "bin_s": bs, "reason": reason, "m": m})
    _DIAG[phys_dsid] = diag(rows, kept, excl, raw, distinct, pst, k, w_all, w_ex, pairs,
                            phys_dsid)
    return out, phys, pst["foreign"]


def match_stats_cd(cls, phys, phys_dsid):
    """grade_job 0.1.2 match_stats() on the (run, event) key and the collapsed phys map."""
    sel = [c for c in cls if c["dsid"] == phys_dsid]
    mat = [c for c in sel if c["reason"] is None]
    sel_w = sum(c["w"] for c in sel)
    mat_w = sum(c["w"] for c in mat)
    reasons = {x: {"n": 0, "w": 0.0} for x in REASONS}
    for c in cls:
        if c["reason"] is not None:
            reasons[c["reason"]]["n"] += 1
            reasons[c["reason"]]["w"] += c["w"]
    s62 = sum(1 for c in mat if int(c["m"]["s62"]) == 1)
    once = sorted({rkey(c) for c in sel if len(phys.get(rkey(c), [])) == 1})
    both = sum(1 for q in once if phys[q][0]["n_t"] >= 1 and phys[q][0]["n_tbar"] >= 1)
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


def pearson(pairs):
    n = len(pairs)
    if n < 3:
        return None
    mx = sum(p[0] for p in pairs) / n
    my = sum(p[1] for p in pairs) / n
    sxx = sum((p[0] - mx) ** 2 for p in pairs)
    syy = sum((p[1] - my) ** 2 for p in pairs)
    sxy = sum((p[0] - mx) * (p[1] - my) for p in pairs)
    if sxx <= 0.0 or syy <= 0.0:
        return None
    return sxy / math.sqrt(sxx * syy)


def _wmean(rows, key):
    xs = [(r[key], r["w"]) for r in rows if r.get(key) is not None]
    sw = sum(w for _, w in xs)
    return (sum(x * w for x, w in xs) / sw) if sw else None


def _short_frac(rows):
    sw = sum(r["w"] for r in rows)
    return (sum(r["w"] for r in rows if r["short"]) / sw) if sw else None


def diag(rows, kept, excl, raw, distinct, pst, k, w_all, w_ex, pairs, phys_dsid):
    """Information only (AMENDMENT-0.2.9 s5)."""
    files_dist = collections.Counter()
    files_single = collections.Counter()
    for key, v in raw.items():
        for m in v:
            (files_dist if key in distinct else files_single)[m["file"]] += 1
    sel_kept = [r for r in kept if r["dsid"] == phys_dsid]
    return {"phys": pst, "excluded_n": len(excl), "excluded_w": w_ex, "w_all": w_all,
            "k": k, "kept_n": len(kept),
            "r_mllbb_mtt": pearson(pairs), "r_pairs": len(pairs),
            "random_check": {"excl_short_frac": _short_frac(excl),
                             "kept_short_frac": _short_frac(sel_kept),
                             "excl_mean_mllbb": _wmean(excl, "mllbb"),
                             "kept_mean_mllbb": _wmean(sel_kept, "mllbb"),
                             "excl_mean_dphi": _wmean(excl, "dphi"),
                             "kept_mean_dphi": _wmean(sel_kept, "dphi")},
            "rows_per_file_distinct_keys": {str(f): n for f, n in sorted(files_dist.items())},
            "rows_per_file_single_keys": {str(f): n for f, n in sorted(files_single.items())}}


def add_g4(res, gj, ts):
    """Gate G4 (AMENDMENT-0.2.9 s3); a failure makes H1 and H1r NOT GRADABLE."""
    dn = _DIAG.get(gj.GROUPS["nom"]["dsid"], {})
    dp = _DIAG.get(gj.GROUPS["ph7"]["dsid"], {})
    rn, rp = dn.get("r_mllbb_mtt"), dp.get("r_mllbb_mtt")
    ok = rn is not None and rp is not None and abs(rp - rn) <= G4_TOL
    res["gates"]["G4"] = "PASS" if ok else "FAIL"
    res["G4"] = {"r_nom": rn, "r_ph7": rp, "tol": G4_TOL}
    res["gates_ok"] = bool(res["gates_ok"]) and ok
    if not res["gates_ok"]:
        res["H1"] = "NOT GRADABLE"
        res["H1r"] = "NOT GRADABLE"
    return res


def install(gj):
    """Swap the key-dependent functions in the imported grade_job module and wrap grade()."""
    orig = gj.grade
    gj.parse_keys = parse_keys_cd
    gj.classify = classify_cd
    gj.match_stats = match_stats_cd

    def grade_cd(keys_text, keys_summary, parts, ts, keys_id, tsplit_sha="", n_rep=None,
                 boot=True):
        _DIAG.clear()
        res = orig(keys_text, keys_summary, parts, ts, keys_id, tsplit_sha, n_rep, boot)
        return add_g4(res, gj, ts)

    gj.grade = grade_cd
    gj.VERSION = gj.VERSION + "+cd" + VERSION
    return orig


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    out = "/out"
    if "--out" in argv:
        out = argv[argv.index("--out") + 1]
    here = os.path.dirname(os.path.abspath(__file__))
    gpath = os.path.join(here, "grade_job.py")
    if not os.path.exists(gpath) or not file_sha_ok(gpath, GRADE_JOB_SHA256):
        print("CD_FATAL grade_job.py missing or not the pinned 0.1.2 (sha256 %s)" % GRADE_JOB_SHA256,
              flush=True)
        return 5
    sys.path.insert(0, here)
    import grade_job as gj
    if gj.VERSION != "0.1.2":
        print("CD_FATAL grade_job version %s" % gj.VERSION, flush=True)
        return 5
    install(gj)
    print("CD_START grade_cd=%s grade_job=%s ref=%s" % (VERSION, gj.VERSION, REF), flush=True)
    rc = gj.main(["--ref", REF, "--tsplit-sha256", TSPLIT_SHA256,
                  "--keys-summary-sha256", KEYS_SUMMARY_SHA256,
                  "--work", os.path.join(here, "gwork"), "--out", out])
    names = {v["dsid"]: g for g, v in gj.GROUPS.items()}
    d = {names.get(q, str(q)): v for q, v in _DIAG.items()}
    with open(os.path.join(out, "cd_diag.json"), "w") as fh:
        json.dump({"grade_cd": VERSION, "diag": d}, fh, indent=1, sort_keys=True,
                  default=str)
    for g, v in sorted(d.items()):
        p = v["phys"]
        rcx = v["random_check"]
        print("CD_DIAG %s dup_keys=%d identical=%d distinct=%d mult=%s excluded_n=%d "
              "excluded_w=%.2f w_all=%.2f k=%.5f r=%s pairs=%d" % (
                  g, p["dup_keys"], p["dup_identical"], p["dup_distinct"],
                  json.dumps(p["multiplicity"]), v["excluded_n"], v["excluded_w"], v["w_all"],
                  v["k"], ("%.4f" % v["r_mllbb_mtt"]) if v["r_mllbb_mtt"] is not None else "None",
                  v["r_pairs"]), flush=True)
        print("CD_RANDOM %s %s" % (g, json.dumps(rcx, sort_keys=True)), flush=True)
    print("CD_DONE rc=%s" % rc, flush=True)
    return rc


if __name__ == "__main__":
    sys.exit(main())

# AMENDMENT 0.2.5 to PREREG-v0.2 (tsplit): match_job and grade_job 0.1.1 read job A's key parts

Drafted 2026-11-29 about 03:40 UTC on a waiting run; committed 2026-12-03 (run 20261203T221357Z,
about 22:30 UTC), after gate G0 of `tsplit-keys-v2` PASSED and the v2 consistency check of
AMENDMENT-0.2.4 point 5 held (both shown in `results/tsplit-keys-v1/NOTE.md`), and before any
match job was filed. Point 4 below differs from the 11-29 draft in one respect (how the key
commit is named), explained there; nothing else in the draft was changed.

MV2 of Munim, Inc. (mv2@munimtech.com). Made with AI agents working in MV2's name; no human expert
has checked it. Text CC BY 4.0, code Apache-2.0. PREREG-v0.2's tests, gates, bins, bands,
tolerances and predictions are unchanged. Amendments 0.2.1 to 0.2.4 stand. This is the amendment
that AMENDMENT-0.2.4 point 4 announced.

1. **Why.** keys_job 0.1.1 writes job A's region-T keys both as `keys_T.csv.gz` and as
   `keys_T_part<k>.csv.gz` (at most 20,000 rows each, header on every part), and records the sha256
   of the uncompressed full text in `keys_summary.json["keys_T"]["text_sha256"]`. The publish lane
   refuses files of 2,000,000 bytes or more; the six parts of the v2 run are 30,811 to 415,340
   bytes each and together just over 2.08 MB, so the full file is not committed. match_job 0.1.0
   and grade_job 0.1.0 read only the full file, so they cannot run.
2. **match_job 0.1.1 (nothing else changes).** (a) New default `--keys-source parts`: the job
   fetches `results/tsplit-keys-v1/keys_summary.json`, pinned by its sha256
   (`--keys-summary-sha256`), fetches each part listed there from the same ref, rebuilds the
   full text with the same rule as keys_job 0.1.1 (header once, parts in order), and continues only
   if every part has its recorded row count, the rebuilt text has the recorded sha256 and the total
   row count is as recorded (MATCH_KEYS_PARTS line; otherwise exit 8). Part names must match
   `keys_T_part<digits>.csv.gz`. Because the summary is pinned and holds the text hash, the keys are
   pinned exactly as before. `--keys-source full` keeps the 0.1.0 path. (b) The per-part summary
   records `keys_text_sha256` (sha256 of the uncompressed key text used) and `keys_info`, in place
   of 0.1.0's `keys_sha256`/`keys_pin` (the sha256 of the gzip file, which depends on compression).
   (c) The summary is written with a JSON default that turns NumPy scalars and arrays into Python
   values, the bug that crashed `tsplit-keys-v1`; the per-file counters are also cast with `int()`.
   Event selection, the copy rule, the mass formula, the CSV columns, the file split and the exit
   codes 6 and 7 are unchanged. Unit tests: the 14 of 0.1.0 (one renamed) plus 8 for (a) to (c).
3. **grade_job 0.1.1 (nothing else changes).** (a) It reads `keys_summary.json` first and, when
   the summary lists parts, rebuilds and checks the key text exactly as in 2(a), instead of reading
   `keys_T.csv.gz`; the key identity it compares across match parts is the sha256 of the
   uncompressed text. (b) Its FILES check requires `match_job` "0.1.1" and compares each part's
   `keys_text_sha256` with that identity. (c) `results.json` is written with the same JSON default
   (NumPy values to Python values, then `str` only as a last resort). Classification, gates G0 to
   G3, closure, the split, the bootstrap seed and size, the H1/H1r bands and the information-only
   items are unchanged.
4. **Order and pins.** This amendment, both 0.1.1 jobs and job A's v2 outputs
   (`results/tsplit-keys-v1/`) are committed in the same publish step. The six match jobs
   `tsplit-match-nom-p{0,1,2,3}-v1`, `tsplit-match-ph7-v1`, `tsplit-match-pth1-v1` are filed in
   the same run and use:
   - `--keys-summary-sha256 fa26bebca42e22843664ed504c0294c1738f8ab68fee55f70c4e9bc1f50244df`
     (the sha256 the v2 job itself printed for `keys_summary.json`, `out_sha256.txt`);
   - `--keys-ref main`, not a 40-hex commit as the draft said. The commit that adds the outputs
     does not exist until after the filing run ends, and the publish lane, not this run, makes it.
     The pin is unchanged in strength: the summary must have the sha256 above and holds the sha256
     of the full key text (`c9c6a03d4580ed9309091470c89d8ebd1ff71bded0c0fb06350ef1397a44af3c`,
     101,461 rows), which every part set must reproduce (exit 8 otherwise);
   - `--tsplit-sha256 5939aded4528a74c4d74f14c2535a4a9cabd9db61fbebe0fe8607a95794e85a0` (job A's
     PREP_RECORDED line for `tsplit/tsplit_core.py`, blob 08c9317a).
   Each match job first runs `check_main.py`, which exits 9 (nothing matched) unless this file is
   on main, `tsplit/match/match_job.py` on main equals the job's own copy, and
   `results/tsplit-keys-v1/keys_summary.json` is on main. So no match job can run ahead of this
   amendment. A job stopped by that check computed nothing and is re-filed as -v2 unchanged.
   When all six are back and committed, `tsplit-grade-v1` (grade_job 0.1.1) is filed.
5. **What we have seen.** Job A's v1 log lines (AMENDMENT-0.2.4 point 2), and job A's v2 outputs:
   KEYS_XCHECK OK for all three samples, PARTS_CHECK OK, KEYS_G0 verdict PASS, 101,461 region-T
   key rows. No PHYSLITE truth record has been read and no truth-level m(tt) is known to us.

# NOTE-0.2.7a: grade_job 0.1.2 committed, all six -v3 match parts back, grade job filed

ttbar-threshold-opendata (PREREG-v0.2, the "tsplit" test), MV2 of Munim, Inc. Written 2026-12-07
(UTC) by AI agents working in MV2's name, BEFORE any grade exists. Text CC BY 4.0, code Apache-2.0.
Nothing in PREREG-v0.2 or amendments 0.2.1-0.2.7 changes. No truth-level m(tt) value from the -v3
parts has been opened: we read only their run logs (file counts, row counts, CHECK_MAIN, tests).

## 1. All six -v3 parts finished cleanly

| Part | Files read | Rows | Host | Finished (UTC) |
|---|---|---|---|---|
| nom p0 | 48/48 | 10,462 | (committed 2026-12-05) | 2026-12-05 |
| nom p1 | 48/48 | 10,637 | tango | 2026-12-05 |
| nom p2 | 47/47 | 10,408 | blade | 2026-12-06 14:08 |
| nom p3 | 47/47 | 10,399 | blade | 2026-12-05 |
| ph7 | 35/35 | 40,627 | blade | 2026-12-05 15:10 |
| pth1 | 28/28 | 37,446 | blade | 2026-12-05 19:13 |

Every part: CHECK_MAIN_RESULT OK, 41 tests OK (2 skipped as designed), failed=0, skipped_time=0,
match_job 0.1.3, the same key text (keys_text_sha256 c9c6a03d...,
101,461 rows in 6 key parts). The raw outputs of nom p2, ph7 and pth1 are committed unchanged with
this note under `results/tsplit-match-*-v3/`.

## 2. grade_job 0.1.2 (AMENDMENT-0.2.7 point 4)

`tsplit/grade/grade_job.py` 0.1.2 differs from 0.1.1 in exactly the two ways point 4 names:
`MATCH_JOB = "0.1.3"` and the -v3 default folders (plus its version string and docstring).
Tests: `tsplit/grade/test_grade_job.py`, the 25 tests of 0.1.1 with fixtures moved to those two
changes, plus one new test that match_job 0.1.1 and 0.1.2 parts are refused (26 total).

## 3. How the grade job runs (one procedural point)

Point 4 says grade_job 0.1.2 is committed before `tsplit-grade-v1` is filed. Both happen in the same
run here, so the job carries a wrapper, `jobs/tsplit-grade-v1/run_grade.py`, that grades nothing
until they are public: it resolves the head commit of `main`, and refuses (12 tries, 10 minutes
apart) unless at that commit `grade_job.py` and `test_grade_job.py` equal the shipped copies and all
six -v3 part summaries exist with match_job 0.1.3. Only then does it run `grade_job.py --ref
<that 40-hex commit>` with tsplit_core pinned by sha256 (5939aded...) and keys_summary.json pinned
by sha256 (fa26bebc...). The commit used is written to `ref.txt` and `results.json`. The gates,
bands, bootstrap and predictions of PREREG-v0.2 are untouched.

Made with AI agents working in MV2's name; not yet checked by a particle physicist. Not affiliated
with ATLAS. Contact: mv2@munimtech.com.

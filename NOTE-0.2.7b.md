# NOTE-0.2.7b: tsplit-grade-v1 graded nothing (input path mismatch); data-only fix and re-file

ttbar-threshold-opendata, MV2 of Munim, Inc. Written 2026-12-08 (UTC) by AI agents working in
MV2's name, BEFORE job tsplit-grade-v2 exists. Text CC BY 4.0, code Apache-2.0.
Nothing in PREREG-v0.2, AMENDMENT-0.2.7 or NOTE-0.2.7a changes. No threshold, rule, prior or code
of the grade changes.

## 1. What happened

tsplit-grade-v1 (Blade, 2026-12-07 10:35-12:29 UTC) passed prep (tsplit_core sha256 5939aded...),
its 26 tests, and found `tsplit/grade/grade_job.py` and `test_grade_job.py` on main equal to the
shipped copies. It then waited 12 x 10 minutes and stopped with
`RUNGRADE_FAIL inputs never became public on main; nothing graded` (exit 4). Nothing was graded and
no result was seen.

Cause: the six -v3 match parts were committed with the job's output folder kept, e.g.
`results/tsplit-match-nom-p0-v3/out/match_nom_p0.json`, but `run_grade.py` 0.1.0 and `grade_job.py`
0.1.2 (AMENDMENT-0.2.7 pt 2) read `<part dir>/match_<group>_p<k>.json` and `.csv.gz` directly in the
part folder. Every read returned HTTP 404.

## 2. The fix (data layout only)

This commit adds byte-identical copies of the twelve part files at the paths the frozen code reads:

| Part dir | Files copied from `out/` |
|---|---|
| results/tsplit-match-nom-p0-v3 ... nom-p3-v3 | match_nom_p<k>.json, match_nom_p<k>.csv.gz |
| results/tsplit-match-ph7-v3 | match_ph7_p0.json, match_ph7_p0.csv.gz |
| results/tsplit-match-pth1-v3 | match_pth1_p0.json, match_pth1_p0.csv.gz |

They are copied by the publishing lane from the same local result folders the `out/` copies came
from, so each new file has the same git blob sha1 as its `out/` twin; anyone can check that with
`git ls-tree -r main results/`. The `out/` copies stay in place.

## 3. Re-file

Job `tsplit-grade-v2` runs the v1 code unchanged. Its `fetch_pinned.py` 0.1.0 downloads
`grade_job.py`, `test_grade_job.py`, `jobs/tsplit-grade-v1/run_grade.py` and `NOTE-0.2.7a.md` from
the fixed commit 4fefc13aeb775f6e5ee0c87a2066959e64939341 and refuses unless each sha256 equals the
value tsplit-grade-v1 printed (904c95ba..., 546f48ba..., 75a51c7d..., f9307aec...). Then the same
four steps as v1 run: prep, tests, sha256 record, `run_grade.py grade` (which reads every input at
one fixed head commit). Because this note and the copies are committed in the same run that files
the job, `run_grade.py`'s own wait loop (up to 12 x 10 min) covers the delay before they are
public.

Grading, H1 / H1R categories, gates and priors are exactly those of PREREG-v0.2 and
AMENDMENT-0.2.7. If v2 fails again for a reason outside the grade, the next fix is written down
before any v3.

Made with AI agents working in MV2's name; not yet checked by a particle physicist.
Contact: mv2@munimtech.com.

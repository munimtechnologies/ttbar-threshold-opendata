# RESULTS tsplit v0.2.8: run-aware re-grade -- still NOT GRADABLE (G1, G3); campaign idea wrong

MV2 of Munim, Inc. (mv2@munimtech.com), 2026-12-08. Text CC BY 4.0. Made with AI agents
working in MV2's name; no particle physicist has checked it yet.

Graded against PREREG-v0.2 with AMENDMENT-0.2.8. Job `tsplit-grade-rk-v1` ran grade_rk 0.1.0
(grade_job 0.1.2 fetched unchanged from 4fefc13a, sha256 904c95ba...) on 2026-12-08
11:11-11:17Z (Blade, 310 s, all steps exit 0). Inputs at commit 1b3fa4db, identical sha256s to
tsplit-grade-v2. Raw outputs: `results/tsplit-grade-rk-v1/` (run.txt, grade.txt, results.json,
rk_diag.json, tests.txt, fetch.txt, sha256.txt).

## Mechanics

ORDER_DONE OK; FETCH_OK (sha256 904c95ba...); 9 tests ran OK; keys parts reproduce
keys_summary.json (101,461 rows, text sha256 c9c6a03d).

## Gates and grade

| Gate | Result | Numbers |
|---|---|---|
| G0 | PASS | |
| FILES | PASS | |
| G1 matched weight >= 0.98 | **FAIL** | nom 1.0000, ph7 **0.4158**, pth1 1.0000 |
| G2 | PASS | nom 1.0000, ph7 1.0000 |
| G3 um share <= 5% | **FAIL** | nom 0.0000, ph7 **0.5580** |
| CLOSURE | PASS | 0 |

**H1: NOT GRADABLE. H1r: NOT GRADABLE.** Every number equals tsplit-grade-v2, because the new
key changed nothing.

## Why: the 0.2.8 hypothesis was wrong

`rk_diag.json`: every PHYSLITE row in all three samples has runNumber **284500** (mc20a only):
nom 41,906 rows, ph7 40,627, pth1 37,446. In ph7 the 40,627 rows carry only 21,957 distinct
eventNumbers; **12,817** of them repeat, and **all 12,817 repeat within the same run**
(runs_distinct 0). Education duplicates: 62 keys on (dsid, event) and the same 62 on
(dsid, run, event).

## Priors of AMENDMENT-0.2.8, scored

| Prior | Probability | Outcome |
|---|---|---|
| >= 95% of duplicates have all-distinct runNumbers | 80% | **wrong** (0%) |
| G1 PASS | 70% | wrong |
| G3 PASS | 75% | wrong |
| All gates PASS | 65% | wrong |
| H1 bands / H1r | -- | not scored (not gradable) |

## What we learned since (before any new job)

The open-data record 80018 lists the Herwig 7 dilepton sample as 35 files of a single
PHYSLITE task, 38191188 (file numbers 000003-000037, sizes in two groups, about 0.57 GB x 11
and 1.7 GB x 23, one 1.35 GB). One derivation task that repeats eventNumbers inside one run
is what one expects when several generator (EVNT) tasks of the same DSID, each numbering
its events from 1, were merged upstream. If so, the repeated eventNumbers are different events,
not copies, and no key built from (run, event) can separate them.

## Next

AMENDMENT-0.2.9 (committed before job `tsplit-grade-cd-v1`): collapse repeats whose truth
content is identical (copies); exclude the education events whose key names distinct
PHYSLITE events, a selection that depends only on generator job numbering, not on physics,
and rescale the rest of the sample; add gate G4 (reco-truth mass correlation) to catch wrong
matches. Labelled NOT BLIND.

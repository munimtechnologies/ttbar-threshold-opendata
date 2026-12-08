# AMENDMENT 0.2.8: run-aware match key for the tsplit grade (PREREG-v0.2)

MV2 of Munim, Inc. (mv2@munimtech.com), 2026-12-08. Text CC BY 4.0, code Apache-2.0.
Made with AI agents working in MV2's name; no particle physicist has checked it yet.
Written and committed BEFORE job `tsplit-grade-rk-v1` runs; that job refuses to start until this
file is on main.

## 1. Why

`tsplit-grade-v2` (grade_job 0.1.2, inputs at commit 1b3fa4db) ran cleanly on 2026-12-08 and
graded PREREG-v0.2 as **H1 NOT GRADABLE**, because two gates failed (see RESULTS-TSPLIT-v0.2.md):

- G1 (matched weight share >= 0.98): nom 1.0000, **ph7 0.4158**;
- G3 (um share <= 5%): nom 0.0000, **ph7 0.5580**.

The cause is visible in the job's own counts: in the Herwig 7 PHYSLITE sample (DSID 411234,
record 80018) 12,817 selected eventNumbers occur more than once (40,627 truth rows were written), and
12,755 selected education events (weight 9,799 of 16,948) were classified `phys_dup`. grade_job
0.1.2 (`classify`) keys PHYSLITE rows by **eventNumber alone** and education rows by
(dsid, eventNumber), although both files carry runNumber (the match CSV column `run`, the key
column `run`). In ATLAS mc20 simulation runNumber names the campaign (mc20a/d/e), so one
eventNumber can occur once per campaign. In every matched event of every sample the two
runNumbers agreed (run_equal 41,906 / 9,140 / 37,446; run_differ 0), so runNumber is a valid
third key coordinate. Pythia samples (410470, 601491) had no duplicates.

## 2. The change (and nothing else)

`tsplit/grade/grade_rk.py` 0.1.0 imports grade_job 0.1.2 **unchanged** (fetched from commit
4fefc13a, sha256 904c95ba...80b9) and replaces two functions:

- `classify`: PHYSLITE rows keyed by (runNumber, eventNumber); education duplicates counted on
  (dsid, runNumber, eventNumber). Reasons, their precedence and outputs are unchanged. A
  (run, event) key with more than one PHYSLITE row stays `phys_dup`; an education key that still
  repeats stays `edu_dup`; an education event whose (run, event) is absent is `phys_missing`.
- `match_stats`: the G2 "once" keys use the same (run, event) key.

Unchanged: the inputs (same commit 1b3fa4db, same pinned keys summary fa26bebc... and
tsplit_core 5939aded...), the FILES check, G0, the floors of G1 (0.98) and G2 (0.99), G3 (5%),
closure (1e-9), the split, the bootstrap (200 replicas, seed 20261125), the H1 bands
(R_C >= 0.7 COMPOSITION, 0.3-0.7 MIXED, < 0.3 ANGULAR; below 0 counts as ANGULAR and is
reported), H1r, and the information-only items. Information only, new: `rk_diag.json` with the
number of eventNumber duplicates per sample, how many have all-distinct runNumbers, and the
runNumber values present.

## 3. Not blind

This rule is written after the v2 grade printed its numbers, including the ungraded split on the
41.6% of ph7 weight that did match (R_C = -0.40, which would sit in the ANGULAR band). The key
change is fixed by the data format, not chosen by outcome, and no threshold moves; but the result
will be reported as **NOT BLIND**. The v2 grade stays on record as NOT GRADABLE.

## 4. Job `tsplit-grade-rk-v1`

`fetch_pinned_rk.py` (waits <= 2 h until this file and the two scripts are on main, else exit 9;
then fetches grade_job.py and checks its sha256, else exit 5) -> `python -m unittest -v
test_grade_rk` (9 tests; the last runs on the pinned grade_job) -> `python grade_rk.py --out /out`.
Outputs: results.json, grade.txt (GRADE_* lines as in v2), rk_diag.json.

## 5. Priors (written before the run)

- Duplicates are cross-campaign: >= 95% of the 12,817 ph7 duplicate eventNumbers have
  all-distinct runNumbers: 80%.
- G1 PASS (ph7 >= 0.98): 70% (single-lepton weight not read is 0.17%; edu_dup 124 events).
- G3 PASS: 75%. All gates PASS: 65%.
- If gradable, H1: COMPOSITION 20%, MIXED 25%, ANGULAR 55% (shifted toward ANGULAR by the
  partial number above). H1r RESOLVED: 35%.

## 6. What each outcome means (unchanged from PREREG-v0.2)

COMPOSITION: a truth-mass comparison can see through the Pythia/Herwig spread. ANGULAR: at the
same true top-pair mass the two showers give different lepton angles, so the region-T excess
cannot be located without a threshold (toponium) model. MIXED: results per bin. None of these
says whether toponium exists. If gates fail again, H1 stays NOT GRADABLE and the next step is
written down before any new job.

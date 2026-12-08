# RESULTS tsplit v0.2: Herwig vs Pythia top spin at threshold -- NOT GRADABLE (gates G1, G3)

MV2 of Munim, Inc. (mv2@munimtech.com), 2026-12-08. Text CC BY 4.0. Made with AI agents
working in MV2's name; no particle physicist has checked it yet.

Graded against PREREG-v0.2 (with amendments 0.2.1 to 0.2.7 and notes 0.2.7a/b). Job
`tsplit-grade-v2` ran grade_job 0.1.2 unchanged on 2026-12-08 02:49-03:04Z (Blade, 848 s), all
inputs at commit 1b3fa4db. Raw outputs: `results/tsplit-grade-v2/` (grade.txt, results.json,
run.txt, tests.txt, sha256.txt).

## Mechanics

- Pinned code fetched and checked (fetch.txt); prep OK; 26 tests ran OK; six match parts present
  (RUNGRADE_PART_OK x6); key parts reproduce keys_summary.json (101,461 rows, text sha256 c9c6a03d).
- FILES PASS: nom 190 of 190 files, ph7 35 of 35, pth1 28 of 28, each read once.

## Gates (prior PASS probability in brackets)

| Gate | Result | Numbers |
|---|---|---|
| G0 closure with ttthresh-v2 [75%] | PASS | consistency checks all true |
| G1 matched weight >= 0.98 [75%] | **FAIL** | nom 1.0000, ph7 **0.4158**, pth1 1.0000 (info) |
| G2 copy rule >= 0.99 [70%] | PASS | nom status-62 1.0000; ph7 both tops 1.0000 |
| G3 um share <= 5% [85%] | **FAIL** | nom 0.0000, ph7 **0.5580** |
| CLOSURE C + S = Delta | PASS | 0 |

**H1: NOT GRADABLE. H1r: NOT GRADABLE.** By PREREG-v0.2, any gate failure means H1 is not
graded. Priors were COMPOSITION 30 / MIXED 40 / ANGULAR 30; none is scored.

## Why G1 and G3 failed

ph7 (Powheg+Herwig 7, DSID 411234): 22,019 selected region-T events (weight 16,948). Matched
9,140 (7,048). Unmatched: `phys_dup` 12,755 (9,799), `edu_dup` 124 (101), `not_read` 19 (30,
the single-lepton DSID 411233, as foreseen). 12,817 eventNumbers occur more than once in the
PHYSLITE sample. grade_job 0.1.2 matched on eventNumber alone (DSID fixed per sample), ignoring
the runNumber both files carry; every matched event had equal runNumbers in all samples
(run_differ = 0). Most likely the same eventNumber appears once per mc20 campaign. This is a
flaw in our key definition, not in the data. AMENDMENT-0.2.8 (committed before any re-grade)
adds runNumber to the key and changes nothing else.

## Ungraded numbers, for the record (computed with 58% of ph7 weight in the um bin)

A_nom = -0.02314, A_ph7 = -0.04139, Delta = 0.01825 (match PREREG-v0.2's quoted values);
C = -0.00734, S = 0.02559, R_C = -0.402; bootstrap 16-84%: -0.805 to -0.130. These are NOT a
result: C carries C_um = +0.0089 from the unmatched bin. Information items: pth1 vs nom
(Pythia 8 variation, all matched) Delta = 0.0026, R_C = 0.25; smallest-barcode copy rule
R_C = -0.28; share of S from m < 380 GeV = 0.29; single-lepton weight shares 0.17% (ph7) and
0.19% (pth1).

## Next

Job `tsplit-grade-rk-v1` (AMENDMENT-0.2.8): same inputs, same code, run-aware key. Its result
will be labelled NOT BLIND because the numbers above were seen first.

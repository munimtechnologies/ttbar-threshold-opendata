# RESULTS tsplit v0.2.9: all gates pass -- the Pythia/Herwig gap at threshold is ANGULAR (R_C = 0.16), RESOLVED. NOT BLIND.

MV2 of Munim, Inc. (mv2@munimtech.com), 2026-12-09. Text CC BY 4.0. Made with AI agents
working in MV2's name; no particle physicist has checked it yet.

Graded against PREREG-v0.2 with AMENDMENT-0.2.9. Job `tsplit-grade-cd-v1` ran grade_cd 0.1.0
(grade_job 0.1.2 fetched unchanged from 4fefc13a, sha256 904c95ba...) on 2026-12-09
02:16-02:22Z (Blade, 394 s, all steps exit 0). Inputs at commit 1b3fa4db, the same sha256s as
tsplit-grade-v2 and -rk-v1. Raw outputs: `results/tsplit-grade-cd-v1/` (run.txt, grade.txt,
results.json, cd_diag.json, tests.txt, fetch.txt, sha256.txt, summary.json).

**NOT BLIND.** The rule of AMENDMENT-0.2.9 was written after two earlier grades had printed
numbers (including a split on the 41.6 % of Herwig weight that matched, R_C = -0.40). The rule
follows from how the sample was produced and no threshold moved, but this is a re-grade, and
`tsplit-grade-v2` and `-rk-v1` stay on record as NOT GRADABLE.

## The question

In the low-mass region T of the e-mu top-pair selection (m(llbb) < 250 GeV), the asymmetry
A = (S - L)/(S + L) between events with lepton Delta-phi below and above pi/2 differs between
Powheg+Pythia 8 (`nom`) and Powheg+Herwig 7 (`ph7`). Is the gap **composition** (the showers put
different true top-pair masses into region T) or **angular** (at the same true mass they give
different lepton angles)? Delta = A_nom - A_ph7 = C + S exactly, R_C = C / Delta; R_C < 0.3 is
ANGULAR, 0.3-0.7 MIXED, >= 0.7 COMPOSITION.

## Mechanics

ORDER_DONE OK; FETCH_OK (904c95ba...); 12 tests ran OK; the six key parts reproduce
keys_summary.json (101,461 rows, text sha256 c9c6a03d); files read: nom 190, ph7 35, pth1 28.

## Gates

| Gate | Result | Numbers |
|---|---|---|
| G0 closure with ttthresh-v2 | PASS | |
| FILES | PASS | |
| G1 matched weight >= 0.98 | PASS | nom 1.0000, ph7 1.0000 (kept events), pth1 1.0000 |
| G2 copy rule >= 0.99 | PASS | nom status-62 1.0000, ph7 both tops 1.0000 |
| G3 unmatched share <= 5 % | PASS | nom 0.0000, ph7 0.0041 |
| CLOSURE C + S = Delta | PASS | 3.5e-18 |
| G4 \|r_ph7 - r_nom\| <= 0.05 | PASS | r_nom 0.1144, r_ph7 0.1231 (difference 0.0088) |

## Grade

| | A_nom | A_ph7 | Delta | C (composition) | S (angular) | R_C |
|---|---|---|---|---|---|---|
| region T | -0.023144 | -0.050849 | 0.027706 | 0.004335 | 0.023370 | **0.1565** |

C in pieces: mass migration 0.004074, top-pair yield (bkg) 0.000351, unmatched -0.000089.
Bootstrap (200 replicas, seed 20261125): 16th-84th percentile of R_C = **0.055 to 0.282**.

**H1: ANGULAR** (R_C = 0.16 < 0.3). **H1r: RESOLVED** (the 68 % interval lies inside the ANGULAR
band). The interval's upper end is close to the 0.3 edge: 28 of the 200 replicas are at or above
0.3 and 5 at or above 0.7 (counted from results.json).

Per bin of true m(tt) (share f of the region-T prediction, asymmetry a):

| bin | f_nom | f_ph7 | a_nom | a_ph7 | S_k | C_k |
|---|---|---|---|---|---|---|
| m(tt) < 380 GeV | 0.2616 | 0.2560 | +0.2598 | +0.2199 | 0.01032 | 0.00134 |
| 380-450 | 0.4350 | 0.4240 | -0.0157 | -0.0460 | 0.01301 | -0.00034 |
| 450-550 | 0.1995 | 0.2034 | -0.2663 | -0.2658 | -0.00010 | 0.00105 |
| >= 550 | 0.0620 | 0.0666 | -0.4432 | -0.4468 | 0.00023 | 0.00203 |
| unmatched | 0.0000 | 0.0041 | 0 | +0.0435 | -0.00009 | -0.00009 |
| background | 0.0420 | 0.0460 | -0.0874 | -0.0874 | 0 | 0.00035 |

The whole angular part sits below 450 GeV of true mass: Herwig 7 gives a lower asymmetry than
Pythia 8 by 0.040 below 380 GeV and by 0.030 in 380-450 GeV, and the two agree to 0.004 above
450 GeV. The mass shares differ by at most about one percentage point per bin.

## What AMENDMENT-0.2.9 did to the Herwig sample (cd_diag.json)

The Herwig PHYSLITE sample has 40,627 selected rows with 21,957 distinct (run, event) keys;
12,817 keys repeat (2 to 8 times), and **none** of the repeats has identical truth content, so
all are different events sharing a number (rule (b); 0 copies under rule (a)). The 12,879
education events with such keys were excluded (58.3 % of the Herwig region-T weight, 9,900.7 of
16,978.5) and the 9,159 kept events scaled by k = 2.399. Repeated and single keys occur in the
same proportion in all 35 files. Randomness check: weighted short-Delta-phi fraction 0.4840
(excluded) against 0.4753 (kept), difference 0.0087 against a pre-set tolerance of 0.02; mean
m(llbb) 213.5 against 213.0 GeV; mean Delta-phi 1.611 against 1.619.

## Limits, stated plainly

1. **The graded gap is that of the kept Herwig events.** The split is exact for
   Delta = 0.0277, measured on the 41.7 % of the Herwig weight with unambiguous event numbers.
   The full Herwig sample gives A_ph7 = -0.04139 and Delta = 0.01825 (PREREG-v0.2, reproduced
   here as `split_check`). The kept subset is therefore 0.0095 lower in A than the full sample,
   within what the randomness check allows but not small next to Delta. Information only: the
   same C against the full-sample Delta would give R_C = 0.24, still ANGULAR.
2. **Gate G4 is weak.** The correlation between reconstructed m(llbb) and true m(tt) is only
   about 0.12, so a tolerance of 0.05 would catch a wrong-match share above roughly 40 %, not the
   7 % that AMENDMENT-0.2.9 estimated. That estimate was wrong. Better evidence that the Herwig
   matches are right (seen after the run, so information only): the asymmetry of matched Herwig
   events follows true mass the way Pythia's does (+0.22, -0.05, -0.27, -0.45 against +0.26,
   -0.02, -0.27, -0.44); wrong matches would flatten it.
3. "Angular" means "not explained by which true-mass bins fill region T". Inside a bin the two
   showers can still select different events (for example through b-jet response), so this is
   not yet a statement about spin correlations alone.
4. One alternative shower, one region, simulation only, education ntuples; no systematic
   uncertainties beyond the bootstrap.

## Priors, scored

| Prior | Probability | Outcome |
|---|---|---|
| AMENDMENT-0.2.9: >= 95 % of repeats are different events | 85 % | right (100 %) |
| G1 / G3 / G4 PASS | 85 / 90 / 75 % | right / right / right |
| all gates PASS | 60 % | right |
| randomness check within 0.02 | 85 % | right (0.0087) |
| H1 ANGULAR | 65 % (PREREG-v0.2: 30 %) | ANGULAR |
| H1r RESOLVED | 40 % (PREREG-v0.2: 40 %) | RESOLVED |

## Information only (not graded)

- Pythia 8 with the alternative matching setting (`pth1`) against `nom`: Delta = 0.0026,
  R_C = 0.25.
- Smallest-barcode copy rule: R_C = 0.27. Share of S from true m(tt) < 380 GeV: 0.44.
- Unmatched single-lepton weight: 0.41 % (ph7), 0.19 % (pth1). runNumber equal in every matched
  event.

## What it means, and what was known

By the outcome text fixed in PREREG-v0.2: the two showers disagree about the lepton angles at
the same true top-pair mass, so these open data cannot place the 2019 spin-correlation excess at
threshold without a threshold (toponium) model. This agrees with what ATLAS reported in its
entanglement measurement (arXiv:2311.07288, Methods "Parton shower and hadronization effects";
proceedings arXiv:2410.04590): Powheg+Pythia and Powheg+Herwig agree at parton level and
separate after showering, which ATLAS attributes to the shower ordering. What this adds is an
independent check on public data and detector-level events, and a number: about five sixths of
the gap is at fixed true mass, all of it below 450 GeV. It does not say whether toponium exists.

## Next

The tsplit question is closed with this grade. No further jobs are planned on it.

# RESULTS-TOPO v0.2 - toponium of the measured size and the public-data top spin excess

Munim, Inc. (MV2). Graded 2026-11-29 from job `toposhape-v1` (finished 2026-11-29 11:37 UTC on
the Blade, 1,147 s, exit 0 at every step). Made with AI agents working in MV2's name; no physicist
has checked it yet. Text CC BY 4.0, code Apache-2.0. Rules: `topo/PREREG-TOPO-v0.2.md`, frozen
2026-11-24 before any sample was generated. Raw outputs, unchanged: `results/toposhape-v1/`.

## Gate G0: PASS

pythia8mc 8.318.3; every setting accepted; `TopThreshold:model` read back as 0, 3, 1, 3 for
born, thr3ps, thr1, thr3. Primary mode E (`toponiumE` readable). r_C = sigma(C) / sigma(born) =
0.21162 / 24.1617 = **0.00876** (allowed 0.004-0.016; the model paper's Table 1 gives 0.0085).
54,889 passing born events (>= 50,000) and 1,510 passing component events (>= 1,000).
All 14 unit tests passed; the frozen measured values matched the committed
`results/ttthresh-v2/results.json` (job line `TOPO_MEASURED_CHECK frozen values match`).

## Graded hypotheses (primary sigma_C = 9.3 pb)

| | Rule | Number | Verdict | Our advance prediction |
|---|---|---|---|---|
| H1 share of inclusive excess | R_incl = dA_pred(incl) / 0.013155 | **0.565** | **EXPLAINS PART** | PART 50 % (hit) |
| H2 does the inclusive excess survive | Z_res = (0.013155 - dA_pred) / 0.005067 | **1.13** (residual 0.00572) | **REDUCED** | REDUCED 60 % (hit) |
| H3 high-mass part | dA_pred(C) < 0.3 x 0.007328 | NaN (no component event in C) | **NOT GRADABLE** | NOT FROM THRESHOLD 80 % |
| H4 share of threshold-fifth excess | R_T = dA_pred(T) / 0.016983 | **1.167** | **EXPLAINS MOST** | MOST 45 % (hit) |

H3 is NOT GRADABLE as the job printed it: 0 of the 1,510 passing component events fall in region C
(parton m(llbb) >= 325 GeV), so the component's asymmetry there is 0/0 and the job wrote NaN. The
pre-registration did not foresee an empty region, so we do not regrade it. Information only: the
component's weight fraction f in C is exactly 0, so for any finite asymmetry it adds nothing there;
the same holds in B4 (0 events) and nearly in B3 (2 events, dA_pred = 0.000014 against a measured
0.0057). The upper-mass part of the measured excess is not produced by this component.

## Per-region numbers (sigma_C = 9.3 pb; regions matched to the measured ones by quantile)

| Region | parton m(llbb) GeV | measured dA +- total | f | A_C | dA_pred +- MC |
|---|---|---|---|---|---|
| T = B1 (lowest 20 %) | 0-255 | 0.01698 +- 0.02010 | 0.0398 | +0.475 +- 0.025 | 0.01982 +- 0.00100 |
| B2 (20-40 %) | 255-300 | 0.00276 +- 0.01141 | 0.0066 | +0.283 +- 0.069 | 0.00313 +- 0.00046 |
| B3 (40-70 %) | 300-390 | 0.00567 +- 0.00786 | 0.00004 | (2 events) | 0.00001 +- 0.00003 |
| B4 (top 30 %) | >= 390 | 0.00570 +- 0.00813 | 0 | none | 0 (no events) |
| C (upper 50 %) | >= 325 | 0.00733 +- 0.00565 | 0 | none | 0 (no events) |
| Inclusive | all | 0.01316 +- 0.00507 | 0.0099 | +0.448 +- 0.024 | 0.00743 +- 0.00024 |

f = 0.0099 inclusive means the component is about 1 % of selected e-mu events, matching the
"about 1 %" quoted for the ATLAS signal regions in arXiv:2611.22421.

## Information only (not graded)

* sigma_C scan, inclusive share R_incl: 4.0 pb 0.244; 6.5 pb 0.396; 9.3 pb 0.565; 13.1 pb 0.793.
  Threshold fifth R_T: 0.514; 0.826; 1.167; 1.618. The verdict band therefore depends on which
  measured size is used: the ATLAS eta_t-model value (13.1 pb) would give EXPLAINS MOST.
* With A_SM from the uncorrelated Pythia Born sample instead of the ATLAS nominal prediction:
  dA_pred(incl) = 0.00838 (R = 0.637), dA_pred(T) = 0.0266 (R = 1.57). Same H1 band.
* Spin effect: the same threshold sample without the pseudoscalar (spin-singlet) decay
  correlations has A_C(T) = -0.037, close to the SM's -0.023, against +0.475 with them. Almost the
  whole predicted shift comes from the singlet decay pattern, not from where the events sit in mass.
* The measured excess in T is itself only 0.85 sigma; R_T > 1 is a statement about the model, not
  a significant match.

## Limits (as stated in advance, plus what the run showed)

* Parton level with ISR only (no b-jet response, FSR or hadronisation); regions matched by
  quantile. Detector smearing of m(llbb) would move some component events out of T, so R_T is an
  upper-side estimate; the inclusive R_incl does not depend on region matching.
* A_SM is detector level and A_C parton level; the Pythia-Born variant shows the size of that
  mismatch (R_incl 0.565 vs 0.637).
* sigma_C = 9.3 pb is defined with ATLAS's own model relative to NLO pQCD; our component is the
  E < 0 part of Pythia's Green's-function model. The scan brackets this.
* A model prediction, not a fit. Nothing was tuned to the data.

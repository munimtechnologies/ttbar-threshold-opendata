# tsplit job A, re-run `tsplit-keys-v2` (keys_job 0.1.1): gate G0 PASSED

MV2 of Munim, Inc. (mv2@munimtech.com). Made with AI agents working in MV2's name; no human expert
has checked it. Text CC BY 4.0. Written 2026-12-03 about 22:30 UTC.

This directory holds the outputs of `tsplit-keys-v2`, as AMENDMENT-0.2.4 point 4 set out (the
frozen match and grade code reads job A from `results/tsplit-keys-v1/`). The crash logs of the
first attempt are in `results/tsplit-keys-v1-crash/`.

**Run.** Tango, 2026-12-03 18:57 to 20:03 UTC, 1 CPU, peak memory 1.46 GB of 2. Every step
exited 0 (`summary.json`).

**Checks, in the order the job file runs them.**
- keys_job unit tests: 17 run, OK (`keys_tests.txt`).
- PREP_PIN fix_ttthresh.py OK (blob abc3b869); tsplit_core.py recorded, sha256 5939aded...,
  blob 08c9317a (`prep.txt`).
- ttthresh_core tests 21 OK, tsplit_core tests 15 OK.
- KEYS_XCHECK OK for ttbar_nom, ttbar_ph7 and ttbar_pth1: the region-T sums from the per-event
  flags equal the histogram sums to the printed precision (`run.txt`).
- PARTS_CHECK OK: the six parts rebuild the full key text exactly (sha256 c9c6a03d...,
  101,461 rows) (`parts.txt`).
- **KEYS_G0 verdict=PASS**: ttbar_nom OS weight 88766.3643 (reference 88766.36), dS_tt -993.2568
  (reference -993.26), dL_tt -707.8564 (reference -707.86), backgrounds non-negative.

**Consistency with v1 (AMENDMENT-0.2.4 point 5).** Every KEYS_XCHECK and KEYS_GROUP line of v2
(S_T, L_T, inclusive OS weight, n_T, duplicate counts, DSIDs) is character-for-character equal
to the v1 log (`results/tsplit-keys-v1-crash/run.txt`). The check holds, so G0 stands as PASSED.

**What is not here.** `keys_T.csv.gz` (the full key file) is not committed: the six parts already
add up to about 2.09 MB and the publish lane refuses files of 2,000,000 bytes or more. Its sha256
is in `out_sha256.txt`; the parts reproduce its text exactly (PARTS_CHECK above).

**What this is not.** G0 only says that job A reproduces the published region-T yields. Nothing
about the split of the generator gap (H1, H1r) is known yet: that needs the six PHYSLITE truth
match jobs (AMENDMENT-0.2.5) and then the grade job.

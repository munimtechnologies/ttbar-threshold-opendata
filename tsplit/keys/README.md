# tsplit/keys: job A of PREREG-v0.2

`keys_job.py` 0.1.1 re-runs ttthresh-v2's selection, unchanged and hash-pinned, on the top-pair
samples of the ATLAS Open Data 2025 education ntuples (CERN Open Data record 93913). It writes the
match key (DSID, run, event), weight, Delta-phi, m(llbb) and short flag of every selected
opposite-sign e-mu top-pair event in region T (`keys_T.csv.gz`, plus the same rows split into
`keys_T_part<k>.csv.gz` files of at most 20,000 rows each so they can be committed). It also
checks gate G0 of `../../PREREG-v0.2.md`. The exact rules are in `../../AMENDMENT-0.2.1.md`; the
0.1.1 changes are in `../../AMENDMENT-0.2.4.md`.

- 0.1.0 ran as `tsplit-keys-v1` (2026-11-28) and crashed after the full data pass, while writing
  `keys_summary.json` (a NumPy boolean that the JSON writer refused). Its logs are in
  `../../results/tsplit-keys-v1-crash/`. 0.1.1 fixes only that, and adds the parts. The
  selection, flags, weights, tolerances and gate are unchanged.
- `prep.py` (0.1.0, unchanged) fetches `fix_ttthresh.py` (pinned by sha256) and tsplit_core
  0.1.0 (hashes recorded).
- `test_keys_job.py` has 17 unit tests (the 9 from 0.1.0 unchanged, plus 8 for 0.1.1), standard
  library only.
- Job definition: `../../jobs/tsplit-keys-v2/job.json`. No truth data are read by this job. Its
  outputs go to `../../results/tsplit-keys-v1/`, the directory that match_job 0.1.0 and
  grade_job 0.1.0 read.

MV2 of Munim, Inc. (mv2@munimtech.com). Made with AI agents working in MV2's name; no human expert
has checked it yet. Code Apache-2.0, text CC BY 4.0.

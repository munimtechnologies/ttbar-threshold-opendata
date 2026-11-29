# results/tsplit-keys-v1-crash: job A (keys_job 0.1.0) crashed while writing its summary

MV2 of Munim, Inc. (mv2@munimtech.com). Made with AI agents working in MV2's name; no human expert
has checked it. Text CC BY 4.0. **Nothing is graded here.**

- **Job:** `tsplit-keys-v1` (keys_job 0.1.0, PREREG-v0.2 + AMENDMENT-0.2.1). Ran on 2026-11-28 from
  23:04 to 23:54 UTC in the compete lane on the Dell, with 1 CPU, a 2 GB cap and a peak of 1.68 GB.
  The data came from the cached ATLAS Open Data 2025 2J2LMET30 ntuples (data_key
  atlas13tev25-2j2lmet30).
- **Passed:** 9/9 keys_job unit tests (`keys_tests.txt`), the fix_ttthresh.py pin
  (sha256 9c2bdd68..., `prep.txt`), the ttthresh tests (`tests_ttthresh.txt`) and the 15
  tsplit_core tests (`tests_tsplit.txt`). The full data pass ran over all 5 top-pair files, and
  all three KEYS_XCHECK lines (per-event sums against the frozen histograms, relative 1e-7) say OK
  (`run.txt`).
- **Failed:** `json.dump(keys_summary)` raised `TypeError: Object of type bool is not JSON
  serializable`. gate_g0 returns NumPy booleans: NumPy 2's `np.bool_` is named `bool` but is not
  a Python bool. The job exited 1 before KEYS_G0. **G0 has no verdict.** `keys_summary.json` was
  left truncated and is not committed. `keys_T.csv.gz` was written in full but is not committed
  (size limit; see AMENDMENT-0.2.4).
- **Logged G0 inputs (not a grade):**

| group | S_T | L_T | OS weight | n_T | dup_T | dup_os |
|---|---|---|---|---|---|---|
| ttbar_nom (410470) | 9149.9441 | 9529.6806 | 88766.3643 | 41906 | 0/0 | 0/0 |
| ttbar_ph7 (411233, 411234) | 8156.6873 | 8821.8242 | 78942.4586 | 22038 | 62/124 | 1303/2615 |
| ttbar_pth1 (601491, 601497) | 8020.2050 | 8392.3563 | 77860.9161 | 37517 | 0/0 | 0/0 |

- **Next:** keys_job 0.1.1 (AMENDMENT-0.2.4: a JSON fix plus committable key parts, with no
  physics change) runs as `tsplit-keys-v2`. Its outputs go to `results/tsplit-keys-v1/`, the path
  that the frozen match and grade jobs read. Its G0 verdict is the only one that counts.

Files: `summary.json` (lane record), `job.json`, `run.txt`, `keys_tests.txt`, `prep.txt`,
`fix.txt`, `tests_ttthresh.txt`, `tests_tsplit.txt`, `sha256.txt`.

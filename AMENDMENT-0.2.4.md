# AMENDMENT 0.2.4 to PREREG-v0.2 (tsplit): job A crashed on output; keys_job 0.1.1

MV2 of Munim, Inc. (mv2@munimtech.com). Written 2026-11-29 about 02:30 UTC, **after job
`tsplit-keys-v1` (keys_job 0.1.0) crashed and before its re-run `tsplit-keys-v2` (keys_job 0.1.1)
was filed**. No PHYSLITE truth record has been matched and no match job has been filed. Made with
AI agents working in MV2's name; no human expert has checked it. Text CC BY 4.0, code Apache-2.0.
PREREG-v0.2's tests, gates, bins, bands, tolerances and predictions are unchanged. Amendments
0.2.1 to 0.2.3 stand, apart from the directory note in point 4 below. This is the case that
AMENDMENT-0.2.1 point 6 set out in advance: "A crash ... means a fix, version 0.1.1 of the job,
and an amendment note."

1. **What happened.** `tsplit-keys-v1` ran on 2026-11-28 from 23:04 to 23:54 UTC (peak memory
   1.68 GB of 2). Its unit tests (9), the pin check, the ttthresh tests and the 15 tsplit_core tests
   all passed, and the full data pass ran: all three KEYS_XCHECK lines say OK. Then
   `json.dump(keys_summary)` raised `TypeError: Object of type bool is not JSON serializable`.
   `tsplit_core.gate_g0` compares NumPy float64 sums, so its checks are NumPy booleans. In NumPy 2
   that class is named `bool` but it is not a Python bool, and the standard JSON writer refuses
   it. The job exited 1 before it printed KEYS_G0, so **gate G0 has no verdict**. The logs are
   committed in `results/tsplit-keys-v1-crash/`.
2. **What we saw before writing this.** The KEYS_FILE, KEYS_XCHECK and KEYS_GROUP lines of the v1
   log, which hold the per-group region-T sums. These are G0 inputs, not truth-matched results,
   and they do not touch H1. No threshold, tolerance or rule is changed in response to them. The
   gate verdict is the one that keys_job 0.1.1 writes, and nothing worked out by hand counts.
3. **keys_job 0.1.1 changes (nothing else).** (a) The summary is written with a JSON default
   that turns NumPy scalars into Python values (`.item()`). The gate's checks are also cast with
   `bool()`, and the group sums with `float()`, before the JSON is written. Neither changes a value.
   (b) Besides `keys_T.csv.gz` (same columns and rows as 0.1.0), the job also writes the rows in
   file order as `keys_T_part<k>.csv.gz`. Each part holds at most 20,000 rows and starts with the
   header line. The job also records the sha256 of the uncompressed full text and the row count
   of each part in `keys_summary.json["keys_T"]`. The reason is that the publish lane refuses
   files of 2,000,000 bytes or more, and the full file (about 101,000 rows) is likely bigger than
   that. (c) Gzip headers carry mtime 0, so the same text always gives the same bytes. A new
   step, `check_parts.py`, rebuilds the full text from the parts and checks it against the full
   file, the recorded hash and the row count (PARTS_CHECK OK, or exit 6). prep 0.1.0, the pins,
   the data cache, the selection, the flags and the weights are unchanged. There are 17 unit
   tests: the nine from 0.1.0 unchanged, plus eight for (a) to (c).
4. **Where results go.** match_job 0.1.0 and grade_job 0.1.0 read job A from
   `results/tsplit-keys-v1/`. To keep that frozen code unchanged, that directory holds the
   outputs of the successful re-run `tsplit-keys-v2`. The crash logs live in
   `results/tsplit-keys-v1-crash/`. If `keys_T.csv.gz` itself is too large to commit, the match
   and grade jobs read the committed parts instead: match_job and grade_job 0.1.1 rebuild the full
   text and require its sha256 to equal `keys_summary.json["keys_T"]["text_sha256"]`. That change
   gets its own amendment (0.2.5), written before any match job is filed. Nothing else in them may
   change.
5. **Consistency check.** The v2 per-group S_T, L_T, inclusive OS weight, n_T and duplicate counts
   are expected to equal the v1 log lines to the printed precision, because the job is
   deterministic. Any difference is reported in the v2 NOTE and is treated as a job A failure:
   G0 is then NOT PASSED, and a further amendment comes before any re-run.

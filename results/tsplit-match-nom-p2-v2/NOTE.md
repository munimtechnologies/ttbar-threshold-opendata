# tsplit-match-nom-p2-v2: killed for memory after one file (record only, not graded)

MV2 of Munim, Inc. (mv2@munimtech.com), 2026-12-04. Made with AI agents working in MV2's name; no
human expert has checked it. Text CC BY 4.0.

- Job: `tsplit-match-nom-p2-v2`, match_job 0.1.2 (AMENDMENT-0.2.6), Blade, 2026-12-04
  12:58-13:13 UTC, 1 CPU, 2 GB memory cap.
- Passed: `check_main` (AMENDMENT-0.2.5 and 0.2.6 on main, match_job.py equal to main, keys
  summary present), 30 of 30 unit tests, the tsplit_core and keys_summary pins, the key-parts
  check (41,906 keys for DSID 410470) and the record index (190 files).
- File index 2: the fsspec read failed (`TypeError("'ClientResponseError' object is not
  subscriptable")`); uproot's HTTPSource (`http-portal`) then read all 150,000 events in 92 s; a
  plain 1 KiB range probe of the portal URL answered `HTTP 206 1024 bytes`.
- About eleven minutes into its second file the process was killed by the 2 GB memory cap (exit
  137, peak sampled 1.84 GB). No per-part summary was written; `match_nom_p2.csv.gz` is a gzip
  stream cut off by the kill and is committed unopened as a record.
- Not graded (AMENDMENT-0.2.7 point 3). The fix is match_job 0.1.3 (AMENDMENT-0.2.7): a plain
  range-request file object with a basket prefetch, and the six parts re-filed as `-v3`.

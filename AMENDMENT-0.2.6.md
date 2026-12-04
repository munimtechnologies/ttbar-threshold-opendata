# AMENDMENT 0.2.6 to PREREG-v0.2 (tsplit): match_job 0.1.2 reads PHYSLITE files through a transport ladder

Written 2026-12-04 about 12:40 UTC (run 20261204T121119Z), after `tsplit-match-nom-p2-v1` failed
to read any file and before any other match job has run. No truth-level m(tt) value is known to us:
the failed job read zero events.

MV2 of Munim, Inc. (mv2@munimtech.com). Made with AI agents working in MV2's name; no human expert
has checked it. Text CC BY 4.0, code Apache-2.0. PREREG-v0.2's tests, gates, bins, bands,
tolerances and predictions are unchanged. Amendments 0.2.1 to 0.2.5 stand.

1. **What happened.** `tsplit-match-nom-p2-v1` (match_job 0.1.1, Blade, 2026-12-04 08:21-11:47
   UTC) passed `check_main` (all three CHECK_MAIN lines OK), its unit tests, the tsplit_core pin,
   the key-parts check (MATCH_KEYS_PARTS all true, 41,906 keys for DSID 410470) and the record
   index (190 files, as expected). Then all 47 of its files failed, each three times, with the
   same error: `TypeError("'ClientResponseError' object is not subscriptable")`. The error comes
   after `uproot.open` succeeded (an open failure would have been recorded with its URL), so the
   file was reachable; the failure is in the data reads. In uproot 5.3.10 the default (fsspec)
   source sends coalesced range requests through `fsspec`'s `_cat_ranges`, which hands back an
   HTTP error as an exception object; uproot then slices that object, so the real HTTP status
   is hidden. The same code, versions (uproot 5.3.10, fsspec 2024.6.1, aiohttp 3.9.5) and portal
   streamed one of these PHYSLITE files without trouble on 2026-11-25 (`truthprobe-v2`), so the
   portal's behaviour for this access pattern has changed or was intermittent on 12-04. Exit code
   7 ("outside read failure") is exactly the case AMENDMENT-0.2.2 point 4 foresaw.
2. **match_job 0.1.2 (nothing else changes).** Each file is read by the first of these methods
   that works, all of which deliver the same bytes of the same file:
   `fsspec-portal` (0.1.1's way), `http-portal` (uproot's own `HTTPSource` on the same URL),
   `fsspec-eos` and `http-eos` (the same two on `https://eospublic.cern.ch:8444//eos/...`), and
   `download` (one plain sequential GET of the whole file into `--cache-dir`, byte count checked
   against the size in the record index, read locally, then deleted; one file at a time). The
   method that worked is tried first for the next file. A file's rows are written only after one
   method read the whole file, as in 0.1.1, so a failed method can never leave partial rows. Each
   file's summary records the method used (`source`), the URL, and the errors of methods that
   failed before it (`ladder_errors`); the first three files whose portal read fails also record
   one plain 1 KiB range probe of the portal URL (`probe`, with its HTTP status) so the error has
   a name. `MATCH_METHODS` gives the count of files per method. The event selection, the copy
   rule, the mass formula, the CSV columns, the file split, the key pins and the exit codes are
   unchanged. Library versions are unchanged (`requirements.txt`). Unit tests: the 22 of 0.1.1
   (the version test now expects 0.1.2) plus 8 for the ladder, download, probe and error records.
3. **Which runs count.** The six parts are re-filed as `-v2`: `tsplit-match-nom-p{0,1,2,3}-v2`,
   `tsplit-match-ph7-v2`, `tsplit-match-pth1-v2`, with the same pins as AMENDMENT-0.2.5 point 4
   (`--keys-summary-sha256 fa26bebc...`, `--keys-ref main`, `--tsplit-sha256 5939aded...`) and
   a cache folder of its own per part (`--cache-dir /data/dl-<group>[-p<k>]`, so parts that run
   side by side on one machine never touch each other's downloads). Under the queue's rule that only the newest version of a name runs, the
   five `-v1` jobs still waiting will not run. If one of them runs anyway, its output is kept and
   committed as information but is not graded; only the `-v2` parts are graded. The failed
   `nom-p2-v1` output (no rows) is committed under `results/tsplit-match-nom-p2-v1/` as a record.
4. **Order.** This file, match_job 0.1.2, its tests and the new `check_main.py` (which now also
   requires this amendment on main and exits 9 otherwise) are committed in one publish step
   before any `-v2` job can pass its first step.
5. **Grade step.** grade_job 0.1.1 accepts only match_job "0.1.1" (AMENDMENT-0.2.5 point 3(b)).
   Before `tsplit-grade-v1` is filed, grade_job 0.1.2 will be committed with exactly two changes:
   it accepts match_job "0.1.2" (and nothing else for parts it grades), and its default part
   folders are `results/tsplit-match-<group>-p<k>-v2` / `results/tsplit-match-<group>-v2`. All
   checks, gates, the classification, the bootstrap and the H1/H1r bands stay as they are.

# AMENDMENT 0.2.7 to PREREG-v0.2 (tsplit): match_job 0.1.3 reads PHYSLITE files as a plain range-request file

Written 2026-12-04 about 19:30 UTC (run 20261204T190649Z), after `tsplit-match-nom-p2-v2` was
killed for memory and before any other `-v2` match job has run. No truth-level m(tt) value is known
to us: the one file that `nom-p2-v2` read (208 rows) sits unopened in its output, and nothing has
been summed, plotted or compared.

MV2 of Munim, Inc. (mv2@munimtech.com). Made with AI agents working in MV2's name; no human expert
has checked it. Text CC BY 4.0, code Apache-2.0. PREREG-v0.2's tests, gates, bins, bands,
tolerances and predictions are unchanged. Amendments 0.2.1 to 0.2.6 stand, except where point 4
below replaces 0.2.6 point 5 (grade step) and point 3 replaces 0.2.6 point 3 (which runs count).

1. **What happened.** `tsplit-match-nom-p2-v2` (match_job 0.1.2, Blade, 2026-12-04 12:58-13:13
   UTC, 1 CPU, 2 GB) passed `check_main` (both amendments, code equal to main), its 30 unit tests,
   the pins and the key-parts check (41,906 keys, as before). For its first file (index 2) the
   fsspec read failed again with the hidden `ClientResponseError`; uproot's own `HTTPSource`
   (`http-portal`) then read the whole file (150,000 events, 92 s), and a plain 1 KiB range probe
   of the same URL answered `HTTP 206 1024 bytes`. Eleven minutes into the second file the job
   was killed by the 2 GB memory cap (peak sampled 1.84 GB, exit 137). The files of this sample are
   2.18-3.07 GB each (CERN record 80017), so a range reader that buffers far more than it asked for
   can exhaust the cap. We did not find the exact cause inside uproot 5.3.10's HTTPSource (it sends
   multi-range requests and falls back to a 10-thread source); we stop using it.
2. **match_job 0.1.3 (nothing else changes).** Two new read methods, `range-portal` and
   `range-eos` (same URLs as 0.1.2's portal and EOS forms), give uproot a plain file object
   (uproot's documented `ObjectSource`: `seek(start)` then `read(n)`, one at a time). Each read is
   one HTTP GET with a single `Range` header; the answer must be `206` with exactly the bytes
   asked for (a `200` body is never read), each request is retried up to 6 times with back-off
   (2, 4, 8, 16, 32 s), and a read under 128 KiB fetches 128 KiB so the small header reads share
   one request. Because a PHYSLITE branch holds hundreds of baskets per file, one request per
   basket would be slow, so before each `tree.arrays` call the job works out the byte ranges of
   the baskets that call will read (from each branch's `fBasketSeek`, `fBasketBytes` and entry
   offsets), merges neighbours (gap <= 64 KiB, block <= 8 MiB) and fetches the blocks 8 plain
   range requests at a time; uproot's own reads are then served from those blocks. The prefetch
   only decides when bytes are fetched, never which bytes uproot uses: a read the blocks do not
   cover is fetched directly, and a prefetch failure is counted and falls back to plain reads.
   Memory is the bytes asked for. The methods and their order are now set on the
   command line; the six `-v3` jobs use `--methods range-portal,range-eos,download`: the whole-file
   download (0.1.2, size-checked, deleted after reading) stays only as the last resort and is now
   throttled to 5 MB/s (`--max-rate-mbs 5`), so that one failing transport cannot flood MV2's
   network with ~100 GB per part. `--max-minutes 690` stops starting new files after 690 minutes so
   the per-part summary is always written (a file not started is `SKIPPED_TIME` and counts as
   failed, exit 7). Each file also records the range reader's request, byte and retry counts and
   the process's peak memory (VmHWM). The event selection, the copy rule, the mass formula, the
   CSV columns, the file split, the key pins, the attempts per file (3) and the exit codes are
   unchanged; library versions are unchanged (`requirements.txt`). Unit tests: the 30 of 0.1.2
   (version and method-list tests updated) plus 11 new (41), including an end-to-end test (inside
   the job, where uproot is installed) that writes a small ROOT file and reads it back through the
   new file object, with and without the prefetch, comparing every value.
3. **Which runs count.** The six parts are re-filed as `-v3`: `tsplit-match-nom-p{0,1,2,3}-v3`,
   `tsplit-match-ph7-v3`, `tsplit-match-pth1-v3`, with the same pins as AMENDMENT-0.2.5 point 4
   (`--keys-summary-sha256 fa26bebc...`, `--keys-ref main`, `--tsplit-sha256 5939aded...`) and
   the same per-part cache folders. Only the `-v3` parts are graded. Under the queue's rule that
   only the newest version of a name runs, the five `-v2` jobs still waiting will not run; if one
   runs anyway, its output is kept and committed as information but not graded. The failed
   `nom-p2-v2` output (one file's rows in a gzip stream cut off by the kill) is committed under
   `results/tsplit-match-nom-p2-v2/` as a record, unopened.
4. **Grade step (replaces 0.2.6 point 5).** Before `tsplit-grade-v1` is filed, grade_job 0.1.2
   will be committed with exactly two changes from 0.1.1: it accepts match_job "0.1.3" (and
   nothing else for the parts it grades), and its default part folders are
   `results/tsplit-match-<group>-p<k>-v3` / `results/tsplit-match-<group>-v3`. All checks,
   gates, the classification, the bootstrap and the H1/H1r bands stay as they are.
5. **Order.** This file, match_job 0.1.3, its tests and `check_main.py` (which now also requires
   this amendment on main and exits 9 otherwise) are committed in one publish step before any
   `-v3` job can pass its first step.

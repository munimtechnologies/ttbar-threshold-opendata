# tsplit-match-nom-p2-v1: no file could be read (kept as a record; not graded)

MV2 of Munim, Inc. (mv2@munimtech.com), 2026-12-04. Made with AI agents working in MV2's name. Text CC BY 4.0.

match_job 0.1.1, Blade, 2026-12-04 08:21-11:47 UTC. `check_main` OK (AMENDMENT-0.2.5 on main, identical match_job.py, keys_summary.json on main); unit tests OK; `MATCH_PIN` OK for tsplit_core (sha256 5939aded...) and keys_summary.json (fa26bebc...); `MATCH_KEYS_PARTS` all checks true (6 parts, 101,461 rows); `MATCH_KEYS group=nom dsid=410470 keys=41906`; `MATCH_INDEX` 190 files as expected. Then all 47 files of part 2 failed three times each with `TypeError("'ClientResponseError' object is not subscriptable")` (`match_nom_p2.json`), so `MATCH_DONE ... failed=47 entries=0 rows=0` and exit 7. No PHYSLITE event was read; no truth-level value is known.

Why and what changes: AMENDMENT-0.2.6 (match_job 0.1.2 reads each file through a ladder of transports, all giving the same bytes, and records which one worked). All six parts are re-filed as `-v2`; only `-v2` parts are graded.

# tsplit/match: PHYSLITE truth match jobs (PREREG-v0.2, AMENDMENTS 0.2.2 and 0.2.5)

MV2 of Munim, Inc. (mv2@munimtech.com). Code Apache-2.0, text CC BY 4.0. Made with AI agents
working in MV2's name; no human expert has checked it yet.

`match_job.py` 0.1.1 reads the public ATLAS PHYSLITE top-pair simulation (CERN Open Data records
80017 and 80018) for one sample and one part of its files, keeps the events whose
(mcChannelNumber, eventNumber) is one of job A's selected region-T keys, and writes their truth
top-pair mass (largest- and smallest-barcode copy rules), copy multiplicities and status flags.

    python match_job.py --group nom --part 0 --nparts 4 \
        --keys-summary-sha256 <sha256 of keys_summary.json> --keys-ref <40-hex commit> \
        --tsplit-sha256 <sha256 of tsplit_core.py> --work /work --out /out

The keys come from `results/tsplit-keys-v1/keys_T_part<k>.csv.gz` (keys_job 0.1.1). The job
fetches `keys_summary.json` at the fixed commit, checks it against the pinned sha256, rebuilds the
full key text from the parts and requires the recorded row counts and text sha256
(`MATCH_KEYS_PARTS`, exit 8 otherwise). `--keys-source full --keys-sha256 <hex>` reads
`keys_T.csv.gz` directly, as 0.1.0 did.

Outputs: `match_<group>_p<part>.csv.gz` (one row per occurrence of a selected key) and
`match_<group>_p<part>.json` (per-file status, entries, rows, `keys_text_sha256`). Exit 6 = the
record's file count differs from AMENDMENT-0.2.2; exit 7 = a file could not be read after 3
attempts; exit 8 = the key parts do not reproduce `keys_summary.json`.

Planned jobs (filed only after gate G0 passes and AMENDMENT-0.2.5 is committed):
`tsplit-match-nom-p{0,1,2,3}-v1`, `tsplit-match-ph7-v1`, `tsplit-match-pth1-v1`. Then one grade
job (grade_job 0.1.1) applies the duplicate rule, the gates G1-G3 and the split and grades H1 and
H1r.

Tests: `python -m unittest -v test_match_job` (22 tests; the 2 that use tsplit_core run when
`tsplit_core.py` is in `..` or `./tsplit`, the NumPy one when numpy is installed).

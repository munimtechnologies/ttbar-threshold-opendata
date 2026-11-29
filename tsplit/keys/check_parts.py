# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""check_parts 0.1.0 (AMENDMENT-0.2.4): after keys_job 0.1.1, rebuild keys_T.csv from the
keys_T_part<k>.csv.gz files and check it equals keys_T.csv.gz, the recorded text sha256 and
the row count in keys_summary.json; also report each part's compressed size against the
2,000,000-byte commit limit. Prints PARTS_CHECK OK or exits 6.

    python check_parts.py --out /out
"""
import argparse
import gzip
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import keys_job as kj  # noqa: E402

LIMIT = 2000000


def read_gz(path):
    with gzip.open(path, "rt", encoding="utf-8", newline="") as fh:
        return fh.read()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    with open(os.path.join(a.out, "keys_summary.json")) as fh:
        summ = json.load(fh)
    info = summ["keys_T"]
    full = read_gz(os.path.join(a.out, info["file"]))
    texts, ok = [], True
    for p in info["parts"]:
        path = os.path.join(a.out, p["file"])
        size = os.path.getsize(path)
        t = read_gz(path)
        n = t.count("\n") - 1
        good = size < LIMIT and n == p["rows"]
        ok = ok and good
        print("PARTS_FILE %s rows=%d bytes=%d %s" % (p["file"], n, size,
                                                     "OK" if good else "BAD"), flush=True)
        texts.append(t)
    rebuilt = kj.rebuild_from_parts(texts) if texts else kj.CSV_HEADER + "\n"
    sha = hashlib.sha256(full.encode("utf-8")).hexdigest()
    checks = {"rebuilt_equals_full": rebuilt == full,
              "sha_matches_record": sha == info["text_sha256"],
              "rows_match_summary": full.count("\n") - 1 == summ["rows_keys_T"] == info["rows"]}
    ok = ok and all(checks.values())
    print("PARTS_CHECK %s parts=%d rows=%d full_text_sha256=%s %s" % (
        "OK" if ok else "FAIL", len(info["parts"]), info["rows"], sha,
        json.dumps(checks, sort_keys=True)), flush=True)
    return 0 if ok else 6


if __name__ == "__main__":
    sys.exit(main())

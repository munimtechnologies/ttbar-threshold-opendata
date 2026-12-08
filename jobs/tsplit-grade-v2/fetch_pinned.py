# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""fetch_pinned 0.1.0 -- bootstrap for job tsplit-grade-v2 (NOTE-0.2.7b).

Fetches the grading code of tsplit-grade-v1 UNCHANGED from the fixed commit 4fefc13a (where
NOTE-0.2.7a shipped it) and refuses unless every file's sha256 equals the value tsplit-grade-v1
printed for its own copy (results/tsplit-grade-v1/out/sha256.txt). Nothing is edited.
"""
import hashlib
import os
import sys
import urllib.request

REPO = "munimtechnologies/ttbar-threshold-opendata"
REF = "4fefc13aeb775f6e5ee0c87a2066959e64939341"
FILES = {  # repo path -> (local name, sha256 printed by tsplit-grade-v1)
    "tsplit/grade/grade_job.py": (
        "grade_job.py", "904c95baa143fa00121423016c0cf2f78771211546bc3c1d5c2f500100fd80b9"),
    "tsplit/grade/test_grade_job.py": (
        "test_grade_job.py", "546f48ba5ef79eb2c7c18ef688384fd2394e8b66d2becf9d61af17326731f8f0"),
    "jobs/tsplit-grade-v1/run_grade.py": (
        "run_grade.py", "75a51c7d86a196cdb8935edc49c197d5109dd8d415a2205d07dd9a7b172abb3e"),
    "NOTE-0.2.7a.md": (
        "NOTE-0.2.7a.md", "f9307aec92683fb2667da8842a0c23dac82f693a7ef7c74fc4007cc48c792b25"),
}


def sha_ok(data, want):
    """True if the raw bytes, or the bytes with CRLF turned into LF, hash to want."""
    raw = hashlib.sha256(data).hexdigest()
    lf = hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()
    return raw == want or lf == want, raw


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    bad = 0
    for path, (local, want) in sorted(FILES.items()):
        url = "https://raw.githubusercontent.com/%s/%s/%s" % (REPO, REF, path)
        req = urllib.request.Request(url, headers={"User-Agent": "mv2-tsplit-fetch/0.1"})
        try:
            with urllib.request.urlopen(req, timeout=120) as fh:
                data = fh.read()
        except Exception as exc:  # pragma: no cover - network
            print("FETCH_FAIL %s (%r)" % (path, exc))
            bad += 1
            continue
        ok, raw = sha_ok(data, want)
        print("FETCH_%s %s ref=%s sha256=%s want=%s" % ("OK" if ok else "MISMATCH", path, REF,
                                                         raw, want))
        if not ok:
            bad += 1
            continue
        with open(os.path.join(here, local), "wb") as fh:
            fh.write(data)
    print("FETCH_DONE problems=%d" % bad)
    return 0 if bad == 0 else 5


if __name__ == "__main__":
    sys.exit(main())

# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""fetch_pinned_cd 0.1.0 -- bootstrap for job tsplit-grade-cd-v1 (AMENDMENT-0.2.9).

Step 1 (order): refuses (exit 9) until main of the public repository holds AMENDMENT-0.2.9.md
and the shipped grade_cd.py / test_grade_cd.py byte-for-byte (CRLF/LF ignored), so the rule is
public before any grade is computed. Retries every 5 minutes for at most 2 hours.
Step 2 (pins): fetches grade_job.py 0.1.2 UNCHANGED from commit 4fefc13a and refuses (exit 5)
unless its sha256 equals the value tsplit-grade-v1, -v2 and -rk-v1 printed.
"""
import hashlib
import os
import sys
import time
import urllib.request

REPO = "munimtechnologies/ttbar-threshold-opendata"
PIN_REF = "4fefc13aeb775f6e5ee0c87a2066959e64939341"
PINNED = {"tsplit/grade/grade_job.py": (
    "grade_job.py", "904c95baa143fa00121423016c0cf2f78771211546bc3c1d5c2f500100fd80b9")}
ORDER = {  # repo path on main -> local shipped copy
    "AMENDMENT-0.2.9.md": "AMENDMENT-0.2.9.md",
    "tsplit/grade/grade_cd.py": "grade_cd.py",
    "tsplit/grade/test_grade_cd.py": "test_grade_cd.py",
}
WAIT_S, STEP_S = 7200, 300


def lf(b):
    return b.replace(b"\r\n", b"\n")


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "mv2-tsplit-cd/0.1",
                                               "Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=120) as fh:
        return fh.read()


def order_ok(here):
    bad = []
    for path, local in sorted(ORDER.items()):
        with open(os.path.join(here, local), "rb") as fh:
            want = hashlib.sha256(lf(fh.read())).hexdigest()
        try:
            data = get("https://raw.githubusercontent.com/%s/main/%s?t=%d" % (REPO, path, time.time()))
            got = hashlib.sha256(lf(data)).hexdigest()
        except Exception as exc:  # pragma: no cover - network
            got = "error %r" % (exc,)
        if got != want:
            bad.append("%s main=%s shipped=%s" % (path, got[:80], want))
    return bad


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    t0 = time.time()
    while True:
        bad = order_ok(here)
        if not bad:
            print("ORDER_DONE OK after %.0f s" % (time.time() - t0), flush=True)
            break
        if time.time() - t0 > WAIT_S:
            for b in bad:
                print("ORDER_MISMATCH " + b, flush=True)
            print("ORDER_DONE REFUSED", flush=True)
            return 9
        print("ORDER_WAIT %d mismatches" % len(bad), flush=True)
        time.sleep(STEP_S)
    probs = 0
    for path, (local, want) in sorted(PINNED.items()):
        url = "https://raw.githubusercontent.com/%s/%s/%s" % (REPO, PIN_REF, path)
        try:
            data = get(url)
        except Exception as exc:  # pragma: no cover - network
            print("FETCH_FAIL %s (%r)" % (path, exc), flush=True)
            probs += 1
            continue
        raw = hashlib.sha256(data).hexdigest()
        ok = want in (raw, hashlib.sha256(lf(data)).hexdigest())
        print("FETCH_%s %s ref=%s sha256=%s want=%s" % ("OK" if ok else "MISMATCH", path, PIN_REF,
                                                         raw, want), flush=True)
        if not ok:
            probs += 1
            continue
        with open(os.path.join(here, local), "wb") as fh:
            fh.write(data)
    print("FETCH_DONE problems=%d" % probs, flush=True)
    return 0 if probs == 0 else 5


if __name__ == "__main__":
    sys.exit(main())

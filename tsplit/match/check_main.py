# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""Order guard for the tsplit match jobs (AMENDMENT-0.2.5 point 4; 0.2.6 point 4; 0.2.7 point 5).

Refuses to let a match job run unless, on the main branch of ttbar-threshold-opendata,
  * AMENDMENT-0.2.5.md, AMENDMENT-0.2.6.md and AMENDMENT-0.2.7.md exist,
  * tsplit/match/match_job.py equals the copy shipped with this job (line endings ignored),
  * results/tsplit-keys-v1/keys_summary.json exists (job A's G0-PASSED outputs).
Prints CHECK_MAIN lines; exit 9 on any failure. Standard library only."""
import hashlib
import sys
import time
import urllib.request

RAW = "https://raw.githubusercontent.com/munimtechnologies/ttbar-threshold-opendata/main/"
AMENDMENTS = (("AMENDMENT-0.2.5.md", b"AMENDMENT 0.2.5"), ("AMENDMENT-0.2.6.md", b"AMENDMENT 0.2.6"),
              ("AMENDMENT-0.2.7.md", b"AMENDMENT 0.2.7"))


def get(path):
    last = None
    for k in range(4):
        try:
            req = urllib.request.Request(RAW + path, headers={"User-Agent": "mv2-tsplit-check/0.3"})
            with urllib.request.urlopen(req, timeout=120) as fh:
                return fh.read()
        except Exception as exc:  # noqa: BLE001
            last = exc
            time.sleep(10 * (k + 1))
    print("CHECK_MAIN FAIL cannot fetch %s: %r" % (path, last), flush=True)
    return None


def norm(b):
    return b.replace(b"\r\n", b"\n")


def main():
    ok = True
    for path, marker in AMENDMENTS:
        amend = get(path)
        if amend is None or marker not in amend:
            print("CHECK_MAIN FAIL %s missing on main" % path, flush=True)
            ok = False
        else:
            print("CHECK_MAIN OK %s sha256=%s" % (path, hashlib.sha256(amend).hexdigest()))
    remote = get("tsplit/match/match_job.py")
    with open("match_job.py", "rb") as fh:
        local = fh.read()
    if remote is None or norm(remote) != norm(local):
        print("CHECK_MAIN FAIL tsplit/match/match_job.py on main differs from the shipped copy",
              flush=True)
        ok = False
    else:
        print("CHECK_MAIN OK match_job.py equals main sha256=%s"
              % hashlib.sha256(norm(local)).hexdigest())
    summ = get("results/tsplit-keys-v1/keys_summary.json")
    if summ is None:
        ok = False
    else:
        print("CHECK_MAIN OK keys_summary.json sha256=%s" % hashlib.sha256(summ).hexdigest())
    print("CHECK_MAIN_RESULT %s" % ("OK" if ok else "FAIL"), flush=True)
    return 0 if ok else 9


if __name__ == "__main__":
    sys.exit(main())

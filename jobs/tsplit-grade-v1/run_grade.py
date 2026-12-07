# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""run_grade 0.1.0 -- wrapper for job tsplit-grade-v1 (ttbar-threshold-opendata, PREREG-v0.2).

NOTE-0.2.7a: grade_job 0.1.2 and the last three -v3 match parts are committed in the same run that
files this job. So the job must not grade anything until they are public. This wrapper:

  prep   fetches tsplit/tsplit_core.py from main into ./tsplit/ and refuses unless its sha256 is
         the pinned one (for the end-to-end tests of grade_job).
  grade  (1) resolves the current head commit of main (40 hex) and refuses, with retries, until at
         that commit tsplit/grade/grade_job.py and test_grade_job.py equal the shipped copies
         (sha256 of the bytes with CRLF turned into LF), and all six -v3 part summaries exist;
         (2) runs grade_job.py --ref <that commit> with the pinned tsplit_core and keys_summary
         sha256, so every input is read at ONE fixed commit (AMENDMENT-0.2.5 / 0.2.7).
Nothing in the grade step itself changes; grade_job 0.1.2 does all the grading.
"""
import hashlib
import json
import os
import subprocess
import sys
import time
import urllib.request

REPO = "munimtechnologies/ttbar-threshold-opendata"
RAW = "https://raw.githubusercontent.com/%s/%%s/%%s" % REPO
API_HEAD = "https://api.github.com/repos/%s/commits/main" % REPO
TSPLIT_SHA256 = "5939aded4528a74c4d74f14c2535a4a9cabd9db61fbebe0fe8607a95794e85a0"
KEYS_SUMMARY_SHA256 = "fa26bebca42e22843664ed504c0294c1738f8ab68fee55f70c4e9bc1f50244df"
SHIPPED = {"tsplit/grade/grade_job.py": "grade_job.py",
           "tsplit/grade/test_grade_job.py": "test_grade_job.py"}
PARTS = ["results/tsplit-match-nom-p%d-v3/match_nom_p%d.json" % (k, k) for k in range(4)] + [
    "results/tsplit-match-ph7-v3/match_ph7_p0.json",
    "results/tsplit-match-pth1-v3/match_pth1_p0.json"]
TRIES, WAIT_S = 12, 600


def get(url, timeout=120):
    req = urllib.request.Request(url, headers={"User-Agent": "mv2-tsplit-grade-run/0.1",
                                               "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=timeout) as fh:
        return fh.read()


def norm_sha(data):
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def prep(here):
    data = get(RAW % ("main", "tsplit/tsplit_core.py"))
    sha = hashlib.sha256(data).hexdigest()
    if sha != TSPLIT_SHA256:
        print("RUNGRADE_PREP FAIL tsplit_core sha256 %s != pinned %s" % (sha, TSPLIT_SHA256))
        return 3
    os.makedirs(os.path.join(here, "tsplit"), exist_ok=True)
    with open(os.path.join(here, "tsplit", "tsplit_core.py"), "wb") as fh:
        fh.write(data)
    print("RUNGRADE_PREP OK tsplit_core sha256=%s bytes=%d" % (sha, len(data)))
    return 0


def check_at(ref, here):
    """Returns a list of problems at commit ref (empty = ready)."""
    probs = []
    for path, local in SHIPPED.items():
        with open(os.path.join(here, local), "rb") as fh:
            want = norm_sha(fh.read())
        try:
            got = norm_sha(get(RAW % (ref, path)))
        except Exception as exc:  # pragma: no cover - network
            probs.append("%s unreadable (%r)" % (path, exc))
            continue
        if got != want:
            probs.append("%s differs from shipped copy" % path)
        else:
            print("RUNGRADE_FILE_OK %s sha256=%s" % (path, got))
    for path in PARTS:
        try:
            s = json.loads(get(RAW % (ref, path)).decode("utf-8"))
        except Exception as exc:  # pragma: no cover - network
            probs.append("%s unreadable (%r)" % (path, exc))
            continue
        if s.get("match_job") != "0.1.3":
            probs.append("%s match_job %r" % (path, s.get("match_job")))
        else:
            print("RUNGRADE_PART_OK %s files_total=%s failed_files=%s" % (
                path, s.get("files_total"), s.get("failed_files")))
    return probs


def grade(here, out):
    ref = None
    for k in range(TRIES):
        try:
            head = json.loads(get(API_HEAD).decode("utf-8"))
            ref = str(head["sha"])
            probs = check_at(ref, here)
        except Exception as exc:  # pragma: no cover - network
            probs = ["head lookup failed (%r)" % (exc,)]
        if not probs:
            break
        print("RUNGRADE_WAIT try=%d/%d ref=%s problems=%s" % (k + 1, TRIES, ref, probs[:4]),
              flush=True)
        ref = None
        if k + 1 < TRIES:
            time.sleep(WAIT_S)
    if ref is None or len(ref) != 40:
        print("RUNGRADE_FAIL inputs never became public on main; nothing graded")
        return 4
    print("RUNGRADE_REF %s" % ref, flush=True)
    with open(os.path.join(out, "ref.txt"), "w") as fh:
        fh.write(ref + "\n")
    cmd = [sys.executable, os.path.join(here, "grade_job.py"), "--ref", ref,
           "--tsplit-sha256", TSPLIT_SHA256, "--keys-summary-sha256", KEYS_SUMMARY_SHA256,
           "--work", os.path.join(here, "gwork"), "--out", out]
    print("RUNGRADE_CMD %s" % " ".join(cmd[1:]), flush=True)
    return subprocess.call(cmd)


def main(argv):
    here = os.path.dirname(os.path.abspath(__file__))
    if len(argv) >= 1 and argv[0] == "prep":
        return prep(here)
    if len(argv) >= 2 and argv[0] == "grade":
        os.makedirs(argv[1], exist_ok=True)
        return grade(here, argv[1])
    print("usage: run_grade.py prep | grade <out dir>")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

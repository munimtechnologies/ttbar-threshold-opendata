# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""match_job 0.1.3 -- the PHYSLITE match jobs of PREREG-v0.2 (tsplit), ttbar-threshold-opendata.

0.1.3 (AMENDMENT-0.2.7, 2026-12-04): HOW a PHYSLITE file is read, and nothing else.
  tsplit-match-nom-p2-v2 (0.1.2) read its first file through uproot's HTTPSource ('http-portal')
  and was then killed for memory (2 GB cap, peak 1.84 GB) 11 minutes into its second file; the
  fsspec source still failed with the hidden ClientResponseError. 0.1.3 adds two transports that
  hand uproot a plain file object (uproot's ObjectSource): 'range-portal' and 'range-eos'. Each
  read of the file object is ONE plain HTTP range GET (urllib, one at a time, answer must be 206
  with exactly the bytes asked for, retried with back-off up to RANGE_TRIES times), with a small
  read-ahead block. Before each tree.arrays call the byte ranges of the baskets it will read
  (fBasketSeek, fBasketBytes) are prefetched, merged into blocks, 8 plain range requests at a
  time, and uproot's reads are then served from those blocks (a prefetch failure only falls back
  to plain reads). Memory is the bytes asked for; no multipart parsing.
  The methods tried, and their order, are now chosen on the command line (--methods; default
  range-portal,range-eos,download). Also new, all information only: per-file request/byte/retry
  counts of the range reader, the process's peak memory (VmHWM) after each file, a throttle for
  the whole-file download (--max-rate-mbs) and a time budget (--max-minutes) after which no new
  file is started (such files are SKIPPED_TIME and count as failed, exit 7) so that the summary
  is always written. Event selection, the copy rule, the mass formula, the CSV columns, the file
  split, the keys and their pins and the exit codes are unchanged from 0.1.1/0.1.2.

0.1.2 (AMENDMENT-0.2.6): ladder of transports fsspec-portal > http-portal > fsspec-eos >
  http-eos > download; sticky; ladder_errors; 1 KiB probe.
0.1.1 (AMENDMENT-0.2.5): (1) region-T keys rebuilt from keys_T_part<k>.csv.gz, pinned through
  keys_summary.json's sha256; (2) NumPy-safe JSON writes.

For one top-pair sample (group nom / ph7 / pth1) and one part of its PHYSLITE files, this job
reads EventInfo (mcChannelNumber, eventNumber, runNumber if present) and the TruthTop container
of every event, keeps the events whose (mcChannelNumber, eventNumber) is a selected region-T key
of job A, and writes for EVERY occurrence of such a key one row:

    match_<group>_p<part>.csv.gz
    dsid,event,run,file,entry,n_t,n_tbar,mtt_l,mtt_s,st_t,st_tbar,s62

n_t / n_tbar: TruthTop entries with pdgId +6 / -6. mtt_l: truth m(tt) in GeV of the
largest-barcode +6 and -6 entries (PREREG-v0.2 copy rule, tsplit_core.pick_tops 'largest');
mtt_s: the same with the smallest barcode (information only). 'nan' if the rule finds no pair.
st_t / st_tbar: status of the largest-barcode copies (-1 if none). s62: 1 if both are status 62
(gate G2 helper, tsplit_core.largest_is_status62).

Nothing is graded here. Duplicate keys are detected by the grade job, which reads every part.
tsplit_core 0.1.0 is fetched from the repository and PINNED by sha256.

    python match_job.py --group nom --part 0 --nparts 4 --keys-summary-sha256 <hex> \
        --keys-ref main --tsplit-sha256 <hex> --work /work --out /out --cache-dir /data/dl \
        --methods range-portal,range-eos,download --max-rate-mbs 5 --max-minutes 690
"""
import argparse
import bisect
import concurrent.futures
import csv
import gzip
import hashlib
import io
import json
import math
import os
import re
import shutil
import sys
import threading
import time
import urllib.request

VERSION = "0.1.3"
UA = "mv2-tsplit-match/0.1.3"
RAW = "https://raw.githubusercontent.com/munimtechnologies/ttbar-threshold-opendata/main/"
KEYS_DIR = "results/tsplit-keys-v1/"
KEYS_PATH = KEYS_DIR + "keys_T.csv.gz"
KEYS_SUMMARY_PATH = KEYS_DIR + "keys_summary.json"
TSPLIT_PATH = "tsplit/tsplit_core.py"
API = "https://opendata.cern.ch/api/records/%d"
PART_RE = r"keys_T_part\d+\.csv\.gz"

# Fixed by PREREG-v0.2 and AMENDMENT-0.2.2 (index keys read from the CERN Open Data records on
# 2026-11-26; file counts as listed there).
SAMPLES = {
    "nom": {"record": 80017, "dsid": 410470, "files": 190,
            "index": r"PhPy8EG_A14_ttbar_hdamp258p75_nonallhad_file_index\.json"},
    "ph7": {"record": 80018, "dsid": 411234, "files": 35,
            "index": r"PowhegHerwig7EvtGen_tt_hdamp258p75_713_dil_file_index\.json"},
    "pth1": {"record": 80018, "dsid": 601491, "files": 28,
             "index": r"PhPy8EG_A14_ttbar_pThard1_dil_file_index\.json"},
}
EI_EVENT = "EventInfoAuxDyn.eventNumber"
EI_CHAN = "EventInfoAuxDyn.mcChannelNumber"
TOP = {"pdgId": "TruthTopAuxDyn.pdgId", "barcode": "TruthTopAuxDyn.barcode",
       "status": "TruthTopAuxDyn.status", "px": "TruthTopAuxDyn.px",
       "py": "TruthTopAuxDyn.py", "pz": "TruthTopAuxDyn.pz", "e": "TruthTopAuxDyn.e"}
CSV_HEADER = "dsid,event,run,file,entry,n_t,n_tbar,mtt_l,mtt_s,st_t,st_tbar,s62"
STEP = 50000
ATTEMPTS = 3
# Every read transport known to the job (0.1.2's five, then 0.1.3's two range-file ones).
METHODS = ("fsspec-portal", "http-portal", "fsspec-eos", "http-eos", "download",
           "range-portal", "range-eos")
# 0.1.3 default order (AMENDMENT-0.2.7).
DEFAULT_METHODS = "range-portal,range-eos,download"
MAX_PROBES = 3
RANGE_TRIES = 6
RANGE_MIN_FETCH = 128 << 10
PREFETCH_WORKERS = 8
PREFETCH_GAP = 64 << 10
PREFETCH_MAX_BLOCK = 8 << 20


# ----------------------------------------------------------------------------- pure helpers
def json_default(o):
    """JSON fallback for NumPy scalars/arrays without importing numpy (0.1.1 fix)."""
    if hasattr(o, "item") and callable(o.item):
        try:
            return o.item()
        except (TypeError, ValueError):
            pass
    if hasattr(o, "tolist") and callable(o.tolist):
        return o.tolist()
    raise TypeError("Object of type %s is not JSON serializable" % type(o).__name__)


def is_root(f):
    for k in ("uri", "filename", "key"):
        if re.search(r"\.root(\.\d+)?$", str(f.get(k, ""))):
            return True
    return False


def index_files(record_json, index_regex):
    """ROOT files of every _file_indices entry whose key matches index_regex, de-duplicated by
    uri and sorted by uri. Returns (matched_index_keys, files)."""
    md = record_json.get("metadata", record_json)
    keys, seen, out = [], set(), []
    for ix in md.get("_file_indices", []) or []:
        key = str(ix.get("key", ""))
        if not re.search(index_regex, key):
            continue
        keys.append(key)
        for f in ix.get("files") or []:
            if isinstance(f, dict) and is_root(f):
                u = str(f.get("uri", ""))
                if u and u not in seen:
                    seen.add(u)
                    out.append(f)
    out.sort(key=lambda f: str(f.get("uri", "")))
    return keys, out


def part_files(files, part, nparts):
    """Round-robin split of the sorted file list: part p gets files p, p + n, p + 2n, ..."""
    if nparts < 1 or not 0 <= part < nparts:
        raise ValueError("bad part %r of %r" % (part, nparts))
    return files[part::nparts]


def https_urls(uri):
    out = []
    if "/eos/" in uri:
        tail = "/eos/" + uri.split("/eos/", 1)[1]
        out.append("https://opendata.cern.ch" + tail)
        out.append("https://eospublic.cern.ch:8444/" + tail)
    return out


def method_url(name, urls):
    """The URL a read method uses (portal = urls[0], eos = urls[1])."""
    if name.endswith("-portal"):
        return urls[0]
    if name.endswith("-eos"):
        return urls[1]
    raise ValueError("method %r has no single URL" % (name,))


def parse_methods(text):
    """0.1.3: '--methods' text -> tuple of method names, in the order given. Every name must be
    one of METHODS, at least one, no repeats."""
    names = tuple(s.strip() for s in str(text).split(",") if s.strip())
    if not names:
        raise ValueError("no read method given")
    for n in names:
        if n not in METHODS:
            raise ValueError("unknown read method %r" % (n,))
    if len(set(names)) != len(names):
        raise ValueError("a read method is repeated")
    return names


def method_plan(start, n):
    """Order in which n read methods are tried, beginning with `start` (the method that last
    worked), then the later ones, then the earlier ones."""
    if n < 1 or not 0 <= start < n:
        raise ValueError("bad start %r of %r" % (start, n))
    return list(range(start, n)) + list(range(0, start))


def describe_exc(exc, depth=3):
    """repr of an exception plus up to `depth` causes/contexts (0.1.2 error records)."""
    out, seen = [], set()
    e = exc
    while e is not None and len(out) <= depth and id(e) not in seen:
        seen.add(id(e))
        out.append(repr(e)[:300])
        e = e.__cause__ or e.__context__
    return " <- ".join(out)


class LadderError(RuntimeError):
    """Every read method failed for one file; .errors lists them."""

    def __init__(self, errors):
        super().__init__("all read methods failed: " + "; ".join(errors)[:1500])
        self.errors = list(errors)


def read_ladder(names, start, read_fn):
    """Tries read_fn(name) in method_plan order. Returns (index used, result, errors of the
    methods that failed before it). Raises LadderError if every method fails."""
    errs = []
    for i in method_plan(start, len(names)):
        try:
            return i, read_fn(names[i]), errs
        except Exception as exc:  # noqa: BLE001
            errs.append("%s: %s" % (names[i], describe_exc(exc)))
    raise LadderError(errs)


def download_to(url, dest, size, opener=None, chunk=8 << 20, timeout=300, max_rate=0.0,
                clock=time.monotonic, sleep=time.sleep):
    """One sequential GET of `url` into `dest` (via dest + '.part'). The byte count must equal
    `size` when size > 0. Never leaves a .part file behind. Returns the byte count.
    0.1.3: max_rate > 0 (bytes per second) throttles the download to at most that average."""
    opener = opener or urllib.request.urlopen
    tmp = dest + ".part"
    got = 0
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        t0 = clock()
        with opener(req, timeout=timeout) as fh, open(tmp, "wb") as out:
            while True:
                b = fh.read(chunk)
                if not b:
                    break
                out.write(b)
                got += len(b)
                if max_rate > 0:
                    ahead = got / float(max_rate) - (clock() - t0)
                    if ahead > 0:
                        sleep(ahead)
        if size > 0 and got != size:
            raise IOError("downloaded %d bytes, the record index says %d" % (got, size))
        os.replace(tmp, dest)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    return got


def probe_range(url, start, length=1024, opener=None, timeout=60):
    """Diagnostic: one plain HTTP range request; returns a short text (status, bytes)."""
    opener = opener or urllib.request.urlopen
    req = urllib.request.Request(url, headers={
        "User-Agent": UA, "Range": "bytes=%d-%d" % (start, start + length - 1)})
    try:
        with opener(req, timeout=timeout) as fh:
            data = fh.read()
            return "HTTP %s %d bytes" % (getattr(fh, "status", "?"), len(data))
    except Exception as exc:  # noqa: BLE001
        code = getattr(exc, "code", None)
        return "HTTP %s %s" % (code if code is not None else "-", repr(exc)[:200])


def fetch_range(url, start, stop, opener=None, timeout=120):
    """0.1.3: one plain HTTP range GET of bytes [start, stop). The answer must be HTTP 206 with
    exactly stop - start bytes; anything else raises IOError (a 200 body is never read)."""
    if stop <= start:
        raise ValueError("empty range %d-%d" % (start, stop))
    opener = opener or urllib.request.urlopen
    req = urllib.request.Request(url, headers={
        "User-Agent": UA, "Range": "bytes=%d-%d" % (start, stop - 1)})
    with opener(req, timeout=timeout) as fh:
        status = getattr(fh, "status", None)
        if status != 206:
            raise IOError("HTTP %s instead of 206 for bytes %d-%d" % (status, start, stop - 1))
        data = fh.read()
    if len(data) != stop - start:
        raise IOError("got %d bytes for a %d-byte range at %d" % (len(data), stop - start, start))
    return data


def merge_ranges(ranges, gap=PREFETCH_GAP, max_block=PREFETCH_MAX_BLOCK, size=None):
    """0.1.3: sorted byte ranges [a, b) -> fewer blocks: a range is joined to the previous block
    when it starts at most `gap` bytes after the block's end (or overlaps it) and the joined
    block stays <= max_block bytes. Ranges are clipped to [0, size) when size is given."""
    rs = sorted((int(a), int(b)) for a, b in ranges)
    out = []
    for a, b in rs:
        a = max(0, a)
        if size is not None:
            b = min(b, int(size))
        if b <= a:
            continue
        if out and a - out[-1][1] <= gap and max(b, out[-1][1]) - out[-1][0] <= max_block:
            out[-1] = (out[-1][0], max(b, out[-1][1]))
        else:
            out.append((a, b))
    return out


class RangeFile(object):
    """0.1.3: a read-only, seekable file object over HTTP range requests, handed to uproot
    (uproot.open(file_object) uses its ObjectSource: seek(start) then read(stop - start), one at
    a time). Each fetch is one fetch_range call, retried up to `tries` times with back-off; a
    read smaller than `min_fetch` fetches `min_fetch` bytes (clipped at the end of the file) and
    later reads inside that block are served from it. prefetch(ranges) fetches the byte ranges
    the next uproot read will ask for (merged into blocks, several requests at a time) so that
    those reads are served from memory; the blocks are replaced by the next prefetch. Either way
    the bytes returned are the file's bytes."""

    def __init__(self, url, size, fetch=None, tries=RANGE_TRIES, min_fetch=RANGE_MIN_FETCH,
                 sleep=time.sleep):
        if int(size) <= 0:
            raise ValueError("RangeFile needs the file size (got %r)" % (size,))
        if int(tries) < 1:
            raise ValueError("tries must be >= 1")
        self.url = url
        self.size = int(size)
        self._fetch = fetch or fetch_range
        self.tries = int(tries)
        self.min_fetch = max(1, int(min_fetch))
        self._sleep = sleep
        self._lock = threading.Lock()
        self.pos = 0
        self._buf_start = 0
        self._buf = b""
        self._blocks = []
        self._starts = []
        self.closed = False
        self.requests = 0
        self.bytes = 0
        self.retries = 0
        self.prefetched = 0
        self.block_hits = 0
        self.prefetch_errors = 0
        self.errors = []

    def _note_error(self, text):
        with self._lock:
            if len(self.errors) < 5:
                self.errors.append(text[:300])

    def prefetch(self, ranges, workers=PREFETCH_WORKERS, gap=PREFETCH_GAP,
                 max_block=PREFETCH_MAX_BLOCK):
        """Fetches the merged blocks of `ranges` (up to `workers` requests at a time) and keeps
        them for the following reads. Returns the number of blocks. Raises if a block fails."""
        self._blocks, self._starts = [], []
        merged = merge_ranges(ranges, gap, max_block, self.size)
        if not merged:
            return 0
        got = {}
        if workers <= 1 or len(merged) == 1:
            for a, b in merged:
                got[a] = self._get(a, b)
        else:
            with concurrent.futures.ThreadPoolExecutor(max_workers=int(workers)) as ex:
                futs = [(a, ex.submit(self._get, a, b)) for a, b in merged]
                for a, fut in futs:
                    got[a] = fut.result()
        self._blocks = sorted(got.items())
        self._starts = [a for a, _ in self._blocks]
        with self._lock:
            self.prefetched += len(merged)
        return len(merged)

    def seek(self, offset, whence=0):
        if whence == 0:
            new = int(offset)
        elif whence == 1:
            new = self.pos + int(offset)
        elif whence == 2:
            new = self.size + int(offset)
        else:
            raise ValueError("bad whence %r" % (whence,))
        if new < 0:
            raise ValueError("negative seek position %d" % new)
        self.pos = new
        return self.pos

    def tell(self):
        return self.pos

    def readable(self):
        return True

    def seekable(self):
        return True

    def _get(self, start, stop):
        last = None
        for k in range(self.tries):
            try:
                data = self._fetch(self.url, start, stop)
            except Exception as exc:  # noqa: BLE001
                last = exc
                with self._lock:
                    self.retries += 1
                self._note_error(describe_exc(exc))
                if k + 1 < self.tries:
                    self._sleep(min(60, 2 ** (k + 1)))
                continue
            with self._lock:
                self.requests += 1
                self.bytes += len(data)
            return data
        raise IOError("range %d-%d failed %d times: %s" % (
            start, stop - 1, self.tries, describe_exc(last)))

    def _from_blocks(self, start, stop):
        """The bytes [start, stop) if one prefetched block holds all of them, else None."""
        k = bisect.bisect_right(self._starts, start) - 1
        if k < 0:
            return None
        a, data = self._blocks[k]
        if stop <= a + len(data):
            return data[start - a:stop - a]
        return None

    def read(self, n=-1):
        if self.closed:
            raise ValueError("read from a closed RangeFile")
        if n is None or n < 0:
            n = self.size - self.pos
        start = self.pos
        stop = min(self.size, start + int(n))
        if stop <= start:
            return b""
        hit = self._from_blocks(start, stop) if self._blocks else None
        if hit is not None:
            self.block_hits += 1
            self.pos = stop
            return hit
        b0 = self._buf_start
        b1 = b0 + len(self._buf)
        if not (b0 <= start and stop <= b1):
            fetch_stop = min(self.size, max(stop, start + self.min_fetch))
            self._buf = self._get(start, fetch_stop)
            self._buf_start = b0 = start
        out = self._buf[start - b0:stop - b0]
        self.pos = stop
        return out

    def stats(self):
        return {"requests": self.requests, "bytes": self.bytes, "retries": self.retries,
                "prefetched_blocks": self.prefetched, "block_hits": self.block_hits,
                "prefetch_errors": self.prefetch_errors, "errors": list(self.errors[:3])}

    def close(self):
        self.closed = True
        self._buf = b""
        self._blocks, self._starts = [], []

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
        return False


def basket_ranges(tree, names, start, stop):
    """0.1.3: byte ranges [fBasketSeek, fBasketSeek + fBasketBytes) of the written (non-embedded)
    baskets of branches `names` that hold entries in [start, stop) -- the same ranges uproot
    reads for those baskets. Only used to prefetch; it never changes what is read."""
    out = []
    for nm in names:
        br = tree[nm]
        offs = list(br.entry_offsets)
        seeks = br.member("fBasketSeek")
        nbytes = br.member("fBasketBytes")
        nw = min(int(br.member("fWriteBasket")), len(offs) - 1, len(seeks), len(nbytes))
        for i in range(nw):
            if int(offs[i]) < stop and int(offs[i + 1]) > start:
                s = int(seeks[i])
                if s > 0 and int(nbytes[i]) > 0:
                    out.append((s, s + int(nbytes[i])))
    return out


def prefetch_hook(rf, workers=PREFETCH_WORKERS):
    """0.1.3: hook for scan_tree: before each tree.arrays call, prefetch the baskets it will
    read. Any failure is only counted and noted; uproot then reads those bytes itself."""
    def hook(tree, names, start, stop):
        try:
            rf.prefetch(basket_ranges(tree, names, start, stop), workers=workers)
        except Exception as exc:  # noqa: BLE001
            rf._blocks, rf._starts = [], []
            rf.prefetch_errors += 1
            rf._note_error("prefetch: " + describe_exc(exc))
    return hook


def peak_rss_mb(path="/proc/self/status"):
    """0.1.3 information: the process's peak resident memory (VmHWM) in MiB, -1 if unknown."""
    try:
        with open(path) as fh:
            for ln in fh:
                if ln.startswith("VmHWM:"):
                    return round(int(ln.split()[1]) / 1024.0, 1)
    except (OSError, ValueError, IndexError):
        pass
    return -1.0


def load_keys(text, dsid):
    """text: keys_T.csv contents (header dsid,run,event,group,...). Returns (set of event
    numbers for this dsid, rows for this dsid, rows read in total). Rows whose event number is
    negative or unreadable raise ValueError (the key file is produced by our own job)."""
    rd = csv.DictReader(io.StringIO(text))
    want = int(dsid)
    keys, n_dsid, n_all = set(), 0, 0
    for row in rd:
        n_all += 1
        if int(row["dsid"]) != want:
            continue
        ev = int(row["event"])
        if ev < 0:
            raise ValueError("negative event number %r" % (row["event"],))
        n_dsid += 1
        keys.add(ev)
    return keys, n_dsid, n_all


def rebuild_from_parts(texts):
    """Same rule as keys_job 0.1.1: decoded part texts in order -> full CSV text (header once).
    Every part must carry the same header line."""
    if not texts:
        return ""
    head = texts[0].split("\n", 1)[0]
    body = []
    for t in texts:
        if "\n" not in t:
            raise ValueError("part without a header line")
        h, rest = t.split("\n", 1)
        if h != head:
            raise ValueError("part header differs")
        body.append(rest)
    return head + "\n" + "".join(body)


def parts_plan(summary):
    """keys_summary.json (keys_job 0.1.1) -> (list of part file names, recorded rows, recorded
    text sha256). Raises ValueError on anything unexpected (names outside PART_RE, row counts
    that do not add up, a missing hash)."""
    info = summary["keys_T"]
    parts = info["parts"]
    names = [str(p["file"]) for p in parts]
    for nm in names:
        if not re.fullmatch(PART_RE, nm):
            raise ValueError("unexpected part name %r" % nm)
    if len(set(names)) != len(names):
        raise ValueError("duplicate part names")
    rows = int(info["rows"])
    if sum(int(p["rows"]) for p in parts) != rows:
        raise ValueError("part rows do not add up to %d" % rows)
    if "rows_keys_T" in summary and int(summary["rows_keys_T"]) != rows:
        raise ValueError("rows_keys_T differs from keys_T.rows")
    sha = str(info["text_sha256"]).lower()
    if not re.fullmatch(r"[0-9a-f]{64}", sha):
        raise ValueError("bad text_sha256")
    return names, rows, sha


def keys_text_from_parts(summary, part_blobs):
    """summary: parsed keys_summary.json; part_blobs: gzip bytes of each part, in the order of
    summary['keys_T']['parts']. Returns (full text, checks dict). The text is accepted only if
    every check is True: same number of parts, each part's row count as recorded, the rebuilt
    text's sha256 equal to the recorded text_sha256, and its row count as recorded."""
    names, rows, sha = parts_plan(summary)
    if len(part_blobs) != len(names):
        raise ValueError("got %d parts, summary lists %d" % (len(part_blobs), len(names)))
    texts = [gzip.decompress(b).decode("utf-8") for b in part_blobs]
    want_rows = [int(p["rows"]) for p in summary["keys_T"]["parts"]]
    got_rows = [t.count("\n") - 1 for t in texts]
    full = rebuild_from_parts(texts) if texts else ""
    checks = {"part_rows_match": got_rows == want_rows,
              "text_sha256_match": hashlib.sha256(full.encode("utf-8")).hexdigest() == sha,
              "rows_match": (full.count("\n") - 1) == rows}
    return full, checks


def entries_from_lists(pdg, bc, st, px, py, pz, e):
    """One event's TruthTop lists -> list of dicts (MeV kept)."""
    return [{"pdgId": int(pdg[i]), "barcode": int(bc[i]), "status": int(st[i]),
             "px": float(px[i]), "py": float(py[i]), "pz": float(pz[i]), "e": float(e[i])}
            for i in range(len(pdg))]


def mtt_from_pair(pair, inv_mass):
    """GeV from a (top, antitop) pair of entries with px, py, pz, e in MeV."""
    if pair is None:
        return float("nan")
    a = tuple(pair[0][k] * 0.001 for k in ("px", "py", "pz", "e"))
    b = tuple(pair[1][k] * 0.001 for k in ("px", "py", "pz", "e"))
    return inv_mass(a, b)


def truth_row(entries, ts):
    """Per-event truth summary with tsplit_core `ts` (pick_tops, inv_mass, largest_is_status62)."""
    n_t = sum(1 for x in entries if x["pdgId"] == 6)
    n_tb = sum(1 for x in entries if x["pdgId"] == -6)
    big = ts.pick_tops(entries, "largest")
    small = ts.pick_tops(entries, "smallest")
    return {"n_t": n_t, "n_tbar": n_tb,
            "mtt_l": mtt_from_pair(big, ts.inv_mass),
            "mtt_s": mtt_from_pair(small, ts.inv_mass),
            "st_t": int(big[0]["status"]) if big else -1,
            "st_tbar": int(big[1]["status"]) if big else -1,
            "s62": 1 if ts.largest_is_status62(entries) else 0}


def fmt_mass(x):
    return "nan" if (x is None or not math.isfinite(x)) else "%.4f" % x


def csv_row(dsid, event, run, fidx, entry, tr):
    return "%d,%d,%d,%d,%d,%d,%d,%s,%s,%d,%d,%d" % (
        int(dsid), int(event), int(run), int(fidx), int(entry), tr["n_t"], tr["n_tbar"],
        fmt_mass(tr["mtt_l"]), fmt_mass(tr["mtt_s"]), tr["st_t"], tr["st_tbar"], tr["s62"])


def sha256_hex(data):
    return hashlib.sha256(data).hexdigest()


def git_blob_sha1(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def write_summary(path, summ):
    """The 0.1.1 fix: NumPy values in the summary can never crash the final write."""
    with open(path, "w") as fh:
        json.dump(summ, fh, indent=1, sort_keys=True, default=json_default)


def over_budget(t0, now, max_minutes):
    """0.1.3: True when a time budget is set (> 0) and has been used up."""
    return max_minutes > 0 and (now - t0) > max_minutes * 60.0


# ----------------------------------------------------------------------------- network
def http_get(url, tries=4, timeout=180):
    last = None
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as fh:
                return fh.read()
        except Exception as exc:  # pragma: no cover - network
            last = exc
            print("download attempt %d of %s failed: %r" % (k + 1, url, exc), flush=True)
            time.sleep(15 * (k + 1))
    raise SystemExit("FATAL could not download %s: %r" % (url, last))


def raw_url(path, ref="main"):
    """raw.githubusercontent URL of `path` at branch or full 40-hex commit `ref`."""
    if ref != "main" and not re.fullmatch(r"[0-9a-f]{40}", ref):
        raise ValueError("ref must be 'main' or a full 40-hex commit sha")
    return RAW.replace("/main/", "/%s/" % ref) + path


def pin_ok(got, want):
    """want: 64-hex sha256 (must match) or 'record' (accepted, hash only recorded)."""
    if want == "record":
        return True
    return got == want.lower()


def fetch_pinned(path, want, dest=None, ref="main"):
    data = http_get(raw_url(path, ref))
    got = sha256_hex(data)
    if not pin_ok(got, want):
        raise SystemExit("FATAL %s sha256 %s != pinned %s" % (path, got, want))
    if dest:
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, "wb") as fh:
            fh.write(data)
    print("MATCH_PIN %s ref=%s sha256=%s blob=%s bytes=%d %s" % (
        path, ref, got, git_blob_sha1(data), len(data),
        "RECORDED" if want == "record" else "OK"), flush=True)
    return data


def fetch_keys_text(args):
    """Returns (keys text, dict of what was pinned/checked). Exits 8 if the parts do not
    reproduce the recorded text."""
    if args.keys_source == "full":
        raw = fetch_pinned(KEYS_PATH, args.keys_sha256, ref=args.keys_ref)
        return gzip.decompress(raw).decode("utf-8"), {"source": "full",
                                                      "keys_sha256": sha256_hex(raw)}
    sraw = fetch_pinned(KEYS_SUMMARY_PATH, args.keys_summary_sha256, ref=args.keys_ref)
    summary = json.loads(sraw.decode("utf-8"))
    names, rows, sha = parts_plan(summary)
    blobs = [http_get(raw_url(KEYS_DIR + nm, args.keys_ref)) for nm in names]
    full, checks = keys_text_from_parts(summary, blobs)
    print("MATCH_KEYS_PARTS parts=%d rows=%d text_sha256=%s %s" % (
        len(names), rows, sha, json.dumps(checks, sort_keys=True)), flush=True)
    if not all(checks.values()):
        print("MATCH_FATAL keys parts do not reproduce keys_summary.json", flush=True)
        raise SystemExit(8)
    return full, {"source": "parts", "keys_summary_sha256": sha256_hex(sraw),
                  "text_sha256": sha, "parts": len(names), "rows": rows}


# ----------------------------------------------------------------------------- job
def scan_tree(tree, fidx, dsid, keys_arr, ts, np, ak, prefetch=None):
    """Reads one CollectionTree; returns (summary dict, CSV lines). Same selection and rows as
    0.1.1's process_file; nothing is written here. 0.1.3: `prefetch(tree, branches, start, stop)`,
    if given, is called before each tree.arrays call (transport only)."""
    names = set(tree.keys())
    run_br = None
    for k in sorted(names):
        if k.startswith("EventInfo") and k.endswith("runNumber"):
            run_br = k
            break
    for b in [EI_EVENT, EI_CHAN] + list(TOP.values()):
        if b not in names:
            raise RuntimeError("missing branch %s" % b)
    n = int(tree.num_entries)
    rows = foreign = 0
    s62 = both = 0
    lines = []
    for start in range(0, n, STEP):
        stop = min(n, start + STEP)
        ei_names = [EI_EVENT, EI_CHAN] + ([run_br] if run_br else [])
        if prefetch is not None:
            prefetch(tree, ei_names, start, stop)
        ei = tree.arrays(ei_names, entry_start=start, entry_stop=stop, library="np")
        ev = np.asarray(ei[EI_EVENT]).astype(np.uint64)
        ch = np.asarray(ei[EI_CHAN]).astype(np.int64)
        foreign += int((ch != dsid).sum())
        hit = np.nonzero(np.isin(ev, keys_arr) & (ch == dsid))[0]
        if hit.size == 0:
            continue
        if prefetch is not None:
            prefetch(tree, list(TOP.values()), start, stop)
        tops = tree.arrays(list(TOP.values()), entry_start=start, entry_stop=stop, library="ak")
        lists = {k: ak.to_list(tops[b][hit]) for k, b in TOP.items()}
        runs = np.asarray(ei[run_br]) if run_br else None
        for j, i in enumerate(hit):
            ents = entries_from_lists(lists["pdgId"][j], lists["barcode"][j], lists["status"][j],
                                      lists["px"][j], lists["py"][j], lists["pz"][j],
                                      lists["e"][j])
            tr = truth_row(ents, ts)
            run = int(runs[i]) if runs is not None else -1
            lines.append(csv_row(dsid, int(ev[i]), run, fidx, start + int(i), tr))
            rows += 1
            s62 += tr["s62"]
            both += 1 if (tr["n_t"] >= 1 and tr["n_tbar"] >= 1) else 0
    return ({"entries": n, "rows": int(rows), "foreign_dsid": int(foreign), "s62": int(s62),
             "both": int(both), "run_branch": run_br}, lines)


def process_file(fidx, f, dsid, keys_arr, ts, gz, np, ak, uproot, state, cache_dir,
                 names=None, max_rate=0.0):
    """Reads one PHYSLITE file through the method ladder `names`; writes its rows only after the
    whole file was read by one method; returns its summary dict. Raises if every method fails.
    state: {'start': index in `names` of the method to try first, 'probes': probes made}."""
    names = tuple(names) if names else parse_methods(DEFAULT_METHODS)
    uri = str(f.get("uri", ""))
    urls = https_urls(uri)
    if len(urls) < 2:
        raise RuntimeError("no https form of %r" % uri)
    size = int(f.get("size", -1))
    range_stats = []

    def read(name):
        if name == "download":
            os.makedirs(cache_dir, exist_ok=True)
            free = shutil.disk_usage(cache_dir).free
            if size > 0 and free < size + (1 << 30):
                raise IOError("only %d bytes free in %s for a %d-byte file" % (free, cache_dir, size))
            dest = os.path.join(cache_dir, os.path.basename(urls[0]))
            last = None
            try:
                for u in urls:
                    try:
                        download_to(u, dest, size, max_rate=max_rate)
                        last = None
                        break
                    except Exception as exc:  # noqa: BLE001
                        last = exc
                if last is not None:
                    raise IOError("download failed: %s" % describe_exc(last))
                with uproot.open(dest) as fh:
                    return scan_tree(fh["CollectionTree"], fidx, dsid, keys_arr, ts, np, ak)
            finally:
                if os.path.exists(dest):
                    os.remove(dest)
        if name.startswith("range-"):
            rf = RangeFile(method_url(name, urls), size)
            try:
                with uproot.open(rf) as fh:
                    return scan_tree(fh["CollectionTree"], fidx, dsid, keys_arr, ts, np, ak,
                                     prefetch=prefetch_hook(rf))
            finally:
                st = rf.stats()
                st["method"] = name
                range_stats.append(st)
                rf.close()
        kw = {"timeout": 300}
        if name.startswith("http-"):
            kw["handler"] = uproot.source.http.HTTPSource
        with uproot.open(method_url(name, urls), **kw) as fh:
            return scan_tree(fh["CollectionTree"], fidx, dsid, keys_arr, ts, np, ak)

    probe = None
    try:
        i, (summ, lines), errs = read_ladder(names, state["start"], read)
    except LadderError:
        if state["probes"] < MAX_PROBES:
            state["probes"] += 1
            state["last_probe"] = probe_range(urls[0], max(0, size // 2))
        raise
    if errs and state["probes"] < MAX_PROBES:
        state["probes"] += 1
        probe = probe_range(urls[0], max(0, size // 2))
    state["start"] = i
    for ln in lines:  # written only after the whole file was read (no partial files)
        gz.write(ln + "\n")
    summ["source"] = names[i]
    summ["url"] = urls[0] if names[i] == "download" else method_url(names[i], urls)
    summ["ladder_errors"] = [e[:600] for e in errs]
    if range_stats:
        summ["range_stats"] = range_stats
    if probe is not None:
        summ["probe"] = probe
    return summ


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--group", required=True, choices=sorted(SAMPLES))
    ap.add_argument("--part", type=int, required=True)
    ap.add_argument("--nparts", type=int, required=True)
    ap.add_argument("--keys-source", default="parts", choices=["parts", "full"])
    ap.add_argument("--keys-summary-sha256", default=None,
                    help="64-hex sha256 of keys_summary.json, or 'record' (parts source)")
    ap.add_argument("--keys-sha256", default=None,
                    help="64-hex sha256 of keys_T.csv.gz, or 'record' (full source)")
    ap.add_argument("--keys-ref", default="main", help="'main' or the 40-hex commit sha")
    ap.add_argument("--tsplit-sha256", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--cache-dir", default="/data/dl",
                    help="where the 'download' method puts one file at a time")
    ap.add_argument("--methods", default=DEFAULT_METHODS,
                    help="0.1.3: comma-separated read methods, in the order to try")
    ap.add_argument("--max-rate-mbs", type=float, default=0.0,
                    help="0.1.3: cap of the 'download' method in MB/s (1e6 bytes); 0 = none")
    ap.add_argument("--max-minutes", type=float, default=0.0,
                    help="0.1.3: start no new file after this many minutes; 0 = no budget")
    args = ap.parse_args()
    if args.keys_source == "parts" and not args.keys_summary_sha256:
        ap.error("--keys-summary-sha256 is required with --keys-source parts")
    if args.keys_source == "full" and not args.keys_sha256:
        ap.error("--keys-sha256 is required with --keys-source full")
    try:
        names = parse_methods(args.methods)
    except ValueError as exc:
        ap.error(str(exc))
    max_rate = max(0.0, args.max_rate_mbs) * 1e6
    t0 = time.time()
    os.makedirs(args.out, exist_ok=True)
    smp = SAMPLES[args.group]
    dsid = smp["dsid"]
    tdir = os.path.join(args.work, "tsplit")
    fetch_pinned(TSPLIT_PATH, args.tsplit_sha256, os.path.join(tdir, "tsplit_core.py"))
    sys.path.insert(0, tdir)
    import tsplit_core as ts
    if ts.VERSION != "0.1.0":
        raise SystemExit("FATAL tsplit_core version %s" % ts.VERSION)
    text, kinfo = fetch_keys_text(args)
    keys_text_sha = sha256_hex(text.encode("utf-8"))
    keys, n_dsid, n_all = load_keys(text, dsid)
    print("MATCH_KEYS group=%s dsid=%d keys=%d rows_dsid=%d rows_all=%d" % (
        args.group, dsid, len(keys), n_dsid, n_all), flush=True)
    import numpy as np
    import awkward as ak
    import uproot
    import uproot.source.http  # noqa: F401  (HTTPSource for the http-* methods)
    print("MATCH_VERSIONS match_job=%s tsplit_core=%s numpy=%s awkward=%s uproot=%s" % (
        VERSION, ts.VERSION, np.__version__, ak.__version__, uproot.__version__), flush=True)
    print("MATCH_SETUP methods=%s max_rate_mbs=%s max_minutes=%s" % (
        ",".join(names), args.max_rate_mbs, args.max_minutes), flush=True)
    keys_arr = np.array(sorted(keys), dtype=np.uint64)
    js = json.loads(http_get(API % smp["record"]).decode("utf-8"))
    ikeys, files = index_files(js, smp["index"])
    print("MATCH_INDEX record=%d indices=%s files=%d expected=%d" % (
        smp["record"], json.dumps(ikeys, default=json_default), len(files), smp["files"]),
        flush=True)
    if len(files) != smp["files"]:
        print("MATCH_FATAL file count %d != %d" % (len(files), smp["files"]), flush=True)
        return 6
    mine = part_files(files, args.part, args.nparts)
    fidx_of = {str(f.get("uri")): i for i, f in enumerate(files)}
    summ = {"match_job": VERSION, "group": args.group, "dsid": dsid, "part": args.part,
            "nparts": args.nparts, "record": smp["record"], "indices": ikeys,
            "files_total": len(files), "keys": len(keys), "keys_info": kinfo,
            "keys_text_sha256": keys_text_sha, "methods": list(names),
            "max_rate_mbs": args.max_rate_mbs, "max_minutes": args.max_minutes,
            "keys_ref": args.keys_ref, "tsplit_sha256": args.tsplit_sha256, "files": []}
    out_csv = os.path.join(args.out, "match_%s_p%d.csv.gz" % (args.group, args.part))
    n_fail = 0
    state = {"start": 0, "probes": 0}
    with gzip.open(out_csv, "wt", newline="\n") as gz:
        gz.write(CSV_HEADER + "\n")
        for f in mine:
            uri = str(f.get("uri"))
            fidx = fidx_of[uri]
            rec = {"file": fidx, "uri": uri, "bytes": int(f.get("size", -1)), "status": "FAILED",
                   "attempts": 0, "errors": []}
            t1 = time.time()
            if over_budget(t0, t1, args.max_minutes):
                rec["status"] = "SKIPPED_TIME"
            else:
                for att in range(1, ATTEMPTS + 1):
                    rec["attempts"] = att
                    state.pop("last_probe", None)
                    try:
                        rec.update(process_file(fidx, f, dsid, keys_arr, ts, gz, np, ak, uproot,
                                                state, args.cache_dir, names, max_rate))
                        rec["status"] = "OK"
                        break
                    except Exception as exc:  # noqa: BLE001
                        if isinstance(exc, LadderError):
                            rec["errors"].append(" | ".join(e[:400] for e in exc.errors)[:2000])
                        else:
                            rec["errors"].append(describe_exc(exc)[:1500])
                        if "last_probe" in state:
                            rec.setdefault("probes", []).append(state["last_probe"])
                        if att < ATTEMPTS and not over_budget(t0, time.time(), args.max_minutes):
                            time.sleep(30 * att)
                        else:
                            break
            rec["seconds"] = round(time.time() - t1, 1)
            rec["peak_rss_mb"] = peak_rss_mb()
            if rec["status"] != "OK":
                n_fail += 1
            summ["files"].append(rec)
            rs = (rec.get("range_stats") or [{}])[-1]
            print("MATCH_FILE %s idx=%d status=%s entries=%s rows=%s foreign=%s s62=%s both=%s "
                  "att=%d s=%.0f via=%s req=%s mb=%s retries=%s pf=%s hits=%s pferr=%s hwm=%s%s" % (
                      args.group, fidx, rec["status"], rec.get("entries"), rec.get("rows"),
                      rec.get("foreign_dsid"), rec.get("s62"), rec.get("both"), rec["attempts"],
                      rec["seconds"], rec.get("source"), rs.get("requests"),
                      (round(rs["bytes"] / 1e6, 1) if "bytes" in rs else None),
                      rs.get("retries"), rs.get("prefetched_blocks"), rs.get("block_hits"),
                      rs.get("prefetch_errors"), rec["peak_rss_mb"],
                      (" probe=" + rec["probe"]) if rec.get("probe") else ""), flush=True)
            if rec.get("ladder_errors"):
                print("MATCH_LADDER idx=%d %s" % (fidx, " | ".join(rec["ladder_errors"])[:900]),
                      flush=True)
            if rec["status"] == "FAILED" and rec["errors"]:
                print("MATCH_ERROR idx=%d %s" % (fidx, rec["errors"][-1][:900]), flush=True)
    ok = [r for r in summ["files"] if r["status"] == "OK"]
    summ["rows"] = sum(r["rows"] for r in ok)
    summ["entries"] = sum(r["entries"] for r in ok)
    summ["failed_files"] = n_fail
    summ["skipped_time"] = sum(1 for r in summ["files"] if r["status"] == "SKIPPED_TIME")
    summ["methods_used"] = {m: sum(1 for r in ok if r.get("source") == m) for m in names}
    summ["peak_rss_mb"] = peak_rss_mb()
    summ["seconds"] = round(time.time() - t0, 1)
    write_summary(os.path.join(args.out, "match_%s_p%d.json" % (args.group, args.part)), summ)
    print("MATCH_METHODS %s" % json.dumps(summ["methods_used"], sort_keys=True), flush=True)
    print("MATCH_DONE group=%s part=%d/%d files=%d failed=%d skipped_time=%d entries=%d rows=%d "
          "s=%.0f hwm=%s" % (
              args.group, args.part, args.nparts, len(mine), n_fail, summ["skipped_time"],
              summ["entries"], summ["rows"], summ["seconds"], summ["peak_rss_mb"]), flush=True)
    return 0 if n_fail == 0 else 7


if __name__ == "__main__":
    sys.exit(main())

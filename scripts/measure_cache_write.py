"""Station 1 for the L06 cluster (fault log CL-61): is the series cache written
in a way a concurrent reader can tear, and is the estate's own atomic writer
really absent?

WHAT THIS MEASURES, from the code and the cache and nothing else:

  1  WRITE SITES. Every whole-file write under `adaptive_apex/data_vendors/`,
     by AST — the function it sits in, whether the target is a cache CSV or its
     `.provenance.json` sidecar, and whether the write goes through a
     tmp-file-plus-`os.replace`. The row quotes LINE NUMBERS, which L04 moved
     when it added the completeness declaration, so the sites are found rather
     than cited.
  2  THE ABSENCE CLAIM, tested. The row says "No `os.replace`, no lock,
     anywhere in `data_vendors/`". Counted.
  3  THE PAIR. Each cache CSV and its sidecar are TWO writes. Measured: how
     many pairs are on disk, and how many carry a sidecar whose `bars` count
     disagrees with the CSV's own row count — a disagreement is a pair that is
     already torn, from any cause.
  4  THE REWRITE RATE, today's figure beside the row's "1,043 of 1,059 ...
     mtime of 2026-09-30": the mtime-day histogram of the daily cache.
  5  THE EXPOSURE. Which modules READ these files, and whether any reader
     validates the row count or the tail against the sidecar — i.e. whether a
     torn read would be noticed by anything at all.

It asserts nothing and fixes nothing. Determinism: no clock in any decision —
the mtime histogram is a property of the files, and the only date used is each
file's own.

Usage:  py -3.14 scripts/measure_cache_write.py [--json PATH]
"""

from __future__ import annotations

import argparse
import ast
import collections
import csv
import datetime as dt
import io
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # F200: never rebind; a dropped wrapper closes the shared buffer
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

VENDOR_DIR = os.path.join("adaptive_apex", "data_vendors")
CACHE = os.path.join("data", "cache")
#: the attribute calls that write a whole file in place
WHOLE_FILE = ("write_text", "write_bytes")


def _enclosing(tree, lineno: int) -> str:
    best = ""
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if node.lineno <= lineno and (node.end_lineno or node.lineno) >= lineno:
                best = node.name
    return best or "<module>"


def write_sites(root: str = ".") -> dict:
    """Every whole-file write under data_vendors, by AST, with its function."""
    out = {"sites": [], "os_replace": [], "locks": [], "files": 0}
    d = os.path.join(root, VENDOR_DIR)
    for name in sorted(os.listdir(d)):
        if not name.endswith(".py"):
            continue
        path = os.path.join(d, name)
        src = open(path, encoding="utf-8").read()
        try:
            tree = ast.parse(src)
        except SyntaxError:
            continue
        out["files"] += 1
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            fn = node.func
            attr = getattr(fn, "attr", None)
            if attr in WHOLE_FILE:
                # is the receiver a `.provenance.json` sidecar path?
                text = ast.get_source_segment(src, node) or ""
                out["sites"].append({
                    "file": f"{VENDOR_DIR}/{name}".replace("\\", "/"),
                    "line": node.lineno, "call": attr,
                    "function": _enclosing(tree, node.lineno),
                    "sidecar": "provenance" in text,
                    "atomic": False,      # a write_text IS the non-atomic form
                })
            if attr == "replace" and isinstance(fn.value, ast.Name) \
                    and fn.value.id == "os":
                out["os_replace"].append(
                    {"file": f"{VENDOR_DIR}/{name}".replace("\\", "/"),
                     "line": node.lineno,
                     "function": _enclosing(tree, node.lineno)})
            if attr in ("flock", "locking"):
                out["locks"].append(
                    {"file": f"{VENDOR_DIR}/{name}".replace("\\", "/"),
                     "line": node.lineno})
    return out


def cache_pairs(root: str = ".") -> dict:
    """CSV row counts against their sidecar's own `bars`, and the mtime days."""
    d = os.path.join(root, CACHE)
    out = {"csv": 0, "with_sidecar": 0, "no_sidecar": 0,
           "bars_disagree": 0, "unreadable": 0, "examples": [],
           "mtime_days": collections.Counter(), "daily_csv": 0,
           "daily_mtime_days": collections.Counter(), "rwlock": 0}
    if not os.path.isdir(d):
        return out
    # L06's own CONSEQUENCE, measured rather than left to be noticed: the pair
    # lock leaves a `.rwlock` sidecar beside every pair it has guarded.
    # CHECKED 2026-10-05, not assumed: the only globs over a cache directory in
    # the estate filter `*.json` or `*.provenance.json`
    # (`scripts/measure_barclose.py`, `scripts/fetch_constituent_volume.py`,
    # `scripts/rebuild_breadth_pit.py`), so none of them picks these up.
    out["rwlock"] = sum(1 for f in os.listdir(d) if f.endswith(".rwlock"))
    for name in sorted(os.listdir(d)):
        if not name.endswith(".csv"):
            continue
        path = os.path.join(d, name)
        out["csv"] += 1
        day = dt.date.fromtimestamp(os.path.getmtime(path)).isoformat()
        out["mtime_days"][day] += 1
        if name.endswith("_daily.csv"):
            out["daily_csv"] += 1
            out["daily_mtime_days"][day] += 1
        side = path[:-4] + ".provenance.json"
        if not os.path.isfile(side):
            out["no_sidecar"] += 1
            continue
        out["with_sidecar"] += 1
        try:
            with open(path, newline="", encoding="utf-8") as fh:
                rows = sum(1 for _ in csv.reader(fh)) - 1      # minus header
            bars = json.load(open(side, encoding="utf-8")).get("bars")
        except (OSError, ValueError):
            out["unreadable"] += 1
            continue
        if isinstance(bars, int) and bars != rows:
            out["bars_disagree"] += 1
            if len(out["examples"]) < 5:
                out["examples"].append({"file": name, "csv_rows": rows,
                                        "sidecar_bars": bars})
    return out


def readers(root: str = ".") -> dict:
    """Who reads the cache, and does the reading FUNCTION check what it read?

    THE FIRST VERSION OF THIS WAS A LOOSE GREP and it was wrong: it counted a
    file as a "validator" if `"bars"`, `len(` and `provenance` appeared anywhere
    in it, which flagged NINE modules including this script and
    `scripts/mc_barclose.py`. A substring is not a reference — the same mistake
    `scripts/mc_part_coverage.py`'s plant goes RED for. Narrowed to a structural
    question answerable by AST: in the FUNCTION that reads a cache CSV, is the
    sidecar opened at all?
    """
    out = {"modules": [], "reading_functions": [],
           "mentions_sidecar_somewhere": []}
    for base in ("adaptive_apex", "scripts"):
        for dirpath, _dirs, files in os.walk(os.path.join(root, base)):
            if "__pycache__" in dirpath:
                continue
            for name in files:
                if not name.endswith(".py"):
                    continue
                p = os.path.join(dirpath, name)
                try:
                    src = open(p, encoding="utf-8").read()
                except OSError:
                    continue
                rel = os.path.relpath(p, root).replace("\\", "/")
                if "data/cache" in src or "get_bars(" in src \
                        or "get_daily(" in src:
                    out["modules"].append(rel)
                try:
                    tree = ast.parse(src)
                except SyntaxError:
                    continue
                for node in ast.walk(tree):
                    if not isinstance(node, (ast.FunctionDef,
                                             ast.AsyncFunctionDef)):
                        continue
                    body = ast.get_source_segment(src, node) or ""
                    reads_csv = ("DictReader" in body or "csv.reader" in body)
                    names_cache = ("_daily.csv" in body or "data/cache" in body
                                   or "CACHE /" in body or "CACHE," in body
                                   or 'CACHE)' in body)
                    if not (reads_csv and names_cache):
                        continue
                    where = f"{rel}:{node.lineno} {node.name}"
                    out["reading_functions"].append(where)
                    # TOKENS IN A FUNCTION BODY CANNOT ANSWER THIS, and the
                    # second version of this check learned it the same way the
                    # first did: `get_daily` contains "provenance" and `"bars"`
                    # because it WRITES the sidecar in its fetch branch, not
                    # because its READ branch consults one. A control-flow
                    # question needs control flow, or an experiment. The
                    # experiment is `truncation_probe` below and it is what
                    # this measurement actually rests on; this count is kept
                    # ONLY as the list of candidates and says nothing on its
                    # own.
                    if "provenance" in body and '"bars"' in body:
                        out["mentions_sidecar_somewhere"].append(where)
    return out


def truncation_probe(root: str = ".") -> dict:
    """WHAT ACTUALLY HAPPENS when a reader lands on a half-written file.

    Inference could not settle whether the read path validates anything, so
    this does it by observation: a real cache pair is copied to a scratch
    directory, the CSV is truncated mid-line the way an interrupted
    `write_text` leaves it, and the SHIPPED reader is pointed at the copy.

    Nothing live is touched: `market_data.CACHE` is redirected to the scratch
    copy and restored in a finally block, and `refresh=False` keeps the fetch
    branch (and the network) out of it entirely.
    """
    import shutil
    import tempfile

    from adaptive_apex.data_vendors import market_data as md

    src_csv = os.path.join(root, CACHE, "BTC-USD_CC_daily.csv")
    if not os.path.isfile(src_csv):
        return {"ran": False, "why": "no BTC-USD_CC_daily.csv to copy"}
    out = {"ran": True, "cases": []}
    tmp = tempfile.mkdtemp(prefix="cl61_probe_")
    real_cache = md.CACHE
    try:
        import pathlib
        dst = pathlib.Path(tmp)
        shutil.copy2(src_csv, dst / "BTC-USD_CC_daily.csv")
        shutil.copy2(src_csv[:-4] + ".provenance.json",
                     dst / "BTC-USD_CC_daily.provenance.json")
        md.CACHE = dst
        whole = (dst / "BTC-USD_CC_daily.csv").read_text(encoding="utf-8")
        full = md.get_daily({"symbol": "BTC-USD.CC", "source": "eodhd"},
                            fetched_on="2026-10-05", refresh=False)
        out["full_bars"] = len(full)
        # THE ROW'S OWN MECHANISM — "a truncated read loses the TAIL" — only
        # occurs if the prefix a reader sees ends at a LINE BOUNDARY, because
        # anything else fails `float()`. So it is tested explicitly, at the
        # boundary nearest the middle and at one 25 lines from the end (the
        # reserved-holdout case the row is about). Roughly one torn prefix in
        # twenty lands on a boundary at this file's ~20-char lines, which is
        # the row's mechanism at a fifth of a tenth of the window rather than
        # at all of it.
        lines = whole.split("\n")
        mid_boundary = "\n".join(lines[:len(lines) // 2]) + "\n"
        tail_boundary = "\n".join(lines[:-25]) + "\n"
        for label, text in (
                ("truncated mid-file, mid-line", whole[:len(whole) // 2]),
                ("truncated mid-line +3", whole[:len(whole) // 2 + 3]),
                ("truncated AT A LINE BOUNDARY, mid-file", mid_boundary),
                ("truncated AT A LINE BOUNDARY, 25 lines short",
                 tail_boundary),
                ("header only", whole.split("\n", 1)[0] + "\n"),
                ("zero bytes, the instant write_text truncates", "")):
            (dst / "BTC-USD_CC_daily.csv").write_text(text, encoding="utf-8")
            try:
                got = md.get_daily({"symbol": "BTC-USD.CC", "source": "eodhd"},
                                   fetched_on="2026-10-05", refresh=False)
                case = {"case": label, "raised": None, "bars": len(got),
                        "last": got[-1][0] if got else None,
                        "lost_bars": out["full_bars"] - len(got)}
            except Exception as exc:
                case = {"case": label, "raised": f"{type(exc).__name__}: {exc}",
                        "bars": None, "last": None, "lost_bars": None}
            out["cases"].append(case)
    finally:
        md.CACHE = real_cache
        shutil.rmtree(tmp, ignore_errors=True)
    return out


def measure(root: str = ".") -> dict:
    return {"write_sites": write_sites(root), "cache": cache_pairs(root),
            "readers": readers(root), "truncation": truncation_probe(root)}


def main() -> int:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    m = measure(a.root)
    w, c, r = m["write_sites"], m["cache"], m["readers"]

    print(f"1. WHOLE-FILE WRITES under {VENDOR_DIR} "
          f"({w['files']} python files scanned):")
    for s in w["sites"]:
        kind = "sidecar" if s["sidecar"] else "cache CSV"
        print(f"   {s['file']}:{s['line']:<5} {s['call']:<11} {kind:<10} "
              f"in {s['function']}")
    csvs = [s for s in w["sites"] if not s["sidecar"]]
    sides = [s for s in w["sites"] if s["sidecar"]]
    print(f"   -> {len(csvs)} cache-CSV writes + {len(sides)} sidecar writes "
          f"= {len(w['sites'])} non-atomic writes; {len(csvs)} PAIRS, each two "
          f"separate calls")

    print(f"\n2. THE ROW'S ABSENCE CLAIM -- \"No os.replace, no lock, anywhere "
          f"in data_vendors/\":")
    print(f"   os.replace calls found: {len(w['os_replace'])}")
    for x in w["os_replace"]:
        print(f"      {x['file']}:{x['line']} in {x['function']}")
    print(f"   file locks found: {len(w['locks'])}")

    print(f"\n3. PAIRS ON DISK: {c['csv']} CSVs, {c['with_sidecar']} with a "
          f"sidecar, {c['no_sidecar']} without; {c['rwlock']} `.rwlock` lock "
          f"file(s) left by the pair lock (no cache glob in the estate matches "
          f"them — checked, not assumed)")
    print(f"   sidecar `bars` disagrees with the CSV's own row count on "
          f"{c['bars_disagree']} file(s); {c['unreadable']} unreadable")
    for x in c["examples"]:
        print(f"      {x['file']}: csv {x['csv_rows']} rows vs sidecar "
              f"bars {x['sidecar_bars']}")

    print(f"\n4. REWRITE RATE -- daily cache CSVs by mtime day "
          f"({c['daily_csv']} files):")
    for day, n in sorted(c["daily_mtime_days"].items(), reverse=True)[:8]:
        print(f"      {day}  {n}")

    print(f"\n5. EXPOSURE: {len(r['modules'])} module(s) touch the cache or "
          f"its readers.")
    print(f"   functions that READ a cache CSV: {len(r['reading_functions'])}")
    for x in r["reading_functions"]:
        print(f"      reads:      {x}")
    print(f"   (candidates only -- {len(r['mentions_sidecar_somewhere'])} of "
          f"those functions mention the sidecar SOMEWHERE in their body, which "
          f"for market_data is its WRITE branch. Tokens cannot answer a "
          f"control-flow question; section 6 does.)")

    tp = m["truncation"]
    print("\n6. WHAT A TORN READ ACTUALLY RETURNS -- the shipped reader on a "
          "truncated copy")
    if not tp.get("ran"):
        print("   DID NOT RUN:", tp.get("why"), "-- this section asserts nothing")
    else:
        print(f"   intact file: {tp['full_bars']} bars")
        for case in tp["cases"]:
            if case["raised"]:
                print(f"   {case['case']:<46} RAISED {case['raised'][:60]}")
            else:
                print(f"   {case['case']:<46} returned {case['bars']} bars "
                      f"(last {case['last']}), {case['lost_bars']} LOST, "
                      f"silently")

    if a.json:
        out = json.loads(json.dumps(m, default=str))
        out["cache"]["mtime_days"] = dict(c["mtime_days"])
        out["cache"]["daily_mtime_days"] = dict(c["daily_mtime_days"])
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump(out, fh, indent=1, default=str)
        print("\nwrote", a.json)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

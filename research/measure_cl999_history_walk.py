"""CL-999 (F35), own measurement: the cost of record_ruling's history walk, and whether a walk over the
row's OWN changes reads the same lead (session A9, 2026-11-30).

    py -3.14 research/measure_cl999_history_walk.py --vault C:/Users/info/Documents/AMOS-vault \
        --rows CL-972 CL-45 ... [--all-rows N] [--out artifacts/cl999_history_walk/<name>.json]

READ-ONLY on the vault: `git log` and `git show` only. For each row it times
  OLD  the shipped `history_cells(vault, row)` walk, whole (every one of HISTORY_DEPTH versions), and
  NEW  `history_cells` as it stands in this tree, consumed by `recover_lead` exactly as `build_cell` does,
and compares what `recover_lead` returns (or refuses) on a cell with no lead, so the two must walk.
With --all-rows N it also compares the two on N rows from one cached copy of every version (the
equivalence census): OLD from the cache, NEW from the shipped function.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time

REPO = pathlib.Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import ruling_record as RR  # noqa: E402


def old_walk(vault, row, depth=RR.HISTORY_DEPTH):
    """The walk as shipped before CL-999, verbatim in effect: every version shown, then read."""
    hs = RR._git(vault, "log", f"-n{depth}", "--format=%H", "--", RR.OPEN_ITEMS_GIT).decode().split()
    out = []
    for h in hs:
        try:
            t = RR._git(vault, "show", f"{h}:{RR.OPEN_ITEMS_GIT}").decode("utf-8")
            _, line = RR.find_row(t, row)
            out.append(RR.row_cells(line)[RR.NEEDS_COL])
        except RR.RulingRefused:
            continue
    return out


def first_lead(cells):
    for c in cells:
        if c and RR._lead_ok(c):
            return c
    return None


def recover(history):
    try:
        return RR.recover_lead("no", history)
    except RR.RulingRefused as e:
        return f"REFUSED: {e}"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--vault", required=True)
    ap.add_argument("--rows", nargs="*", default=[])
    ap.add_argument("--old", action="store_true", help="also time the old whole walk per row")
    ap.add_argument("--all-rows", type=int, default=0)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    res = {"vault_head": RR._git(a.vault, "rev-parse", "HEAD").decode().strip(), "rows": {}}
    for row in a.rows:
        r = {}
        t0 = time.perf_counter()
        r["new"] = recover(RR.history_cells(a.vault, row))
        r["new_seconds"] = round(time.perf_counter() - t0, 2)
        if a.old:
            t0 = time.perf_counter()
            r["old"] = recover(lambda: old_walk(a.vault, row))
            r["old_seconds"] = round(time.perf_counter() - t0, 2)
            r["same"] = r["old"] == r["new"]
        res["rows"][row] = r
        print(row, {k: (v[:70] if isinstance(v, str) else v) for k, v in r.items()}, flush=True)
    if a.all_rows:
        hs = RR._git(a.vault, "log", f"-n{RR.HISTORY_DEPTH}", "--format=%H", "--",
                     RR.OPEN_ITEMS_GIT).decode().split()
        t0 = time.perf_counter()
        texts = [RR._git(a.vault, "show", f"{h}:{RR.OPEN_ITEMS_GIT}").decode("utf-8") for h in hs]
        res["cache_seconds"] = round(time.perf_counter() - t0, 1)
        import re
        ids = sorted(set(re.findall(r"^\| \*\*(CL-\d+)\*\* \|", texts[0], re.M)),
                     key=lambda s: int(s[3:]))
        step = max(1, len(ids) // a.all_rows)
        sample = ids[::step][: a.all_rows]
        diffs, n_lead, secs = [], 0, []
        for row in sample:
            cells = []
            for t in texts:
                try:
                    _, line = RR.find_row(t, row)
                    cells.append(RR.row_cells(line)[RR.NEEDS_COL])
                except RR.RulingRefused:
                    continue
            want = first_lead(cells)
            t0 = time.perf_counter()
            got = first_lead(RR.history_cells(a.vault, row)())
            secs.append(time.perf_counter() - t0)
            n_lead += want is not None
            if want != got:
                diffs.append({"row": row, "old": (want or "")[:120], "new": (got or "")[:120]})
        secs.sort()
        res["census"] = {"rows": len(sample), "rows_with_a_lead_in_history": n_lead,
                         "mismatches": diffs, "new_seconds_median": round(secs[len(secs) // 2], 2),
                         "new_seconds_max": round(secs[-1], 2)}
        print(json.dumps(res["census"], indent=1)[:3000])
    if a.out:
        p = REPO / a.out
        p.parent.mkdir(parents=True, exist_ok=True)
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps(res, indent=1) + "\n", p)
        print(p)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

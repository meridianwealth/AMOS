r"""Station 1 and leg 1 for CL-686 (F169): what is the residue CL-483 left in
the LIVE vintage ledgers, and does it change any reading today?

Read-only. It reads the live tree through `live_root` with this tree's code,
prints one JSON document, writes nothing. No randomness; the run day is a
parameter (`--run-on`), never the clock.

  1  THE RESIDUE, classified per root ledger by the residue's own signature
     (A3's census signals, R-F96 section 1), never by the file's current
     sidecar: a row whose vendor is a store's (`eodhd-intraday-1m`, the
     fx-candle store); a row whose first bar is the presample sibling's first
     bar and not the series'; a row observed after the run day; a ledger with
     no cache file (an orphan).
  2  THE DERIVED CLASS: true rows whose stored `change` was computed against
     a residue row (their `previous_digest` names only a residue row).
  3  WHAT A READER READS, with and without the residue: the holder-restatement
     anchor (`holder_restatement.anchor_for`, the call `scan` makes) for
     every registered daily holder leg on the run day and two later days,
     and `market_data.vintage_record` for every judged row naming a digest.

Usage:  py -3.14 scripts/measure_cl686_vintage_residue.py --run-on 2026-11-13
"""

from __future__ import annotations

import argparse
import collections
import json
import os
import pathlib
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from adaptive_apex.data_vendors import market_data as md            # noqa: E402
from adaptive_apex.governance.live_root import live_root            # noqa: E402

FOREIGN_VENDORS = frozenset({"eodhd-intraday-1m"})
LATER_DAYS = ("2026-12-02", "2027-01-01")


def _first_bar(path) -> str | None:
    try:
        with open(path, encoding="utf-8") as fh:
            fh.readline()
            line = fh.readline()
        return line.split(",")[0] or None
    except OSError:
        return None


def _series_file(cache: pathlib.Path, stem: str) -> pathlib.Path:
    p = cache / (stem + ".csv")
    if p.exists():
        return p
    alt = [a for a in cache.glob(stem + ".*")
           if a.suffix not in (".json", ".rwlock") and not a.name.endswith(".provenance.json")]
    return alt[0] if alt else p


def classify(cache, path, rows, run_on) -> list:
    """Per row, the residue classes it carries; [] is a true row."""
    orphan = not path.exists()
    fb = _first_bar(path)
    pre = _first_bar(cache / "presample" / path.name)
    out = []
    for r in rows:
        c = []
        if orphan:
            c.append("orphan")
        if r.get("vendor") in FOREIGN_VENDORS:
            c.append("store_vendor")
        if pre and pre != fb and r.get("first") == pre:
            c.append("presample")
        if str(r.get("observed_at") or "")[:10] > run_on:
            c.append("future")
        out.append(c)
    return out


def _jsonl(path):
    out = []
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip().strip("\x00")
                if line:
                    try:
                        out.append(json.loads(line))
                    except ValueError:
                        continue
    except OSError:
        pass
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    run_on = ap.parse_args().run_on
    live = pathlib.Path(live_root())
    cache = live / "data" / "cache"
    md.CACHE = cache                                  # read-only: no publish is made
    ledgers = sorted((cache / "vintages").glob("*.jsonl"))
    classes, per_ledger, by_path = collections.Counter(), collections.Counter(), {}
    derived, derived_ledgers, rows_total = 0, set(), 0
    last_is_residue = []
    for f in ledgers:
        path = _series_file(cache, f.stem)
        rows = md.read_vintages(path)
        rows_total += len(rows)
        cl = classify(cache, path, rows, run_on)
        by_path[str(path)] = (rows, cl)
        for c in cl:
            classes[tuple(c)] += 1
            if c:
                per_ledger[f.stem] += 1
        if rows and cl[-1] and "orphan" not in cl[-1]:
            last_is_residue.append(f.stem)
        bad = {r.get("digest") for r, c in zip(rows, cl) if c}
        good = {r.get("digest") for r, c in zip(rows, cl) if not c}
        for r, c in zip(rows, cl):
            if not c and r.get("previous_digest") in bad - good:
                derived += 1
                derived_ledgers.add(f.stem)

    from adaptive_apex.testing import holder_restatement as hr
    from adaptive_apex.testing.asset_access import legs_of
    from adaptive_apex.testing.t0_parity import series_spec
    passes = {}
    for rel in ("data/loop_state/bg_passes.jsonl", "data/loop_state/bg_failures.jsonl"):
        for r in _jsonl(live / rel):
            passes.setdefault(r.get("strategy_id"), r)
    anchors = collections.Counter()
    differs = []
    for s in _jsonl(live / "data/tester/registry.jsonl"):
        if (s.get("interval") or "1d") != "1d":
            continue
        for inst in legs_of(s):
            path = md.cache_path((series_spec(inst) or {"symbol": inst})["symbol"], "1d")
            if not path.exists():
                anchors["no_file"] += 1
                continue
            side = md.read_sidecar(path) or {}
            rows = md.read_vintages(path)
            for day in (run_on,) + LATER_DAYS:
                keep = [r for r, c in zip(rows, classify(cache, path, rows, day)) if not c]
                kw = dict(vendor=side.get("vendor"), file=path.name,
                          judged_on=(passes.get(s["strategy_id"]) or {}).get("run_on"),
                          run_on=day, admitted_on=s.get("verified_on"))
                a = hr.anchor_for(passes.get(s["strategy_id"]), rows, **kw)
                b = hr.anchor_for(passes.get(s["strategy_id"]), keep, **kw)
                key = lambda x: None if x is None else (x["basis"], x["digest"],  # noqa: E731
                                                       bool(x.get("ambiguous")),
                                                       len(x.get("candidates") or []))
                same = key(a) == key(b)
                anchors[f"{day} {'same' if same else 'DIFFERS'}"] += 1
                if not same:
                    differs.append([s["strategy_id"], inst, day])
    judged = collections.Counter()
    for rel in ("data/loop_state/bg_passes.jsonl", "data/loop_state/bg_failures.jsonl"):
        for r in _jsonl(live / rel):
            src = (r.get("data") or {}).get("source") or {}
            if not (src.get("file") and src.get("digest")):
                continue
            p = cache / src["file"]
            rows, cl = by_path.get(str(p)) or (md.read_vintages(p), None)
            if cl is None:
                cl = classify(cache, p, rows, run_on)
            full = next((x for x in rows if x.get("digest") == src["digest"] and x.get("blocks")), None)
            filt = next((x for x, c in zip(rows, cl)
                         if not c and x.get("digest") == src["digest"] and x.get("blocks")), None)
            judged["neither" if full is None and filt is None
                   else "same" if full == filt else "DIFFERS"] += 1
    doc = {"root": str(live), "run_on": run_on, "ledgers": len(ledgers), "rows": rows_total,
           "classes": {"+".join(k) or "true": v for k, v in sorted(classes.items())},
           "ledgers_with_residue": len(per_ledger),
           "root_ledgers_ending_on_residue": last_is_residue,
           "derived_rows": derived, "derived_ledgers": len(derived_ledgers),
           "holder_anchor": dict(anchors), "holder_anchor_differs": differs,
           "judged_vintage_record": dict(judged)}
    json.dump(doc, sys.stdout, indent=1, sort_keys=True)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

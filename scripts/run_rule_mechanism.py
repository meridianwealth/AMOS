"""Run each library rule against the property written from its stated hypothesis, and record it
(F67 / CL-1295; R-CL1131-1, PROVISIONAL). RECORDS AND NEVER GATES: nothing reads the store to
decide anything. The properties, plants, limits and families not covered are
`adaptive_apex/research/rule_mechanism.py`'s; read its docstring.

    py -3.14 scripts/run_rule_mechanism.py --run-on YYYY-MM-DD [--family F ...] [--seed N ...]
                                           [--bars N] [--out PATH] [--dry-run]

Each family is run at the params of the convention IN FORCE on `--run-on`
(`averaged_position.convention_as_of`: the book, or a ruled version from
`config/family_conventions.yaml`), so a ruled form is checked the day it takes effect and a
drift stays visible until it is ruled. One row per family is appended to
`data/research/rule_mechanism.jsonl` (`--out` to write elsewhere) through the estate's locked
append.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from adaptive_apex.research import rule_mechanism as rm  # noqa: E402

FAMILIES = tuple(sorted(set(rm.PROPERTIES) | set(rm.NOT_COVERED)))


def _reset_ema(rs):
    """The EMA cache is keyed to the series it computed from (CL-297); emptied between series so
    the run's memory stays flat."""
    cache = rs._ema.__defaults__[0]
    return cache.clear


def rows(run_on: str, families=FAMILIES, seeds=rm.DEFAULT_SEEDS, bars: int = rm.SERIES_BARS):
    import scripts.run_specifications as rs
    from adaptive_apex.testing.averaged_position import convention_as_of
    reset = _reset_ema(rs)
    out = []
    for fam in families:
        conv = convention_as_of(fam, run_on)
        row = rm.check_family(fam, rs.SINGLE, conv.candidate, warmup=rs.WARMUP, seeds=seeds,
                              bars=bars, reset=reset)
        row = {"run_on": run_on, "convention_version": conv.version, "convention_source": conv.source,
               **row}
        out.append(row)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--run-on", required=True, help="the run's date (no clock is read)")
    ap.add_argument("--family", action="append", choices=FAMILIES)
    ap.add_argument("--seed", action="append", type=int)
    ap.add_argument("--bars", type=int, default=rm.SERIES_BARS)
    ap.add_argument("--out", default=None)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    got = rows(a.run_on, tuple(a.family or FAMILIES), tuple(a.seed or rm.DEFAULT_SEEDS), a.bars)
    for r in got:
        print(r["family"], r["status"], r.get("counts") or r.get("why"))
    if a.dry_run:
        return 0
    from adaptive_apex.governance import locked_append
    path = Path(a.out) if a.out else ROOT.joinpath(*rm.STORE_REL)
    path.parent.mkdir(parents=True, exist_ok=True)
    for r in got:
        locked_append.append_line(path, json.dumps(r, sort_keys=True, default=str))
    print("appended", len(got), "row(s) to", path)
    return 0


if __name__ == "__main__":
    sys.exit(main())

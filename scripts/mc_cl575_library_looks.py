r"""THE GATE for F141 / CL-575: the library's earlier looks stay counted once the
library is retired, and losing their record can never read as zero looks.

The pinned digest and totals come from `scripts/freeze_library_looks.py --prove`,
which compared the new reader with the reader at the fold's base while the
source still stood (`artifacts/cl575_library_looks_proof_2026-11-06.json`). This
gate reads only the frozen record, so it still runs after the source moves.

    py -3.14 scripts/mc_cl575_library_looks.py [--run-on 2026-11-06] [--out PATH]

Exit 0 only when the shipped path is GREEN and every plant fires.
"""
from __future__ import annotations

import argparse
import contextlib
import json
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.dont_write_bytecode = True

import scripts.freeze_library_looks as fz      # noqa: E402
import scripts.loop_background as lb           # noqa: E402
from adaptive_apex.governance.gate_report import write_record  # noqa: E402
from adaptive_apex.research import family_scope as fs      # noqa: E402
from adaptive_apex.research import library_retired as lr   # noqa: E402
from adaptive_apex.research import strategy_library as sl  # noqa: E402

#: Derived from data: the proof's record, at the fold's base.
PINNED = {"f04_today_sha256": "88f9b569481c1f595ddeeda6d94eb589c1f503762fe216098c632ac356e334d7",
          "every_family_sha256": "f765d42a0c3c10768b9adc9fe5a71583f51c368d7cc2596aa6bdbd09ea1ee48b",
          "rows": 244, "looks_total": 874}
#: CL-11's measured cells (2026-10-13), the check `mc_f04_shape_map.py` I7 carries.
WANT = {("lead_lag", "ETH-USD.CC"): 6, ("aux_trend", "BTC-USD.CC"): 3,
        ("aux_extreme", "GLD.US"): 6}
ZERO = (("lead_lag", "SOL-USD.CC"), ("macd", "ETH-USD.CC"), ("aux_extreme", "AAPL.US"))

R24 = {
    "red": [
        "P1 RECORD DELETED: the reader raises, it never returns a table",
        "P2 RECORD EMPTIED and P3 ROW EDITED: a row removed or a count lowered "
        "without its digest is refused",
        "P4 THE OLD HABIT: a reader that turns a lost record into an empty table "
        "reads as losing the looks (the table check) ",
        "P5 THE LOOP: with the record gone an F04 family is withheld and its count "
        "raises, never 0",
    ],
    "green": "the table matches the pinned digest for today's F04 and for every "
             "family, CL-11's cells read their measured counts, and retired "
             "entry points refuse by name",
    "twin": "a family outside F04 still counts 0 with the record gone, and "
            "still runs: the loss stops only what it can mis-count",
}


@contextlib.contextmanager
def planted_root(mutate):
    """A root holding only a mutated copy of the record."""
    with tempfile.TemporaryDirectory() as tmp:
        target = os.path.join(tmp, lr.FROZEN_LOOKS)
        with open(os.path.join(ROOT, lr.FROZEN_LOOKS), encoding="utf-8") as fh:
            write_record(fh.read(), target)
        mutate(target)
        yield tmp


def _delete(path):
    os.remove(path)


def _empty(path):
    doc = json.load(open(path, encoding="utf-8"))
    doc["rows"] = []
    doc["rows_sha256"] = lr.rows_digest([])
    write_record(json.dumps(doc), path)


def _edit_row(path):
    doc = json.load(open(path, encoding="utf-8"))
    doc["rows"][0]["n_trials"] = 0
    write_record(json.dumps(doc), path)


def _truncate(path):
    text = open(path, encoding="utf-8").read()
    write_record(text[:len(text) // 2], path)


def raises_lost(mutate) -> bool:
    with planted_root(mutate) as tmp:
        try:
            fs.prior_library_looks(tmp)
        except lr.LibraryLooksLost:
            return True
        return False


def table_checks(reader=fs.prior_library_looks) -> dict:
    bad = {}
    table = reader(ROOT)
    if fz.table_digest(table) != PINNED["f04_today_sha256"]:
        bad["f04_table"] = fz.table_digest(table)
    for (f, s), n in WANT.items():
        got = fs.prior_looks_for(table, f, s)
        if got != n:
            bad[f"{f}|{s}"] = got
    for f, s in ZERO:
        got = fs.prior_looks_for(table, f, s)
        if got:
            bad[f"zero:{f}|{s}"] = got
    return bad


def every_family_check() -> dict:
    rows = lr.read_rows(ROOT)
    every = tuple(sorted({r["family"] for r in rows if r["family"]}))
    saved = fs.F04_FAMILIES
    fs.F04_FAMILIES = every
    try:
        got = fz.table_digest(fs.prior_library_looks(ROOT))
    finally:
        fs.F04_FAMILIES = saved
    bad = {}
    if got != PINNED["every_family_sha256"]:
        bad["every_family"] = got
    if len(rows) != PINNED["rows"]:
        bad["rows"] = len(rows)
    if sum(r["n_trials"] for r in rows) != PINNED["looks_total"]:
        bad["looks_total"] = sum(r["n_trials"] for r in rows)
    return bad


def loop_checks() -> dict:
    """With the record gone: the F04 family is withheld and its count raises;
    a family outside F04 keeps counting 0 and keeps running."""
    bad = {}
    saved_repo, saved_prior, saved_state = lb.REPO, dict(lb._F04_PRIOR), dict(lb._F04_STATE)
    with planted_root(_delete) as tmp:
        import pathlib
        lb.REPO = pathlib.Path(tmp)
        lb._F04_PRIOR.clear()
        lb._F04_STATE.clear()
        try:
            try:
                got = lb.f04_prior_looks("lead_lag", "ETH-USD.CC")
                bad["f04_count"] = f"read {got}, not a refusal"
            except lr.LibraryLooksLost:
                pass
            if lb.f04_prior_looks("breakout", "ETH-USD.CC") != 0:
                bad["twin_count"] = "a family outside F04 moved"
            args = dict(run_on="2026-11-06", sym="ETH-USD.CC", interval="1d",
                        data_date="2026-11-06", cell="c")
            if not lb._f04_gate(family="lead_lag", **args):
                bad["f04_gate"] = "the F04 family was not withheld"
            if lb._f04_gate(family="breakout", **args) is not None:
                bad["twin_gate"] = "a family outside F04 was withheld"
        finally:
            lb.REPO = saved_repo
            lb._F04_PRIOR.clear()
            lb._F04_PRIOR.update(saved_prior)
            lb._F04_STATE.clear()
            lb._F04_STATE.update(saved_state)
    return bad


def retired_checks() -> dict:
    bad = {}
    if sl.available():
        bad["strategy_library"] = "still available"
    try:
        sl.strategies()
        bad["strategies"] = "returned"
    except sl.StrategyLibraryRetired as exc:
        if "R-CL575-1" not in str(exc):
            bad["strategies"] = "does not name the ruling"
    return bad


def old_habit(root):
    """P4: the base's behaviour on a lost record."""
    try:
        return fs.prior_library_looks(root)
    except lr.LibraryLooksLost:
        return {}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", default="2026-11-06")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    checks = {"table": table_checks(), "every_family": every_family_check(),
              "loop": loop_checks(), "retired": retired_checks()}
    green = not any(checks.values())
    with planted_root(_delete) as tmp:
        habit_red = fs.prior_looks_for(old_habit(tmp), "lead_lag", "ETH-USD.CC") != WANT[("lead_lag", "ETH-USD.CC")]
    plants = {"P1_deleted": raises_lost(_delete), "P2_emptied": raises_lost(_empty),
              "P3_row_edited": raises_lost(_edit_row), "P3b_truncated": raises_lost(_truncate),
              "P4_old_habit_reads_short": habit_red}
    fired = all(plants.values())
    report = {"run_on": a.run_on, "R24": R24, "pinned": PINNED, "checks": checks,
              "plants": plants, "shipped_green": green, "plants_all_fired": fired,
              "verdict": "GREEN" if green and fired else "RED"}
    out = a.out or os.path.join(ROOT, "artifacts", f"mc_cl575_library_looks_{a.run_on}.json")
    write_record(json.dumps(report, indent=1, sort_keys=True) + "\n", out)
    print(json.dumps({k: report[k] for k in ("verdict", "shipped_green", "plants_all_fired", "plants", "checks")}))
    return 0 if report["verdict"] == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())

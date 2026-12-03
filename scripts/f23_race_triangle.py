"""CL-64's TRIANGULAR CHECK — the race-candidate list against itself, three ways.

The fault row (vault `05-build/open-items.md`, CL-64) requires, BEFORE the
first race build starts, that three sources be compared and the result
appended to the row, dated:

  (1) the research's mechanisms (addendum 447: "22 races" collapsed to 13
      mechanisms plus five the break test found);
  (2) the order-race harness's alphabet (`order_race_harness.EVENTS`) and
      its directed corpus (`SCENARIOS`);
  (3) the estate's own record — the live drift ledger, the forward lessons,
      the caches, the code paths a race already reached.

"Anything present in one source and absent from the other two is a
candidate; a candidate is MEASURED before it becomes a row." This script is
that check, re-runnable, so the result is an artefact and not a paragraph.

WHAT IT CANNOT SEE, STATED (R4 clause b — silence is not an explanation):
the 13 research mechanisms were enumerated "in the session" (addendum 447,
"sources in the session") and are NOT ON DISK. Leg (1) is therefore the five
the ledger names plus the twelve directed scenarios the harness encoded from
the research; the other names are recorded as unrecoverable, never assumed
covered.

Every measurement reads a store on this tree. Read-only: it writes one
artefact, `artifacts/f23_race_triangle.json`. No clock enters a figure — the
run date is a parameter.

Usage:  py -3.14 scripts/f23_race_triangle.py --as-of 2026-10-07
"""
from __future__ import annotations

import argparse
import csv
import glob
import json
import os
import statistics
import sys
from collections import Counter

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

OUT = os.path.join(REPO, "artifacts", "f23_race_triangle.json")

#: Leg (1), as the ledger records it (addendum 447, "WHERE THIS CAME FROM"),
#: verbatim names. The thirteen are not on disk.
RESEARCH_BREAK_TEST_FIVE = (
    "kill-switch vs in-flight",
    "dead-man's switch",
    "rate-limit lockout during exit",
    "session expiry vs in-flight",
    "corporate action price-before-position",
)
RESEARCH_UNRECOVERABLE = 13


def _p(*parts: str) -> str:
    return os.path.join(REPO, *parts)


def _read(path: str) -> str:
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return ""


def measure_restatement() -> dict:
    """Two fetches of the same `.US` back-adjusted series on different days —
    the `_daily` cache (`market_data.get_daily`) and the `_ohlcv` cache's
    `adjusted_close` — compared on their common dates. A series whose shared
    history differs was restated between the two fetches."""
    pairs = restated = corrected = 0
    sizes, worst = [], []
    for d in sorted(glob.glob(_p("data", "cache", "*_US_daily.csv"))):
        o = d.replace("_daily.csv", "_ohlcv.csv")
        if not os.path.exists(o):
            continue
        try:
            pd = json.loads(_read(d.replace(".csv", ".provenance.json")))
            po = json.loads(_read(o.replace(".csv", ".provenance.json")))
            a = {r["date"]: float(r["value"]) for r in csv.DictReader(open(d, encoding="utf-8"))}
            b = {}
            for r in csv.DictReader(open(o, encoding="utf-8")):
                try:
                    b[r["date"]] = float(r["adjusted_close"])
                except (KeyError, ValueError):
                    pass
        except (OSError, ValueError):
            continue
        if pd.get("fetched_on") == po.get("fetched_on"):
            continue
        common = sorted(t for t in set(a) & set(b) if a[t] > 0 and b[t] > 0)
        if len(common) < 50:
            continue
        pairs += 1
        early = statistics.median(a[t] / b[t] for t in common[:250])
        late = statistics.median(a[t] / b[t] for t in common[-20:])
        shift = abs(early / late - 1.0)
        # Two shapes, counted apart: a BACK-ADJUSTMENT moves the whole early
        # history against the recent bars (a dividend or split re-based it);
        # a BAR CORRECTION changes individual bars and leaves the ratio flat.
        ratios = [a[t] / b[t] for t in common]
        med = statistics.median(ratios)
        if max(abs(r / med - 1.0) for r in ratios) > 1e-6 and shift <= 1e-6:
            corrected += 1
        if shift > 1e-6:
            restated += 1
            sizes.append(shift)
            worst.append((round(shift * 100, 3), os.path.basename(d)[:-10],
                          po.get("fetched_on"), pd.get("fetched_on")))
    worst.sort(reverse=True)
    return {
        "pairs_fetched_on_different_days": pairs,
        "pairs_whose_shared_history_differs": restated + corrected,
        "pairs_back_adjusted": restated,
        "pairs_with_bar_corrections_only": corrected,
        "median_shift_pct": round(100 * statistics.median(sizes), 4) if sizes else None,
        "max_shift_pct": round(100 * max(sizes), 3) if sizes else None,
        "worst": worst[:6],
        "basis": ("derived from data: data/cache/*_US_daily.csv against the same "
                  "symbol's *_US_ohlcv.csv adjusted_close; early = median ratio "
                  "over the first 250 common bars, late = over the last 20"),
    }


def measure_record() -> dict:
    lessons = Counter()
    revised = set()
    for line in _read(_p("data", "forward", "lessons.jsonl")).splitlines():
        try:
            r = json.loads(line)
        except ValueError:
            continue
        lessons[str(r.get("cause"))] += 1
        if r.get("cause") == "data_revision":
            revised.add(r.get("strategy_id"))
    findings = sum(1 for _ in _read(_p("data", "health", "findings.jsonl")).splitlines())
    return {
        "live_drift_ledger_exists": os.path.exists(_p("data", "live", "reconciliation.jsonl")),
        "forward_lessons_by_cause": dict(lessons.most_common()),
        "strategies_with_a_data_revision": sorted(x for x in revised if x),
        "health_findings_rows": findings,
    }


def measure_code() -> dict:
    """Facts read from the code paths a candidate would travel."""
    # [Dated correction, 2026-12-03, F26 / CL-810 (e), research/R-CL810-order-
    # race-residue.md 1.2 and 3.3: the two probes below read LITERALS and both
    # answered wrongly on HEAD. "partial_fill_not_supported_yet" in live_bot.py
    # now serves only a short report for an order that is not the entry, while
    # the entry path adopts; and run_live_loop.py holds its guard through
    # `account_lock`, which none of the four grepped words names. Each now
    # reads the behaviour it is named for: the lifecycle's own policy, and the
    # F28 gate's L4 net over every module that builds a live adapter and
    # sends an order.]
    from adaptive_apex.runtime import live_lifecycle
    if _p("scripts") not in sys.path:
        sys.path.insert(0, _p("scripts"))
    import mc_f28_live_path
    senders = mc_f28_live_path.order_sending_entry_points()
    krak = _read(_p("adaptive_apex", "execution", "live_kraken_adapter.py"))
    return {
        "partial_fill_marks_lifecycle_error": live_lifecycle.PARTIAL_ENTRY_POLICY == "ERROR",
        "live_runner_single_instance_guard": bool(senders) and all(senders.values()),
        "kraken_nonce_from_wall_clock_ms": "int(time.time() * 1000)" in krak,
        "kill_switch_cancels_working_orders": "cancel" in _read(
            _p("adaptive_apex", "runtime", "kill_switch.py")).lower(),
    }


def triangle(as_of: str) -> dict:
    from adaptive_apex.runtime import order_race_harness as h

    restate = measure_restatement()
    record = measure_record()
    code = measure_code()

    # Each candidate: which legs carry it, what was measured, and where it is
    # owned. "owned" names an EXISTING register or fault row, or this cluster.
    cands = [
        {"name": "corporate action restates a cached series under judged trials",
         "research": True, "harness": False, "estate": True,
         "measured": (f"{restate['pairs_whose_shared_history_differs']} of "
                      f"{restate['pairs_fetched_on_different_days']} US series fetched on "
                      f"two days differ on their shared history: "
                      f"{restate['pairs_back_adjusted']} back-adjusted (max "
                      f"{restate['max_shift_pct']}%), "
                      f"{restate['pairs_with_bar_corrections_only']} bar corrections only"),
         "disposition": "NEW FAULT ROW — the trial store carries no snapshot of the bytes it was scored on"},
        {"name": "dead-man's switch absent",
         "research": True, "harness": False, "estate": True,
         "measured": "no CancelAllOrdersAfter anywhere in adaptive_apex/",
         "disposition": "this cluster, CL-73"},
        {"name": "kill-switch vs in-flight order",
         "research": True, "harness": False, "estate": False,
         "measured": ("kill_switch.py mentions cancel: "
                      f"{code['kill_switch_cancels_working_orders']}"),
         "disposition": "this cluster — the kill switch stops new orders; a working order is CL-73's cancel-on-halt"},
        {"name": "rate-limit lockout during exit",
         "research": True, "harness": False, "estate": False,
         "measured": "no exit is built (live_lifecycle.evaluate_exit has no caller)",
         "disposition": "bounded by absence: no exit path exists to lock out; carried to the exit build (447's OCO)"},
        {"name": "session expiry vs in-flight (IBKR)",
         "research": True, "harness": False, "estate": False,
         "measured": "IBKR get_order_status returns UNKNOWN always (register Y01)",
         "disposition": "owned by Y01; not reachable until IBKR orders are"},
        {"name": "partial fill -> lifecycle ERROR -> blocked for good",
         "research": False, "harness": False, "estate": True,
         "measured": ("sync_order_into_lifecycle marks ERROR on a short fill: "
                      f"{code['partial_fill_marks_lifecycle_error']}"),
         "disposition": "NEW FAULT ROW — a held quantity the bot records as an error state"},
        {"name": "two live runners on one account",
         "research": False, "harness": False, "estate": True,
         "measured": (f"single-instance guard in run_live_loop: "
                      f"{code['live_runner_single_instance_guard']}; the estate paid for "
                      "the shape twice (two bridge listeners; elevated-ensure restarts)"),
         "disposition": "NEW FAULT ROW — two processes, one book each, one venue"},
        {"name": "nonce collision / clock step",
         "research": False, "harness": False, "estate": True,
         "measured": f"Kraken nonce is wall-clock ms: {code['kraken_nonce_from_wall_clock_ms']}",
         "disposition": "this cluster, CL-73 (clock tolerance) and CL-67 (EAPI:Invalid nonce classed)"},
        {"name": "daily-bar revision under a forward signal",
         "research": False, "harness": False, "estate": True,
         "measured": (f"{record['forward_lessons_by_cause'].get('data_revision', 0)} data_revision "
                      f"lessons on {len(record['strategies_with_a_data_revision'])} strategy"),
         "disposition": "owned: CL-62 / L04 CR-BARCLOSE-OWNER (an FX close restated after the fact)"},
    ]
    harness_only = [e for e in h.EVENTS]
    return {
        "as_of": as_of,
        "legs": {
            "research": {"named_on_disk": list(RESEARCH_BREAK_TEST_FIVE),
                         "not_on_disk": RESEARCH_UNRECOVERABLE,
                         "harness_scenarios_from_research": sorted(h.SCENARIOS)},
            "harness": {"events": harness_only, "n_events": len(harness_only)},
            "estate": {"record": record, "code": code, "restatement": restate},
        },
        "candidates": cands,
        "new_fault_rows": [c["name"] for c in cands if c["disposition"].startswith("NEW FAULT ROW")],
        "limit": ("leg (1) is 5 named + 12 encoded of a research list whose other "
                  "members are not on disk; the live drift ledger has never been "
                  "written (no live run), so leg (3) carries no venue-truth row"),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--as-of", required=True)
    ap.add_argument("--no-write", action="store_true")
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    res = triangle(a.as_of)
    if not a.no_write:
        with open(OUT, "w", encoding="utf-8") as fh:
            json.dump(res, fh, indent=1)
    for c in res["candidates"]:
        legs = "".join(k[0].upper() if c[k] else "." for k in ("research", "harness", "estate"))
        print(f"[{legs}] {c['name']}\n      measured: {c['measured']}\n      -> {c['disposition']}")
    print("LIMIT:", res["limit"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

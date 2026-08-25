"""What the library actually shows, read from the records rather than recalled.

**WHY A SCRIPT AND NOT A WRITTEN SUMMARY.** Every count in this programme that
was typed by hand went stale, and several were wrong in the direction that
flattered the work. This reads `data/backtests/*/post_test.jsonl` and the
conviction register and reports what is there — so the breakdown cannot
describe a run that did not happen.

Reports three things, in the order they change a decision:

  1. **VERDICTS** — what passed, what was killed, and on which criterion.
  2. **MEASUREMENT COVERAGE** — for each measure, how many runs took it, and
     for those that did not, the reason. A measure absent from a row and a
     measure that could not be taken look identical from outside; that
     ambiguity let six measures sit unrun.
  3. **GAPS** — separated into what a run could fix by collecting more, and
     what no run today can answer.

DETERMINISM
===========
No clock. Reads files, prints. `recorded_on` comes off the rows.
"""
from __future__ import annotations

import json
import pathlib
import sys
from collections import Counter, defaultdict

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from adaptive_apex.research.measurement_runner import (  # noqa: E402
    ALL_MEASURES, MEASURED_BUT_UNRESERVED, STRUCTURALLY_BLOCKED,
)


def rows(recorded_on=None):
    out = []
    for p in sorted((REPO / "data" / "backtests").glob("*/post_test.jsonl")):
        for line in p.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            if recorded_on is None or r.get("recorded_on") == recorded_on:
                out.append(r)
    return out


def latest_per_strategy(all_rows):
    """**ONE ROW PER STRATEGY, THE MOST RECENT.** The file is append-only, so
    a strategy re-run today has both rows; counting both would double-count
    every re-run and report coverage as better than it is."""
    best = {}
    for r in all_rows:
        k = r["strategy_id"]
        if k not in best or r.get("recorded_on", "") >= best[k].get("recorded_on", ""):
            best[k] = r
    return best


def main() -> int:
    on = sys.argv[1] if len(sys.argv) > 1 else None
    every = rows()
    latest = latest_per_strategy(rows(on) if on else every)
    if not latest:
        print(f"no rows{f' recorded on {on}' if on else ''}")
        return 1

    print(f"LIBRARY STATE — {len(latest)} strategies with a post-test record"
          + (f", recorded_on={on}" if on else ""))
    print(f"  (from {len(every)} rows total; the file is append-only, so only "
          "the most recent row per strategy is counted)")

    # ── measurement coverage ────────────────────────────────────────────────
    FIELD = {
        "kc1_return_per_maxdd": "return_over_maxdd",
        "kc2_return_floor": "net_vs_benchmark",
        "walk_forward": "oos_split",
        "return_shape": "realized_skew",
        "edge_decay": "subperiod_edge_decay",
        "regime_conditional": "regime_conditional",
        "implementation_shortfall": "net_vs_gross_cost_gap",
        "pbo": "deflated_t_and_pbo",
        "deflated_t_stat": "deflated_t_and_pbo",
        # Ratified columns, 2026-08-25. Apex-added, not workbook columns.
        "kc3_episode_robustness": "episode_robustness",
        "kc5_cross_asset": "cross_asset_majority",
        "factor_residual_alpha": "factor_residual_alpha",
        "correlation_to_book": "correlation_to_book",
    }
    print(f"\n  MEASUREMENT COVERAGE across {len(latest)} strategies")
    n = len(latest)
    for m in ALL_MEASURES:
        if m in STRUCTURALLY_BLOCKED:
            print(f"    {m:<26}{'—':>5}      NOT MEASURABLE BY ANY RUN TODAY: "
                  f"{STRUCTURALLY_BLOCKED[m][:52]}")
            continue
        if m in MEASURED_BUT_UNRESERVED:
            c = sum(1 for r in latest.values()
                    if m in (r.get("stated_gaps") or "")
                    and "NO RESERVED COLUMN" in (r.get("stated_gaps") or ""))
            print(f"    {m:<26}{c:>5}/{n}  (no reserved column — carried in "
                  "stated_gaps)")
            continue
        f = FIELD.get(m)
        c = sum(1 for r in latest.values()
                if (r.get("measured") or {}).get(f) is not None)
        bar = "#" * int(20 * c / n) if n else ""
        print(f"    {m:<26}{c:>5}/{n}  {bar}")

    # ── why the gaps ────────────────────────────────────────────────────────
    reasons = defaultdict(Counter)
    for r in latest.values():
        g = r.get("stated_gaps") or ""
        for chunk in g.split("NOT MEASURED — the run did not produce the inputs:")[1:]:
            for part in chunk.split(".")[0].split(";"):
                if "(" in part:
                    name = part.split("(")[0].strip()
                    why = part.split("(", 1)[1].rstrip(")").strip()
                    reasons[name][why[:110]] += 1
    if reasons:
        print("\n  WHY A MEASURE WAS NOT TAKEN — an absence someone can act on")
        for name in sorted(reasons):
            for why, c in reasons[name].most_common(2):
                print(f"    {name:<26}{c:>4}x  {why[:96]}")

    # ── the validation triple ───────────────────────────────────────────────
    from adaptive_apex.research.post_test_record import VALIDATION_FIELDS
    full = sum(1 for r in latest.values()
               if all((r.get("measured") or {}).get(f) for f in VALIDATION_FIELDS))
    none_ = sum(1 for r in latest.values()
                if not any((r.get("measured") or {}).get(f)
                           for f in VALIDATION_FIELDS))
    print(f"\n  VALIDATION — the three fields that separate validation from "
          "description")
    print(f"    all three present        {full:>4}/{n}")
    print(f"    IN-SAMPLE ONLY (none)    {none_:>4}/{n}"
          + ("   <- these describe their own sample and nothing more"
             if none_ else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

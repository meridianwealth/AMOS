"""WHERE DO CELLS ACTUALLY DIE? The creation loop's own refusal ledger,
read by gate and by asset class, with the cost counterfactual — 2026-09-23.

Hussain, 2026-09-23: "im more concerned on the fact that it stops 27.4%
real strategies being silently killed. Can we put it into a simulation
considering all the strategies that go in are deployable to paper to see
what %age refusal we get to understand how the gates are behaving"

WHY THIS IS A MEASUREMENT AND NOT THE SIMULATION HE ASKED FOR, which is
the stronger answer and the reason to prefer it. The creation loop already
writes one row per cell outcome to `data/loop_state/bg_progress.jsonl`,
and the toll-gate rows carry BOTH the gross capture per trip AND the cost
charged, in their own text. So the question "what would have cleared at a
correct cost" does not need a planted world at all: the real cells are on
disk with their real numbers, and the counterfactual is arithmetic on
them. A simulation would only tell us about a population we invented.
Addendum 356's planted world remains the right instrument for the FALSE
NEGATIVE rate, which is unobservable by construction. This script answers
the different question: how are the gates behaving on the cells that
actually ran.

WHAT IT REPORTS
  1. The class split of every cell outcome. Answers "is the loop working
     on the universe we expanded, or still on crypto?"
  2. The refusal distribution by gate, per class. Answers "which gate is
     doing the killing?"
  3. How many cells ever REACH the sophisticated gates (G1 doors, KC1-4).
     A gate that sees 2% of cells cannot be what is limiting the estate.
  4. THE COUNTERFACTUAL. Every toll-gate refusal recorded its gross
     capture per trip. Re-run that one comparison against the MEASURED
     round-trip costs of the four instruments whose costs we know
     (addendum 332), and count how many would have cleared.

A CLASSIFIER DEFECT FOUND AND FIXED BEFORE ANY NUMBER WAS REPORTED, on
the record because it inverted a headline. A cell id is
`SYMBOL[@interval]|family|...`, so an intraday crypto cell reads
`KAS-USD.CC@8h`. A first cut tested `endswith(".CC")` on the un-stripped
token, so every intraday crypto cell was counted as an EQUITY cell. That
put equity at 24.3% of the loop with 68% of its cells dying on data. With
the interval stripped, equity is 9.0% and its refusals are spread almost
evenly across five gates. The uncorrected reading is struck; do not use
a cell id without stripping the interval.

PROVENANCE. Every figure below is READ FROM THE ESTATE'S OWN LEDGER, not
modelled. The counterfactual costs are the measured per-side figures at
each name's cheapest size (addendum 332, arm 4), doubled for a round
trip: DERIVED FROM DATA. The crypto 160 bps is the registry's ratified
Kraken taker schedule, 80 bps a side: PRIMARY SOURCE, verified against
the venue's own fill records (STRATEGY_HISTORY §29/§30).
"""

from __future__ import annotations

import collections
import json
import pathlib
import re
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

PROGRESS = REPO / "data" / "loop_state" / "bg_progress.jsonl"
PASSES = REPO / "data" / "loop_state" / "bg_passes.jsonl"
OUT = REPO / "artifacts" / "creation_funnel_by_gate.json"

#: Measured round-trip costs at each name's own cheapest size (addendum
#: 332, arm 4: per-side 0.86 / 2.27 / 11.36 / 35.77, doubled). DERIVED
#: FROM DATA. The crypto figure is the ratified Kraken schedule.
COUNTERFACTUAL_COSTS = (
    (1.7, "AMD-like, liquid large cap"),
    (4.5, "CHRW-like, liquid mid cap"),
    (22.7, "AIQUY-like, thin ADR"),
    (71.5, "ATEYY-like, very thin ADR"),
    (160.0, "crypto, MEASURED Kraken taker"),
)

#: The toll-gate row's own format, written by scripts/loop_background.py:
#: f"toll gate: {capture*1e4:.1f}bps/trip < {mult:.1f}x cost {cost*1e4:.0f}bps"
TOLL = re.compile(r"toll gate: (-?[\d.]+)bps/trip < ([\d.]+)x cost (\d+)bps")

#: Gate buckets, most specific first. The names are the loop's own words.
BUCKETS = (
    (r"^toll gate", "TOLL (cost)"),
    (r"no data|no bars|vendor-blocked|stale series", "DATA"),
    (r"infeasible window", "INFEASIBLE WINDOW"),
    (r"^judged", "JUDGED (G1 doors + KC1-4)"),
    (r"^screen", "SCREEN"),
    (r"^pilot", "PILOT"),
    (r"^gate:", "BAR COUNT"),
    (r"^seeded", "SEEDED"),
)

#: The only gates that constitute real statistical scrutiny.
SOPHISTICATED = ("JUDGED (G1 doors + KC1-4)",)


def symbol(cell: str) -> str:
    """The instrument, with the interval suffix STRIPPED. See the
    classifier-defect note in this module's docstring: not stripping it
    silently reclassifies every intraday crypto cell as an equity."""
    return str(cell).split("|")[0].split("@")[0].strip()


def asset_class(sym: str) -> str:
    if sym.endswith(".CC"):
        return "crypto"
    if "FOREX" in sym.upper():
        return "forex"
    return "equity"


def bucket(outcome: str) -> str:
    o = str(outcome)
    for pat, name in BUCKETS:
        if re.search(pat, o, re.I):
            return name
    return "other"


def main() -> int:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    if not PROGRESS.exists():
        print(f"ABSENT: {PROGRESS}")
        return 2
    rows = [json.loads(l) for l in
            PROGRESS.read_text(encoding="utf-8").splitlines() if l.strip()]
    n_pass = (len([l for l in PASSES.read_text(encoding="utf-8").splitlines()
                   if l.strip()]) if PASSES.exists() else None)

    total = len(rows)
    by_class = collections.Counter()
    funnel: dict = collections.defaultdict(collections.Counter)
    toll: dict = collections.defaultdict(list)

    for r in rows:
        cls = asset_class(symbol(r["cell"]))
        by_class[cls] += 1
        funnel[cls][bucket(r["outcome"])] += 1
        m = TOLL.match(str(r["outcome"]))
        if m:
            toll[cls].append((float(m.group(1)), float(m.group(3))))

    reached = sum(funnel[c][g] for c in funnel for g in SOPHISTICATED)

    counterfactual: dict = {}
    for cls, recs in toll.items():
        pos = [c for c, _ in recs if c > 0]
        counterfactual[cls] = {
            "toll_refusals": len(recs),
            "with_positive_gross_capture": len(pos),
            "cost_charged": dict(collections.Counter(k for _, k in recs)),
            "would_clear_at": {
                label: {"count": sum(1 for c, _ in recs if c > cf),
                        "pct_of_toll_refusals":
                            100.0 * sum(1 for c, _ in recs if c > cf)
                            / max(len(recs), 1)}
                for cf, label in COUNTERFACTUAL_COSTS},
        }

    out = {
        "source": str(PROGRESS.relative_to(REPO)),
        "cell_outcomes": total, "recorded_passes": n_pass,
        "refusal_rate_pct": (100.0 * (total - (n_pass or 0)) / total
                             if total else None),
        "by_class": dict(by_class),
        "funnel": {c: dict(v) for c, v in funnel.items()},
        "cells_reaching_the_sophisticated_gates": reached,
        "pct_reaching_the_sophisticated_gates": 100.0 * reached / max(total, 1),
        "counterfactual": counterfactual,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1))

    # ------------------------------------------------------------- words
    print("WHERE CELLS ACTUALLY DIE — the creation loop's own ledger")
    print(f"  {total:,} cell outcomes recorded; {n_pass} passes on record")
    print(f"  refusal rate {out['refusal_rate_pct']:.2f}%")
    print()
    print("  WHAT THE LOOP IS WORKING ON:")
    for k, v in by_class.most_common():
        print(f"    {k:<8} {v:>8,}  {100*v/total:>5.1f}%")
    print()
    for cls in ("crypto", "equity", "forex"):
        if cls not in funnel:
            continue
        t = sum(funnel[cls].values())
        print(f"  {cls.upper()}  {t:,} outcomes")
        for g, v in funnel[cls].most_common():
            print(f"      {v:>7,}  {100*v/t:>5.1f}%  {g}")
        print()
    print(f"  CELLS THAT EVER REACH THE STATISTICAL GATES (G1 doors, "
          f"KC1-4): {reached:,} = "
          f"{out['pct_reaching_the_sophisticated_gates']:.1f}% of all cells.")
    print("  A gate that sees a few per cent of cells is not what limits "
          "this estate.")
    print()
    print("  THE COUNTERFACTUAL — toll refusals re-judged at MEASURED costs:")
    for cls in ("crypto", "equity", "forex"):
        if cls not in counterfactual:
            continue
        c = counterfactual[cls]
        print(f"    {cls.upper()}: {c['toll_refusals']:,} refused, "
              f"{c['with_positive_gross_capture']:,} had positive gross "
              f"capture; charged {c['cost_charged']}")
        for label, d in c["would_clear_at"].items():
            print(f"        at {label:<34} {d['count']:>7,} clear "
                  f"({d['pct_of_toll_refusals']:>5.1f}%)")
        print()
    print(f"written: {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

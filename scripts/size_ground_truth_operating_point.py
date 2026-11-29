"""§46.7 SIZING — can each operating point reach 300 EFFECTIVE positives?

**This is sizing, not selection.** §46.7 performs the same computation itself
("a 1e-5 flag rate yields approximately 1,584 positive predictions"). What it
forbids is choosing an operating point AFTER observing precision and recall at
it. No precision or recall is computed here and none may be, until an operating
point is registered.

~~`reaches 300?` tested the raw firing count against 300 at a universe of
one.~~ **CHANGED 2026-08-10.** §46.7's floor was ruled an EFFECTIVE count
(Hussain, 2026-08-09; ledger addendum 41), so the raw count was the wrong test
in both directions — it under-reported points that a small universe does reach,
and gave no signal at all about the distinction that matters: unreachable at
any universe size, versus reachable only if an unregistered parameter happens
to fall favourably.

The detector is S023's Zweig Breadth Thrust: the 10-day EMA of
advances/(advances+declines) rising from below `lower` to above `upper` within
`window` trading days. Registered point: 0.40 / 0.615 / 10 (§28).

Run from the repo root:

    python scripts/size_ground_truth_operating_point.py
"""
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from adaptive_apex.alpha.breadth_thrust_sizing import (  # noqa: E402
    FLOOR, ICC_DEFAULT_HORIZON, ICC_MAX, ICC_MIN, REGISTERED_POINT,
    effective_n, load_series, size_grid, universe_needed,
)


def main() -> None:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ema, dates = load_series(root=REPO_ROOT)
    print(f"bars: {len(ema)}   {dates[0]} .. {dates[-1]}")
    print(f"floor: {FLOOR} EFFECTIVE positives "
          f"(ruled 2026-08-09, ledger addendum 41)")
    print(f"measured ICC bracket: {ICC_MIN} .. {ICC_MAX}  "
          f"(addendum 39, 33 tickers)\n")

    rows = size_grid(ema, dates)

    print(f"{'lower':>6} {'upper':>7} {'window':>7} {'events':>7} "
          f"{'best ICC':>10} {'worst ICC':>10}   class")
    for lower, upper, window, events, cls in rows:
        best = universe_needed(events, ICC_MIN)
        worst = universe_needed(events, ICC_MAX)
        reg = "   <-- REGISTERED (S023, §28)" if (
            (lower, upper, window) == REGISTERED_POINT) else ""
        print(f"{lower:>6.2f} {upper:>7.3f} {window:>7} {events:>7} "
              f"{(str(best) + ' names') if best else '--':>10} "
              f"{(str(worst) + ' names') if worst else '--':>10}   "
              f"{cls}{reg}")

    counts = {}
    for *_, cls in rows:
        counts[cls] = counts.get(cls, 0) + 1
    print(f"\nacross {len(rows)} grid points: "
          + "  ".join(f"{k} {v}" for k, v in sorted(counts.items())))

    reachable = sorted({r[0] for r in rows if r[4] == "REACHABLE"})
    print(f"every REACHABLE point sits at lower = {reachable} — a move from "
          "just below the\n  midline to just above it, which addendum 37 "
          'called "stopped being a breadth\n  thrust in any meaningful sense."')

    print("\nTHE REGISTERED POINT, in detail:")
    events = next(r[3] for r in rows
                  if (r[0], r[1], r[2]) == REGISTERED_POINT)
    for icc, label in ((ICC_MIN, "best measured"),
                       (ICC_DEFAULT_HORIZON, "model default horizon"),
                       (ICC_MAX, "worst measured")):
        print(f"  ICC {icc:.3f} ({label:22s})  "
              f"effective n at m=25: {effective_n(events, 25, icc):6.1f}   "
              f"ceiling at any m: {events / icc:6.1f}   FAIL")

    print("\nNOTE: no precision or recall is computed here, and none may be "
          "until an\noperating point is registered. §46.7 is NOT SATISFIABLE "
          "by this detector —\nsee ledger addendum 41.")


if __name__ == "__main__":
    main()

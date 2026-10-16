"""F10 LOOP-COST-INPUT's last four rows: register row L67 and four Status cells.

Session prod-49, 2026-10-16, addendum 753. Row-by-row and REFUSING: every line
this script does not own must be byte-identical before and after, and each
target must be found exactly once in its expected shape, or nothing is written.

CORRECTED AFTER APPLYING (2026-10-16, same session): the kappa sentence below
("clean median 0.32 on majors, 302 hidden-size runs") was run 1's figure. Run 2
showed one run's median is sampling noise on a bimodal ratio; the row and the
CL-223 cell were re-written in place to the pooled clean figure (median 0.74,
lower 95% bound 0.35 over 110 runs, 346 hidden-size runs). This script is kept
as written, as the record of what it first wrote; addendum 753 says so.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

VAULT = Path(os.environ.get("AMOS_VAULT") or os.path.expanduser("~/Documents/AMOS-vault"))
REG = VAULT / "05-build" / "open-items.md"

L67 = (
    "| L67 | DONE | CR-COST-KNOWLEDGE-AND-BOUNDS | Backtests ignored cost corrections; equity interim unbounded; "
    "kappa unmeasured; ISUS v2 text stale (CL-222/223/224/229) | engineering | BUILT 2026-10-16 "
    "(addendum 752). `adaptive_apex/research/backtest_costs.py`: `price_window` takes `known_by` and every "
    "runner passes its own recorded date, so a corrected figure prices its own past; a point-in-time run "
    "states it and COUNTS the bars it charged a refuted figure. `adaptive_apex/research/cell_cost.py` "
    "`derive_us_equity`: an unregistered US equity (or the US ETF a metal is held as) is derived from its "
    "own data by the registry's own rule - floor = IBKR's published tiered commission and fees + one tick "
    "(Rule 612), LIQUID by known ADV >= 1M, THIN at an identified Roll-15m's 99% upper bound (design 2; "
    "the point was REJECTED by the pre-registered MC), else the larger of floor and constant; opt-in "
    "(`derive_us=True`, passed by the loop). `adaptive_apex/execution/kappa_estimate.py` + "
    "`scripts/measure_kraken_kappa.py`: kappa from Kraken's PUBLIC tape against book snapshots; clean "
    "median 0.32 on majors, 302 hidden-size runs - the touch charge stands ON a measurement (R-CL216-3). "
    "ISUS v2's two texts struck in place. R-CL222-1, R-CL224-1, R-CL223-1 provisional, break-tested, sent "
    "to amos-assistant. **LEFTOVERS:** the registry's liquid one-tick point is frozen at one day's price "
    "and is a lower bound published as the point - `CL-281`; non-US equities have no registered venue "
    "schedule and keep the constant - `CL-282`; kappa is measured on majors at USD 1-2k, never minors at "
    "USD 5,000 - `LIMIT - measured, minors trade too rarely; the WebSocket L2 experiment is pre-registered "
    "in the research note section 9`; the kappa collector runs on demand, not under the daemon manager - "
    "`LIMIT - by design, its first runs are read before a standing loop is registered`; 347 of 425 cached "
    "US names carry no volume, so a liquid name with an identified Roll is charged as thin - `LIMIT - the "
    "conservative direction, stated`; a zero-return liquidity proxy was tried and REFUTED - `LIMIT - "
    "measured, in the research note section 4` | nothing blocks it | 1 | creation | M14 | "
    "`tests/test_f10_cost_knowledge_and_bounds.py` (28) | `scripts/mc_f10_cost_knowledge_and_bounds.py` "
    "GREEN (seeds 20261016, 7, 11, fresh 20261016; 4 of 4 plants RED) | addendum 752 |"
)

STATUS = {
    "222": ("~~OPEN~~ FOLDED 2026-10-16 as `CR-COST-KNOWLEDGE-AND-BOUNDS` (addendum 753) - `price_window` "
            "takes `known_by` and all eleven callers pass their recorded date; 64 restated bars priced at the "
            "corrected figure, 0 mismatches; a point-in-time run counts its refuted bars"),
    "223": ("~~OPEN~~ FOLDED 2026-10-16 as `CR-COST-KNOWLEDGE-AND-BOUNDS` (addendum 753) - kappa MEASURED "
            "from Kraken's public tape against book snapshots: clean median 0.32 on majors, 302 hidden-size "
            "runs, so the visible walk OVER-states a sweep there and the touch charge stands on a "
            "measurement; minors at USD 5,000 stay unobserved, stated"),
    "224": ("~~OPEN~~ FOLDED 2026-10-16 as `CR-COST-KNOWLEDGE-AND-BOUNDS` (addendum 753) - an unregistered "
            "US equity is derived by the registry's rule, floored at commission + one tick; reproduces AMD, "
            "CHRW and ATEYY exactly; FUJIY 11.02 -> 73.41, SKFRY 11.02 -> 194.83 bps; non-US equities logged "
            "as CL-282"),
    "229": ("~~OPEN~~ FOLDED 2026-10-16 as `CR-COST-KNOWLEDGE-AND-BOUNDS` (addendum 753) - both texts "
            "struck in place with a dated note citing the ruled CORRECTION"),
}


def main() -> int:
    raw = REG.read_bytes()
    nl = "\r\n" if b"\r\n" in raw else "\n"
    lines = raw.decode("utf-8").split(nl)
    before = list(lines)
    touched = set()

    # 1. the four Status cells: the row's LAST cell must read exactly "OPEN"
    for cid, new in STATUS.items():
        hits = [i for i, l in enumerate(lines) if l.startswith(f"| **CL-{cid}** |")]
        if len(hits) != 1:
            print(f"REFUSE: CL-{cid} found {len(hits)} times"); return 1
        i = hits[0]
        if not lines[i].endswith("| OPEN |"):
            print(f"REFUSE: CL-{cid}'s last cell is not exactly OPEN: {lines[i][-60:]!r}"); return 1
        lines[i] = lines[i][: -len("| OPEN |")] + f"| {new} |"
        touched.add(i)

    # 2. L67 directly after L66, which must exist once and L67 must not
    if any(l.startswith("| L67 |") for l in lines):
        print("REFUSE: L67 already present"); return 1
    l66 = [i for i, l in enumerate(lines) if l.startswith("| L66 |")]
    if len(l66) != 1:
        print(f"REFUSE: L66 found {len(l66)} times"); return 1
    item = L67.split(" | ")[3]
    if len(item) > 120:
        print(f"REFUSE: Item cell {len(item)} chars > 120 (REG-37c)"); return 1
    lines.insert(l66[0] + 1, L67)

    # 3. PROOF: every other pre-existing line byte-identical, in order
    shifted = [l for j, l in enumerate(lines) if j != l66[0] + 1]
    for j, (a, b) in enumerate(zip(before, shifted)):
        if j in touched:
            continue
        if a != b:
            print(f"REFUSE: line {j + 1} would change"); return 1
    if len(shifted) != len(before):
        print("REFUSE: line count drifted"); return 1

    tmp = REG.with_suffix(".md.f10tmp")
    tmp.write_bytes(nl.join(lines).encode("utf-8"))
    from adaptive_apex.runtime.durable_replace import replace as durable_replace
    durable_replace(str(tmp), str(REG))
    print(f"WROTE L67 + 4 Status cells; {len(before) - len(touched)} other lines proven identical")
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    raise SystemExit(main())

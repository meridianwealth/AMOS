"""F81 US-EQUITY-SPREAD-POINT: register row L69 and CL-281's Status cell.

Session adaptive-apex-oneclick-prod-07, 2026-10-16. Row-by-row and REFUSING:
every line this script does not own must be byte-identical before and after,
and each target must be found exactly once in its expected shape, or nothing
is written. L68 is prod-2f's (F29), agreed by message; this row is L69 and is
inserted directly after the newest L row present when it runs.
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

VAULT = Path(os.environ.get("AMOS_VAULT") or os.path.expanduser("~/Documents/AMOS-vault"))
REG = VAULT / "05-build" / "open-items.md"

L69 = (
    "| L69 | DONE | CR-US-EQUITY-SPREAD-POINT | The registry's liquid US spread point was one tick at one day's "
    "price, a floor published as the point (CL-281) | engineering | BUILT 2026-10-16 (addendum {N}). "
    "`adaptive_apex/execution/cost_registry.py`: `CostSchedule.spread_floor_tick_usd` - the venue's minimum "
    "pricing increment in USD (Rule 612(b)(2), 0.01 today; the half-penny tier of Nov 2026 is a per-name dated "
    "act), priced at lookup by `spread_point_bps` as max(registered point, one tick at the lookup price), band "
    "untouched, no price -> refused; default 0.0 inert on every existing row (20 rows, 0 differ). AMD.US and "
    "CHRW.US version 2 (`US_EQUITY_QUOTE_SPREADS_V2`): a CORRECTION restated over v1's range for a lookup that "
    "knows it, v1 closed 2026-10-16 and retained (142 point-in-time lookups, 0 differ). The point is the p90 of "
    "the account's OWN delayed regular-hours IBKR quotes of 2026-09-30 (AMD 9.14 bps, n=17; CHRW 16.11, n=5), "
    "read by `adaptive_apex/execution/spread_estimate.py` `quote_rth_summary` (stamps shifted by the 15-minute "
    "delay, regular hours only, two-sided only; the pre-open 404 bps excluded by rule) from the committed "
    "fixture; band = p90 - min. p90 was chosen by the pre-registered Monte Carlo's FALLBACK: no statistic met "
    "both the permissive-share and the over-charge clause once E/Q 0.624 (IBKR Pro, Barber et al.) and a "
    "narrowing close are in the worlds - the breach is on the record. Live effect: AMD's T2 dial 0.608 -> 9.588 "
    "bps (S-BG-0238/0239, flat USD 0.35 minimum still dominates at USD 25; no state moved). R-F81-1, R-F81-2 "
    "self-resolved, PROVISIONAL, break-tested, sent to amos-assistant. **LEFTOVERS:** creation's LIQUID_TICK "
    "branch still charges the floor the registry corrected - `RULING CL-284`; the account has no US realtime "
    "entitlement, so the sampler counts no US quote and the closer cannot run - `RULING CL-286`; the sampler "
    "counts by grade, not session - `CL-287`; one day, mid-morning, n=17 and n=5, between-day variation "
    "unmeasured - `LIMIT - measured: p90 stays permissive 0.33 MAIN / 0.64 STRESS in the worst simulated worlds; "
    "closes with CL-286 and days of sampling`; the DRIFT watcher compares realtime medians only and is blind to "
    "US names - `LIMIT - by design, stated in the research note pre-mortem` | nothing blocks it | 2 | cost | M14 | "
    "`tests/test_f81_us_equity_spread_point.py` (15) | `scripts/mc_f81_us_equity_spread_point.py` GREEN (seeds "
    "20261016, 7, 11, fresh 20261016; 8 of 8 invariants, 4 of 4 plants RED) | addendum {N} |"
)

STATUS_281 = (
    "~~OPEN~~ FOLDED 2026-10-16 as `CR-US-EQUITY-SPREAD-POINT` (row L69, addendum {N}) - the one-tick figure is "
    "now a LIVE floor (`spread_floor_tick_usd`, priced at lookup) under a quote-measured point: AMD.US and "
    "CHRW.US v2, a CORRECTION on the account's own delayed regular-hours quotes of 2026-09-30 (p90 by the "
    "pre-registered MC's fallback, breach recorded); AMD 0.16 -> 9.14 bps, CHRW 0.65 -> 16.11; v1 retained "
    "point-in-time; CL-284, CL-286, CL-287 logged through the door"
)


def main(argv) -> int:
    if len(argv) != 2 or not argv[1].isdigit():
        print("usage: F81_apply_fold.py <addendum N>"); return 2
    n = argv[1]
    raw = REG.read_bytes()
    nl = "\r\n" if b"\r\n" in raw else "\n"
    lines = raw.decode("utf-8").split(nl)
    before = list(lines)

    # 1. CL-281's Status cell: the row's LAST cell must read exactly "OPEN"
    hits = [i for i, l in enumerate(lines) if l.startswith("| **CL-281** |")]
    if len(hits) != 1:
        print(f"REFUSE: CL-281 found {len(hits)} times"); return 1
    i = hits[0]
    if not lines[i].endswith("| OPEN |"):
        print("REFUSE: CL-281's last cell is not OPEN"); return 1
    lines[i] = lines[i][: -len("| OPEN |")] + "| " + STATUS_281.format(N=n) + " |"
    touched = {i}

    # 2. L69 after the newest L row (L67 today; L68 if prod-2f landed first)
    if any(l.startswith("| L69 |") for l in lines):
        print("REFUSE: L69 already present"); return 1
    lrows = [(int(m.group(1)), j) for j, l in enumerate(lines)
             for m in [re.match(r"^\| L(\d+) \|", l)] if m]
    if not lrows:
        print("REFUSE: no L rows"); return 1
    top, j = max(lrows)
    if top not in (67, 68):
        print(f"REFUSE: newest L row is L{top}, expected L67 or L68"); return 1
    lines.insert(j + 1, L69.format(N=n))

    # 3. PROOF: every pre-existing line byte-identical, in order
    after_minus_new = [l for k, l in enumerate(lines) if k != j + 1]
    if len(after_minus_new) != len(before):
        print("REFUSE: line count moved"); return 1
    for k, (a, b) in enumerate(zip(before, after_minus_new)):
        if a != b and k not in touched:
            print(f"REFUSE: line {k + 1} would change and is not mine"); return 1
    tmp = REG.with_suffix(".md.f81tmp")
    tmp.write_bytes(nl.join(lines).encode("utf-8"))
    os.replace(tmp, REG)
    print(f"APPLIED: CL-281 status cell; L69 inserted after L{top} (line {j + 2}); addendum {n}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

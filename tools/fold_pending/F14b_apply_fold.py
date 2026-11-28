"""F14 #2 FX ALIGNED CANDLE — the vault fold, row by row (session prod-49).

    py -3.14 tools/fold_pending/F14b_apply_fold.py --addendum N --in PATH > OUT

Reads a copy of vault `05-build/open-items.md` (the HEAD blob), inserts row
L77 `CR-FX-ALIGNED-CANDLE` directly after L76, and sets the Status cell of
CL-327 to FOLDED. It PROVES every other line byte-identical and refuses rather
than writes on any mismatch (the L09 protocol, as `F14_apply_fold.py`). The
generated Order column is left to `tools/register_order.py --write`.

It WRITES NOTHING: the proven text goes to stdout, byte for byte, and the
caller redirects it - so the script is not a second writer of any record.
"""
from __future__ import annotations

import argparse
import sys

ROW_ID = "L77"
AFTER = "L76"
CR = "CR-FX-ALIGNED-CANDLE"
ITEM = ("FX daily candles sit on different clocks per pair and year; the estate had "
        "no candle of its own at the ruled cutoff")
CL = "CL-327"


def status_cell(n: int) -> str:
    return (f"~~OPEN~~ FOLDED 2026-10-19 as `{CR}` (row {ROW_ID}, addendum {n}) - the "
            "estate's own FX daily candle, built from the vendor's 1-minute bars at the "
            "ruled 17:00 New York cutoff (`adaptive_apex/series/fx_day.py`, "
            "`adaptive_apex/series/fx_candle.py`), into its own store read by no loop; "
            "the vendor's clock read from its own minutes: 136 of 157 pairs reproduce "
            "none of 16:00 NY, 17:00 NY and 00:00 UTC within 1 bp (another feed), and "
            "by timing the 2026 majors close at 17:00 New York while the crosses, the "
            "three traded ones included, close at 00:00 UTC on the date itself - a "
            "whole date label, not eight hours (`research/R-F14-fx-aligned-candle.md` §5)")


def new_row(n: int) -> str:
    status = (
        f"BUILT 2026-10-19 (addendum {n}). The cutoff `adaptive_apex/series/fx_day.py` "
        "(17:00 America/New_York via zoneinfo, weekdays, the weekend gap belongs to no "
        "day); the fetch `adaptive_apex/data_vendors/market_data.py` `eodhd_minutes` "
        "(one request, at most 120 days); the call budget "
        "`adaptive_apex/data_vendors/fx_minute_budget.py` (whole-day windows, "
        "incremental, capped, its own fetch memory); the builder and own store "
        "`adaptive_apex/series/fx_candle.py` (pre-registered hole rules, a second feed "
        "refused); the comparison `adaptive_apex/series/fx_vendor_compare.py` "
        "(pre-registered at 71d2777, and a labelled diagnostic); the drift alert "
        "`adaptive_apex/series/fx_drift.py`; the runner `scripts/build_fx_candles.py`. "
        "Research `research/R-F14-fx-aligned-candle.md`. LEFTOVERS: - R-F14-1 answered "
        "from the minutes, option (a) holds for vendor bars — `RULING CL-72` - which "
        "series a loop, gate or panel reads (the own candle or the vendor's) — "
        "`LIMIT — a ruling, addendum 797's terms; nothing reads the store` - the hourly "
        "figure 16:00 NY for 98 against the minutes' 17:00 NY, unresolved — `LIMIT — "
        "R4 clause (a) contradiction, research note section 5.2` - the store is built "
        "for the traded crosses and their legs only — `LIMIT — the build is incremental, "
        "the rest runs on the next build` - the drift alert reads UNMEASURED wherever "
        "the comparison found no MATCH — `LIMIT — research note section 6`")
    cells = [ROW_ID, "DONE", CR, ITEM, "engineering", status, "nothing blocks it",
             "2", "data", "M14",
             "`tests/test_fx_day.py`, `tests/test_fx_candle.py`, "
             "`tests/test_fx_vendor_compare.py`, `tests/test_fx_drift.py`, "
             "`tests/test_fx_minute_budget.py`",
             "`scripts/mc_f14_fx_candle.py` GREEN (seeds 20261019, 7 and the run day; 6 "
             "of 6 plants RED); the reading's record is the F14 compare file of "
             "2026-10-19",
             f"addendum {n}"]
    return "| " + " | ".join(cells) + " |"


def apply(text: str, n: int) -> str:
    assert len(ITEM) <= 120, len(ITEM)
    nl = "\r\n" if "\r\n" in text else "\n"
    lines = text.split(nl)
    before = list(lines)
    if any(l.startswith(f"| {ROW_ID} |") for l in lines):
        raise SystemExit(f"REFUSED: {ROW_ID} already present")
    anchor = [i for i, l in enumerate(lines) if l.startswith(f"| {AFTER} |")]
    if len(anchor) != 1:
        raise SystemExit(f"REFUSED: {AFTER} found {len(anchor)} times")
    at = anchor[0] + 1
    lines.insert(at, new_row(n))
    idx = [i for i, l in enumerate(lines) if l.startswith(f"| **{CL}** |")]
    if len(idx) != 1:
        raise SystemExit(f"REFUSED: {CL} found {len(idx)} times")
    i = idx[0]
    parts = lines[i].split("|")
    if parts[-2].strip() != "OPEN":
        raise SystemExit(f"REFUSED: {CL} Status is {parts[-2].strip()[:40]!r}, not OPEN")
    parts[-2] = " " + status_cell(n) + " "
    lines[i] = "|".join(parts)
    without = lines[:at] + lines[at + 1:]
    if len(without) != len(before):
        raise SystemExit("REFUSED: line count moved beyond the one inserted row")
    diff = {k for k, (x, y) in enumerate(zip(before, without)) if x != y}
    target = {k for k, l in enumerate(before) if l.startswith(f"| **{CL}** |")}
    if diff != target:
        raise SystemExit(f"REFUSED: changed lines {sorted(diff - target)[:5]} are not the target")
    return nl.join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--addendum", type=int, required=True)
    ap.add_argument("--in", dest="inp", required=True)
    a = ap.parse_args(argv)
    with open(a.inp, encoding="utf-8", newline="") as fh:
        text = fh.read()
    out = apply(text, a.addendum)
    sys.stdout.buffer.write(out.encode("utf-8"))
    print(f"ok: {ROW_ID} inserted, {CL} FOLDED", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())

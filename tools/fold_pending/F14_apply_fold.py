"""F14 VENDOR-FETCH-AND-TIME — the vault fold, row by row (session prod-49).

    py -3.14 tools/fold_pending/F14_apply_fold.py --addendum N --in PATH --out PATH

Reads a copy of vault `05-build/open-items.md` (the HEAD blob, or the working
copy), inserts row L75 `CR-VENDOR-FETCH-AND-TIME` after the last L row, and
sets the Status cell of CL-10, CL-16, CL-66, CL-72 and CL-214 to FOLDED. It
PROVES every other line byte-identical and refuses rather than writes on any
mismatch (the L09 protocol). It never touches the generated Order column
beyond the new row's own cell, which `tools/register_order.py --write`
regenerates afterwards.
"""
from __future__ import annotations

import argparse
import re
import sys

ROW_ID = "L75"
CR = "CR-VENDOR-FETCH-AND-TIME"
ITEM = ("Fetch path had no memory, a 404 read as malformed, intraday floor at 24h, "
        "frozen feeds read fresh, aux feeds unproduced")


def status_cells(n: int) -> dict:
    tag = f"~~OPEN~~ FOLDED 2026-10-19 as `{CR}` (row {ROW_ID}, addendum {n}) - "
    return {
        "CL-10": tag + (
            "every aux series has a producer, `adaptive_apex/data_vendors/aux_feeds.py` "
            "(hash rate and chain TVL; TRIN from an incremental survivorship-free "
            "constituent fetch; ETF volume and leader closes; the own-volume OHLCV "
            "companions), run at the creation loop's sweep start when a feed is a day "
            "old (four for trading-day feeds), writing under the aux data folder with a "
            "vintage row per refresh; the artifacts originals stay frozen and "
            "`scripts/run_specifications.py` `load_aux` reads the live copy, reloading "
            "when it changes. Run for real 2026-10-19 in a scratch root: on-chain "
            "current to 2026-10-19, breadth to 2026-10-16"),
        "CL-16": tag + (
            "restated at station 1: intraday cells HAVE reached the gates (judged "
            "rows exist at every interval, the majors tried at intraday); the live "
            "defect was X18's floor carried at 24 trading hours a day, which refused "
            "every session-venue series. The floor is now 504 x the series' own median "
            "bars per trading date, capped at the 24-hour figure "
            "(`scripts/loop_background.py` `session_floor_bars`, R-F14-2 ratified, addendum 798): "
            "on the live cache no series under 504 trading days is admitted, no "
            "crypto series moves, none is lost"),
        "CL-66": tag + (
            "`adaptive_apex/data_vendors/fetch_memory.py`: classify by the taxonomy, "
            "park a refusal 28 days, pause a throttled or spent vendor, full-jitter "
            "backoff on a fault, a per-vendor breaker fed by faults only, a retry "
            "budget; `prepare_instrument` asks it before every vendor call and serves a "
            "deferred key from cache. `http_client` and the intraday path now keep the "
            "status: an EODHD 404 ('Ticker Not Found.') had been raised as a malformed "
            "response and filed as a fault"),
        "CL-72": tag + (
            "the convention is `adaptive_apex/contracts/origin_time.py` (ts the "
            "origin, observed_at our clock, ts_basis VENUE_TIME or UNCHANGED_SINCE) on "
            "all four venue adapters, and `adaptive_apex/runtime/data_integrity.py` "
            "judges a polled feed on its origin's age; the HKEX, ASX, TSX and FX "
            "calendars are registered as ruled in addendum 768 (FX bar close at the "
            "latest measured candidate, provisional R-F14-1); every registered cached "
            "series kept or regained its final bar"),
        "CL-214": tag + (
            "the AUX_FEED open item has its producer (`adaptive_apex/data_vendors/"
            "aux_feeds.py`, see CL-10's fold); `adaptive_apex/research/family_scope.py` "
            "FEEDS now names the live file and that producer, so a park clears when "
            "the feed is current instead of waiting on a file nothing writes"),
    }


def new_row(n: int) -> str:
    status = (
        f"BUILT 2026-10-19 (addendum {n}). `adaptive_apex/data_vendors/fetch_memory.py` "
        "(CL-66); `adaptive_apex/data_vendors/http_client.py` and `exceptions.py` keep a "
        "404/402/4xx status; `adaptive_apex/contracts/origin_time.py` and the four adapters, "
        "`adaptive_apex/runtime/data_integrity.py` polled-origin rule (CL-72); "
        "`adaptive_apex/runtime/session_calendar.py` HKEX/ASX/TSX/FX and "
        "`adaptive_apex/data_vendors/bar_completeness.py` (ruled, addendum 768); "
        "`scripts/loop_background.py` `session_floor_bars` (CL-16); "
        "`adaptive_apex/data_vendors/aux_feeds.py` with `family_scope.FEEDS` and "
        "`run_specifications.load_aux` (CL-10, CL-214). Research "
        "`research/R-F14-vendor-fetch-and-time.md`. LEFTOVERS: - R-F14-1 the FX daily "
        "bar close at 00:00 UTC next day — `PROVISIONAL R-F14-1` - R-F14-2 the "
        "session-aware floor — `RULED R-F14-2, ratified addendum 798` - unregistered venues (.KO .SW .TSE "
        ".SG and others) stay UNDETERMINED by addendum 768's own fallback — `LIMIT — a "
        "recommendation to Hussain, not a fault` - HKEX holidays and Easter dates are "
        "declared gaps in the session state — `LIMIT — state only, not a bar's close` - "
        "the Kraken origin is UNCHANGED_SINCE, the venue-time WebSocket origin is not "
        "built — `LIMIT — research note section 7` - the loops run the new code only "
        "after a release — `LIMIT — CL-244 release model`")
    cells = [ROW_ID, "DONE", CR, ITEM, "engineering", status, "nothing blocks it",
             "2", "data", "M14",
             "`tests/test_fetch_memory.py`, `tests/test_f14_origin_time_and_calendars.py`, "
             "`tests/test_aux_feeds.py`, `tests/test_bar_completeness.py`",
             "`scripts/mc_f14_fetch_and_time.py` GREEN (seeds 20261019, 14 and the run "
             "day; 7 of 7 plants RED; record under the gate's own name in artifacts)",
             f"addendum {n}"]
    return "| " + " | ".join(cells) + " |"


def apply(text: str, n: int) -> str:
    assert len(ITEM) <= 120, len(ITEM)
    nl = "\r\n" if "\r\n" in text else "\n"
    lines = text.split(nl)
    before = list(lines)
    if any(l.startswith(f"| {ROW_ID} |") for l in lines):
        raise SystemExit(f"REFUSED: {ROW_ID} already present")
    # Directly after L74 (prod-7a takes L76; order holds whichever lands first)
    anchor = [i for i, l in enumerate(lines) if l.startswith("| L74 |")]
    if len(anchor) != 1:
        raise SystemExit(f"REFUSED: L74 found {len(anchor)} times")
    last_l = anchor[0]
    lines.insert(last_l + 1, new_row(n))
    changed = {last_l + 1}
    cells = status_cells(n)
    for cl, new_status in cells.items():
        idx = [i for i, l in enumerate(lines)
               if l.startswith(f"| **{cl}** |") or l.startswith(f"| **{cl}**  |")]
        if len(idx) != 1:
            raise SystemExit(f"REFUSED: {cl} found {len(idx)} times")
        i = idx[0]
        parts = lines[i].split("|")
        # the Status cell is the second-last content cell
        if parts[-2].strip() != "OPEN":
            raise SystemExit(f"REFUSED: {cl} Status is {parts[-2].strip()[:40]!r}, not OPEN")
        parts[-2] = " " + new_status + " "
        lines[i] = "|".join(parts)
        changed.add(i)
    # PROOF: without the inserted row the file has the original length, and
    # the ONLY lines that differ are the five CL rows' own lines.
    without = lines[:last_l + 1] + lines[last_l + 2:]
    if len(without) != len(before):
        raise SystemExit("REFUSED: line count moved beyond the one inserted row")
    diff = {k for k, (x, y) in enumerate(zip(before, without)) if x != y}
    targets = {k for k, l in enumerate(before)
               if any(l.startswith(f"| **{c}**") for c in cells)}
    if diff != targets:
        raise SystemExit(f"REFUSED: changed lines {sorted(diff - targets)[:5]} are not targets")
    return nl.join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--addendum", type=int, required=True)
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    with open(a.inp, encoding="utf-8", newline="") as fh:
        text = fh.read()
    out = apply(text, a.addendum)
    with open(a.out, "w", encoding="utf-8", newline="") as fh:
        fh.write(out)
    print(f"ok: {ROW_ID} inserted, five CL rows FOLDED -> {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

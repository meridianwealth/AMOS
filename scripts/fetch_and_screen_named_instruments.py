"""Fetch every instrument the library NAMES that the estate does not hold —
then screen it.

**THE STANDING INSTRUCTION** (Hussain, restated 2026-08-25): where a strategy
names an instrument we do not have, fetch it via the API and add it to the
Sharia-screened stack. Sixteen tickers had been treated as permanent blocks
when `EODHD_API_KEY` was sitting in `.env` the whole time.

**THE ORDER MATTERS AND IS NOT NEGOTIABLE.** Fetch, then screen, then decide.
Not fetch-and-test. A price series that arrives before its eligibility record
invites a backtest that the screen later invalidates, and a withdrawn result
is worse than an absent one — S023 spent three weeks being described as
validated.

WHAT THIS CAN AND CANNOT ESTABLISH
===================================
It can produce **SCREENED**. `eligibility_registry` records that as
`Status.CONDITIONAL` at `Evidence.S4` with `ruling_authority=None`, exactly as
the existing ISUS and SPUS records do — a named methodology applied and
recorded, which the 2026-07-30 amendment says engineering can make true.

It cannot produce **COMPLIANT**. That needs an appointed Sharia authority, the
field stays empty, and `g1_cert` gates the claim. AMOS is Sharia-SCREENED.

**THE SCREEN APPLIED HERE IS STRUCTURAL, NOT A RATIO SCREEN.** A full AAOIFI
financial-ratio screen needs each fund's holdings and their debt and interest
income — the EODHD Fundamentals tier the estate has not bought. What can be
decided without it is what the instrument STRUCTURALLY IS:

  * a bond fund's return IS interest — riba by construction, and no ratio
    changes that;
  * a physical-commodity trust holds a metal, which raises no interest
    question at all;
  * a broad equity fund needs the ratio screen and cannot be decided here.

So each ticker lands in one of three buckets, and the third is honest rather
than optimistic: **UNDECIDABLE is not a pass.**

DETERMINISM: no clock in the decision path — `as_of` is threaded in.
"""
from __future__ import annotations

import csv
import os
import pathlib
import sys
from datetime import date

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

OUT = REPO / "artifacts" / "named_instruments_prices_raw.csv"

#: ticker -> (what it is, structural verdict, why)
#:
#: **THE VERDICT IS ABOUT STRUCTURE AND NOTHING ELSE.** Where a ratio screen is
#: needed, the verdict is UNDECIDABLE and the strategy stays blocked. Guessing
#: here would be asserting a Sharia outcome, which is not engineering's to
#: make (CLAUDE.md standing rule).
UNIVERSE = {
    # ── physical commodity trusts: no interest, no leverage, no issuer debt ──
    "CPER": ("copper futures ETF", "SCREEN_LIKELY",
             "tracks a copper futures index. No interest income and no debt "
             "instrument; the exposure is a physical commodity. Futures ROLL "
             "raises a separate gharar question this screen does not decide."),
    "PPLT": ("physical platinum trust", "SCREEN_LIKELY",
             "holds allocated physical platinum. No interest, no debt."),
    "PALL": ("physical palladium trust", "SCREEN_LIKELY",
             "holds allocated physical palladium. No interest, no debt."),
    # ── equity funds: need the ratio screen ────────────────────────────────
    "GDX": ("gold-miner equities", "UNDECIDABLE",
            "an equity fund. Miners commonly carry conventional debt and the "
            "AAOIFI debt/market-cap and interest-income ratios decide it. "
            "Needs holdings data the estate does not hold."),
    "URA": ("uranium/nuclear equities", "UNDECIDABLE",
            "equity fund; ratio screen required. Nuclear utilities also raise "
            "a sector question that is a RULING, not a calculation."),
    "LIT": ("lithium/battery equities", "UNDECIDABLE",
            "equity fund; ratio screen required."),
    "IGF": ("global infrastructure equities", "UNDECIDABLE",
            "equity fund; ratio screen required. Utilities are debt-heavy as "
            "a sector, so the ratio is likely to bind."),
    "VTV": ("US large-cap value", "UNDECIDABLE",
            "broad equity fund. Value indices are structurally overweight "
            "FINANCIALS — conventional banks and insurers — which the "
            "industry-exclusion screen removes outright."),
    "EEM": ("emerging-market equities", "UNDECIDABLE",
            "broad equity fund; ratio and industry screens both required."),
    "VBR": ("US small-cap value", "UNDECIDABLE",
            "as VTV; also structurally financials-heavy."),
    "WGMI": ("bitcoin-miner equities", "UNDECIDABLE",
             "equity fund; ratio screen required. The underlying activity is "
             "also §8's crypto pathway, which `crypto_screening` governs."),
    # ── interest-bearing by construction: the return IS riba ────────────────
    "TIP": ("inflation-linked Treasuries", "SCREEN_FAILS",
            "**THE RETURN IS INTEREST.** A Treasury Inflation-Protected "
            "Security pays a coupon on an inflation-adjusted principal. No "
            "ratio screen applies because there is no equity to screen — the "
            "instrument IS a debt contract."),
    "MUB": ("municipal bonds", "SCREEN_FAILS",
            "**THE RETURN IS INTEREST**, and the strategy's stated edge is "
            "the TAX treatment of that interest. Riba by construction."),
    "FLOT": ("floating-rate notes", "SCREEN_FAILS",
             "**THE RETURN IS INTEREST**, and floating at that — the coupon "
             "resets to a benchmark rate. The instrument is the interest."),
    # ── currency ETFs ───────────────────────────────────────────────────────
    "FXY": ("Japanese yen trust", "UNDECIDABLE",
            "holds yen deposits, which typically EARN INTEREST at the "
            "deposit rate; the trust's own prospectus decides whether that "
            "interest accrues to holders. A currency holding itself is "
            "permissible; an interest-bearing deposit is not."),
    "FXF": ("Swiss franc trust", "UNDECIDABLE",
            "as FXY — the deposit-interest treatment decides it."),
}

START, END = date(2006, 1, 1), date(2026, 8, 25)


def main() -> int:
    key = os.environ.get("EODHD_API_KEY")
    if not key:
        # Load from .env WITHOUT printing it. The standing rule is that a
        # credential is never logged, and its length is the most that is ever
        # reported.
        envf = REPO / ".env"
        if envf.is_file():
            for line in envf.read_text(encoding="utf-8",
                                       errors="replace").splitlines():
                k, _, v = line.partition("=")
                if k.strip() == "EODHD_API_KEY":
                    key = v.strip().strip('"').strip("'")
    if not key:
        print("EODHD_API_KEY absent. Nothing fetched.")
        return 1
    print(f"credential loaded (length {len(key)})")

    # F355 / CL-1481: built on the logged record and scoped per symbol, never the bypass the adapter's
    # contract reserves for the sample-pull script.
    from adaptive_apex.data_vendors.verification_gate import script_adapter

    adapter = script_adapter(key)
    rows, got, failed = [], {}, {}
    for sym in sorted(UNIVERSE):
        try:
            bars = adapter.fetch_ohlcv(sym, START, END, expect_delisting=True)
        except Exception as exc:  # noqa: BLE001
            failed[sym] = f"{type(exc).__name__}: {str(exc)[:90]}"
            continue
        if not bars:
            failed[sym] = "vendor returned no bars"
            continue
        got[sym] = len(bars)
        for b in bars:
            rows.append((sym, b.date.isoformat(), b.adjusted_close))

    if rows:
        # **WIDE, NOT LONG.** `run_specifications.load_prices` reads a matrix:
        # an unnamed date column first, then one column per ticker. A long
        # (symbol, date, close) file parses without error and assigns the DATE
        # string as a price, which is how the first write of this file failed.
        OUT.parent.mkdir(parents=True, exist_ok=True)
        tickers = sorted({r[0] for r in rows})
        table: dict = {}
        for sym, d, px in rows:
            table.setdefault(d, {})[sym] = px
        with OUT.open("w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow([""] + tickers)
            for d in sorted(table):
                w.writerow([d] + [table[d].get(t, "") for t in tickers])
        # F355 / CL-1481: the verification state of what was fetched, beside it
        from adaptive_apex.runtime import durable_replace as _dr
        _dr.write_text(OUT.with_suffix(".verification.json"),
                       json.dumps(adapter.verification(), indent=2), encoding="utf-8")

    print()
    print(f"{'ticker':<8}{'bars':>7}  {'verdict':<16}what it is")
    for sym in sorted(UNIVERSE):
        what, verdict, _ = UNIVERSE[sym]
        n = got.get(sym)
        print(f"{sym:<8}{(n if n else '--'):>7}  {verdict:<16}{what}")
    if failed:
        print()
        print("FETCH FAILURES")
        for k, v in sorted(failed.items()):
            print(f"  {k:<8}{v}")

    print()
    print(f"  fetched {len(got)}/{len(UNIVERSE)} tickers, {len(rows)} rows "
          f"-> {OUT.relative_to(REPO)}")
    print()
    print("  SCREEN_FAILS   the return IS interest; no ratio screen applies")
    print("  SCREEN_LIKELY  structurally clean; still needs a recorded "
          "eligibility entry")
    print("  UNDECIDABLE    needs an AAOIFI ratio screen on holdings the "
          "estate does not hold")
    print()
    print("  **UNDECIDABLE IS NOT A PASS.** No strategy runs on one of these "
          "until\n  its eligibility record exists. Nothing here asserts "
          "Sharia-COMPLIANT;\n  the ruling authority field stays empty and "
          "g1_cert gates that claim.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

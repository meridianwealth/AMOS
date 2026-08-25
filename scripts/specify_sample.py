"""Apply Section E to a stratified sample. **Specification only — no data.**

**THIS SCRIPT NEVER READS A PRICE.** Section E must be completed before the
strategy's data is examined, and the cheapest way to guarantee that is a
script that cannot do otherwise. It emits specifications; a separate runner
executes them, and the specifications are committed first.

WHY A STRATIFIED SAMPLE AND NOT THE WHOLE LIBRARY
==================================================
Nine strategies have been tested and nine died. Specifying all 244 before
knowing whether ANY family survives answers a coverage question when the open
one is a power question.

Three per family, spread across the conviction range:

  * **three** distinguishes "this family is dead" from "that one strategy was
    badly chosen";
  * **spread across conviction**, not top-down, because every scoreable
    outcome so far is a KILL — the outcome column is constant, the rank
    correlation is undefined rather than zero, and only a spread sample can
    ever give it variance.

THE PRECEDENCE ORDER, RECORDED PER FIELD
=========================================
1. the strategy's OWN spec        2. cited literature
3. the E15a family convention     4. SPEC SILENT

**A lower level never overrides a higher one.** On 2026-08-25 an automated
pass applied family defaults OVER values the specs already carried: 74
strategies, 19 distinct results, all 72 runs retracted. Every field below
records which level supplied it, so that failure is visible in the output
rather than discoverable in the results.

**`SPEC SILENT` IS A SUCCESSFUL OUTCOME**, per Section E. A sample that
specifies 14 honestly and returns 10 silent is worth more than one that
specifies 24 by inference.

DETERMINISM
===========
No clock, no randomness. Selection is by fixed rank within family.

Usage:
    python scripts/specify_sample.py --specified-on 2026-08-25
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from adaptive_apex.research import strategy_library as sl  # noqa: E402
from adaptive_apex.research.conviction_calibration import Outcome  # noqa: E402
from scripts.build_conviction_register import load as load_register  # noqa: E402
from scripts.classify_testability import classify  # noqa: E402

OUT = REPO_ROOT / "data" / "specifications"

#: E15a, transcribed. **The two families with NO convention are present as
#: None**, so a caller reads a refusal rather than a missing key.
E15A = {
    "breakout": {
        "entry": "close >= highest close of the prior N bars",
        "exit": "close <= lowest close of the prior M bars",
        "candidate": {"N": 20, "M": 10},
        "sweep": {"N": [20, 40, 55, 100], "M": [10, 20, 40]},
        "cite": "Turtle rules (Dennis & Eckhardt, 1983), System 1 = 20/10",
    },
    "ma_cross": {
        "entry": "close > SMA(N)", "exit": "close <= SMA(N)",
        "candidate": {"N": 200}, "sweep": {"N": [50, 100, 150, 200, 250]},
        "cite": ("Faber (2007) uses a 10-MONTH SMA on monthly data; the "
                 "200-day daily figure is the conventional analogue and is "
                 "NOT Faber's parameter (chosen a priori)"),
    },
    "ts_momentum": {
        "entry": "trailing N-bar return > 0",
        "exit": "trailing N-bar return <= 0",
        "candidate": {"N": 252}, "sweep": {"N": [63, 126, 189, 252]},
        "cite": "Moskowitz, Ooi & Pedersen (2012), 12-month lookback",
    },
    "xs_momentum": {
        "entry": "rank on trailing return SKIPPING the most recent month; "
                 "hold the top K",
        "exit": "monthly rebalance; out of the top K -> out",
        "candidate": {"lookback": "12-1", "K": "top third"},
        "sweep": {"lookback": ["6-1", "12-1"], "K": [1, 2, "top third"]},
        "cite": ("Jegadeesh & Titman (1993). The one-month SKIP is part of "
                 "the convention: omitting it tests a different effect"),
    },
    "stretch_reversion": {
        "entry": "close < SMA(N) - k*sigma over the same N",
        "exit": "close >= SMA(N)",
        "candidate": {"N": 20, "k": 2.0},
        "sweep": {"N": [20, 50, 100], "k": [1.5, 2.0, 2.5]},
        "cite": "Bollinger Bands, standard 20-period / 2-sigma",
    },
    "rsi_reversion": {
        "entry": "RSI(n) < lower", "exit": "RSI(n) > upper",
        "candidate": {"n": 14, "lower": 30, "upper": 70},
        "sweep": {"n": [7, 14, 21], "bands": [[20, 80], [30, 70], [35, 65]]},
        "cite": "Wilder (1978), RSI 14-period default with 30/70 lines",
    },
    "vol_target": {
        "entry": "weights proportional to 1/sigma over trailing N, normalised",
        "exit": "monthly rebalance",
        "candidate": {"N": 60}, "sweep": {"N": [20, 60, 120, 250]},
        "cite": "CHOSEN A PRIORI — no canonical published parameterisation",
    },
    "seasonality": {
        "entry": "the last trading day of a month",
        "exit": "after d trading days of the new month",
        "candidate": {"d": 3}, "sweep": {"d": [1, 3, 5]},
        "cite": "Ariel (1987); Lakonishok & Smidt (1988)",
    },
    "ratio": None,
    "threshold_macro": None,
}

#: Values a spec may state in its own words, and the field each fills.
#: **Precedence level 1 — these beat every convention.**
SPEC_VALUE = [
    (r"(\d+)\s*-?\s*(?:day|d)\s*(?:high|low)", "entry_period"),
    (r"(?:ma|ema|sma|dma)\s*\(?\s*(\d+)", "entry_period"),
    (r"(\d+)\s*-?\s*(?:day|d)\s*(?:ma|ema|sma|dma|moving average)", "entry_period"),
    (r"rsi\s*\(?\s*(\d+)", "rsi_period"),
    (r"macd\s*\(?\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)", "macd"),
    (r"(\d+(?:\.\d+)?)\s*%", "pct_threshold"),
]

#: **E_INSTRUMENT IS THE STRATEGY'S FIELD, NOT A GOVERNANCE RULING.** A1 of
#: the checklist already requires it — *"Exact instrument(s), or an explicit,
#: unambiguous selection rule. (Required field — nothing downstream can be
#: assessed without this.)"* — so a missing instrument is a SPECIFICATION gap
#: of exactly the same kind as a missing exit, and filling it is a
#: specification act carrying an R1 basis. It is not escalated.
#:
#: R1 — BASIS: chosen a priori. For each asset class the most liquid,
#: longest-history US-listed ETF that is a plain long holding of the class.
#: Liquidity because a thin proxy measures the proxy's spread rather than the
#: strategy; longest history because the test window is the binding
#: constraint; plain-long because AMOS is long-only spot with
#: PROHIBITED_INSTRUMENT_TYPES excluding leveraged and derivative wrappers.
#:
#: **AN ETF IS NOT THE ASSET.** "Indian equities via INDA" is a claim about
#: INDA — its tracking, its fees, its currency exposure. Every run states the
#: proxy rather than the class.
#:
#: **NOT A SHARIA CLEARANCE.** Checklist item 0b is a separate gate and none
#: of these has been screened; naming a tradeable instrument is not asserting
#: it is permissible.
#: **TIER 1 — a SPECIFIC asset the prose names.** Beats the class default,
#: because "rotate into CHF" is a claim about CHF and not about FX generally.
SPECIFIC_INSTRUMENT = {
    r"\bindia\b|nifty": "INDA",     r"healthcare|health care|pharma": "XLV",
    r"\boil\b|crude|\bwti\b|brent": "USO",
    r"\bgold\b": "GLD",             r"silver": "SLV",
    r"platinum|palladium": "PPLT",  r"copper": "CPER",
    r"lithium|battery metal": "LIT", r"rare.?earth": "REMX",
    r"uranium": "URA",              r"\bcoal\b": "KOL",
    r"\bchina\b|hang seng|\bcsi\b": "FXI",
    r"\bjapan\b|nikkei|topix": "EWJ",
    r"emerging market(?!.*\bfx\b)": "EEM",
    r"\beurope\b|euro stoxx|\bdax\b|\bftse\b": "VGK",
    r"real estate|\breit\b": "VNQ", r"infrastructur": "IGF",
    r"utilit": "XLU",               r"financial|\bbank\b": "XLF",
    r"technolog|semiconduct|nasdaq": "QQQ",
    r"consumer staple": "XLP",      r"small.?cap|russell 2000": "IWM",
    r"\bvix\b|volatility": "VXX",
    r"swiss|\bchf\b": "FXF",         r"\byen\b|\bjpy\b": "FXY",
    r"\beuro\b|\beur\b(?!o)": "FXE", r"sterling|\bgbp\b": "FXB",
    r"\bem\b.?fx|emerging.*currenc": "CEW",
    r"inflation|\btips\b|breakeven": "TIP",
    r"\bdividend\b": "VYM",         r"low.?vol": "USMV",
    r"\bvalue\b": "VTV",            r"\bgrowth\b": "VUG",
    r"energy sector": "XLE",        r"\bipo\b": "IPO",
    r"biotech": "XBI",              r"\bagricultur|\bwheat\b|\bcorn\b": "DBA",
    r"natural gas": "UNG",          r"\bs&p 500\b|\bspy\b|us large.?cap": "SPY",
}

#: **TIER 2 — the STRUCTURED `asset_class` column.** Present on all 244 and
#: previously unused: the first draft regex-matched prose and reported 179
#: strategies as having "no asset class", while a column naming it sat beside
#: them. Multi 61, Eq 47, Crypto 22, Comm 18 covers most of the library.
#:
#: R1 — BASIS: chosen a priori. The most liquid, longest-history plain-long
#: US-listed proxy for the class, and for `Multi` the GTAA5 basket already
#: ruled for S096 on 2026-07-31.
#: Classes that are real and have NO plain-long listed proxy. Refused, not
#: redirected: a substitute would test something else under this name.
NO_PROXY = r"music|royalt|private equity|\bbdc\b|litigation|farmland|timber"

CLASS_DEFAULT = [
    (r"^multi", ["SPY", "EFA", "IEF", "GSG", "VNQ"]),
    (r"crypto", ["BTC-USD"]),
    (r"^comm|commodit", ["DBC"]),
    (r"^rates|bond|treasur", ["TLT"]),
    (r"^fx\b|currenc", ["UUP"]),
    (r"^vol\b", ["VXX"]),
    (r"^eq|equit|etf|index", ["SPY"]),
]

PER_FAMILY = 3


def rule_text(strategy) -> str:
    """The rule clause only. The `Edge source`/`History` tail carries
    incidental mentions and matching it sent 36 trend rules to Bitcoin."""
    return re.split(r"\|\s*(?:Edge source|History)\s*:",
                    str(strategy.spec or ""))[0]


def stated_values(strategy) -> dict:
    """What the spec says in its own words. Precedence level 1."""
    text = rule_text(strategy)
    found = {}
    for pattern, field in SPEC_VALUE:
        m = re.search(pattern, text, re.I)
        if m and field not in found:
            found[field] = m.group(0).strip()
    return found


def family_is_ratio(strategy) -> bool:
    """A ratio spec compares two assets rather than naming one to hold."""
    return bool(re.search(r"ratio|/\s*gold|gold\s*/|relative price|"
                          r"\bspread between\b", rule_text(strategy), re.I))


def instrument_for(strategy) -> dict:
    """A1's required field. **Specified, never escalated.**

    Precedence: a RULED cell, then a SPECIFIC asset the prose names, then the
    structured `asset_class` column, then SPEC SILENT.

    **SPEC SILENT is reserved for choices that pick between materially
    DIFFERENT strategies** — a ratio with neither leg tradeable, a class with
    no plain-long proxy. It is not for choices that are merely unstated: a
    defensible default with its basis recorded is what Section E's
    `chosen a priori` exists for, and refusing there makes nothing testable.
    """
    ruled = str(strategy.instruments or "")
    if ruled.strip().upper().startswith(("RESOLVED", "REVISED")):
        return {"value": ruled[:200], "precedence": "SPEC",
                "basis": "the strategy's own RULED instrument cell"}

    text = rule_text(strategy)
    if family_is_ratio(strategy):
        return {"value": None, "precedence": "SPEC_SILENT",
                "basis": ("a ratio names a RELATIONSHIP between two assets "
                          "and what to rotate into; neither leg is given as a "
                          "tradeable and no destination is named. Choosing "
                          "would pick between materially different "
                          "strategies")}
    if re.search(NO_PROXY, text, re.I):
        return {"value": None, "precedence": "SPEC_SILENT",
                "basis": ("names an asset class with no plain-long listed "
                          "proxy; a substitute would test something else")}

    for pattern, ticker in SPECIFIC_INSTRUMENT.items():
        if re.search(pattern, text, re.I):
            return {"value": [ticker], "precedence": "A_PRIORI_SPECIFIC",
                    "basis": (f"the spec names a specific asset (matched "
                              f"{pattern!r}); {ticker} is the most liquid "
                              "plain-long US-listed proxy. AN ETF IS NOT THE "
                              "ASSET. Not a Sharia clearance (0b separate)")}

    ac = str(strategy.asset_class or "")
    for pattern, tickers in CLASS_DEFAULT:
        if re.search(pattern, ac, re.I):
            return {"value": tickers, "precedence": "A_PRIORI_CLASS",
                    "basis": (f"the spec names no specific asset; the "
                              f"structured asset_class column says {ac!r}, "
                              f"so {'/'.join(tickers)} is the class default. "
                              "A weaker claim than a named asset and stated "
                              "as such")}

    return {"value": None, "precedence": "SPEC_SILENT",
            "basis": (f"asset_class is {ac!r}, which matches no class "
                      "default, and the prose names no specific asset")}


def specify(strategy, family) -> dict:
    """Section E for one strategy. **Reads no data.**"""
    conv = E15A.get(family)
    blocked = classify(strategy)
    stated = stated_values(strategy)
    spec_txt = rule_text(strategy)

    def field(value, level, note=""):
        return {"value": value, "precedence": level, "basis": note}

    if conv is None:
        silent = field(None, "SPEC_SILENT",
                       f"family {family!r} has NO E15a convention — the field "
                       "has no published standard and inventing one would be "
                       "a specification act wearing a citation's clothes")
        e9 = e10 = e15 = silent
    else:
        if stated.get("entry_period"):
            e9 = field(f"{conv['entry']} with the period the spec states: "
                       f"{stated['entry_period']}", "SPEC",
                       "the strategy's own words; the convention supplies the "
                       "FORM, the spec supplies the VALUE")
        elif stated.get("rsi_period") and family == "rsi_reversion":
            e9 = field(f"{conv['entry']} with {stated['rsi_period']}", "SPEC",
                       "the strategy's own words")
        else:
            e9 = field(conv["entry"], "CONVENTION", conv["cite"])
        e10 = field(conv["exit"], "CONVENTION", conv["cite"])
        e15 = field({"candidate": conv["candidate"], "sweep": conv["sweep"]},
                    "SPEC" if stated else "CONVENTION",
                    conv["cite"] + (
                        f" — but the spec states {stated}, which OVERRIDES the "
                        "candidate's corresponding value" if stated else ""))

    return {
        "strategy_id": strategy.strategy_id,
        "conviction": strategy.conviction,
        "family": family,
        "data_verdict": blocked["verdict"],
        "data_blocker": blocked["why"],
        "spec_text": spec_txt.strip(),
        "stated_in_spec": stated,
        "E9_entry": e9,
        "E10_exit": e10,
        "E11_horizon": field(
            "none — the exit is conditional", "CONVENTION",
            "no E15a family carries a time stop; where a spec names one it "
            "is level 1 and none in this sample does"),
        "E12_warmup": field(
            "the longest period in E9/E10, plus 252 bars",
            "A_PRIORI",
            "252 bars beyond the indicator's own lookback, so every "
            "configuration in the sweep is scored over identical bars — "
            "pbo's own precondition"),
        "E13_sizing": field("full, single position", "A_PRIORI",
                            "the spec names no scaling; sizing is a capital "
                            "decision and the 2026-08-19 regime-sizing "
                            "multipliers remain unmade"),
        "E14_benchmark": field(
            "buy-and-hold the same universe, equal-weight if multi-asset",
            "A_PRIORI",
            "a long/flat timing rule is decided against HOLDING; KC1 is a "
            "ratio and this is its denominator"),
        "E15_candidate_and_sweep": e15,
        "E_INSTRUMENT": instrument_for(strategy),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--specified-on", required=True)
    ap.add_argument("--all", action="store_true",
                    help="specify the WHOLE library, not a "
                         "stratified sample")
    args = ap.parse_args()

    reg = load_register()
    lib = {s.strategy_id: s for s in sl.strategies()}
    by_family = {}
    for e in reg.entries:
        if e.outcome is not Outcome.NOT_TESTED:
            continue
        s = lib[e.strategy_id]
        c = classify(s)
        # **NO PRE-FILTER WHEN SPECIFYING THE LIBRARY.** Specification is free
        # and does not depend on the data existing: a data-blocked strategy
        # that is fully specified is ready the day its vendor gap closes, and
        # one with no mechanism records E9 = SPEC SILENT, which is a valid
        # output rather than a reason to skip it. Filtering here is what kept
        # reporting 82 and then 25 and then 4 when the library has 244.
        if not args.all and c["verdict"] != "RUNNABLE":
            continue
        fam = next((f for f in ("vol_target", "ratio", "seasonality",
                                "threshold_macro", "xs_momentum", "breakout",
                                "stretch_reversion", "ma_cross",
                                "ts_momentum")
                    if f in c["mechanisms"]), None)
        if re.search(r"\brsi\b", rule_text(s), re.I):
            fam = "rsi_reversion"
        by_family.setdefault(fam or "(no mechanism named)", []).append((e, s))

    OUT.mkdir(parents=True, exist_ok=True)
    print(f"{'family':<20}{'pool':>5}  sampled (spread across conviction)")
    sample = []
    for fam, members in sorted(by_family.items()):
        members.sort(key=lambda x: -(x[0].conviction or 0.0))
        n = len(members)
        # **SPREAD, NOT TOP-DOWN**: highest, median and lowest conviction.
        picks = members if args.all else [members[0], members[n // 2],
                                          members[-1]][:PER_FAMILY]
        seen, chosen = set(), []
        for e, s in picks:
            if e.strategy_id not in seen:
                seen.add(e.strategy_id)
                chosen.append((e, s))
        print(f"{fam:<20}{n:>5}  " + ", ".join(
            f"{e.strategy_id}({e.conviction})" for e, _ in chosen))
        for e, s in chosen:
            sample.append(specify(s, fam))

    path = OUT / (f"section_e_{'library' if args.all else 'sample'}"
                  f"_{args.specified_on}.json")
    path.write_text(json.dumps({
        "specified_on": args.specified_on,
        "ruling": "Section E + E15a, ratified by Hussain 2026-08-25",
        "note": ("WRITTEN BEFORE ANY DATA WAS EXAMINED. This script reads no "
                 "price series; execution is a separate act on a separate "
                 "script, and this file is committed first."),
        "specifications": sample,
    }, indent=1), encoding="utf-8")

    silent = sum(1 for x in sample
                 if x["E9_entry"]["precedence"] == "SPEC_SILENT")
    from_spec = sum(1 for x in sample if x["E9_entry"]["precedence"] == "SPEC")
    print(f"\nspecified {len(sample)} strategies -> {path.name}")
    print(f"  E9 from the strategy's OWN spec : {from_spec}")
    print(f"  E9 from an E15a convention      : "
          f"{len(sample) - from_spec - silent}")
    print(f"  E9 SPEC SILENT                  : {silent}")
    inst = {}
    for x in sample:
        k = x["E_INSTRUMENT"]["precedence"]
        inst[k] = inst.get(k, 0) + 1
    print("")
    print("  E_INSTRUMENT by precedence: " + str(inst))
    print("  A1 makes this the STRATEGY's field, not a ruling;")
    print("  specified here with an R1 basis, not escalated.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

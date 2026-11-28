"""MC gate for CL-287: does the quote sampler count a sample by the SESSION its quote belongs to?

THE GAP (R3): `scripts/ibkr_quote_spread.py` counted a sample only when the venue graded it realtime (field 6509
'R'). The defect that rule guarded was a closed-market indicative quote (CHF/ZAR, Sunday 2026-09-27, 274.4 bps): a
SESSION defect. Keyed on grade, the sampler dropped every two-sided delayed quote inside regular hours (17 AMD and
5 CHRW on 2026-09-30) and would have counted a realtime quote taken before the open. The rule is now one predicate,
`adaptive_apex/execution/spread_estimate.py` `quote_session`, read by the sampler's `sample_once`.
research/R-CL287-quote-sampler-session.md is the reasoning.

TWO LEGS, both through the SHIPPED `sample_once` on a stub gateway (the plants swap only the predicate it calls):
  L1 GENERATED  seeded samples over nine symbols (US, FX, LSE, HK, two bare forms), eight 6509 grades and every
                minute of 2026-09-01 .. 2027-01-10, scored against a venue TRUTH written here from the venues'
                published rules (US 09:30-16:00 ET, the 2026 holidays and early closes listed by hand; FX the New
                York 17:00 roll, Sunday to Friday; LSE 08:00-16:30 London, the 2026 closures by hand), never from
                `runtime/session_calendar.py`. CIRCULAR only in the delay: 15 min is the constant both read.
  L2 REAL       the committed record of 2026-09-30 (tests/fixtures/ibkr_quote_spreads_us_2026-09-30.jsonl),
                against the meaning read by hand from its stamps (research note section 4): AMD 17 and CHRW 5
                delayed samples in session, the 13:31 UTC run (09:16 ET shifted) none, and the delayed statistic
                equal to `quote_rth_summary`'s (AMD p90 9.14, CHRW 16.11).

THE PLANTS, each MUST read RED: the old grade-only rule; the delay not applied (a delayed quote read at its stamp);
the US delay applied at every venue; a symbol with no venue read as US; fixed 09:30-16:00 hours with no holiday or
early close.

DETERMINISM: seeds fixed and stated; the fresh seed is the ordinal of --run-on.

    py -3.14 scripts/mc_cl287_quote_session_count.py --run-on 2026-11-13 [--n 4000]
"""
from __future__ import annotations

import argparse
import datetime as _dt
import importlib.util
import json
import random
import sys
import types
from pathlib import Path
from zoneinfo import ZoneInfo

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.execution import spread_estimate as SE  # noqa: E402

R24 = {
    "red": ["the old grade-only rule: a realtime pre-open quote counted, a delayed in-session one dropped (L1, L2)",
            "the delay not applied: a delayed quote placed in the session at its stamp (L1)",
            "the US delay applied at every venue: a delayed LSE quote counted (L1)",
            "a symbol with no venue read as US: bare CHFZAR counted on the US calendar (L1)",
            "fixed 09:30-16:00 hours: a US holiday or early close counted (L1)"],
    "green": ["spread_estimate.quote_session through the sampler's sample_once, as shipped"],
    "same_path": ("both legs score the counted flag sample_once writes on a stub gateway; a plant replaces exactly "
                  "the one predicate sample_once calls and nothing else"),
    "seeds": {"fixed": [7, 11], "fresh": "the ordinal of --run-on"},
}
OUT = REPO / "artifacts" / "mc_cl287_quote_session_count"
FIXTURE = REPO / "tests" / "fixtures" / "ibkr_quote_spreads_us_2026-09-30.jsonl"

NY, LON = ZoneInfo("America/New_York"), ZoneInfo("Europe/London")
#: the venues' published 2026-27 closures in the window, listed by hand (NYSE holiday and early-close calendar;
#: LSE business days), not read from the calendar module under test
US_HOLIDAYS = {_dt.date(2026, 9, 7), _dt.date(2026, 11, 26), _dt.date(2026, 12, 25), _dt.date(2027, 1, 1)}
US_EARLY = {_dt.date(2026, 11, 27), _dt.date(2026, 12, 24)}
UK_HOLIDAYS = {_dt.date(2026, 12, 25), _dt.date(2026, 12, 28), _dt.date(2027, 1, 1)}
UK_EARLY = {_dt.date(2026, 12, 24), _dt.date(2026, 12, 31)}
SYMBOLS = ["AMD.US", "CHRW.US", "SPY.US", "CHFZAR.FOREX", "EURUSD.FOREX", "SGLN.LSE", "0700.HK", "CHFZAR", "ISUS"]
GRADES = ["RB", "R", "D", "DB", "ZB", "P", "p", None]
START, MINUTES = _dt.datetime(2026, 9, 1, tzinfo=_dt.timezone.utc), 132 * 24 * 60


def truth(symbol: str, grade, stamp: _dt.datetime) -> bool:
    """Whether the quote's own time is inside its venue's session, from the venues' rules."""
    letter = str(grade or "")[:1]
    if letter not in ("R", "D"):
        return False
    venue = next((v for suf, v in ((".US", "us"), (".FOREX", "fx"), (".LSE", "lse"), (".HK", "hk"))
                  if symbol.endswith(suf)), None)
    if venue is None or (letter == "D" and venue != "us"):
        return False
    t = stamp - _dt.timedelta(minutes=15 if letter == "D" else 0)
    if venue == "us":
        x = t.astimezone(NY)
        close = _dt.time(13, 0) if x.date() in US_EARLY else _dt.time(16, 0)
        return (x.weekday() < 5 and x.date() not in US_HOLIDAYS
                and _dt.time(9, 30) <= x.time() < close)
    if venue == "fx":
        x = t.astimezone(NY)
        wd, hm = x.weekday(), x.time()
        return not (wd == 5 or (wd == 4 and hm >= _dt.time(17, 0)) or (wd == 6 and hm < _dt.time(17, 0)))
    if venue == "lse":
        x = t.astimezone(LON)
        close = _dt.time(12, 30) if x.date() in UK_EARLY else _dt.time(16, 30)
        return (x.weekday() < 5 and x.date() not in UK_HOLIDAYS
                and _dt.time(8, 0) <= x.time() < close)
    raise AssertionError("a realtime HK quote is not generated: the hand truth carries no HK calendar")


def _sampler():
    spec = importlib.util.spec_from_file_location("scripts.ibkr_quote_spread_gate",
                                                  REPO / "scripts" / "ibkr_quote_spread.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class _Resp:
    def __init__(self, p):
        self._p = p

    def json(self):
        return self._p

    def raise_for_status(self):
        return None


class _Gateway:
    def __init__(self):
        self.row = {}

    def get(self, url, params=None, timeout=None):
        return _Resp([self.row])


def counted_flag(mod, gw, symbol, grade, stamp, bid, ask, calendar):
    gw.row = {"84": bid, "86": ask, "31": bid}
    if grade is not None:
        gw.row["6509"] = grade
    return mod.sample_once(gw, "https://gw", "1", symbol, 5, stamp, calendar=calendar)["counted"]


# ------------------------------------------------------------------ plants: one predicate each

def _plant_grade_only(symbol, grade, stamp, *, calendar=None):
    r = SE.quote_session(symbol, grade, stamp, calendar=calendar)
    return r.__class__(**{**r.__dict__, "in_session": str(grade or "")[:1] == "R"})


def _plant_no_delay(symbol, grade, stamp, *, calendar=None):
    g = "R" if str(grade or "")[:1] == "D" and symbol.endswith(".US") else grade
    return SE.quote_session(symbol, g, stamp, calendar=calendar)


def _plant_delay_everywhere(symbol, grade, stamp, *, calendar=None):
    if str(grade or "")[:1] == "D" and not symbol.endswith(".US") and SE.quote_session(
            symbol, "R", stamp, calendar=calendar).venue is not None:
        t = (_dt.datetime.strptime(stamp, "%Y-%m-%d %H:%M:%S") - _dt.timedelta(minutes=15))
        return SE.quote_session(symbol, "R", t.strftime("%Y-%m-%d %H:%M:%S"), calendar=calendar)
    return SE.quote_session(symbol, grade, stamp, calendar=calendar)


def _plant_no_venue_is_us(symbol, grade, stamp, *, calendar=None):
    r = SE.quote_session(symbol, grade, stamp, calendar=calendar)
    if r.venue is None:
        return SE.quote_session(symbol + ".US", grade, stamp, calendar=calendar)
    return r


def _plant_fixed_hours(symbol, grade, stamp, *, calendar=None):
    r = SE.quote_session(symbol, grade, stamp, calendar=calendar)
    if r.venue == "ibkr" and r.read_at:
        x = _dt.datetime.strptime(r.read_at, "%Y-%m-%d %H:%M:%S").replace(tzinfo=_dt.timezone.utc).astimezone(NY)
        ok = x.weekday() < 5 and _dt.time(9, 30) <= x.time() < _dt.time(16, 0)
        return r.__class__(**{**r.__dict__, "in_session": ok})
    return r


PLANTS = {"grade_only": _plant_grade_only, "no_delay": _plant_no_delay,
          "delay_everywhere": _plant_delay_everywhere, "no_venue_is_us": _plant_no_venue_is_us,
          "fixed_hours": _plant_fixed_hours}


def _with_predicate(mod, fn):
    if fn is None:
        mod.se = SE
    else:
        shim = types.SimpleNamespace(**{k: getattr(SE, k) for k in dir(SE) if not k.startswith("__")})
        shim.quote_session = fn
        mod.se = shim
    return mod


def leg_l1(seed, n, mod, calendar):
    rng = random.Random(seed)
    gw = _Gateway()
    wrong, kinds = 0, {}
    for _ in range(n):
        sym = rng.choice(SYMBOLS)
        grade = rng.choice([g for g in GRADES if not str(g or "").startswith("R")] if sym.endswith(".HK")
                           else GRADES)
        # half the draws near a session edge (an open or close, +-40 min), where the rules differ
        if rng.random() < 0.5:
            day = START + _dt.timedelta(days=rng.randrange(MINUTES // 1440))
            edge = rng.choice([(9, 30, NY), (16, 0, NY), (13, 0, NY), (17, 0, NY), (8, 0, LON), (16, 30, LON),
                               (12, 30, LON)])
            local = _dt.datetime.combine(day.date(), _dt.time(edge[0], edge[1]), tzinfo=edge[2])
            t = local.astimezone(_dt.timezone.utc) + _dt.timedelta(minutes=rng.randrange(-40, 41))
        else:
            t = START + _dt.timedelta(minutes=rng.randrange(MINUTES))
        stamp = t.strftime("%Y-%m-%d %H:%M:%S")
        two = rng.random() < 0.9
        bid, ask = (100.0, 100.05) if two else (None, 100.05)
        want = two and truth(sym, grade, t.replace(second=0))
        got = counted_flag(mod, gw, sym, grade, stamp, bid, ask, calendar)
        if bool(got) != bool(want):
            wrong += 1
            k = f"{sym}:{str(grade or '')[:1] or '-'}:{'over' if got else 'under'}"
            kinds[k] = kinds.get(k, 0) + 1
    return {"n": n, "wrong": wrong, "kinds": dict(sorted(kinds.items()))}


def leg_l2(mod, calendar):
    rows = [json.loads(line) for line in FIXTURE.read_text(encoding="utf-8").splitlines() if line.strip()]
    gw = _Gateway()
    got = {}
    for r in rows:
        for s in r["series"]:
            c = counted_flag(mod, gw, r["symbol"], s.get("md_grade") or None, s["stamp"],
                             s.get("bid"), s.get("ask"), calendar)
            if c:
                got.setdefault(r["symbol"], []).append(float(s["spread_bps"]))
    wrong = []
    for sym, n, p90 in (("AMD.US", 17, 9.14), ("CHRW.US", 5, 16.11)):
        xs = got.get(sym, [])
        st = SE.quote_statistics(xs)
        reader = SE.quote_rth_summary(rows, symbol=sym, run_on="2026-09-30", grade="D")
        if len(xs) != n or st["p90_spread_bps"] != p90 or reader.p90_bps != p90:
            wrong.append(f"{sym}: counted {len(xs)} (want {n}), p90 {st['p90_spread_bps']} (want {p90})")
    pre = [r for r in rows if r["series"] and r["series"][0]["stamp"].startswith("2026-09-30 13:3")]
    for r in pre:
        k = sum(1 for s in r["series"] if counted_flag(mod, gw, r["symbol"], s.get("md_grade") or None,
                                                       s["stamp"], s.get("bid"), s.get("ask"), calendar))
        if k:
            wrong.append(f"{r['symbol']} 13:3x UTC run (09:1x ET shifted, pre-open): {k} counted (want 0)")
    # the 2026-09-27 rule, as a sample: a frozen Sunday CHF/ZAR quote is never counted
    if counted_flag(mod, gw, "CHFZAR.FOREX", "ZB", "2026-09-27 14:00:00", 19.3801, 19.9193, calendar):
        wrong.append("the frozen Sunday CHF/ZAR quote of 2026-09-27 counted")
    # the grade-only rule's own hole: a realtime pre-open US quote
    if counted_flag(mod, gw, "CHRW.US", "RB", "2026-09-30 13:16:00", 146.67, 152.72, calendar):
        wrong.append("a realtime pre-open CHRW quote (09:16 ET) counted")
    return {"wrong": wrong}


def red(r1, r2):
    return bool(r1["wrong"] or r2["wrong"])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True, help="YYYY-MM-DD; the fresh seed is its ordinal (never a clock)")
    ap.add_argument("--n", type=int, default=4000)
    a = ap.parse_args(argv)
    from adaptive_apex.runtime.session_calendar import build_default_session_calendar
    calendar = build_default_session_calendar()
    fresh = _dt.date.fromisoformat(a.run_on).toordinal()
    seeds = [*R24["seeds"]["fixed"], fresh]
    res = {"R24": R24, "run_on": a.run_on, "seeds": seeds, "n": a.n, "count_rule": SE.QUOTE_COUNT_RULE,
           "green": {}, "plants": {}}
    ok = True
    mod = _sampler()
    for s in seeds:
        _with_predicate(mod, None)
        r1, r2 = leg_l1(s, a.n, mod, calendar), leg_l2(mod, calendar)
        res["green"][str(s)] = {"L1": r1, "L2": r2}
        ok &= not red(r1, r2)
    for name, fn in PLANTS.items():
        verdicts = {}
        for s in seeds:
            _with_predicate(mod, fn)
            r1, r2 = leg_l1(s, a.n, mod, calendar), leg_l2(mod, calendar)
            verdicts[str(s)] = {"red": red(r1, r2), "L1": r1["kinds"], "L1_wrong": r1["wrong"], "L2": r2["wrong"]}
        res["plants"][name] = verdicts
        ok &= all(v["red"] for v in verdicts.values())
    _with_predicate(mod, None)
    res["verdict"] = "GREEN" if ok else "RED"
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"mc_cl287_{a.run_on}.json"
    from adaptive_apex.governance import gate_report
    gate_report.write_record(json.dumps(res, indent=1, ensure_ascii=False), str(path))
    print(f"{res['verdict']}: shipped green on seeds {seeds}; plants red: "
          + ", ".join(f"{k}={all(v['red'] for v in vv.values())}" for k, vv in res["plants"].items()))
    for s, g in res["green"].items():
        print(f"  seed {s}: L1 wrong {g['L1']['wrong']}/{g['L1']['n']} {g['L1']['kinds']}; L2 {g['L2']['wrong']}")
    print(f"record: {path.relative_to(REPO)}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

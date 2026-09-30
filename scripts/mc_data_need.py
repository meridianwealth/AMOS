"""MC V-gate for `HC-DQ-6`'s NEVER-DEFAULTED rule (register D06). Seed 20260930.

QUESTION. Addendum 428's load-bearing clause is that a requirement nobody
declared must be NAMED and never defaulted to zero, because defaulting it
*"would render every instrument adequate"*. That is an assertion about a
failure mode. This measures it: over randomised caches, how often does the
naive rule (a missing requirement is zero, so the row passes) declare a
series adequate when its real consumer would refuse it — and does the
shipped rule (`data_need.assess`) reach zero on the same worlds?

The second question is the R3 one. `research/data_gate.MIN_HISTORY_BARS` is
504 bars, derived at DAILY frequency ("252 + 252"), and
`scripts/loop_background.py` applies the same literal at every interval it
hunts. 504 daily bars is two years; 504 fifteen-minute bars is about five
trading days. Does the shipped rule flag that, where a rule reading only
HAVE against NEED cannot?

WORLDS. N_PATHS caches of CACHE_ROWS sidecars. Each row draws:
  * a TRUE interval from INTERVALS (uniform),
  * a bar count from a log-uniform span BARS_LO..BARS_HI, so both sides of
    every floor are populated,
  * with probability P_HIDDEN, the interval is HIDDEN — the sidecar carries
    no `interval` field and the filename suffix is `ohlcv`, which is the
    live shape of the 134 such sidecars in `data/cache/`.
The TRUE interval is retained as ground truth and never shown to either
rule. A row is TRULY SHORT when its bar count is below the strictest
declared floor governing its true interval.

RULES.
  naive   — HAVE against NEED, with an undeclared or unreadable requirement
            defaulted to 0. This is not a straw man: it is what every one of
            the four existing HAVE-side readings does by omission, and what
            `freshness.assess` does explicitly (`sidecar.get("interval") or
            "1d"`).
  shipped — `data_need.assess`, which returns INTERVAL_UNREADABLE or
            UNDECLARED and a `shortfall` of None.

PLANTS THAT MUST GO RED (a gate nothing can fail is not one):
  requirement_less — a truly-short row whose interval is hidden. Naive must
                     call it adequate; shipped must not call it satisfied.
  interval_blind   — a 15m row governed only by the daily-derived floor.
                     Shipped must flag it; a rule that does not is blind to
                     the defect the census exposed.

THE GATE, PRE-REGISTERED (before the first run):
  GREEN iff (a) shipped's SILENT-PASS rate over truly-short rows is exactly
  0.0 on every path — this is a logical property of the state machine, not a
  statistical one, so any nonzero value is a defect and not noise; AND
  (b) naive's silent-pass rate over the same rows is above 0.05, else the
  shipped rule buys nothing and should not exist; AND (c) shipped flags
  every interval-blind row and naive flags none; AND (d) shipped's FALSE
  SHORTFALL rate — rows it calls SHORT that are not truly short — is 0.0,
  because a table that refuses everything is not a table.
Exit 1 on RED.

CRITERION (e), ADDED AFTER THE FIRST RUN — 2026-09-30, dated here, and the
four criteria above are UNCHANGED
====================================================================
The first run went GREEN, and then the two plants were run against it. The
interval-blind plant went RED as designed. **The DEFAULTING plant — read an
unreadable interval as daily, which is precisely what `freshness.assess`
does — went GREEN, and it should not have.**

The reason is not a bug in the gate's arithmetic. It is that **every declared
floor in `DECLARED_NEEDS` is currently the same number.** The creation hunt
gate governs 15m, 1h, 4h, 8h and daily at `MIN_HISTORY_BARS`, and the
sentinel's 250 is looser everywhere it applies, so `governing()` returns 504
for every interval. Defaulting an unreadable interval to daily therefore
changes no number, and criterion (a) has nothing to detect.

**So `INTERVAL_UNREADABLE` costs nothing numerically today**, exactly as
`G25`'s ladder repriced nothing on the day it shipped. It starts mattering
the moment one interval's floor differs from another's — which is the
interval-blind finding's own remedy, so the two are the same issue seen from
both ends. Recording it rather than quietly enjoying a green.

Criterion (e) measures the state machine under a synthetic need table where
15m requires MORE bars than daily: **GREEN iff a rule that defaults an
unreadable interval to daily produces a silent pass above 0.05 there, and
the shipped rule still produces exactly 0.0.** That proves the state is
load-bearing for the right reason instead of coincidentally free.
"""
from __future__ import annotations

import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.health.data_need import (  # noqa: E402
    DAILY_SPELLINGS, DECLARED_NEEDS, INTERVAL_UNREADABLE, SATISFIED, SHORT,
    UNDECLARED, Need, assess, governing,
)

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SEED = 20260930
N_PATHS = 300
CACHE_ROWS = 120
P_HIDDEN = 0.25
BARS_LO = 3
BARS_HI = 8000
INTERVALS = ("15m", "1h", "daily")


def _draw_bars(rng: random.Random) -> int:
    """Log-uniform, so both sides of a 250 and a 504 floor are populated.

    Uniform on 3..8000 would put 94% of rows above 504 and measure almost
    nothing about the boundary.
    """
    import math
    lo, hi = math.log(BARS_LO), math.log(BARS_HI)
    return int(round(math.exp(rng.uniform(lo, hi))))


def _naive_satisfied(bars, interval_readable, need_bars) -> bool:
    """HAVE against NEED with an absent requirement read as zero."""
    floor = need_bars if (interval_readable and need_bars is not None) else 0
    return bars >= floor


#: A need table whose floors DIFFER by interval. Not a proposal and not
#: registered anywhere — it exists only so criterion (e) can tell a rule that
#: defaults an unreadable interval from one that refuses it. The real table's
#: floors all coincide at 504, which is why the distinction is invisible
#: against it.
DIVERGENT_NEEDS = (
    Need(name="synthetic intraday floor", consumer="mc_data_need.py",
         constant="(synthetic — nothing registers this)", bars=4000,
         basis="a priori, chosen so 15m is STRICTER than daily and a "
               "default-to-daily therefore under-charges",
         basis_interval="15m", intervals=("15m",)),
    Need(name="synthetic daily floor", consumer="mc_data_need.py",
         constant="(synthetic — nothing registers this)", bars=500,
         basis="a priori, the looser of the pair",
         basis_interval="daily", intervals=DAILY_SPELLINGS + ("1h",)),
)


def _interval_default_arm(rng: random.Random):
    """Criterion (e): does refusing an unreadable interval buy anything?

    Two rules on identical inputs, under `DIVERGENT_NEEDS`:
      default  — an unreadable interval is read as daily (freshness's rule)
      shipped  — `assess`, which names it and satisfies nothing

    Ground truth is the TRUE interval's floor. Returns both silent-pass
    rates over truly-short rows.
    """
    default_silent = shipped_silent = truly_short = 0
    for i in range(N_PATHS * CACHE_ROWS):
        true_iv = rng.choice(("15m", "daily"))
        bars = _draw_bars(rng)
        need = governing(true_iv, DIVERGENT_NEEDS)
        if need is None or bars >= need.bars:
            continue
        truly_short += 1

        hidden = {"symbol": f"E{i}.US", "vendor": "mc", "bars": bars}
        fname = f"E{i}_US_ohlcv.provenance.json"

        # the defaulting rule: pretend the interval is daily
        as_daily = dict(hidden, interval="daily")
        if assess(as_daily, f"E{i}_US_daily.provenance.json",
                  DIVERGENT_NEEDS).state == SATISFIED:
            default_silent += 1

        if assess(hidden, fname, DIVERGENT_NEEDS).state == SATISFIED:
            shipped_silent += 1

    return (default_silent / max(truly_short, 1),
            shipped_silent / max(truly_short, 1), truly_short)


def main() -> int:
    rng = random.Random(SEED)
    red = []

    shipped_silent = shipped_false_short = 0
    naive_silent = 0
    truly_short = not_short = 0
    blind_rows = shipped_flagged = naive_flagged = 0
    per_path_shipped_silent = []

    for _ in range(N_PATHS):
        path_silent = 0
        for i in range(CACHE_ROWS):
            true_iv = rng.choice(INTERVALS)
            bars = _draw_bars(rng)
            hidden = rng.random() < P_HIDDEN

            need = governing(true_iv, DECLARED_NEEDS)
            assert need is not None, "every drawn interval must be governed"
            is_short = bars < need.bars

            if hidden:
                sidecar = {"symbol": f"S{i}.US", "vendor": "mc", "bars": bars}
                fname = f"S{i}_US_ohlcv.provenance.json"
            else:
                sidecar = {"symbol": f"S{i}.US", "vendor": "mc",
                           "bars": bars, "interval": true_iv}
                fname = f"S{i}_US_{true_iv}.provenance.json"

            row = assess(sidecar, fname)

            # ---- the naive rule, on exactly the same inputs
            nv_sat = _naive_satisfied(bars, not hidden,
                                      None if hidden else need.bars)

            if is_short:
                truly_short += 1
                if row.state == SATISFIED:
                    shipped_silent += 1
                    path_silent += 1
                if nv_sat:
                    naive_silent += 1
            else:
                not_short += 1
                if row.state == SHORT:
                    shipped_false_short += 1

            # ---- the interval-blind reading, on visible intraday rows only
            if not hidden and true_iv in ("15m", "1h"):
                blind_rows += 1
                if row.interval_blind:
                    shipped_flagged += 1
                # the naive rule reads HAVE against NEED and has no concept
                # of the interval a floor was DERIVED at, so it flags nothing
                naive_flagged += 0
        per_path_shipped_silent.append(path_silent)

    sh_rate = shipped_silent / max(truly_short, 1)
    nv_rate = naive_silent / max(truly_short, 1)
    fs_rate = shipped_false_short / max(not_short, 1)
    flag_rate = shipped_flagged / max(blind_rows, 1)

    print(f"seed {SEED}  paths {N_PATHS}  rows/path {CACHE_ROWS}  "
          f"hidden {P_HIDDEN:.0%}")
    print(f"  truly short        {truly_short}    not short {not_short}")
    print(f"  SILENT PASS rate   shipped={sh_rate:.4f}  naive={nv_rate:.4f}")
    print(f"  false shortfall    shipped={fs_rate:.4f}")
    print(f"  interval-blind     rows={blind_rows}  shipped flagged "
          f"{flag_rate:.0%}  naive flagged {naive_flagged}")

    # ---- (a) a logical property, so any nonzero value is a defect
    if shipped_silent != 0:
        bad = sum(1 for v in per_path_shipped_silent if v)
        red.append(f"requirement_less: shipped called {shipped_silent} truly-"
                   f"short row(s) SATISFIED across {bad} path(s) — the "
                   "never-defaulted rule is a state-machine property and "
                   "admits no nonzero rate")
    # ---- (b) the rule must buy something
    if not nv_rate > 0.05:
        red.append(f"requirement_less: naive silent-pass {nv_rate:.4f} is not "
                   "above 5% — the shipped rule buys nothing on these worlds "
                   "and should not exist")
    # ---- (c) the R3 extra must actually fire
    if flag_rate < 1.0:
        red.append(f"interval_blind: shipped flagged {flag_rate:.0%} of "
                   f"{blind_rows} intraday rows governed by a daily-derived "
                   "floor; the flag is not a sample, it is a property")
    if naive_flagged:
        red.append("interval_blind: the naive rule is credited with flags it "
                   "cannot produce — the comparison is rigged")
    # ---- (d) a table that refuses everything is not a table
    if fs_rate != 0.0:
        red.append(f"positive control: shipped called {fs_rate:.4f} of "
                   "not-short rows SHORT")

    # ---- (e) added 2026-09-30: the real table's floors all coincide at 504,
    # so the interval-default hazard is invisible against it. Measured under
    # a table whose floors differ.
    dflt_rate, shipd_rate, e_short = _interval_default_arm(rng)
    print(f"  (e) divergent-floor arm: truly short {e_short}  "
          f"default-to-daily silent={dflt_rate:.4f}  shipped={shipd_rate:.4f}")
    if shipd_rate != 0.0:
        red.append(f"interval_default: shipped silent-pass {shipd_rate:.4f} "
                   "under divergent floors — an unreadable interval was read "
                   "as something")
    if not dflt_rate > 0.05:
        red.append(f"interval_default: the defaulting rule's silent-pass "
                   f"{dflt_rate:.4f} is not above 5% even under divergent "
                   "floors, so this arm cannot tell the two rules apart and "
                   "criterion (e) measures nothing")

    out = os.path.join(REPO, "data", "health", "mc_data_need.json")
    payload = {
        "seed": SEED, "paths": N_PATHS, "rows_per_path": CACHE_ROWS,
        "p_hidden": P_HIDDEN,
        "results": {
            "truly_short": truly_short, "not_short": not_short,
            "shipped_silent_pass_rate": sh_rate,
            "naive_silent_pass_rate": nv_rate,
            "shipped_false_shortfall_rate": fs_rate,
            "interval_blind_rows": blind_rows,
            "shipped_flag_rate": flag_rate,
            "divergent_floor_arm": {
                "truly_short": e_short,
                "default_to_daily_silent_pass_rate": dflt_rate,
                "shipped_silent_pass_rate": shipd_rate,
                "note": "criterion (e), added 2026-09-30: the real table's "
                        "floors all coincide at 504, so the interval-default "
                        "hazard is invisible against it",
            },
        },
        "red": red,
    }
    try:
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=1, sort_keys=True)
    except OSError:
        pass

    if red:
        print("MC DATA-NEED RED")
        for r in red:
            print("  -", r)
        return 1
    print("MC DATA-NEED GREEN")
    return 0


if __name__ == "__main__":
    sys.exit(main())

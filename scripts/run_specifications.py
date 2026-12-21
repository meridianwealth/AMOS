"""Execute the Section E specifications — each strategy on ITS OWN terms.

**THE DEFECT THIS REPLACES.** `backtest_all_runnable.py` mapped every spec to
a family label and ran one rule on one basket: 74 strategies produced 19
distinct results, 63 shared an answer, and all 72 records were retracted under
MAF05's ruling. It read the LIBRARY and inferred; this reads the
SPECIFICATIONS and obeys.

The difference is not stylistic. A specification carries the values the spec
itself stated, the instrument resolved for that strategy, and the precedence
level that supplied each — so two strategies can only collide here if they
were genuinely specified the same, which is a finding rather than a bug.

WHAT IT REFUSES TO DO
======================
**It never infers a rule.** A specification whose E9 or E10 is `SPEC SILENT`
is skipped with that reason recorded. Filling it here would put the inference
back one layer down.

**It never substitutes an instrument.** A specification with no instrument is
skipped, not redirected to a default basket. Redirecting is how S120
(healthcare) came to be tested on a five-asset basket that contains no
healthcare.

**It never reports a result without its cost coverage.** Cost resolves through
`cost_registry`; where the registry cannot price the window the run states how
much was assumed.

DUPLICATES ARE DETECTED TWICE, AND BOTH MATTER
===============================================
**Before running** — identical (rule, params, instrument) triples are grouped,
and each group is executed ONCE. Running the same computation eleven times to
discover it eleven times is waste, and reporting it as eleven results is the
retracted batch.

**After running** — the existing `test_no_shared_backtest_results` guard fails
if two SEPARATE specifications still claim an identical KC1. The pre-flight
check catches what is identical by construction; the guard catches what
converges by accident.

DETERMINISM
===========
No clock, no randomness. Grids fixed and swept in full.

Usage:
    python scripts/run_specifications.py --recorded-on 2026-08-26
    python scripts/run_specifications.py --recorded-on ... --dry-run
"""

from __future__ import annotations

import argparse
import csv
import datetime as _dt
import hashlib
import json
import math
import pathlib
import subprocess
import sys
from dataclasses import dataclass

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from adaptive_apex.runtime import regime_estimator  # noqa: E402
from adaptive_apex.research import cross_asset_validation as kc5_mod  # noqa: E402
from adaptive_apex.research import measurement_runner as mr  # noqa: E402
from adaptive_apex.research.backtest_costs import price_window  # noqa: E402
from adaptive_apex.research.conviction_calibration import Outcome  # noqa: E402
from adaptive_apex.research.evidence_collector import sweep  # noqa: E402
from adaptive_apex.research.hansen_spa import (  # noqa: E402
    KC4_BLOCK_LENGTH, KC4_RESAMPLES, KC4_SEED, KC4_SIGNIFICANCE_LEVEL,
    kc4_verdict, spa_test,
)
from adaptive_apex.strategy_testing import kill_criteria  # noqa: E402
from adaptive_apex.strategy_testing.kill_criteria import (  # noqa: E402
    KC1_MULTIPLE,
)
from scripts.build_conviction_register import load as load_register, save
from adaptive_apex.research.holdout import boundary_for_dated
from adaptive_apex.research.stepping_view import StepView as _StepView, base_of as _base_of  # F199 / CL-851 (a)

SPEC_FILE = REPO / "data" / "specifications" / "section_e_library_2026-08-25.json"
PRICES = (REPO / "artifacts" / "gtaa5_basket_prices_raw.csv",
          REPO / "artifacts" / "asset_class_proxies.csv",
          # **INSTRUMENTS THE LIBRARY NAMES, FETCHED 2026-08-25.** Sixteen
          # tickers had been treated as permanent blocks while EODHD_API_KEY
          # sat in `.env`. Three of them screened clean (CPER, PPLT, PALL);
          # three failed structurally because their return IS interest (TIP,
          # MUB, FLOT) and the strategies needing those are NOT_SCOREABLE
          # rather than killed on evidence. The rest are undecidable without
          # holdings data, and **undecidable is not a pass** — a ticker being
          # present in this file does NOT make it eligible. Eligibility is
          # `compliance/eligibility_registry`, and nothing here changes it.
          REPO / "artifacts" / "named_instruments_prices_raw.csv",
          # **FREE, AND I HAD BEEN CALLING THEM PURCHASES.** KRBN is an
          # ordinary US-listed carbon-allowance ETF and ETH/SOL are §8 Group A
          # spot assets; all three were one EODHD call away while being
          # described as blocked on data that had to be bought.
          REPO / "artifacts" / "extra_instruments_prices_raw.csv",
          # Currency trusts for the lead-lag pairs. **A CURRENCY HOLDING IS
          # PERMISSIBLE; AN INTEREST-BEARING DEPOSIT IS NOT** — these carry
          # the same unresolved deposit-interest question recorded on
          # FXY/FXF, so being priced here does NOT make them eligible.
          REPO / "artifacts" / "fx_instruments_raw.csv",
          # The §8 GROUP A spot-route assets. All ten assess CONDITIONAL via
          # `crypto_screening`; being priced here does NOT change that — the
          # eligibility record is `compliance/eligibility_registry`.
          REPO / "artifacts" / "crypto_group_a_prices_raw.csv")

INTERIM_PER_SIDE_BPS = 5.51
INTERIM_BASIS = ("IBKR_US_EQUITY@interim-2026-08-21: median half-spread 0.51bp "
                 "measured live plus IBKR's published 5bp commission; one "
                 "moment's snapshot")

#: E12's warm-up, from the specification: the indicator's own lookback plus a
#: fixed span, so every configuration in a sweep is scored over identical bars.
WARMUP = 252

_COST = None


class NotRunnable(Exception):
    """Recorded against the strategy, never swallowed."""


class _WFRow:
    """A development row for fold construction.

    `walk_forward.plan` reads `information_anchor` (when the information was
    knowable) and `resolved_at` (when the outcome was known); the gap between
    them is what purge and embargo are measured against. Positions stand in for
    both here because these rules resolve on the next bar.
    """

    __slots__ = ("information_anchor", "resolved_at")

    def __init__(self, i):
        self.information_anchor = float(i)
        self.resolved_at = float(i + 1)


@dataclass(frozen=True)
class _Row:
    information_anchor: float
    resolved_at: float


# ── the rules. One per E15a family; each reads ITS OWN params. ───────────────

def r_breakout(s, i, p, pos):
    """Donchian breakout on closes: enter at the prior N-bar high, exit at the prior M-bar low.

    F67 / CL-1133 (R-CL1131-1, PROVISIONAL): the entry's TIE is a form key. `tie` absent or
    "enter" is the legacy form, entering when the close EQUALS the prior high (E15a's "close >=
    highest close"); "strict" enters only on a close ABOVE it, as the Turtle source E15a cites
    says ("exceeding"). A params block with no key reads the legacy form, so every frozen leg
    and judged row runs what it ran. The strict form reaches a spawn only through a ruled
    convention version (`config/family_conventions.yaml`), never by editing this book."""
    n, m = p["N"], p["M"]
    if i < max(n, m):
        return 0
    px = s[i][1]
    tie = p.get("tie", "enter")
    if tie not in ("enter", "strict"):
        raise ValueError(f"breakout: unknown tie form {tie!r}")
    prior_high = max(v for _, v in s[i - n:i])
    if not pos and (px > prior_high if tie == "strict" else px >= prior_high):
        return 1
    if pos and px <= min(v for _, v in s[i - m:i]):
        return 0
    return pos


def r_ma_cross(s, i, p, pos):
    n = p["N"]
    if i < n:
        return 0
    return 1 if s[i][1] > sum(v for _, v in s[i - n:i]) / n else 0


def r_ts_momentum(s, i, p, pos):
    n = p["N"]
    return 0 if i < n else (1 if s[i][1] > s[i - n][1] else 0)


def r_stretch(s, i, p, pos):
    n, k = p["N"], p["k"]
    if i < n:
        return 0
    window = [v for _, v in s[i - n:i]]
    ma = sum(window) / n
    sd = (sum((v - ma) ** 2 for v in window) / (n - 1)) ** 0.5
    px = s[i][1]
    if not pos and sd > 0 and px < ma - k * sd:
        return 1
    if pos and px >= ma:
        return 0
    return pos


#: Non-price series a rule may condition on, keyed as the CSV names them.
#: Loaded once; empty where the file is absent, so nothing here is required.
AUX_FILES = (REPO / "artifacts" / "onchain_series_raw.csv",
             # Breadth computed from the survivorship-free PIT roster.
             REPO / "artifacts" / "breadth_series_raw.csv",
             # ETF volume — S257's rule IS a volume threshold.
             REPO / "artifacts" / "etf_volume_raw.csv",
             # Leader prices for lead-lag, written as px.<TICKER>.
             REPO / "artifacts" / "leader_prices_raw.csv")
_AUX: dict = {}
#: F14 / CL-10: the (path, mtime) set the cached `_AUX` was read from. A
#: long-running loop held its first reading for the life of the process, so a
#: refreshed feed was never seen; now a changed file is re-read.
_AUX_STAMP: tuple = ()


def _aux_paths() -> tuple:
    """The aux files to read: each feed's LIVE copy under data/aux where the
    producer (`data_vendors/aux_feeds.py`) has written one, else the frozen
    artifacts original listed in `AUX_FILES`."""
    try:
        from adaptive_apex.data_vendors import aux_feeds as _AF
        return tuple(pathlib.Path(_AF.resolve(str(REPO), n)) for n in
                     ("onchain", "breadth", "etf_volume", "leader_prices"))
    except Exception:                                   # noqa: BLE001
        return AUX_FILES


def load_aux() -> dict:
    """Auxiliary (non-price) series — hash rate, chain TVL.

    **THESE ARE REVISED SERIES AND THE RECORD MUST SAY SO.** Neither
    blockchain.info nor DefiLlama publishes vintages: today's value for a past
    date is partly determined after the fact. `onchain_adapter` marks every
    series `is_revised=True` and refuses to pretend otherwise; a strategy
    conditioning on one carries that as a stated gap, on the same footing as
    a regime label whose provenance is unstated.
    """
    global _AUX, _AUX_STAMP
    paths = _aux_paths()
    stamp = tuple((str(p), p.stat().st_mtime if p.exists() else None)
                  for p in paths)
    # A dict that was never read from files (`_AUX_STAMP` empty: set by a
    # caller, as the volume_spike exposure test's fixture does) is returned
    # as it is - the pre-F14 contract. Only a reading OF FILES is renewed,
    # and only when one of those files changed.
    if _AUX and (not _AUX_STAMP or stamp == _AUX_STAMP):
        return _AUX
    _AUX = {}
    _AUX_STAMP = stamp
    for path in paths:
        if not path.exists():
            continue
        with path.open(encoding="utf-8") as fh:
            reader = csv.reader(fh)
            cols = next(reader)[1:]
            for row in reader:
                if not row or not row[0]:
                    continue
                for name, v in zip(cols, row[1:]):
                    if v not in (None, ""):
                        try:
                            _AUX.setdefault(name, {})[row[0]] = float(v)
                        except ValueError:
                            pass
    return _AUX


def _aux_at(name, d, aux):
    """Most recent value AT OR BEFORE `d`. **Never a later one.** The series
    are daily but not aligned to market days, and reaching forward for the
    next available point is the look-ahead this lookup exists to prevent."""
    ser = aux.get(name)
    if not ser:
        return None
    v = ser.get(d)
    if v is not None:
        return v
    keys = sorted(k for k in ser if k <= d)
    return ser[keys[-1]] if keys else None


def register_aux(name: str, series) -> None:
    """Put a daily non-price series the estate keeps CURRENT into the store
    the rules read (F04, 2026-10-13). `load_aux()` reads four CSVs written
    once under `artifacts/` and refreshed by nothing; a series registered
    here — the live VIX panel, a cached leader's closes, an instrument's own
    volume, a ranking panel — replaces a stale column of the same name and
    leaves every other column as it was. Keys are ISO dates."""
    aux = load_aux()
    aux[name] = dict(series)
    _VRP_CACHE.clear()


def _aux_before(name, d, aux):
    """Most recent value STRICTLY BEFORE `d`: for a series published after
    the bar's own close (the VIX closes 16:15 ET, after the US close)."""
    ser = aux.get(name)
    if not ser:
        return None
    keys = sorted(k for k in ser if k < d)
    return ser[keys[-1]] if keys else None


#: F14 / CL-856, R-CL856-1 option R-c, BUILT PROVISIONAL 2026-12-02 (session A9;
#: research/R-CL856-aux-availability-four-steps.md section 8). When True,
#: `r_aux_trend` reads its series through `series/aux_availability` (a PUBLISHED
#: series at D - K, K from the fetch sightings). HELD False: it moves aux_trend
#: verdicts, which waits for Hussain's yes and the note's pre-registered run 2.
#: On his yes, set True and retire
#: `tests/test_cl856_aux_availability.py::test_the_live_act_is_held_until_the_ruling`.
AUX_AVAILABILITY = False

_AUX_LAG: dict = {}


def _aux_lag(name: str):
    """K for `name` from the store's sightings (the producer's vintage rows and
    the loop log, from the note's live window, 2026-10-19), memoised on the two
    files' (size, mtime) so a new sighting is read on the next call."""
    import datetime as _d
    from adaptive_apex.data_vendors import aux_feeds as _af
    from adaptive_apex.series import aux_availability as _av
    vint = REPO / _af.VINTAGES
    log = REPO / "data" / "loop_state" / "bg_run.log"
    key = (name,) + tuple((p.stat().st_size, p.stat().st_mtime) if p.exists() else None
                          for p in (vint, log))
    if key not in _AUX_LAG:
        _AUX_LAG.clear()
        _AUX_LAG[key] = _av.declared_lag(_av.sightings_from_store(
            name, vintages=vint, log=log, since=_d.date(2026, 10, 19)))
    return _AUX_LAG[key]


def r_aux_trend(s, i, p, pos):
    """Hold while an AUXILIARY series is expanding. **The signal is not the
    price.**

    THE GAP THIS CLOSES. S276 tracks PoW hash rate and shifts weight toward
    protocols with expanding hash security. No implemented rule could read a
    non-price series at all, so it was recorded as blocked on data that is in
    fact published free.

    **STATED GAP: ONE PROTOCOL, SO NO ROTATION.** blockchain.info serves
    BITCOIN hash rate; the estate holds no hash-rate series for a second PoW
    chain. This therefore tests the TIMING half of the strategy — hold while
    hash rate expands — and not the CROSS-PROTOCOL rotation the spec
    describes. A weaker test, and a different one.
    """
    aux = load_aux()
    name, n = p["series"], p["N"]
    d = s[i][0]
    if AUX_AVAILABILITY:
        # F14 / CL-856 (R-c, provisional): read only what the store could have
        # held at the decision, by the series' declared kind and measured K.
        from adaptive_apex.series import aux_availability as _av
        lag = _aux_lag(name)
        now = _av.read_at(name, d, aux.get(name), lag)
        past = _av.read_at(name, s[i - n][0], aux.get(name), lag) if i >= n else None
    else:
        now = _aux_at(name, d, aux)
        past = _aux_at(name, s[i - n][0], aux) if i >= n else None
    if now is None or past is None or past <= 0:
        return 0
    return 1 if now > past else 0


class _Held(int):
    """An EXPOSURE of exactly 1 that also remembers how many bars of a fixed
    hold are left. F10 / CL-09 (ledger addendum of 2026-10-12).

    THE DEFECT. `r_volume_spike` returned the countdown ITSELF as the position
    (`hold`, `hold - 1`, ... `1`). Every consumer reads a position as EXPOSURE:
    `single_returns` charges `cost / 2` whenever `positions[i] != held`, so a
    10-bar hold paid ten half-costs; the loop's turnover count (`nxt != pos`)
    counted every step as a flip; the timing test's `float(pos)` handed
    Masters' permutation a magnitude of 10, 9, ...; while `trades_for`, which
    reads truthiness, counted one round trip. Measured on SPY, BTC-USD and QQQ
    over the whole grid: 3,264 of the rule's 3,884 value changes (84%) changed
    no exposure, so cost and turnover were overstated about 6.3x. It is the
    only one of the 20 rules in `SINGLE` whose position left {0, 1}.

    THE FIX, AT THE SOURCE AND NOT AT ELEVEN CALL SITES. The rule API has one
    state channel — the position it is handed back — so the countdown rides on
    the position as an ATTRIBUTE while its integer VALUE is the exposure. `==`,
    `!=`, `bool()`, `float()`, `int()` and JSON all see 1, so every consumer is
    right with no change, and the exposure path is bit-for-bit the old
    `bool(pos)` path (the gate `scripts/mc_f10_cost_input.py` replays it).

    A caller that NORMALISES the position before handing it back (passes a
    plain `1`) has dropped the countdown; the rule then exits on the next bar
    rather than guessing a length. No caller in this tree does that, and
    `tests/test_volume_spike_exposure.py` walks them.
    """

    def __new__(cls, left: int):
        obj = int.__new__(cls, 1)
        obj.left = int(left)
        return obj

    def __reduce__(self):
        return (_Held, (self.left,))

    def __repr__(self):
        return f"_Held(left={self.left})"


def r_volume_spike(s, i, p, pos):
    """Enter on a volume spike confirming a move. **THE THRESHOLD IS THE
    STRATEGY.**

    THE GAP THIS CLOSES. S257 states its mechanism completely — "3x volume
    spike confirms conviction behind a move; enter with it" — and was recorded
    as having no entry rule, because no implemented rule could read volume at
    all. The multiple is the spec's own; only the EXIT is supplied here, which
    is the same act E15a already performs for every stated family.

    R1 — BASIS: the 3x multiple is **stated in the spec**. The exit is
    **CONVENTION**: a fixed holding horizon, because the spec names no exit
    and a volume spike is a point event with no natural end condition.
    """
    aux = load_aux()
    mult, look, hold = p["mult"], p["look"], p["hold"]
    vol = aux.get(f"vol.{p['ticker']}")
    if not vol or i < look + 1:
        return 0
    d = s[i][0]
    v = vol.get(d)
    if v is None:
        return pos
    hist = [vol[s[j][0]] for j in range(i - look, i) if vol.get(s[j][0])]
    if len(hist) < look // 2:
        return 0
    avg = sum(hist) / len(hist)
    # **THE MOVE'S DIRECTION MATTERS.** "Confirms conviction behind a move"
    # is directional; a spike on a down day confirms selling. Entering on
    # either would test volume alone, which is a different strategy.
    up = s[i][1] > s[i - 1][1]
    if not pos and up and avg > 0 and v >= mult * avg:
        # F10 / CL-09: exposure 1, the hold length carried beside it (`_Held`)
        return _Held(hold)
    if pos:
        left = getattr(pos, "left", 1)
        return _Held(left - 1) if left > 1 else 0
    return 0


def r_lead_lag(s, i, p, pos):
    """Enter this asset after a LEADING asset has moved. **The signal is
    another instrument's price, not this one's.**

    THE GAP THIS CLOSES. S147 exploits BTC -> ETH -> alt propagation. No
    implemented rule could read a second instrument, so a strategy whose whole
    content is the relationship between two series had nowhere to live.

    **STATED GAP: TWO LINKS, NOT THREE.** The spec names a BTC -> ETH -> alt
    chain; the estate prices BTC, ETH and SOL, so the chain is tested one hop
    at a time rather than as a propagating sequence.
    """
    aux = load_aux()
    lead = aux.get(f"px.{p['leader']}")
    n, thr = p["N"], p["threshold"]
    if not lead or i < n:
        return 0
    d, then = s[i][0], s[i - n][0]
    a, b = lead.get(d), lead.get(then)
    if a is None or b is None or b <= 0:
        return pos
    move = a / b - 1.0
    if not pos and move >= thr:
        return 1
    if pos and move <= 0:
        return 0
    return pos


def r_divergence(s, i, p, pos):
    """Price at a local low while VOLATILITY is falling — seller exhaustion.

    THE GAP THIS CLOSES. S266 flags exhaustion when price prints new local
    lows on falling volatility. Its stated mechanism is a DIVERGENCE between
    two series computed from one price history, which no implemented rule
    expressed: `stretch_reversion` reads distance from a mean and is blind to
    whether volatility is confirming or contradicting the move.
    """
    n, v = p["N"], p["vol_window"]
    if i < n + v + 1:
        return 0
    lows = [x for _, x in s[i - n:i]]
    at_low = s[i][1] <= min(lows)
    now = _sd(s, i, v)
    before = _sd(s, i - v, v)
    if now is None or before is None:
        return 0
    falling = now < before
    if not pos and at_low and falling:
        return 1
    if pos and s[i][1] >= sum(x for _, x in s[i - n:i]) / n:
        return 0
    return pos


def r_dead_cat(s, i, p, pos):
    """A sharp decline, then a partial bounce — and the bounce is FADED.

    THE GAP THIS CLOSES. S068 states its mechanism completely: 'fade a
    dead-cat bounce after a sharp decline (continuation down)'. It was
    recorded as having no mechanism because no implemented rule expressed a
    SEQUENCE — decline, then bounce, then act — and `stretch_reversion` buys
    the dip rather than fading the recovery from it.

    **THIS IS A LONG-ONLY ESTATE, AND FADING IS SHORTING.** The stated trade
    cannot be taken. What is testable is the position the fade implies: BE
    FLAT, and specifically be flat where a naive dip-buyer would be long. So
    the rule returns 0 through the bounce and 1 only once price has recovered
    past its pre-decline level — the continuation-down thesis failing.

    **That is a WEAKER and DIFFERENT test than the spec describes**, and it is
    stated rather than presented as the strategy. A short-enabled estate would
    test the fade directly.
    """
    n, drop, bounce = p["N"], p["drop"], p["bounce"]
    if i < 2 * n:
        return 0
    peak = max(v for _, v in s[i - 2 * n:i - n])
    trough = min(v for _, v in s[i - n:i])
    if peak <= 0 or trough <= 0:
        return 0
    fell = (peak - trough) / peak
    px = s[i][1]
    if fell < drop:
        return pos
    recovered = (px - trough) / max(peak - trough, 1e-9)
    if not pos and recovered >= 1.0:
        return 1                      # the decline was undone; thesis failed
    if pos and px < trough:
        return 0
    if recovered >= bounce and recovered < 1.0:
        return 0                      # inside the bounce — the fade zone
    return pos


def r_martingale_dca(s, i, p, pos):
    """Baseline buy, then larger buys at successively deeper drawdowns.

    THE GAP THIS CLOSES. S268 states its mechanism completely — 'after a
    baseline buy, set successively larger safety-order limits' — and had no
    implemented home because every rule in this runner is LONG/FLAT and this
    one SCALES.

    **THE SCALING IS THE STRATEGY AND THIS RUNNER CANNOT EXPRESS IT.** E13
    sizing is `full, single position` because the regime-sizing multipliers
    are unmade (2026-08-19). So the position returned is binary: in once the
    baseline triggers, out at the take-profit. **The martingale ladder — the
    thing that makes it a martingale — is NOT TESTED.**

    Recorded as an approximation, and a severe one. The risk profile of a
    martingale is dominated by the ladder, so a binary version says almost
    nothing about the strategy's actual drawdown behaviour. It is run because
    the entry and exit ARE specified; the sizing is what is missing.
    """
    step, take = p["step"], p["take"]
    if i < 1:
        return 0
    px = s[i][1]
    if not pos:
        return 1
    # Entry price is unavailable in this interface, so the take-profit is
    # measured against the recent trough — a proxy, and named as one.
    look = p.get("look", 63)
    if i < look:
        return pos
    trough = min(v for _, v in s[i - look:i + 1])
    if trough > 0 and (px - trough) / trough >= take:
        return 0
    return pos


def r_aux_extreme(s, i, p, pos):
    """Enter when an AUXILIARY series hits a panic extreme; exit on reversion.

    THE GAP THIS CLOSES. S012 is the Arms Index (TRIN) at a panic extreme
    signalling oversold internals. TRIN is a ratio of four market-internal
    numbers and no price series supplies any of them; the strategy had been
    labelled as waiting on data that turned out to be a fetch away.

    **THE THRESHOLD IS A PERCENTILE OF THE SERIES' OWN TRAILING HISTORY, NOT
    AN ABSOLUTE.** A fixed TRIN of 2.0 means different things in different
    volatility eras, and an absolute cut would be a parameter chosen with
    hindsight about which eras mattered. The percentile is computed from bars
    strictly BEFORE the current one — the same causality rule as
    `filtered_labels`, and for the same reason.
    """
    aux = load_aux()
    name, look, pct = p["series"], p["look"], p["pct"]
    ser = aux.get(name)
    if not ser or i < 1:
        return 0
    d, prev = s[i][0], s[i - 1][0]
    now = ser.get(d)
    if now is None:
        return pos
    hist = sorted(v for k, v in ser.items() if k < d)[-look:] \
        if look else sorted(v for k, v in ser.items() if k < d)
    if len(hist) < 100:
        return 0
    hist.sort()
    high = hist[min(int(len(hist) * pct), len(hist) - 1)]
    med = hist[len(hist) // 2]
    if not pos and now >= high:
        return 1
    if pos and now <= med:
        return 0
    return pos


#: F158 / CL-655: the VRP paths `_vrp_path` holds, keyed by `id(s)` through
#: `_series_slot`. Each entry holds its series, and per VIX column name the
#: VIX dict and the path built from the two of them.
_VRP_CACHE: dict = {}

#: F158 / CL-655: how many distinct series `_vrp_path` keeps. CHOSEN A
#: PRIORI, on `EMA_CACHE_SERIES`' reasoning: one judge walk reads one series,
#: and the family's scope admits three indices, so a handful covers every hit
#: the cache exists for. A miss recomputes the same path, so the number
#: decides nothing and only bounds memory in a standing loop.
VRP_CACHE_SERIES = 32


def _series_slot(cache, s, limit):
    """The per-series slot of an id-keyed derived-value cache: a dict served
    ONLY for the same list object, with its length and both endpoints
    unchanged. Anything else gets a fresh slot.

    **CL-297's rule, in one place.** `_ema` and `_vrp_path` both derive a
    whole path from a series and read it once per bar, so each needs a
    cache. Each cache must also be keyed on the SERIES and not on an address
    or a span. An entry keeps a reference to its series, so the id cannot be
    recycled while the entry lives (Python's `id()`: *"Two objects with
    non-overlapping lifetimes may have the same id() value"*). It is served
    only to that object. Two different series of one span, or an id reused
    after a free, therefore never share a slot. At most `limit` series are
    kept, oldest out first.

    **The limit, stated:** an interior bar rewritten IN PLACE in a list
    already cached is not seen. No caller in the tree does that; every reader
    builds a new list. A per-call digest would see it, at O(len) on every bar
    (`research/R-CL655-vrp-path-key.md` section 7, D2)."""
    ent = cache.get(id(s))
    if (ent is None or ent[0] is not s or ent[1] != len(s)
            or (s and (ent[2] != s[0] or ent[3] != s[-1]))):
        ent = (s, len(s), s[0] if s else None, s[-1] if s else None, {})
        cache.pop(id(s), None)
        while len(cache) >= limit:
            cache.pop(next(iter(cache)))
        cache[id(s)] = ent
    return ent[4]


def _vrp_path(s, p):
    """VRP_t = VIX_{t-1}^2 / 12 - RV_t, both in monthly %^2 (Bollerslev,
    Tauchen & Zhou 2009, eq. 2's units). RV_t is the sum of the last 21
    squared daily log returns x 100^2 of THIS instrument — coarser than BTZ's
    five-minute realised variance, and stated. The VIX is the PREVIOUS day's:
    it closes after the instrument's own close.

    **F158 / CL-655 (session A9, 2026-11-11): THE CACHE HOLDS WHAT THE PATH
    WAS COMPUTED FROM.** It was keyed on `(first date, last date, bar count,
    VIX name)`. Two indices cut to one window share that key: SPUS.US and
    HLAL.US on 2019-12-18..2026-11-10 have 1,733 bars each on identical
    dates. The second was then served the first's realised variance, which
    was wrong on 1,712 of 1,733 bars and flipped 61 of 1,481 positions.

    The path is now served only for the same series OBJECT (`_series_slot`)
    and the same VIX dict OBJECT that the store holds now. `register_aux`
    stores a copy, and a renewal of the store from its files (F14 / CL-10)
    builds new dicts and drops every registered series. Either one is
    therefore a miss, even where nobody cleared the cache. A hit reads the
    store as it stands and never stats its files (`load_aux` costs ~115 us a
    call, more than the rule's own bar). A miss calls `load_aux`, as before.
    **The limit:** a VIX dict edited IN PLACE is not seen. The store's
    writers never do that."""
    s = _base_of(s)        # F199 / CL-851: a DECLARED whole-series reader (causal, proven)
    name = p.get("vix", "vix")
    slot = _series_slot(_VRP_CACHE, s, VRP_CACHE_SERIES)
    hit = slot.get(name)
    if hit is not None and hit[0] is _AUX.get(name):
        return hit[1]
    aux = load_aux()
    vix_ser = aux.get(name)
    sq = [0.0] + [(100.0 * math.log(s[j][1] / s[j - 1][1])) ** 2
                  for j in range(1, len(s))]
    out = [None] * len(s)
    acc = 0.0
    for j in range(len(s)):
        acc += sq[j]
        if j >= 21:
            acc -= sq[j - 21]
        if j < 21:
            continue
        vix = _aux_before(name, s[j][0], aux)
        if vix is not None and vix > 0:
            out[j] = vix * vix / 12.0 - acc
    slot[name] = (vix_ser, out)
    return out


def r_vrp_timing(s, i, p, pos):
    """Long an equity INDEX while the variance risk premium is WIDE.

    THE GAP THIS CLOSES (F04, CL-23 ruled 2026-10-12, ledger addendum 665).
    The volatility risk premium sat in the known-knowns inventory on a family
    with no convention, so it fed SPEC SILENT forever. Ruled: *"a spot timing
    rule on an index, long only when the implied-minus-realised gap is
    wide"*; reading the VIX as information is ruled the same day (an
    options-derived index read, never traded).

    R1 — BASIS. The premium's definition and its quarterly horizon are
    PRIMARY-SOURCED: BTZ 2009 (quarterly t 2.86); Bollerslev, Marrone, Xu &
    Zhou 2014 (seven countries, peak near four months). "Wide" is CHOSEN A
    PRIORI as above its own trailing median over `look` bars: no primary
    source uses a threshold (they regress on the level), so this is grade E
    and the bar decides. AGAINST: Pyun 2019 (JFE) — out-of-sample R2 -0.8% to
    5.2%, not significant unless scaled by a variance beta. The hold is the
    horizon: a fixed `hold` bars, then re-read.
    """
    if pos:
        left = getattr(pos, "left", 1)
        return _Held(left - 1) if left > 1 else 0
    look, hold = p["look"], p["hold"]
    path = _vrp_path(s, p)
    now = path[i]
    if now is None or i < look + 21:
        return 0
    hist = sorted(v for v in path[i - look:i] if v is not None)
    if len(hist) < look // 2:
        return 0
    med = hist[len(hist) // 2]
    return _Held(hold) if now > med else 0


def r_low_vol_rank(s, i, p, pos):
    """Hold the instrument while it ranks among the LEAST volatile of its
    Sharia-PASS peers; re-ranked at each month's first bar.

    THE GAP THIS CLOSES (F04, CL-23 ruled 2026-10-12). Low volatility sat in
    the known-knowns inventory on a basket-weighting family no single route
    reaches. Ruled: *"a long-only ranking over Sharia-PASS instruments"*.
    The ranking is a panel built ONCE per sweep from the PASS peers' own
    daily closes (`research/family_scope.low_vol_membership`, causal: a
    date's rank uses returns up to that date) and registered under
    `lvrank.<ticker>.<N>`.

    R1 — BASIS. Trailing volatility, bottom quintile, monthly rebalance:
    PRIMARY-SOURCED, Baker, Bradley & Wurgler 2011 (quintiles, monthly) and
    Blitz & van Vliet 2007 (deciles). The 252-day window is CHOSEN A PRIORI
    (theirs are 36-60 months on monthly data; the estate's shortest PASS
    histories are a few years). AGAINST: Novy-Marx 2014 and Fama-French 2016
    (profitability and value exposure); Liu, Tsyvinski & Wu 2022 in crypto.
    """
    d = s[i][0]
    if i > 0 and s[i - 1][0][:7] == d[:7]:
        return pos                              # rebalance at month turn only
    member = load_aux().get(f"lvrank.{p['ticker']}.{p['N']}")
    if not member:
        return 0
    return 1 if member.get(d) == 1 else 0


_EVENT_CHANGES = None


def _event_changes():
    """The index change log, fetched once per process."""
    global _EVENT_CHANGES
    if _EVENT_CHANGES is None:
        from adaptive_apex.data_vendors import index_membership as _M
        try:
            _EVENT_CHANGES = _M.fetch_changes()
        except Exception:  # noqa: BLE001
            _EVENT_CHANGES = []
    return _EVENT_CHANGES


def event_window(per, params, cost) -> list:
    """**THE ELEVENTH FAMILY. Ruled by Hussain, 2026-08-25.**

    E15a carried ten families and every one of them reads a CONTINUOUS PRICE
    SERIES and derives a position per bar. Six strategies trade around DATED
    EVENTS — index additions and deletions, rebalance flows, new listings —
    and that is a different shape, not a variation on the ten. Wedging
    index-add front-running into `breakout` is precisely what produced the
    74-collapse.

    The amendment was taken rather than worked around because the evidence
    already existed: **S210 was tested on 2026-08-24 with 261 events and a
    candidate pre-registered from Shleifer (1986)**, and died at KC4
    (p=0.1453) rather than at the framework. A framework that cannot express
    a strategy it has already measured is the thing that needs changing.

    THE SHAPE
    =========
    Hold the traded instrument for `hold` bars starting `offset` bars from
    each event date. `offset=-5` is the front-run the specs name in their own
    titles; `offset=0` enters on the event.

    **THIS IS AN INDEX-LEVEL PROXY AND THAT IS THE CENTRAL LIMITATION.** The
    strategies are about the ADDED NAME — the stock being forced into index
    portfolios — and the estate prices the INDEX, not each added constituent
    on its own event window. So this measures whether the index moves around
    membership changes, which is a far weaker claim than the strategies make
    and is a different question. Stated, not approximated silently.

    **EFFECTIVE DATES, NOT ANNOUNCEMENT DATES.** `index_membership` supplies
    the date a change took effect. Front-running "T-5 ahead of forced demand"
    needs the ANNOUNCEMENT, which typically precedes the effective date by
    days and is not in this source. An offset measured from the effective date
    is therefore NOT the front-run the spec describes.
    """
    kind, offset, hold = params["kind"], params["offset"], params["hold"]
    ticker = next(iter(per))
    s = per[ticker]
    pos_of = {d: i for i, (d, _) in enumerate(s)}
    dates = sorted(pos_of)

    # **FETCHED ONCE, NOT ONCE PER CONFIGURATION.** The first version called
    # the vendor inside every grid evaluation — eighteen network round-trips
    # for one sweep — and the later calls came back empty under rate limiting.
    # That produced ZERO-LENGTH series for some configurations and non-zero
    # for others, which is the same misalignment `hansen_spa` refuses: a
    # comparison across configurations that do not span the same periods.
    changes = _event_changes()
    if not changes:
        return []
    events = []
    for c in changes:
        if kind == "add" and not getattr(c, "added", None):
            continue
        if kind == "remove" and not getattr(c, "removed", None):
            continue
        eff = getattr(c, "effective", None)
        if not eff:
            continue
        # Nearest TRADING day at or after the effective date. Never before —
        # that would enter on information not yet effective.
        nxt = [d for d in dates if d >= eff]
        if nxt:
            events.append(pos_of[nxt[0]])
    if not events:
        return []

    inside = set()
    for e in events:
        start = e + offset
        for k in range(start, start + hold):
            if 0 <= k < len(s):
                inside.add(k)

    out, held = [], False
    for i in range(WARMUP, len(s)):
        now = i in inside
        day = math.log(s[i][1] / s[i - 1][1]) if held else 0.0
        if now != held:
            day -= cost / 2
        held = now
        out.append(day)
    return out


def ratio_rotation(per, params, cost) -> list:
    """E15a's `ratio` convention. **Ruled by Hussain, 2026-08-25.**

    THE GAP THIS CLOSES. Four strategies name both legs of a ratio and none
    names a DESTINATION — "rotate accordingly" is as specific as they get.
    E15a deliberately left `ratio` without a convention on ratification, so
    the field was blank and the strategies unrunnable.

    THE METHOD, AND WHERE IT COMES FROM
    ====================================
    R1 — BASIS: **primary source cited.** Gatev, Goetzmann & Rouwenhorst
    (2006), *Pairs Trading: Performance of a Relative-Value Arbitrage Rule* —
    the distance method, which standardises the spread and trades its
    extremes. Entry thresholds of 1.5, 2.0 and 2.5 standard deviations are the
    conventional grid across that literature; 2.0 is the most-cited default
    and is the candidate here. Exit on reversion toward the mean is Gatev's
    own rule.

    **THE RATIO IS TAKEN IN LOGS.** A price ratio is bounded below by zero and
    unbounded above, so its distribution is skewed and a z-score computed on
    the raw ratio is not symmetric between "A is cheap" and "A is rich". The
    log ratio is.

    **THE WINDOW IS TRAILING AND STRICTLY BACKWARD.** The mean and standard
    deviation come from bars before the current one — the same causality rule
    as `filtered_labels`, and for the same reason.

    THE SUBSTITUTION, WHICH IS NOT SMALL
    =====================================
    **PAIRS TRADING IS LONG-SHORT AND THIS ESTATE IS LONG-ONLY.** Gatev's rule
    opens a long in the cheap leg and a SHORT in the rich one; the spread is
    the return, and it is close to market-neutral. The published Sharpe ratios
    for this family — 0.4 to 0.6 for equity pairs, and 0.68 to 0.73 in the
    recent gold/silver work — are for that spread.

    What is testable here is a ROTATION: hold the cheap leg, and hold the
    other leg when the ratio inverts. That is a different object. It carries
    full directional exposure to whichever metal it holds, so its return is
    dominated by the commodity's own trend rather than by the convergence the
    strategy is about. **A result here is not evidence for or against pairs
    trading in these assets.**

    Hysteresis is deliberate: between the thresholds the last leg is held
    rather than flipping at the mean. Flipping at z=0 in a long-only rotation
    doubles the turnover and captures none of the convergence, because there
    is no short leg for the convergence to accrue to.
    """
    a, b = params["legs"]
    look, entry = params["look"], params["entry"]
    idx = {t: {d: i for i, (d, _) in enumerate(s)} for t, s in per.items()}
    if a not in per or b not in per:
        return []
    bars = sorted(set(idx[a]) & set(idx[b]))
    out, held = [], None
    for j in range(WARMUP, len(bars)):
        d, prev = bars[j], bars[j - 1]
        # **EVERY CONFIGURATION MUST COVER THE SAME PERIODS.** Skipping a bar
        # when the lookback is unavailable makes the series LENGTH depend on
        # `look`, so a 504-bar config and a 126-bar config span different
        # windows and Hansen's SPA is then comparing windows rather than
        # models. `hansen_spa` refuses that outright — it caught this on the
        # 2026-08-25 run. Flat is emitted instead: no signal, no position.
        if j < look:
            out.append(0.0)
            continue
        hist = []
        for k in range(j - look, j):          # strictly before today
            dk = bars[k]
            pa, pb = per[a][idx[a][dk]][1], per[b][idx[b][dk]][1]
            if pa > 0 and pb > 0:
                hist.append(math.log(pa / pb))
        if len(hist) < look // 2:
            out.append(0.0)
            continue
        mu = sum(hist) / len(hist)
        sd = (sum((x - mu) ** 2 for x in hist) / (len(hist) - 1)) ** 0.5
        pa, pb = per[a][idx[a][d]][1], per[b][idx[b][d]][1]
        if sd <= 0 or pa <= 0 or pb <= 0:
            out.append(0.0)
            continue
        z = (math.log(pa / pb) - mu) / sd
        new = held
        if z <= -entry:
            new = a          # A cheap relative to B
        elif z >= entry:
            new = b          # A rich; B is the cheap leg
        day = 0.0
        if held is not None:
            i0, i1 = idx[held].get(prev), idx[held].get(d)
            if i0 is not None and i1 is not None:
                day = math.log(per[held][i1][1] / per[held][i0][1])
        if new != held and held is not None:
            day -= cost / 2
        held = new
        out.append(day)
    return out


def xs_aux_momentum(per, params, cost) -> list:
    """Rotate into the asset whose AUXILIARY series is growing fastest.

    THE GAP THIS CLOSES. S146 rotates into the Layer-1 currency seeing
    liquidity inflows — TVL momentum, not price momentum. Ranking on price
    would be a different strategy that happens to trade the same assets.

    **STATED GAP: TWO CHAINS.** DefiLlama serves TVL for Ethereum and Solana
    here; bitcoin has no meaningful TVL and is excluded rather than given a
    zero, which would rank it last by construction. "Rotate among Layer-1
    tokens" over two candidates is a thin cross-section and is a weaker test
    than the spec describes.
    """
    aux = load_aux()
    n, k = params["N"], params["K"]
    tvl_of = params["map"]
    idx = {t: {d: i for i, (d, _) in enumerate(s)} for t, s in per.items()}
    bars = sorted({d for s in per.values() for d, _ in s})
    out, held = [], set()
    for j in range(WARMUP, len(bars)):
        d, prev = bars[j], bars[j - 1]
        scored = []
        for t in per:
            name = tvl_of.get(t)
            if not name or j < n:
                continue
            now = _aux_at(name, d, aux)
            was = _aux_at(name, bars[j - n], aux)
            if now is None or was is None or was <= 0:
                continue
            scored.append((now / was - 1.0, t))
        if not scored:
            out.append(0.0)      # same alignment rule as ratio_rotation
            continue
        scored.sort(reverse=True)
        new = {t for _, t in scored[:k]}
        day = 0.0
        for t in held:
            a, b = idx[t].get(d), idx[t].get(prev)
            if a is not None and b is not None:
                day += math.log(per[t][a][1] / per[t][b][1]) / max(len(held), 1)
        day -= (len(new ^ held) / max(len(new | held), 1)) * cost / 2
        held = new
        out.append(day)
    return out


def _sd(s, i, n):
    """Sample standard deviation of the last `n` closes. None where short."""
    if i < n:
        return None
    w = [v for _, v in s[i - n + 1:i + 1]]
    m = sum(w) / len(w)
    return (sum((x - m) ** 2 for x in w) / (len(w) - 1)) ** 0.5


#: F118 / CL-1021: each window's (sample sd, sum) by the window's own VALUES.
#: A pure function of the key, so it holds across bars, members and series and
#: can never answer for a window it was not given; never `base_of` (the
#: stepping view's two declared caches stay two). Cleared whole at the cap.
_BOLLINGER_WINDOW_STATS: dict = {}
_BOLLINGER_WINDOW_CAP = 65536


def _bollinger_window_stats(w: tuple):
    """`_sd`'s arithmetic and the moving mean's sum over one window, exactly as
    `_sd` and `r_bollinger_squeeze` wrote them, memoised by value."""
    got = _BOLLINGER_WINDOW_STATS.get(w)
    if got is None:
        m = sum(w) / len(w)
        got = ((sum((x - m) ** 2 for x in w) / (len(w) - 1)) ** 0.5, sum(w))
        if len(_BOLLINGER_WINDOW_STATS) >= _BOLLINGER_WINDOW_CAP:
            _BOLLINGER_WINDOW_STATS.clear()
        _BOLLINGER_WINDOW_STATS[w] = got
    return got


def r_bollinger_squeeze(s, i, p, pos):
    """**A SQUEEZE IS THE CONTRACTION, NOT THE BREAKOUT.**

    THE GAP THIS CLOSES. S022 specifies 'volatility squeeze (narrow bands)
    PRECEDES expansion; trade the breakout direction' and was blocked on
    'options' — a label naming data it never reads. Its convention-filled rule
    was Donchian, which detects the breakout and is blind to the contraction
    that qualifies it. Every N-bar high would have counted, squeeze or not.

    Band width is `2k*sd(N)/SMA(N)`, normalised so it is comparable across
    price levels. The squeeze condition is that width sits in the lowest
    `pct` of its own trailing year — a percentile of itself rather than an
    absolute threshold, because a fixed width means different things on BTC
    and on IEF.
    """
    n, k, pct = p["N"], p["k"], p["pct"]
    if i < n + 252:
        return 0
    sd = _sd(s, i, n)
    if sd is None:
        return 0
    ma = sum(v for _, v in s[i - n + 1:i + 1]) / n
    if ma <= 0:
        return 0
    width = 2 * k * sd / ma
    # *(2026-12-03, F118 / CL-1021, session A7:)* the trailing year is read
    # through the view ONCE per decision, and each window's (sd, sum) once per
    # distinct window, by `_bollinger_window_stats`: the identical expressions,
    # so every position is bit for bit the loop's below, kept struck:
    # ~~for j in range(i - 252, i):~~
    # ~~    d = _sd(s, j, n)~~
    # ~~    m2 = sum(v for _, v in s[j - n + 1:j + 1]) / n if j >= n else 0~~
    # ~~    if d is not None and m2 > 0:~~
    # ~~        hist.append(2 * k * d / m2)~~
    # (`i >= n + 252` here, so every j has a full window and `_sd` is never None.)
    lo = i - 252 - n + 1
    closes = [v for _, v in s[lo:i]]
    hist = []
    for j in range(i - 252, i):
        d, total = _bollinger_window_stats(tuple(closes[j - n + 1 - lo:j + 1 - lo]))
        m2 = total / n
        if m2 > 0:
            hist.append(2 * k * d / m2)
    if len(hist) < 100:
        return 0
    hist.sort()
    squeezed = width <= hist[int(len(hist) * pct)]
    upper = ma + k * sd
    if not pos and squeezed and s[i][1] > upper:
        return 1
    if pos and s[i][1] < ma:
        return 0
    return pos


def r_macd(s, i, p, pos):
    """MACD line above its signal line. **A DIFFERENCE OF TWO EMAs, NOT A
    TRAILING RETURN.**

    THE GAP THIS CLOSES. S166 was blocked on 'options' and its convention rule
    was `rank on trailing return`. MACD is a momentum OSCILLATOR — it turns on
    the fast EMA pulling away from the slow one, which can happen while the
    trailing return is negative, and can fail to happen while it is positive.

    THE SIGNAL LINE IS A SIMPLE MOVING AVERAGE of the last `signal` MACD values
    (F67 / CL-1132, stated 2026-12-21). That is a platform convention
    (MetaTrader 5's MACD), NOT the exponential signal line of the peer-reviewed
    tests (Chong, Ng & Liew 2014) or, as reported, of Appel; the family's own
    hypothesis names "Appel's MACD" and no signal form. Behaviour is unchanged:
    switching would move a live paper leg on about 7.5% of bars with no ruling
    to stand on (research/R-CL1131-library-rule-fidelity.md 1.3, 3.6 item 2).
    """
    f, sl, sig = p["fast"], p["slow"], p["signal"]
    if i < sl + sig + 1:
        return 0
    ef, es = _ema(s, i, f), _ema(s, i, sl)
    if ef is None or es is None:
        return 0
    macd_now = ef - es
    hist = []
    for j in range(i - sig + 1, i + 1):
        a, b = _ema(s, j, f), _ema(s, j, sl)
        if a is None or b is None:
            return 0
        hist.append(a - b)
    signal = sum(hist) / len(hist)
    return 1 if macd_now > signal else 0


def r_hull_ma(s, i, p, pos):
    """Hull MA slope positive. **THE HULL IS A SPECIFIC CONSTRUCTION.**

    THE GAP THIS CLOSES. S125 was blocked on 'fundamentals' and reads none.
    HMA(n) = WMA(2*WMA(n/2) - WMA(n), sqrt(n)) — Hull (2005). Its whole point
    is reduced lag, so approximating it with an SMA would remove the property
    the strategy is named for.
    """
    n = p["N"]
    half, root = max(int(n / 2), 1), max(int(n ** 0.5), 1)
    if i < n + root + 2:
        return 0

    def wma(idx, w):
        if idx < w - 1:
            return None
        vals = [v for _, v in s[idx - w + 1:idx + 1]]
        den = w * (w + 1) / 2
        return sum((j + 1) * v for j, v in enumerate(vals)) / den

    def hma(idx):
        a, b = wma(idx, half), wma(idx, n)
        if a is None or b is None:
            return None
        raw = [None] * root
        for t in range(root):
            aa, bb = wma(idx - root + 1 + t, half), wma(idx - root + 1 + t, n)
            if aa is None or bb is None:
                return None
            raw[t] = 2 * aa - bb
        den = root * (root + 1) / 2
        return sum((j + 1) * v for j, v in enumerate(raw)) / den

    now, prev = hma(i), hma(i - 1)
    if now is None or prev is None:
        return 0
    return 1 if now > prev else 0


def r_log_corridor(s, i, p, pos):
    """Position within a fitted LOG-LINEAR regression channel.

    THE GAP THIS CLOSES. S271 specifies 'logarithmic-regression corridors ...
    scaling down buying near the top of the log channel' and was blocked on
    'fundamentals; on-chain'. It reads neither. A log corridor is an
    ordinary-least-squares fit of log(price) on time, with bands at a multiple
    of the residual standard deviation — a fundamentally different object from
    the N-bar extreme its convention rule used.

    **LONG/FLAT, NOT SCALED.** The spec scales buying by corridor position;
    E13 sizing is `full, single position` because the regime-sizing
    multipliers are unmade (2026-08-19). So this enters below the lower band
    and exits above the upper — the direction of the stated rule at a sizing
    granularity the estate has not ruled. Stated, not silently simplified.
    """
    n, k = p["N"], p["k"]
    if i < n:
        return 0
    ys = []
    for j in range(i - n + 1, i + 1):
        v = s[j][1]
        if v <= 0:
            return 0
        ys.append(math.log(v))
    xs = list(range(len(ys)))
    mx = sum(xs) / len(xs)
    my = sum(ys) / len(ys)
    den = sum((x - mx) ** 2 for x in xs)
    if den <= 0:
        return 0
    beta = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / den
    alpha = my - beta * mx
    resid = [y - (alpha + beta * x) for x, y in zip(xs, ys)]
    sd = (sum(r * r for r in resid) / (len(resid) - 2)) ** 0.5
    if sd <= 0:
        return 0
    z = resid[-1] / sd
    if not pos and z <= -k:
        return 1
    if pos and z >= k:
        return 0
    return pos


def r_vcp(s, i, p, pos):
    """Volatility contraction, then breakout. **VOLUME IS MISSING AND SAID.**

    THE GAP THIS CLOSES. S252 (Minervini VCP) was blocked on 'on-chain', which
    a 1990s equity chart technique does not read. Its convention rule was
    Donchian, blind to the contraction.

    **STATED GAP: Minervini's VCP requires VOLUME DRY-UP through each
    contraction, and the estate holds closes only.** This tests the price half
    — successively tighter ranges followed by a breakout — and is therefore a
    WEAKER test than the specification describes. It is not the same rule.
    """
    n, c = p["N"], p["contractions"]
    if i < n * (c + 1) + 1:
        return 0
    ranges = []
    for b in range(c):
        seg = s[i - n * (b + 1) + 1:i - n * b + 1]
        vals = [v for _, v in seg]
        ranges.append((max(vals) - min(vals)) / max(min(vals), 1e-9))
    # ranges[0] is the most recent block; each must be tighter than the one
    # before it in time, i.e. strictly increasing as we look further back.
    if not all(ranges[j] < ranges[j + 1] for j in range(len(ranges) - 1)):
        return 0
    hi = max(v for _, v in s[i - n + 1:i])
    if not pos and s[i][1] > hi:
        return 1
    if pos and s[i][1] < min(v for _, v in s[i - n + 1:i]):
        return 0
    return pos


def xs_low_vol(per, params, cost) -> list:
    """Hold the LOWEST-volatility names in the universe. Long/flat, equal
    weight, rebalanced when membership changes.

    THE GAP THIS CLOSES. S098 was blocked on 'options' and assigned VXX — a
    single volatility ETN, which is not a universe to rank. The low-volatility
    anomaly ranks a CROSS-SECTION by realised volatility and holds the calmest
    decile; it needs breadth, and the estate now holds 39 series.
    """
    n, k = params["N"], params["K"]
    idx = {t: {d: i for i, (d, _) in enumerate(s)} for t, s in per.items()}
    bars = sorted({d for s in per.values() for d, _ in s})
    out, held = [], set()
    for j in range(WARMUP, len(bars)):
        d, prev = bars[j], bars[j - 1]
        scored = []
        for t, s in per.items():
            i = idx[t].get(d)
            if i is None or i < n:
                continue
            rets = [math.log(s[m][1] / s[m - 1][1])
                    for m in range(i - n + 1, i + 1) if s[m - 1][1] > 0]
            if len(rets) < n // 2:
                continue
            mu = sum(rets) / len(rets)
            sd = (sum((r - mu) ** 2 for r in rets) / (len(rets) - 1)) ** 0.5
            scored.append((sd, t))
        if not scored:
            out.append(0.0)      # same alignment rule as ratio_rotation
            continue
        scored.sort()                      # lowest volatility first
        new = {t for _, t in scored[:k]}
        day = 0.0
        for t in held:
            i, q = idx[t].get(d), idx[t].get(prev)
            if i is not None and q is not None:
                day += math.log(per[t][i][1] / per[t][q][1]) / max(len(held), 1)
        day -= (len(new ^ held) / max(len(new | held), 1)) * cost / 2
        held = new
        out.append(day)
    return out


def _ema(s, i, n, cache={}):
    """EMA at bar `i`. Seeded on the first `n` bars' SMA, then recursive.

    **Seeding matters and is stated.** An EMA seeded on the first CLOSE
    instead of the first `n` closes carries that single price forward with
    weight (1-alpha)^k forever; on a 9-period EMA the difference is gone
    within a few dozen bars, on a 200-period one it is still visible hundreds
    of bars later. Seeded on the SMA, which is the convention Wilder and every
    charting package use.

    **F67 / CL-297 (ledger addendum of 2026-10-19): THE CACHE HOLDS THE SERIES
    IT COMPUTED FROM.** It was keyed on `(id(s), n)` alone, and CPython hands a
    freed list's id to the next list it allocates, so a later series could be
    served an EARLIER series' EMA: macd, and ma_crossover's EMA members, then
    decided on another instrument's prices. An entry now keeps a reference to
    its series, so the id cannot be recycled while the entry lives, and is
    served only to that same object with its length and both endpoints
    unchanged; anything else recomputes. A per-call digest of the whole series
    would cost O(len) on every one of the ~20 calls macd makes per bar, so
    identity plus the held reference is the content guarantee. **What it
    cannot see:** an interior bar rewritten in place in a list already cached
    — no caller in the tree does that; every reader builds a new list. The
    cache keeps at most `EMA_CACHE_SERIES` series, oldest out first, so a
    standing loop no longer grows it with every series it ever sees. The
    rule lives in `_series_slot`, shared with `_vrp_path` since F158 / CL-655.
    """
    s = _base_of(s)        # F199 / CL-851: a DECLARED whole-series reader (causal, proven)
    slot = _series_slot(cache, s, EMA_CACHE_SERIES)
    got = slot.get(n)
    if got is None:
        vals = [None] * len(s)
        if len(s) >= n:
            sma = sum(v for _, v in s[:n]) / n
            vals[n - 1] = sma
            a = 2.0 / (n + 1.0)
            for j in range(n, len(s)):
                vals[j] = a * s[j][1] + (1 - a) * vals[j - 1]
        slot[n] = vals
        got = vals
    return got[i] if i < len(got) else None


#: F67 / CL-297: how many distinct series `_ema` keeps. CHOSEN A PRIORI: one
#: judge call scores one instrument (a cross-sectional rule a few), so a
#: handful suffices for every hit the cache exists for; 32 leaves room for
#: callers that interleave instruments, and costs at most 32 series of memory.
EMA_CACHE_SERIES = 32


def r_ma_crossover(s, i, p, pos):
    """**FAST MA ABOVE SLOW MA — two lines, not price against one.**

    THE GAP THIS CLOSES. `r_ma_cross` (above) implements `close > SMA(N)`, a
    price-versus-average TREND FILTER. Four strategies in the library specify
    an actual CROSSOVER — S172 "50/200 golden cross", S171 "10x30",
    S242 "triple-EMA 9/21/55" — and all were run through the filter because
    the family classifier put them in `ma_cross` on the strength of the words
    "MA cross".

    A parameter fix would have made this worse, not better: setting S171's
    N to 10 gives `close > SMA(10)`, a clean number for a rule nobody wrote,
    and the record would then LOOK correct on inspection. That is MAF05's
    ruling in its subtler form — tested not as another strategy but as another
    KIND of rule.

    `mode` selects SMA or EMA because the specs do: S172 says SMA, S171 says
    "SMA/EMA", S242 says EMA. `third` supports the triple-EMA alignment, where
    the entry needs fast > mid > slow rather than one crossing.
    """
    fast, slow = p["fast"], p["slow"]
    third, mode = p.get("third"), p.get("mode", "sma")
    if i < max(slow, third or 0):
        return 0

    def line(n):
        if mode == "ema":
            return _ema(s, i, n)
        return sum(v for _, v in s[i - n:i]) / n

    f, sl = line(fast), line(slow)
    if f is None or sl is None:
        return 0
    if third:
        m = line(third)
        if m is None:
            return 0
        # Alignment, not a single cross: all three stacked in order.
        return 1 if (f > m > sl) else 0
    return 1 if f > sl else 0


def r_stoch_rsi(s, i, p, pos):
    """**STOCHASTIC RSI — the stochastic OF the RSI, not the RSI.**

    THE GAP THIS CLOSES. S226 specifies "StochRSI(14), oversold cross-up" and
    was run through `r_rsi`, plain Wilder RSI. They are different indicators
    with different distributions: RSI rarely reaches its extremes, while
    StochRSI ranges over the full 0-1 by construction because it rescales RSI
    against ITS OWN recent range. A 30/70 band on RSI and a 0.2/0.8 band on
    StochRSI are not the same threshold in different units — one fires a
    handful of times a year, the other constantly.

    Chande & Kroll (1994). Computed from the same Wilder RSI as `r_rsi` so the
    two share one definition rather than drifting apart.

    F67 / CL-1131 (R-CL1131-1, PROVISIONAL): the ENTRY is a form key. `entry`
    absent or "level" is the legacy form, entering on any bar K is below
    `lower` (in practice the bar K falls through it); "cross_up" enters only on
    the bar K crosses back UP through `lower` (K[i-1] < lower <= K[i]), the
    "oversold cross-up" S226 and the family's hypothesis state. A params block
    with no key reads the legacy form, so every frozen leg and judged row runs
    what it ran. The cross-up form reaches a spawn only through a ruled
    convention version (`config/family_conventions.yaml`), never by editing
    this book.
    """
    n, lo, hi = p["n"], p["lower"], p["upper"]
    entry = p.get("entry", "level")
    if entry not in ("level", "cross_up"):
        raise ValueError(f"stoch_rsi: unknown entry form {entry!r}")
    if i < 2 * n + (2 if entry == "cross_up" else 1):
        return 0

    def rsi_at(k):
        gains = losses = 0.0
        for j in range(k - n + 1, k + 1):
            d = s[j][1] - s[j - 1][1]
            gains += max(d, 0.0)
            losses += max(-d, 0.0)
        ag, al = gains / n, losses / n
        return 100.0 if al == 0 else 100.0 - 100.0 / (1.0 + ag / al)

    def k_at(t):
        window = [rsi_at(k) for k in range(t - n + 1, t + 1)]
        lowest, highest = min(window), max(window)
        if highest - lowest < 1e-12:
            # A flat RSI window makes the rescaling undefined. Held, not
            # guessed: defaulting to 0.5 would invent a mid-range reading.
            return None
        return (window[-1] - lowest) / (highest - lowest)

    k_val = k_at(i)
    if k_val is None:
        return pos
    if not pos and entry == "cross_up":
        k_prev = k_at(i - 1)
        return 1 if (k_prev is not None and k_prev < lo <= k_val) else 0
    if not pos and k_val < lo:
        return 1
    if pos and k_val > hi:
        return 0
    return pos


def r_rsi(s, i, p, pos):
    """~~**Wilder's RSI, and the smoothing is the point.** A simple average of
    gains and losses is a different indicator that happens to share a name;
    Wilder (1978) uses a running smoothed average, and the 30/70 lines are
    calibrated to it.~~

    *Struck 2026-11-03 (CL-485, R-CL485-1, RULED by Hussain, option b, ledger
    addendum 1030):* the claim was false of the code. This IS **Cutler's RSI**:
    the simple n-bar average of gains over the simple n-bar average of losses,
    the window ending at bar `i`. It is the form every `rsi_reversion` verdict
    was judged on, and the one the family keeps. Cutler's form exists to remove
    Wilder's start-point dependence: a smoothed average depends on where it was
    seeded, and a simple one does not. Measured in the CL-485 research
    (`research/R-CL485-rsi-form.md`), neither form earns more than the other
    within noise on this family. Wilder's form trades 2 to 7 times less at the
    same lines. No Wilder variant of `rsi_reversion` is admitted.
    `rsi2_trend` keeps Wilder's form (`_wilder_rsi`), as published.
    `tests/test_cl485_rsi_form.py` pins this docstring to the arithmetic, so
    the two cannot drift apart again."""
    n, lo, hi = p["n"], p["lower"], p["upper"]
    if i < n + 1:
        return 0
    gains = losses = 0.0
    for j in range(i - n + 1, i + 1):
        d = s[j][1] - s[j - 1][1]
        gains += max(d, 0.0)
        losses += max(-d, 0.0)
    ag, al = gains / n, losses / n
    if al == 0:
        rsi = 100.0
    else:
        rsi = 100.0 - 100.0 / (1.0 + ag / al)
    if not pos and rsi < lo:
        return 1
    if pos and rsi > hi:
        return 0
    return pos


# ── CL-473 (F04, 2026-11-02): the swing horizon and its trend filter ─────────
#
# THE GAP (R3). Every rule above runs at its published anchor speed or slower.
# On daily bars no cell had tested a 1-to-10-day hold, and no rule could carry a
# trend filter, because the filter was not an element any rule had.
# `_trend_ok` IS that element: a long-horizon state read beside a short-horizon
# entry. Its `trend` parameter set to 0 switches it off, so each family's grid
# carries the filtered and the unfiltered arm and the SPA pool counts both.
# Nagel (2012, RFS) puts reversal's largest returns in high-VIX states, which
# the filter excludes. Whether the filter adds return is therefore a measured
# question, not an assumption (research/R-CL473-swing-horizon.md).
#
# The rule reads (date, close) only. The day's range is REFUSED as an input
# (R-CL473-2): an IBS entry was not knowable at the closing-auction order
# cutoff on 35% of its entry days, against 14% for RSI(2) and 11% for
# stretch_reversion, measured on the estate's own 15-minute series
# (artifacts/cl473_swing_families_2026-11-02/). Double 7s was built, measured
# and REFUSED: addendum 533 R2's breadth conjunct reads +0.18 effective bets
# against the ruled 0.5; its reference form is in scripts/measure_cl473_cutoff.py.

#: Wilder's smoothing forgets at ((n-1)/n) a bar, so seeding it WILDER_SEED_BARS
#: x n bars back leaves a truncation of at most ((n-1)/n)^(50n) < e^-49 of the
#: seed's weight. ~~That is exact to float precision for any n~~, and keeps each
#: call O(n) rather than O(i). CHOSEN A PRIORI from the decay rate.
#: *Struck 2026-11-03 (CL-496, F124):* not for any series. A run of unchanged
#: closes longer than the seed put the seed inside the run, where both averages
#: start at 0 and the RSI reads 100 while full-history Wilder holds the ratio it
#: had before the run: up to 41.9 RSI points on AUDZAR.FOREX and CADZAR.FOREX
#: (2006). The bound holds when the 50 x n are counted in bars that MOVE an
#: average (zero bars shrink the kept and the truncated part alike), and
#: `_wilder_rsi` now counts them so (`research/R-CL496-wilder-seed.md`).
WILDER_SEED_BARS = 50


def _wilder_rsi(s, i, n):
    """Wilder's (1978) RSI at bar `i` from closes up to and including `i`.

    Smoothed averages, seeded with the simple mean of the first `n` changes of
    the window. Connors & Alvarez's RSI(2) is the standard, Wilder, RSI.
    A simple n-bar average (Cutler's) is a different indicator, and the gate's
    `cutler` plant shows that it trades differently.

    THE SEED IS COUNTED IN BARS THAT MOVE AN AVERAGE (CL-496, 2026-11-03).
    Every bar multiplies everything the averages already hold by (n-1)/n, and
    a zero change adds nothing, so across zero bars the part of the averages
    the window keeps and the part it truncates shrink TOGETHER: zero bars never
    shrink the seed's share. What bounds that share is the decay across the
    window's NONZERO changes. The window therefore reaches back until it holds
    WILDER_SEED_BARS x n nonzero changes, or to the series start, and still
    steps EVERY bar in it (zero bars are never skipped: skipping them changes
    how much the past weighs against later changes, and the gate's W6 measured
    that at up to 84 RSI points). Before this, a run of unchanged closes longer
    than the seed started the window inside the run: both averages seeded at
    0 and the RSI read 100. Gate `scripts/mc_cl496_wilder_seed.py`."""
    need, start = WILDER_SEED_BARS * n, i
    while start > 1 and need > 0:
        if s[start][1] != s[start - 1][1]:
            need -= 1
        start -= 1
    start = max(1, start)
    if i - start + 1 < n:
        return None
    ag = sum(max(s[j][1] - s[j - 1][1], 0.0) for j in range(start, start + n)) / n
    al = sum(max(s[j - 1][1] - s[j][1], 0.0) for j in range(start, start + n)) / n
    for j in range(start + n, i + 1):
        d = s[j][1] - s[j - 1][1]
        ag = (ag * (n - 1) + max(d, 0.0)) / n
        al = (al * (n - 1) + max(-d, 0.0)) / n
    if al == 0:
        return 100.0
    return 100.0 - 100.0 / (1.0 + ag / al)


def _trend_ok(s, i, n):
    """THE TREND FILTER ELEMENT: the close above its own n-bar simple average,
    today's close included (the rule decides at that close). `n` 0 = no filter.
    Too short a history reads False: a filter that cannot be read never admits
    an entry."""
    if not n:
        return True
    if i + 1 < n:
        return False
    return s[i][1] > sum(v for _, v in s[i - n + 1:i + 1]) / n


def r_rsi2_trend(s, i, p, pos):
    """Connors & Alvarez (2008) RSI(2): long when the close is above SMA(`trend`)
    and Wilder's RSI(2) is below `entry`; exit on a close above SMA(`exit_ma`).
    No stop and no time exit, as published.

    R1 BASIS: primary source cited. The book was NOT read directly; the rule is
    the form consistently reported by secondary sources (research note §2,
    grade B: Connors sells books, courses and a subscription). The thresholds
    10 and 5 are both published variants; the 200-day filter and the 5-day exit
    are the published defaults."""
    if i < 2:
        return 0
    if pos:
        m = p["exit_ma"]
        if i + 1 >= m and s[i][1] > sum(v for _, v in s[i - m + 1:i + 1]) / m:
            return 0
        return pos
    r = _wilder_rsi(s, i, 2)
    if r is not None and r < p["entry"] and _trend_ok(s, i, p["trend"]):
        return 1
    return 0


def r_seasonality(s, i, p, pos):
    """The turn of the month, E15a family 8: the last trading day plus the
    first d (F89, CL-299 and CL-569; `research/R-F89-seasonality-window.md`).

    A day's return is earned by the position held at the PREVIOUS close, so to
    earn days -1 and 1..d the rule is long at the close of the second-last
    trading day and flat at the close of day d. Earlier it was long on days
    1..d, which earned days 2..d+1, and it counted BARS, which on a sub-day
    series is d bars and no calendar effect. Rows judged before this keep what
    they tested; each birth's form names its window.

    CAUSAL: only `s[:i + 1]` and the calendar are read. The days left in the
    month are walked from the date, never from later bars, so the rule needs no
    symbol. The price of that, measured and accepted (R-F89-1): a holiday
    among the month's last days makes the entry late (1.47% of window days on
    the US calendar 2010-2020, 1.83% over 1993-2025, Good Friday counted), never
    early. A venue trades weekends when its own last 16
    dates hold two Saturdays: chosen a priori, the fewest a seven-day venue
    always shows and a stray stamp does not.

    On a sub-day series the position is by the bar's DATE, because its last
    bar of a day is not known at the bar. Sub-day cells are not hunted
    (`family_scope.DAILY_ONLY_FAMILIES`); this is the unit for any other
    caller."""
    d = p["d"]
    if i == 0:
        return 0
    stamp = s[i][0]
    month = stamp[:7]
    day, last, j = 0, None, i
    while j >= 0 and s[j][0][:7] == month and day <= d:
        if s[j][0][:10] != last:
            day, last = day + 1, s[j][0][:10]
        j -= 1
    today = _dt.date.fromisoformat(stamp[:10])
    left = 2                # any month keeps at least 2 trading days past the 24th
    if today.day > 24:
        seen, j = [], i
        while j >= 0 and len(seen) < 16:
            if not seen or seen[-1] != s[j][0][:10]:
                seen.append(s[j][0][:10])
            j -= 1
        seven = sum(_dt.date.fromisoformat(x).weekday() == 5 for x in seen) >= 2
        left, x = 0, today + _dt.timedelta(days=1)
        while x.month == today.month:
            left += seven or x.weekday() < 5
            x += _dt.timedelta(days=1)
    if len(stamp) > 10:
        return 1 if left == 0 or day <= d else 0
    return 1 if left <= 1 or day < d else 0


def r_intraday_momentum(s, i, p, pos):
    """Gao, Han, Li & Zhou (2018), "Market intraday momentum", JFE 129(2):
    the first half-hour's return, from the previous session's close, predicts
    the last half-hour's. LONG ONLY: long over the last `hold_min` minutes when
    the first `open_min` minutes rose (and, with `confirm` 1, when the half-hour
    before the hold rose too, their eta(r1, r12)); flat at every other bar.

    R1 BASIS: primary source cited, read from the paper's own text (grade A):
    r1 runs from "previous day's close price" to "the price at 10:00am"; the
    position is taken "at the beginning of the last half-hour" and "closed at
    the market close"; long-only because "intraday momentum is a phenomenon
    specific to days when the first half-hour returns are positive" (their
    section 5.1). The trading day, its open and its close are the venue's
    (`adaptive_apex/research/intraday_session.py`: the exchange session, the
    ruled 17:00 New York FX day, the UTC day for crypto). Which bars decide is
    a function of each bar's CLOSE INSTANT, never of its position, so a
    positional 15m series (EODHD's) is read where its bars actually closed.

    The scope (`family_scope.INTRADAY_FAMILIES`) injects `symbol` and
    `interval`, and the gate's I4 proves it does on every admitted cell.
    Called without them the rule cannot know its venue's day and holds FLAT,
    as every scope-bound family does without its input (`vrp_timing` without
    the VIX, `volume_spike` without volume): a raise here broke the F67
    detector, which runs every family's candidate on a bare price series."""
    from adaptive_apex.research import intraday_session as _isn
    sym, iv = p.get("symbol"), p.get("interval")
    if not sym or not iv:
        return 0
    # CL-905: ONE decision, read from this bar's own trading day and the one
    # before it. `roles_for` built the whole prefix's roles and memoised them on
    # its length, which a stepping view changes at every bar (quadratic).
    r, ref = _isn.role_at(sym, iv, s, i, open_min=p["open_min"],
                          hold_min=p["hold_min"])
    if r == _isn.HOLD:
        return pos
    if r != _isn.ENTRY:
        return 0
    if ref.held:
        return 0
    if not s[ref.open_end][1] > s[ref.prev_close][1]:
        return 0
    if p.get("confirm"):
        if ref.confirm_start is None or not s[i][1] > s[ref.confirm_start][1]:
            return 0
    return 1


SINGLE = {"breakout": r_breakout, "ma_cross": r_ma_cross,
          "ts_momentum": r_ts_momentum, "stretch_reversion": r_stretch,
          "rsi_reversion": r_rsi, "seasonality": r_seasonality,
          # Added 2026-08-25. `ma_cross` is a price-versus-average FILTER and
          # had been carrying four strategies that specify an actual
          # CROSSOVER; `rsi_reversion` had been carrying a StochRSI spec.
          "ma_crossover": r_ma_crossover, "stoch_rsi": r_stoch_rsi,
          # Added 2026-08-25 for the seven strategies whose blockers named
          # data they never read. Each is a rule form that did not exist, not
          # a series that had to be bought.
          "bollinger_squeeze": r_bollinger_squeeze, "macd": r_macd,
          "hull_ma": r_hull_ma, "log_corridor": r_log_corridor, "vcp": r_vcp,
          # Reads a NON-PRICE series. No rule could before 2026-08-25, which
          # is why two strategies were recorded as blocked on data that is
          # in fact published free.
          "aux_trend": r_aux_trend, "aux_extreme": r_aux_extreme,
          "volume_spike": r_volume_spike, "lead_lag": r_lead_lag,
          "divergence": r_divergence, "dead_cat": r_dead_cat,
          "martingale_dca": r_martingale_dca,
          # F04 (CL-23, ruled 2026-10-12): the two known-knowns that could
          # never spawn as single routes.
          "vrp_timing": r_vrp_timing, "low_vol_rank": r_low_vol_rank,
          # CL-473 (2026-11-02): the swing horizon, with the trend filter as an
          # element (R-CL473-1, self-resolved and PROVISIONAL).
          "rsi2_trend": r_rsi2_trend,
          # CL-517 (2026-11-03): the first SUB-DAY family, decided on each
          # bar's close instant against its venue's trading day.
          "intraday_momentum": r_intraday_momentum}

#: Grids, keyed to E15a's sweep. Each entry is a list of param dicts and the
#: PRE-REGISTERED candidate index.
GRIDS = {
    "breakout": ([{"N": n, "M": m} for n in (20, 40, 55, 100)
                  for m in (10, 20, 40) if m <= n], {"N": 20, "M": 10}),
    "ma_cross": ([{"N": n} for n in (50, 100, 150, 200, 250)], {"N": 200}),
    "ts_momentum": ([{"N": n} for n in (63, 126, 189, 252)], {"N": 252}),
    "stretch_reversion": ([{"N": n, "k": k} for n in (20, 50, 100)
                           for k in (1.5, 2.0, 2.5)], {"N": 20, "k": 2.0}),
    "rsi_reversion": ([{"n": n, "lower": lo, "upper": hi}
                       for n in (7, 14, 21)
                       for lo, hi in ((20, 80), (30, 70), (35, 65))],
                      {"n": 14, "lower": 30, "upper": 70}),
    "seasonality": ([{"d": d} for d in (1, 3, 5)], {"d": 3}),
    # **THE CANDIDATE IS THE SPEC'S OWN PAIR, NOT A FAMILY DEFAULT.** These
    # families exist because four strategies stated a crossover and were run
    # through a filter; substituting a family default here would repeat the
    # defect one layer down. The sweep spans the pairs the library actually
    # names — 10/30, 50/200, 9/21 — so each strategy's own values are IN the
    # grid, and R-KILL-4's k counts every one of them.
    "ma_crossover": ([{"fast": f, "slow": s, "mode": m}
                      for f, s in ((10, 30), (20, 50), (50, 200), (9, 21))
                      for m in ("sma", "ema")],
                     {"fast": 50, "slow": 200, "mode": "sma"}),
    # R1 — BASIS: primary source cited for each candidate.
    # Bollinger (1980s) uses 20 periods at 2 standard deviations; the squeeze
    # percentile is CHOSEN A PRIORI at the lowest quintile, since Bollinger
    # states no threshold for "narrow".
    "bollinger_squeeze": ([{"N": n, "k": k, "pct": p}
                           for n in (20, 50) for k in (2.0, 2.5)
                           for p in (0.10, 0.20)],
                          {"N": 20, "k": 2.0, "pct": 0.20}),
    # Appel's original MACD is 12/26/9.
    "macd": ([{"fast": f, "slow": s, "signal": g}
              for f, s in ((12, 26), (5, 35)) for g in (9, 5)],
             {"fast": 12, "slow": 26, "signal": 9}),
    # Hull (2005) publishes no canonical period; 20 is the common default and
    # is CHOSEN A PRIORI.
    "hull_ma": ([{"N": n} for n in (9, 16, 20, 49)], {"N": 20}),
    # The log-regression corridor's window and band multiple are both CHOSEN
    # A PRIORI: the "power law" literature is informal and publishes no
    # standard. 504 bars is two years, 2 sd is the conventional band.
    "log_corridor": ([{"N": n, "k": k} for n in (252, 504, 756)
                      for k in (1.5, 2.0)], {"N": 504, "k": 2.0}),
    # Minervini describes 2-4 contractions; 3 is his typical illustration.
    "vcp": ([{"N": n, "contractions": c} for n in (10, 20)
             for c in (2, 3)], {"N": 20, "contractions": 3}),
    "low_vol": ([{"N": n, "K": k} for n in (63, 126, 252)
                 for k in (3, 5, 8)], {"N": 252, "K": 5}),
    # Hash-rate trend. Windows CHOSEN A PRIORI: hash rate is slow-moving and
    # a sub-quarterly window would read mining noise rather than security.
    "aux_trend": ([{"series": "hash-rate", "N": n} for n in (63, 126, 252)],
                  {"series": "hash-rate", "N": 126}),
    # TVL momentum across the two chains DefiLlama covers here.
    # TRIN panic extreme. Percentiles CHOSEN A PRIORI: TRIN above its own
    # 95th percentile is the conventional "panic" reading, and the 90th is
    # the looser variant. `look` None means the whole trailing history.
    # The 3x multiple is the SPEC'S OWN. `hold` is CONVENTION: a volume
    # spike is a point event with no natural exit, so a fixed horizon is
    # supplied the way E15a supplies exits for every stated family.
    "volume_spike": ([{"mult": m, "look": 63, "hold": h, "ticker": "SPY"}
                      for m in (2.0, 3.0) for h in (5, 10, 21)],
                     {"mult": 3.0, "look": 63, "hold": 10, "ticker": "SPY"}),
    # F04 (CL-23). `look` one and two years, `hold` one month and BTZ's
    # quarter; candidate a year and a quarter. CHOSEN A PRIORI.
    "vrp_timing": ([{"look": lk, "hold": h} for lk in (252, 504)
                    for h in (21, 63)], {"look": 252, "hold": 63}),
    # F04 (CL-23). Window and quintile per Baker-Bradley-Wurgler's form; the
    # ticker is filled per cell (`family_scope`), the panel per sweep.
    "low_vol_rank": ([{"ticker": "", "N": n, "q": 0.2} for n in (126, 252)],
                     {"ticker": "", "N": 252, "q": 0.2}),
    "lead_lag": ([{"leader": "BTC-USD", "N": n, "threshold": t}
                  for n in (5, 10, 21) for t in (0.05, 0.10)],
                 {"leader": "BTC-USD", "N": 10, "threshold": 0.05}),
    # A sharp decline is CHOSEN A PRIORI at 15% over 20 bars; "sharp" is
    # not quantified anywhere in the spec.
    "dead_cat": ([{"N": n, "drop": d, "bounce": 0.5} for n in (20, 40)
                  for d in (0.10, 0.15)], {"N": 20, "drop": 0.15,
                                            "bounce": 0.5}),
    # Take-profit CHOSEN A PRIORI. The martingale LADDER is not expressible
    # here (E13 sizing is full-or-flat) and is the strategy's whole risk
    # character — see the rule's own docstring.
    #
    # F67 / CL-206 (ledger addendum of 2026-10-19): the grid crossed `step`,
    # which the rule never reads, so its four configs were two strategies
    # counted as four trials (the step=0.10 pair duplicates the step=0.05
    # pair bar for bar). It now crosses `take` only. `step` is CARRIED FIXED
    # at the candidate's value, still unread, so the candidate's params, its
    # strategy signature and every pool id built from them are the ones
    # already on the stores. Whether the rule becomes the martingale it is
    # named for is ruling R-F67-1, Hussain's.
    "martingale_dca": ([{"step": 0.05, "take": tk, "look": 63}
                        for tk in (0.05, 0.10)],
                       {"step": 0.05, "take": 0.10, "look": 63}),
    "divergence": ([{"N": n, "vol_window": v} for n in (20, 40)
                    for v in (10, 21)], {"N": 20, "vol_window": 21}),
    "aux_extreme": ([{"series": "trin", "look": lk, "pct": pc}
                     for lk in (252, 756) for pc in (0.90, 0.95, 0.98)],
                    {"series": "trin", "look": 756, "pct": 0.95}),
    # E15a's `ratio` convention, ruled 2026-08-25.
    # R1 — BASIS: primary source cited. Gatev, Goetzmann & Rouwenhorst
    # (2006) distance method; 1.5/2.0/2.5 sd is the conventional threshold
    # grid across that literature and 2.0 is the most-cited default. The
    # 252-bar window is one year, Gatev's formation period.
    # **THE ELEVENTH FAMILY**, ruled 2026-08-25. Offsets are the specs' own:
    # S128 and S129 name "T-5d" in their titles. R1 — BASIS: primary source
    # cited, Shleifer (1986) for the index-inclusion demand effect, which is
    # what S210's prior run pre-registered against.
    "event": ([{"kind": k, "offset": o, "hold": h}
               for k in ("add", "remove") for o in (-5, -1, 0)
               for h in (5, 10, 21)],
              {"kind": "add", "offset": -5, "hold": 10}),
    "ratio": ([{"look": lk, "entry": e, "legs": ("GLD", "SLV")}
               for lk in (126, 252, 504) for e in (1.5, 2.0, 2.5)],
              {"look": 252, "entry": 2.0, "legs": ("GLD", "SLV")}),
    "aux_xs": ([{"N": n, "K": 1, "map": {"ETH-USD": "tvl.Ethereum",
                                          "SOL-USD": "tvl.Solana"}}
                for n in (63, 126, 252)],
               {"N": 126, "K": 1, "map": {"ETH-USD": "tvl.Ethereum",
                                          "SOL-USD": "tvl.Solana"}}),
    "stoch_rsi": ([{"n": n, "lower": lo, "upper": hi}
                   for n in (14, 21)
                   for lo, hi in ((0.2, 0.8), (0.1, 0.9))],
                  # R1 — BASIS: primary source cited. Chande & Kroll (1994)
                  # use 14 and the 0.2/0.8 bands; NOT the 30/70 that plain
                  # RSI uses, which is the substitution this family exists to
                  # stop.
                  {"n": 14, "lower": 0.2, "upper": 0.8}),
    # CL-473 (2026-11-02). R1 BASIS: primary source cited (Connors & Alvarez,
    # read through secondary sources, grade B). The candidate is the rule's
    # published default. The grid adds the filter's OFF arm (trend 0), which the
    # research requires: Nagel 2012 (grade A) predicts the filter removes the
    # best reversal episodes. RSI(2) also adds its other published threshold, 5.
    "rsi2_trend": ([{"trend": t, "entry": e, "exit_ma": 5}
                    for t in (200, 0) for e in (10, 5)],
                   {"trend": 200, "entry": 10, "exit_ma": 5}),
    # CL-517 (2026-11-03). R1 BASIS: primary source cited (Gao, Han, Li & Zhou
    # 2018, grade A, read from the paper). The candidate is their eta(r1): the
    # first half-hour, the last half-hour. The one other point is their
    # eta(r1, r12), the published confirming signal. No window was searched.
    "intraday_momentum": ([{"open_min": 30, "hold_min": 30, "confirm": c}
                           for c in (0, 1)],
                          {"open_min": 30, "hold_min": 30, "confirm": 0}),
    "xs_momentum": ([{"look": l, "K": k} for l in (126, 252)
                     for k in (1, 2, 3)], {"look": 252, "K": 2}),
    "vol_target": ([{"N": n} for n in (20, 60, 120, 250)], {"N": 60}),
}

# CL-577 (F142, R-CL577-1): the rules the programme admitted live in their own module, each with its grid, scope
# and source. Only the admitted ones reach these tables.
from adaptive_apex.research import rule_library as _rule_library  # noqa: E402

SINGLE.update(_rule_library.admitted_single())
GRIDS.update(_rule_library.admitted_grids())


def load_prices() -> dict:
    out = {}
    for path in PRICES:
        if not path.exists():
            continue
        with path.open(encoding="utf-8") as fh:
            reader = csv.reader(fh)
            head = next(reader)
            cols = head[1:]
            for row in reader:
                if not row or not row[0]:
                    continue
                for t, v in zip(cols, row[1:]):
                    if t and v not in (None, ""):
                        out.setdefault(t, {})[row[0]] = float(v)
    return out


def series_for(prices, tickers) -> dict:
    """Per-ticker (date, price) series, **ALIGNED TO A SHARED CALENDAR**.

    **THE DEFECT THIS FIXES, FOUND 2026-08-25.** This returned each ticker's
    own sorted series, of its own length. Every basket rule then indexed them
    POSITIONALLY — `s[i]` for each ticker in turn — and the tickers do not
    start on the same day. In the GTAA5 basket, GSG begins 2006-07-21 while
    SPY begins 2006-01-03, so index 300 is **2007-10-01 for GSG and
    2007-03-15 for SPY**: a seven-month offset, silently paired as one bar.

    That is the exact failure `cross_asset_validation` records in its own
    docstring — *"a positional alignment silently pairs different calendar
    days and reported rho-bar 0.449 where the truth was 0.619"* — reappearing
    one layer down, in the code that prepares the series rather than the code
    that consumes them.

    **IT AFFECTED EVERY MULTI-ASSET RESULT.** The GTAA5 tests, the low-vol
    universe, the ratio pairs. Single-instrument tests are untouched: with one
    ticker there is nothing to misalign.

    **THE FIX TRUNCATES RATHER THAN FILLS.** The shared calendar is the
    INTERSECTION of the tickers' dates, so the basket starts when its last
    constituent starts — 138 bars later for GTAA5. Forward-filling the missing
    ticker would invent prices; equal-weighting an asset that did not yet
    trade is not a portfolio anyone could have held.
    """
    got = {t: prices[t] for t in tickers if t in prices}
    if len(got) <= 1:
        return {t: sorted(v.items()) for t, v in got.items()}
    common = set.intersection(*[set(v) for v in got.values()])
    return {t: [(d, v[d]) for d in sorted(common)] for t, v in got.items()}


def single_returns(per, family, params, cost, fills=None) -> list:
    """Equal-weight across the named instruments; cost on the turn.

    `fills` (CL-476, R-CL476-1, ledger addendum 1019) maps an instrument to
    its `fill_convention.FillPlan`: the creation JUDGE passes one and each
    bar is then priced where the venue can fill the decision (the position
    from two bars back held to the fill, the one from one bar back from the
    fill, the turn charged on the bar the fill lies in). Without it, the
    same close, unchanged — the screen and the pilot read that."""
    if fills:
        from adaptive_apex.research import fill_convention as fc
    fn = SINGLE[family]
    positions, n_bars = {}, max(len(s) for s in per.values())
    for t, s in per.items():
        pos, seq = 0, {}
        for i in range(WARMUP, len(s)):
            pos = fn(_StepView(s, i), i, params, pos)
            seq[i] = pos
        # R-CL521-2/3: a decision that fills later than its next bar, or not at
        # all, is carried to where it fills (no plan it does not touch moves)
        positions[t] = fills[t].retimed(seq).positions if fills and t in fills else seq
    out = []
    for i in range(WARMUP, n_bars):
        day, k = 0.0, 0
        for t, s in per.items():
            if i >= len(s) or i < 1:
                continue
            if fills and t in fills:
                hp2 = 1.0 if positions[t].get(i - 2, 0) else 0.0
                hp1 = 1.0 if positions[t].get(i - 1, 0) else 0.0
                f = fills[t].inner[i]
                g = fc.earned(hp2, hp1, f, s[i - 1][1], s[i][1])
                day += g - (cost / 2 if hp1 != hp2 else 0.0)
                k += 1
                continue
            held = positions[t].get(i - 1, 0)
            r = math.log(s[i][1] / s[i - 1][1]) if held else 0.0
            if positions[t].get(i, 0) != held:
                r -= cost / 2
            day += r
            k += 1
        if k:
            out.append(day / k)
    return out


def xs_returns(per, params, cost) -> list:
    look, top = params["look"], params["K"]
    idx = {t: {d: i for i, (d, _) in enumerate(s)} for t, s in per.items()}
    bars = sorted({d for s in per.values() for d, _ in s})
    out, held = [], set()
    for j in range(WARMUP, len(bars)):
        d, prev = bars[j], bars[j - 1]
        scored = []
        for t, s in per.items():
            i = idx[t].get(d)
            # **THE ONE-MONTH SKIP IS PART OF THE CONVENTION** (Jegadeesh &
            # Titman): rank on look..21 bars ago, not look..today.
            if i is None or i < look:
                continue
            scored.append((s[i - 21][1] / s[i - look][1] - 1.0, t))
        if not scored:
            continue
        scored.sort(reverse=True)
        new = {t for _, t in scored[:top]}
        day = 0.0
        for t in held:
            i, p = idx[t].get(d), idx[t].get(prev)
            if i is not None and p is not None:
                day += math.log(per[t][i][1] / per[t][p][1]) / max(len(held), 1)
        day -= (len(new ^ held) / max(len(new | held), 1)) * cost / 2
        held = new
        out.append(day)
    return out


def vol_returns(per, params, cost) -> list:
    n = params["N"]
    idx = {t: {d: i for i, (d, _) in enumerate(s)} for t, s in per.items()}
    bars = sorted({d for s in per.values() for d, _ in s})
    weights, out = {}, []
    for j in range(WARMUP, len(bars)):
        d, prev = bars[j], bars[j - 1]
        day = 0.0
        for t, w in weights.items():
            i, p = idx[t].get(d), idx[t].get(prev)
            if i is not None and p is not None:
                day += w * math.log(per[t][i][1] / per[t][p][1])
        if d[:7] != prev[:7]:
            inv = {}
            for t, s in per.items():
                i = idx[t].get(d)
                if i is None or i < n:
                    continue
                rets = [math.log(s[k][1] / s[k - 1][1])
                        for k in range(i - n + 1, i + 1)]
                m = sum(rets) / len(rets)
                sd = (sum((r - m) ** 2 for r in rets) / (len(rets) - 1)) ** 0.5
                if sd > 0:
                    inv[t] = 1.0 / sd
            tot = sum(inv.values())
            new = {t: v / tot for t, v in inv.items()} if tot else {}
            day -= sum(abs(new.get(t, 0) - weights.get(t, 0))
                       for t in set(new) | set(weights)) * cost / 2
            weights = new
        out.append(day)
    return out


def evaluate(per, family, params, cost):
    if family == "xs_momentum":
        return xs_returns(per, params, cost)
    if family == "vol_target":
        return vol_returns(per, params, cost)
    # **CROSS-SECTIONAL, LIKE xs_momentum — IT RANKS A UNIVERSE.** Routing it
    # through `single_returns` would run the rank independently per asset,
    # which is not a ranking at all.
    if family == "low_vol":
        return xs_low_vol(per, params, cost)
    if family == "aux_xs":
        return xs_aux_momentum(per, params, cost)
    if family == "ratio":
        return ratio_rotation(per, params, cost)
    if family == "event":
        return event_window(per, params, cost)
    return single_returns(per, family, params, cost)


def rpm(rets):
    lvl, curve = 1.0, [1.0]
    for r in rets:
        lvl *= math.exp(r)
        curve.append(lvl)
    peak, dd = curve[0], 0.0
    for v in curve:
        peak = max(peak, v)
        dd = max(dd, (peak - v) / peak if peak else 0.0)
    return ((curve[-1] - 1.0) / dd) if dd > 0 else None


def walk_forward_score(per, family, params, cost, holdout_frac=0.25):
    """**The walk-forward VALIDATION, not just its plan.**

    `research/walk_forward.py` has always built the folds and
    `compare_windows` has always accepted a `score` callable. **Nothing ever
    supplied one**, so `oos_split` recorded the fold STRUCTURE and never a
    fold RESULT — the estate could describe a walk-forward it had not run.

    Returns per-fold return-per-maxDD on the TEST slice of each fold, plus the
    anchored-versus-rolling comparison that `walk_forward` calls a diagnostic
    rather than a preference: **if rolling beats anchored, stale data is
    hurting and the regime has shifted.**

    The most recent `holdout_frac` is excluded entirely — `holdout.py` reserves
    it and this must not reach into it.
    """
    from adaptive_apex.research import walk_forward as wf

    rets = evaluate(per, family, params, cost)
    if len(rets) < 400:
        return None
    dev_n = boundary_for_dated(rets, fraction=holdout_frac).index
    dev = rets[:dev_n]

    rows = [_WFRow(i) for i in range(len(dev))]

    def _seg(fold):
        """**`Fold.test` is a tuple of the ROWS handed in, not indices.**
        Read, not guessed — the first draft assumed `test_start`/`test_end`
        and raised. Each row's `information_anchor` is its position, which is
        how the returns are recovered."""
        return [dev[int(r.information_anchor)] for r in fold.test
                if int(r.information_anchor) < len(dev)]

    def score(plan):
        """Mean per-fold return-per-maxDD on the TEST slice only."""
        out = []
        for f in plan.folds:
            seg = _seg(f)
            if len(seg) < 20:
                continue
            v = rpm(seg)
            if v is not None:
                out.append(v)
        return sum(out) / len(out) if out else 0.0

    # **ANCHORED VS ROLLING IS DEGENERATE HERE, AND THAT IS A PROPERTY OF
    # THESE STRATEGIES, NOT A BUG.** `walk_forward` offers the comparison as a
    # diagnostic — "if rolling beats anchored, stale data is hurting you" —
    # but it only discriminates when the strategy is REFIT on each fold's
    # training window. These parameters are pre-registered and CITED
    # (Donchian 20/10, the 200-day line, RSI(14) 30/70); nothing is fitted, so
    # the training window is unused and both configurations score identically
    # by construction. Measured: 0 of 24 tests showed any difference.
    #
    # What the folds DO test is stability across time — a rule that is
    # positive in 5 of 5 sub-periods is a different object from one positive
    # in 1 of 5 with the same aggregate. That is reported per fold.
    plan = wf.plan(rows, steps=5, anchored=True, purge=5, embargo=5)
    per_fold = []
    for f in plan.folds:
        seg = _seg(f)
        per_fold.append(None if len(seg) < 20 else rpm(seg))
    cmp_ = wf.compare_windows(rows, score, steps=5, purge=5, embargo=5)
    good = [v for v in per_fold if v is not None]
    return {
        "plan": plan.summary(),
        "per_fold_rpm": [None if v is None else round(v, 3) for v in per_fold],
        "folds_positive": sum(1 for v in good if v > 0),
        "folds_scored": len(good),
        "anchored": round(cmp_.anchored_score, 3),
        "rolling": round(cmp_.rolling_score, 3),
    }


def dated_single(per, ticker, family, params, cost):
    """The STRATEGY's returns on one asset, KEYED BY DATE.

    *(Corrected 2026-08-27. This line read "One asset's returns", which names
    the asset's own series — a different object, and the one KC5's electorate
    now takes. The mismatch between this sentence and what the function
    returns is how the electorate came to be set from strategy returns; the
    caller at `record_measurements` builds `own_dated` for that instead.)*

    **KC5 refuses a bare sequence.**

    `cross_asset_validation.evaluate` requires dated keys because positional
    alignment silently pairs different calendar days — its own docstring
    records that doing so reported rho-bar 0.449 where the truth was 0.619.
    These baskets do not share a calendar (GSG and EFA have different holidays),
    so this is load-bearing here, not defensive.
    """
    s = per[ticker]
    rets = evaluate({ticker: s}, family, params, cost)
    # `single_returns` emits one value per bar from WARMUP forward, so bar
    # `WARMUP + j` carries return `j`. Recovered rather than assumed: an
    # off-by-one here would date every return one day early, which is a
    # look-ahead that no downstream measure could detect.
    return {s[WARMUP + j][0]: r for j, r in enumerate(rets)
            if WARMUP + j < len(s)}


def trades_for(per, ticker, family, params, cost, fill_path=None, plan=None):
    """A closed-trade ledger for ONE instrument, for `evaluate_kill_criteria`.

    **WHY BUILD A LEDGER INSTEAD OF COMPUTING KC2 AND KC3 FROM THE RETURNS.**
    Both are computable from a return series in a few lines, and writing those
    lines would put a SECOND implementation of a ratified criterion in the
    tree. That is R-002's exact shape, and `measurement_runner` says so in its
    own source: *"two implementations of a ratified criterion is R-002's
    shape, and `kill_criteria` is the one §6 points at."* So the runner is
    adapted to the ratified API rather than the criterion re-derived to suit
    the runner.

    KC3 in particular cannot be had any other way: it removes the single
    largest DRAWDOWN-AVOIDANCE EPISODE — the stretch the rule sat out while
    the asset fell — and re-scores with those bars forced long. That episode
    is a property of the position path, which a return series has already
    collapsed.

    Long/flat only, which is what every family in `SINGLE` produces. Costs are
    carried in the fill prices, half a round trip on each leg, which is where
    `build_strategy_curve` expects them.

    `fill_path` (CL-476, R-CL476-1) is the judge's fills indexed by DECISION
    (`FillPlan.fill_path`): a decision on bar k executes at `fill_path[k]`,
    and the price path the criteria read IS those fills, so a trade and its
    comparator stand on the same executable prices. Decisions are made on
    the series' own closes; the path ends at its last priced fill (a
    trailing None is a decision not yet executable), and an open position is
    closed there. Without it, the closes, unchanged.

    `plan` (R-CL521-2/3) is the plan that path came from: a decision that fills
    later than its next bar opens or closes its trade where it fills, and an
    entry R-CL521-3 did not take makes no trade.
    """
    s = per[ticker]
    fn = SINGLE[family]
    px = [p for _, p in s]
    if fill_path is not None:
        px = list(fill_path)
        while px and px[-1] is None:
            px.pop()
        if len(px) > len(s) or any(p is None or p <= 0 for p in px):
            raise ValueError("trades_for: a fill path must be priced on every "
                             "decision it covers and no longer than the series")
    decided = None
    if plan is not None and plan.fill_bar:
        walk, seq = 0, {}
        for i in range(WARMUP, len(s)):
            walk = fn(_StepView(s, i), i, params, walk)
            seq[i] = walk
        decided = plan.retimed(seq).positions
    pos, trades, entry = 0, [], None
    for i in range(WARMUP, len(px)):
        nxt = decided.get(i, 0) if decided is not None else fn(_StepView(s, i), i, params, pos)
        if nxt and not pos:
            entry = i
        elif pos and not nxt and entry is not None:
            trades.append({
                "entry_bar_index": entry, "exit_bar_index": i,
                "entry_fill_price": px[entry] * (1 + cost / 2),
                "exit_fill_price": px[i] * (1 - cost / 2)})
            entry = None
        pos = nxt
    if pos and entry is not None:
        # **AN OPEN POSITION IS CLOSED AT THE LAST BAR, NOT DISCARDED.**
        # Dropping it would silently exclude the most recent trade from every
        # criterion, and the most recent trade is the one least likely to be
        # representative of the fitted past.
        trades.append({
            "entry_bar_index": entry, "exit_bar_index": len(px) - 1,
            "entry_fill_price": px[entry] * (1 + cost / 2),
            "exit_fill_price": px[-1] * (1 - cost / 2)})
    return trades, px


def record_measurements(*, members, family, tickers, per, base, ev, bh,
                        ratio, candidate, cost, recorded_on, run_id):
    """**Every measure the run's evidence supports, written to the record.**

    THE GAP THIS CLOSES. This runner imported `measurement_runner` and never
    called it. It computed KC1, KC4 and the walk-forward, wrote them into the
    conviction register as PROSE, and stopped — so `post_test.jsonl`, the file
    the library's `Post-test outcomes` sheet is built from, received nothing
    from the 75-strategy run at all. Six measures that need only what this loop
    already had in local variables went untaken:

      * PBO and the deflated Sharpe needed `ev` — the full swept grid, which
        was computed for the SPA pool and then discarded;
      * return shape and edge decay needed `base`, the candidate series;
      * `n_trials` needed nothing but `len(ev)`;
      * KC5 needed the per-asset split, available for any single-instrument
        family run over a basket.

    None of this is new measurement CODE. All of it existed, was tested, and
    was reachable from a runner that held its inputs and did not pass them.
    That is the same defect as KC1's key-name mismatch and the dropped
    walk-forward, at a coarser grain: not one field lost, one whole module.

    **KC5 IS ATTEMPTED ONLY WHERE THE UNIVERSE SUPPORTS IT.** A cross-sectional
    family has no per-asset decomposition — its position in one asset is a
    function of the others — so asking for one would fabricate a series. Where
    that holds, KC5 is left unmeasured with the reason stated, rather than
    computed on a decomposition that does not exist.
    """
    kc1_by_asset, asset_returns, lengths = None, None, None
    if family in SINGLE and len(per) >= getattr(kc5_mod, "MIN_ASSETS", 3):
        kc1_by_asset, asset_returns, lengths = {}, {}, {}
        bench = {}
        for t in per:
            d = dated_single(per, t, family, candidate, cost)
            if len(d) < 60:
                continue
            s = per[t]
            own_dated = {s[i][0]: math.log(s[i][1] / s[i - 1][1])
                         for i in range(WARMUP, len(s))}
            own = list(own_dated.values())
            # **THE ELECTORATE IS SET BY ASSET RETURNS, NOT STRATEGY RETURNS.**
            # Ruled 2026-08-27 (Hussain delegated the choice; adopted on the
            # measurement below). This line previously passed `d` — the
            # STRATEGY's returns on t — and that is a units mismatch against
            # the 0.70 linkage threshold, which `shortlist` states governs
            # RETURN correlation.
            #
            # MEASURED ON EFA/GSG/IEF/SPY/VNQ, breakout 20/10: the strategy is
            # in-market 39.8%-53.3% of bars, so two legs are simultaneously
            # active on roughly a fifth of days and the shared-zero bars
            # dilute Pearson. Every pair shrinks in the SAME rank order —
            # EFA/SPY 0.885 -> 0.645, SPY/VNQ 0.748 -> 0.478, IEF/SPY -0.294
            # -> -0.064 — so the dependence is ordered correctly and only its
            # SCALE is wrong. Because 0.70 is a threshold on MAGNITUDE, that
            # shrinkage is exactly what stopped EFA/SPY merging: 5 blocs from
            # 5 names in 22 of 31 evaluations, which is the state
            # `effective_electorate_is_blocs` reports.
            #
            # It fails in ONE direction only — always under-merging — so it
            # inflates the electorate and raises the bar above what a
            # diversified universe can independently supply. On asset returns
            # the same universe gives 3 blocs (EFA/SPY/VNQ | GSG | IEF) and a
            # bar of 1.50 against 2.50.
            #
            # **NOT A CHANGE TO THE CHECK (R3).** Rank order is preserved, so
            # nothing is reordered; this restores the units the threshold was
            # specified in. And it changes NO standing verdict: of the 31
            # measured, 16 clear KC1 on zero assets and 15 on exactly one, so
            # the most any can cast is 1.00 against the 1.50 bar. Adopted with
            # that already known, which is why it is not selection on results.
            asset_returns[t] = own_dated
            lengths[t] = len(own_dated)
            r_s, r_b = rpm(list(d.values())), rpm(own)
            kc1_by_asset[t] = bool(r_s and r_b and r_b > 0
                                   and r_s / r_b >= KC1_MULTIPLE)
            bench[t] = r_b
        if len(kc1_by_asset) < getattr(kc5_mod, "MIN_ASSETS", 3):
            kc1_by_asset = asset_returns = lengths = None

    # **KC2 AND KC3 THROUGH THE RATIFIED IMPLEMENTATION, WHERE IT APPLIES.**
    # `evaluate_kill_criteria` takes a trade ledger against ONE close series.
    # A basket test has no single close series — five instruments equal-
    # weighted have five — so on a basket these are reported as not measured
    # with that reason, rather than computed against an invented composite.
    # That is a real limitation of the ratified API meeting a basket runner,
    # and it is stated rather than worked around.
    kcr = {"kc1_ratio": ratio}
    if family in SINGLE and len(per) == 1:
        t = next(iter(per))
        try:
            trades, closes = trades_for(per, t, family, candidate, cost)
            full = kill_criteria.evaluate_kill_criteria(
                candidate=members[0]["strategy_id"], validator_asset=t,
                trades=trades, closes=closes)
            # KC1 stays the runner's own figure so the console and the record
            # cannot disagree; KC2 and KC3 are taken from the ratified
            # evaluation, which is the only thing that computes them.
            kcr["kc2_ratio"] = full.kc2_ratio
            if full.kc3_evaluated:
                kcr["kc3_ratio"] = (
                    f"pass={full.kc3_pass} on the largest drawdown-avoidance "
                    f"episode removed ({full.kc3_episode})")
        except Exception as exc:  # noqa: BLE001
            kcr["kc2_ratio"] = None

    # **REGIME-CONDITIONAL PERFORMANCE, ON REAL-TIME LABELS.**
    # `measurement_runner` refuses this measure unless the caller states
    # whether the labels were declared in real time — hindsight labels show
    # conditionality and say nothing about detectability. `filtered_labels`
    # is the causal labeller; `smoothed_labels` must never be used here.
    #
    # The labels are taken from the FIRST named instrument. On a basket that
    # is a proxy — the market's regime as seen through one member — and it is
    # stated rather than presented as the basket's own regime.
    by_regime = None
    try:
        anchor = tickers[0] if tickers[0] in per else next(iter(per))
        s = per[anchor]
        labels = regime_estimator.filtered_labels(
            [{"ts": d, "close": p} for d, p in s])
        if labels:
            buckets = {}
            for j, r in enumerate(base):
                i = WARMUP + j
                if i >= len(s):
                    break
                lab = labels.get(s[i][0])
                if lab:
                    buckets.setdefault(lab[0], []).append(r)
            # A bucket too thin to say anything is dropped rather than
            # reported: a "regime" of nine bars is a coincidence with a name.
            by_regime = {k: v for k, v in buckets.items() if len(v) >= 60}
            if len(by_regime) < 2:
                by_regime = None
    except Exception:  # noqa: BLE001
        by_regime = None

    dev_rows = None
    if len(base) >= 400:
        n = int(len(base) * 0.75)
        dev_rows = [_WFRow(i) for i in range(n)]

    out = mr.BacktestOutput(
        strategy_id=members[0]["strategy_id"], run_id=run_id,
        returns=base,
        # **THE LOSERS ARE THE POINT.** PBO asks whether the configuration that
        # won in-sample would rank below median out-of-sample, so it needs the
        # whole swept grid and not the winner. `ev` already held it.
        trial_returns=[v for v in ev.values()],
        development_rows=dev_rows,
        returns_by_regime=by_regime,
        # **NOT A CONVENIENCE FLAG.** True is asserted only because
        # `filtered_labels` recomputes its threshold from bars strictly before
        # each labelled one. Passing True with smoothed labels would turn a
        # hindsight artefact into a claim about detectability.
        regimes_declared_in_real_time=(True if by_regime else None),
        kc1_by_asset=kc1_by_asset, asset_returns=asset_returns,
        asset_history_lengths=lengths,
        kill_criteria_result=kcr,
        walk_forward_steps=5, walk_forward_purge=5, walk_forward_embargo=5)

    result, _ = mr.run_and_record(
        out, recorded_on=recorded_on,
        cost_model_version=f"{_COST.round_trip_bps:.1f}bps round-trip",
        code_hash=code_hash())
    # Every member of a duplicate group gets its OWN row. They share one
    # computation and that is stated in the note, but a strategy with no row
    # is a strategy the sheet cannot see.
    for m in members[1:]:
        mr.run_and_record(
            mr.BacktestOutput(**{**out.__dict__, "strategy_id":
                                 m["strategy_id"]}),
            recorded_on=recorded_on,
            cost_model_version=f"{_COST.round_trip_bps:.1f}bps round-trip",
            code_hash=code_hash())
    return result


#: Strategies whose stated candidate the rule could not read, so the family
#: default was used instead. Reported at the end of every run — a silent
#: substitution here is how nine strategies came to be tested with
#: parameters they never specified.
_CANDIDATE_FALLBACKS: list = []


def candidate_for(spec):
    """The parameters this strategy will actually be run with.

    **THE SPEC'S OWN VALUES WIN.** `E15_candidate_and_sweep` carries a
    precedence; where it is SPEC, the strategy stated its parameters and they
    govern. Where it is anything else, E15a's family convention filled the gap
    and the family grid governs — which is the ratified behaviour, not a
    fallback.
    """
    e15 = spec.get("E15_candidate_and_sweep") or {}
    fam = spec["family"]
    grid_list, fam_candidate = GRIDS[fam]
    # **PRECEDENCE RECORDS WHO DECIDED, NOT WHETHER TO USE IT.**
    #
    # This read `if precedence != "SPEC": return the family default`, so a
    # candidate recorded as CONVENTION was DISCARDED. The ratio strategies
    # were written that way on purpose — the METHOD is E15a's convention — but
    # their LEGS are the strategy's own, and throwing the whole candidate away
    # replaced S020's BTC/gold pair with the family's GLD/SLV example. It then
    # produced an empty series, because S020's `per` holds no silver.
    #
    # Found 2026-08-25 when S020 raised `no return series to test`. An
    # explicit candidate is used wherever one exists; `precedence` remains the
    # provenance record R1 requires, and is not a switch.
    cand = (e15.get("value") or {}).get("candidate")
    if not isinstance(cand, dict) or not cand:
        return grid_list, fam_candidate

    # **A CANDIDATE THE RULE CANNOT READ IS REFUSED LOUDLY, NOT SILENTLY.**
    #
    # E15a records some candidates in HUMAN notation — `lookback: "12-1"`,
    # `K: "top third"` — which states Jegadeesh & Titman's convention
    # precisely and is not what the rule's signature takes (`look: 252`,
    # `K: 2`). Passing it through raises KeyError; discarding it quietly
    # substitutes the family default for the strategy's own parameters, which
    # is the exact defect found this morning on nine strategies.
    #
    # So the fallback happens AND IS RECORDED. `_CANDIDATE_FALLBACKS` is
    # reported at the end of a run: a strategy running on family defaults when
    # its spec states something else is a finding, not a detail.
    missing = set(fam_candidate) - set(cand)
    if missing:
        _CANDIDATE_FALLBACKS.append(
            (spec["strategy_id"], fam, sorted(missing), dict(cand)))
        return grid_list, fam_candidate
    # **STRUCTURAL PARAMETERS COME FROM THE SPEC, NOT FROM THE GRID.**
    #
    # A grid entry like `{"leader": "BTC-USD", "N": 10}` mixes two kinds of
    # parameter: N is a KNOB to sweep, and `leader` says WHICH STRATEGY this
    # is. The grids were written with one example's structural values baked
    # in, so S048 — copper leading equities — was swept against configurations
    # led by BITCOIN, and S020's copper/gold ratio was swept against GLD/SLV
    # legs it does not hold, which returned an empty series and stopped the
    # run outright.
    #
    # That is worse than a crash where it does NOT crash: Hansen's SPA prices
    # a candidate against its pool, and a pool of different strategies makes
    # the p-value meaningless rather than merely wrong. R-KILL-4 defines k as
    # every configuration compared, and they must be configurations OF THIS
    # STRATEGY.
    #
    # Found 2026-08-25 when S020 raised `no return series to test`.
    STRUCTURAL = ("legs", "ticker", "leader", "series", "map", "kind")
    fixed = {k: v for k, v in cand.items() if k in STRUCTURAL}
    if fixed:
        grid_list = [{**g, **fixed} for g in grid_list]
        seen, uniq = set(), []
        for g in grid_list:
            key = json.dumps(g, sort_keys=True, default=str)
            if key not in seen:
                seen.add(key)
                uniq.append(g)
        grid_list = uniq

    # The stated candidate must be REACHABLE in the swept grid, or R-KILL-4's
    # k would not count the configuration that was actually chosen.
    if cand not in grid_list:
        grid_list = grid_list + [cand]
    return grid_list, cand


def signature(spec) -> tuple:
    """**What makes two specifications the SAME TEST.** Family, the params
    that will actually be swept, and the instruments. Two strategies matching
    on all three are one test however differently their prose reads.

    **THE PARAMS WERE NOT IN HERE UNTIL 2026-08-25, AND THIS DOCSTRING SAID
    THEY WERE.** It returned `(family, instruments)`, so strategies were
    grouped on family and universe alone and every member of a group ran with
    the FAMILY's candidate. Nine tested strategies state their own entry value
    and all nine were run with something else — S171 asked for a 10-period
    line and was tested at 252.

    Found by Hussain asking whether each strategy had been checked for rules
    of its own before being grouped. The answer was no, and the docstring had
    been asserting yes.
    """
    inst = spec["E_INSTRUMENT"]["value"]
    inst = tuple(sorted(inst)) if isinstance(inst, list) else (inst,)
    _, cand = candidate_for(spec)
    # **VALUES ARE STRINGIFIED, NOT USED RAW.** `aux_xs` carries a `map` of
    # ticker -> series name, and a dict is unhashable, so the raw tuple raised
    # the moment a family with a nested parameter existed. Stringifying keeps
    # the discrimination — two different maps still produce two different
    # signatures — without requiring every parameter to be a scalar forever.
    return (spec["family"], inst,
            tuple(sorted((k, json.dumps(v, sort_keys=True))
                         for k, v in cand.items())))


def code_hash():
    """The code identity a judged row carries. CL-244 (addendum 717, ruling 1:
    *"Every record row carries the release id"*): in a frozen release this is
    the release id from its stamp and no git is run; in the working tree it
    is HEAD as before; "unknown" where neither can be read, the same word as
    before so no reader changes."""
    try:
        from adaptive_apex.governance import live_root as _LR
        return _LR.code_hash(REPO)
    except Exception:
        pass
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO,
                                       text=True,
                                       stderr=subprocess.DEVNULL).strip()
    except Exception:
        return "unknown"


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    global _COST
    from adaptive_apex.research.library_retired import refuse
    refuse("scripts/run_specifications.py")      # CL-575: no run starts from the library
    ap = argparse.ArgumentParser()
    ap.add_argument("--recorded-on", required=True)
    ap.add_argument("--dry-run", action="store_true",
                    help="group and report, execute nothing")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--rerun", action="store_true",
                    help="re-run strategies this runner already recorded, "
                         "to add a measurement it did not carry before")
    args = ap.parse_args()

    specs = json.loads(SPEC_FILE.read_text(encoding="utf-8"))["specifications"]
    reg = load_register()
    prices = load_prices()

    runnable, skipped = [], []
    for x in specs:
        e = reg._entries and next(
            (r for r in reg.entries if r.strategy_id == x["strategy_id"]), None)
        if e is None:
            continue
        # **A RE-RUN IS NOT A RE-TEST.** The walk-forward was computed and
        # dropped before reaching the record; adding it does not change any
        # verdict, and the runner is deterministic, so the KC figures are
        # identical. Guarded behind a flag so an ordinary run never silently
        # overwrites a standing result.
        if e.outcome is not Outcome.NOT_TESTED:
            if not (args.rerun and e.note and "universe=" in e.note):
                continue
        for f in ("E9_entry", "E10_exit", "E_INSTRUMENT"):
            if x[f]["precedence"] == "SPEC_SILENT":
                skipped.append((x["strategy_id"], f, x[f]["basis"][:90]))
                break
        else:
            if x["data_verdict"] == "BLOCKED_DATA":
                skipped.append((x["strategy_id"], "DATA", x["data_blocker"]))
            elif x["family"] not in GRIDS:
                skipped.append((x["strategy_id"], "FAMILY",
                                f"no rule implemented for {x['family']!r}"))
            else:
                runnable.append(x)

    groups = {}
    for x in runnable:
        groups.setdefault(signature(x), []).append(x)

    print(f"specifications      {len(specs)}")
    print(f"  runnable          {len(runnable)}")
    print(f"  DISTINCT TESTS    {len(groups)}   <- identical (family, "
          f"instrument) run ONCE")
    print(f"  skipped           {len(skipped)}")
    dupes = {k: v for k, v in groups.items() if len(v) > 1}
    if dupes:
        print(f"\n  {sum(len(v) for v in dupes.values())} specifications "
              f"collapse into {len(dupes)} tests — identical BY "
              f"CONSTRUCTION, detected before running:")
        for k, v in sorted(dupes.items(), key=lambda kv: -len(kv[1]))[:8]:
            print(f"    {k[0]:<18} {'/'.join(str(t) for t in k[1]):<26} "
                  f"x{len(v):<3} {' '.join(s['strategy_id'] for s in v[:8])}")
    if args.dry_run:
        return 0

    todo = list(groups.items())[:args.limit] if args.limit else list(groups.items())
    dates = sorted({d for s in prices.values() for d in s})
    _COST = price_window(instrument_id="SPY", venue_id="ibkr",
                         account_class="retail_spot", dates=dates,
                         size_usd=10_000.0,
                         interim_per_side_bps=INTERIM_PER_SIDE_BPS,
                         interim_basis=INTERIM_BASIS,
                         known_by=args.recorded_on)   # CL-222: the trade's cost, not the day's belief
    cost = _COST.round_trip_bps / 10_000

    print(f"\n  {'test':<26}{'family':<18}{'KC1':>8}{'pass':>6}{'SPA p':>8}"
          f"  strategies")
    ran, failures, coverage = 0, [], []
    for sig, members in todo:
        family, tickers = sig[0], sig[1]
        per = series_for(prices, tickers)
        per = {t: s for t, s in per.items() if len(s) > WARMUP + 60}
        if not per or (family == "xs_momentum" and len(per) < 3):
            for m in members:
                reg.record(m["strategy_id"], Outcome.NOT_TESTED,
                           reason=f"universe {tickers} unusable for {family}")
            continue
        # **THE GROUP'S OWN CANDIDATE, NOT THE FAMILY'S.** Every member of a
        # group shares a signature, and the signature now includes the
        # candidate, so members[0] speaks for all of them by construction.
        grid_list, candidate = candidate_for(members[0])
        grid = {f"g{i}": p for i, p in enumerate(grid_list)}
        ev = {k: evaluate(per, family, p, cost) for k, p in grid.items()}
        base_key = next(k for k, p in grid.items() if p == candidate)
        base = ev[base_key]

        # **THE BENCHMARK MUST SPAN THE BARS THE STRATEGY ACTUALLY TRADED.**
        #
        # This indexed positionally over the LONGEST series. `ratio_rotation`
        # and `xs_aux_momentum` trade the INTERSECTION of their legs' dates —
        # CPER starts in 2011 and GLD in 2004 — so the strategy series and the
        # benchmark covered different windows and `hansen_spa` refused the
        # comparison outright. It was right to: KC1 is a ratio, and a ratio
        # whose numerator and denominator span different periods is not a
        # comparison between a strategy and its benchmark, it is a comparison
        # between two calendars.
        #
        # Built from the shared date set instead, positional indexing dropped.
        # Found 2026-08-25, after the same guard caught the same class of
        # defect twice already in this run.
        common = sorted(set.intersection(*[{d for d, _ in s}
                                           for s in per.values()])) \
            if len(per) > 1 else sorted(d for d, _ in next(iter(per.values())))
        at = {t: {d: i for i, (d, _) in enumerate(s)} for t, s in per.items()}
        bh = []
        for j in range(WARMUP, len(common)):
            d, prev = common[j], common[j - 1]
            day, k = 0.0, 0
            for t, s in per.items():
                i0, i1 = at[t].get(prev), at[t].get(d)
                if i0 is not None and i1 is not None and s[i0][1] > 0:
                    day += math.log(s[i1][1] / s[i0][1]); k += 1
            if k:
                bh.append(day / k)
        # A residual length difference means the strategy family emits on a
        # different cadence again. Aligned from the END, where both series
        # finish on the most recent shared bar, and never padded.
        if len(bh) != len(base) and bh and base:
            n = min(len(bh), len(base))
            bh, base = bh[-n:], base[-n:]
        a, b = rpm(base), rpm(bh)
        ratio = (a / b) if (a and b and b > 0) else None
        kc1 = bool(ratio and ratio >= KC1_MULTIPLE)
        spa = spa_test(candidate=members[0]["strategy_id"],
                       candidate_returns=base,
                       pool_returns={k: v[:len(base)] for k, v in ev.items()
                                     if k != base_key},
                       benchmark_returns=bh[:len(base)],
                       block_length=KC4_BLOCK_LENGTH,
                       resamples=KC4_RESAMPLES, seed=KC4_SEED)
        kc4 = kc4_verdict(spa, alpha=KC4_SIGNIFICANCE_LEVEL)
        wfr = walk_forward_score(per, family, candidate, cost)

        # **THE MEASUREMENT SUITE, WHICH THIS RUNNER IMPORTED AND NEVER
        # CALLED.** Everything it needs is already in this scope.
        run_id = ("spec-" + hashlib.sha256(
            f"{family}|{'/'.join(str(t) for t in tickers)}|{args.recorded_on}"
            .encode()).hexdigest()[:12])
        try:
            meas = record_measurements(
                members=members, family=family, tickers=tickers, per=per,
                base=base, ev=ev, bh=bh, ratio=ratio, candidate=candidate,
                cost=cost, recorded_on=args.recorded_on, run_id=run_id)
        except Exception as exc:  # noqa: BLE001
            # A measurement failure must not silently degrade to "not
            # measured" — it is reported and counted.
            meas = None
            failures.append((family, tickers, f"{type(exc).__name__}: {exc}"))

        ids = " ".join(m["strategy_id"] for m in members)
        wf_txt = ("--" if wfr is None else
                  f"{wfr['folds_positive']}/{wfr['folds_scored']}")
        if meas is not None:
            coverage.append((family, tickers, meas))
        print(f"  {'/'.join(str(t) for t in tickers)[:24]:<26}{family:<18}"
              f"{'' if ratio is None else round(ratio,3):>8}{str(kc1):>6}"
              f"{spa.p_consistent:>8.4f}{wf_txt:>7}  {ids}")

        note = (f"KC1 {None if ratio is None else round(ratio,3)}x "
                f"family={family} universe={'/'.join(str(t) for t in tickers)} "
                f"SPA p={spa.p_consistent:.4f} kc4={kc4}. "
                + (f"IDENTICAL TEST shared with {len(members)-1} other "
                   f"specification(s): {ids} — same family and same universe, "
                   "so one computation. Recorded on each, and they are ONE "
                   "strategy for coverage purposes."
                   if len(members) > 1 else "")
                + ("" if wfr is None else
                   f" WALK-FORWARD: {wfr['folds_positive']}/"
                   f"{wfr['folds_scored']} folds positive, per-fold "
                   f"{wfr['per_fold_rpm']}, anchored {wfr['anchored']} vs "
                   f"rolling {wfr['rolling']} ({wfr['plan']})."))
        for m in members:
            reg.record(m["strategy_id"],
                       Outcome.PASS if (kc1 and kc4) else Outcome.KILL,
                       note=note)
        ran += 1
        if ran % 10 == 0:
            save(reg)
    save(reg)
    print(f"\n  ran {ran} distinct tests covering "
          f"{sum(len(v) for _, v in todo)} specifications")
    print(f"  cost: {_COST.summary()[:100]}")

    # **WHAT WAS MEASURED, AND WHAT WAS NOT AND WHY.** Reported here rather
    # than left to be inferred from the records: a measure absent from a row
    # and a measure that could not be taken look identical from outside, and
    # that ambiguity is what let six measures sit unrun without anyone seeing.
    if coverage:
        taken, unmet = {}, {}
        for _, _, m in coverage:
            for k in m.measured:
                taken[k] = taken.get(k, 0) + 1
            for k in m.missing_inputs:
                unmet.setdefault(k, m.skipped[k])
        print(f"\n  MEASUREMENT COVERAGE over {len(coverage)} distinct tests")
        for k in sorted(taken, key=lambda x: -taken[x]):
            print(f"    {k:<26}{taken[k]:>4}/{len(coverage)}")
        if unmet:
            print("\n  NOT MEASURED — the run did not produce the inputs:")
            for k, why in sorted(unmet.items()):
                print(f"    {k:<26}{why[:96]}")
        blocked = sorted(coverage[0][2].structurally_blocked)
        if blocked:
            print("\n  NOT MEASURABLE BY ANY RUN TODAY: " + ", ".join(blocked))
    if failures:
        print(f"\n  MEASUREMENT FAILURES {len(failures)} — these are defects, "
              "not absent inputs:")
        for fam, tick, why in failures:
            print(f"    {fam:<18}{'/'.join(str(t) for t in tick)[:22]:<24}{why[:80]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

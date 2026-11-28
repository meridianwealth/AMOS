"""Per-strategy stop-out distance — R-CL-16's limit against the leg's own
drawdown (charter build order A3b, 2026-09-19).

THE GAP, NAMED (R3): the money page's kill board reads the per-class
envelopes and stated that the ONE distance nobody emits is the per-strategy
stop-out. No store carries it: the envelope engine computes R-CL-16's limit
for the whole BOOK at the T2 gate and discards the object
(`dynamic_envelope`), the T2 status object carries sizing evidence but no
limit, and `t1_state.jsonl` carries equities only. What this does that no
check requires: the limit is the RULED calculator's — `drawdown_limit.
calculate` with the bootstrap half from `monte_carlo.path_risk`, worse-of
per R-CL-19 — never a re-derivation; a leg below the ruled 30-informative-
observation floor (`dynamic_envelope.MIN_FORWARD_OBS`, reused not
re-chosen; an informative step is a non-zero return, `evidence_sizing`'s
own definition) is UNMEASURED and says so with its counts, while its
current drawdown (plain arithmetic on its equity history) is still
reported; the calculator's refusal is a stated status, never a throw;
the resampler's seed is fixed so the same history projects the same
figure (the emitter builds twice for the metamorphic pin).

DETERMINISM: no clock; `seed` is a constant threaded to the resampler.

*Dated note, 2026-10-13 (F64 / CL-202, ledger addendum of that date):* the
leg's returns were handed to the calculator and the resampler as SIMPLE
returns (`returns_from_equity`, b/a - 1), and both read LOG returns — the
resampler compounds `exp(r)` ("Log returns in, fraction out") and
`forward_judge.compounded_limit` converts the closed form as a log loss by
1 - exp(-x). So the resampled drawdowns were understated by about r^2/2 a
step, a 1000x step (the voided MXNZAR re-scale, S-BG-7900) overflowed into a
"refused", and the non-positive-mean refusal read the SIMPLE mean, which
stays positive on a leg whose compounded equity decays (volatility drag).
Both now take `log_returns_from_equity` — ln(b/a), which reproduces the
equity's own drawdown exactly — declared to the resampler as
`returns_kind="log"`. `returns_from_equity` is unchanged and still counts the
informative steps (a zero is a zero in either unit). Evidence and sources:
`research/R-F64-return-units.md`; gate `scripts/mc_f64_return_units.py`.
"""

from __future__ import annotations

import math
from typing import Optional, Sequence

from adaptive_apex.testing.dynamic_envelope import MIN_FORWARD_OBS

#: A priori, stated: the resampler needs a seed; fixed so a projection of
#: the same history is byte-identical (the emit is a function of the store).
SEED = 20260919
#: The resampler's OWN floor — `monte_carlo.path_risk` refuses fewer than
#: 100 periods ("the tail would be an artefact of the sample length");
#: reused here so the second floor is stated as UNMEASURED up front rather
#: than surfacing as a refusal after the informative floor is cleared.
RESAMPLER_MIN_PERIODS = 100


def returns_from_equity(equity: Sequence[float]) -> list:
    out = []
    for i in range(1, len(equity)):
        a, b = equity[i - 1], equity[i]
        if isinstance(a, (int, float)) and isinstance(b, (int, float)) and a > 0:
            out.append(float(b) / float(a) - 1.0)
    return out


def log_returns_from_equity(equity: Sequence[float]) -> list:
    """ln(b/a) over the same steps `returns_from_equity` keeps — the unit
    the R-CL-16 machinery reads (F64 / CL-202). Compounding these by exp
    reproduces the equity path exactly, so the resampler's realised drawdown
    IS the leg's. A step to a non-positive equity is skipped, as there."""
    out = []
    for i in range(1, len(equity)):
        a, b = equity[i - 1], equity[i]
        if (isinstance(a, (int, float)) and isinstance(b, (int, float))
                and a > 0 and b > 0):
            out.append(math.log(float(b) / float(a)))
    return out


def current_drawdown(equity: Sequence[float]) -> float:
    """The leg's drawdown NOW from its own peak, as a POSITIVE loss
    fraction (0.0 at a new high)."""
    peak, cur = None, None
    for e in equity:
        if not isinstance(e, (int, float)):
            continue
        cur = float(e)
        peak = cur if peak is None else max(peak, cur)
    if peak is None or peak <= 0 or cur is None:
        return 0.0
    return max(0.0, (peak - cur) / peak)


def stopout_for_leg(equity: Sequence[float], *, seed: int = SEED,
                    min_informative: int = MIN_FORWARD_OBS) -> dict:
    """One leg's stop-out picture. Statuses:
      measured   — the limit is R-CL-16's (worse-of with the bootstrap p95)
      unmeasured — below the ruled informative floor; counts stated
      refused    — the ruled calculator or resampler refused; reason stated
    `room` = limit − dd_now (loss fractions); negative means BREACHED."""
    rets = returns_from_equity(equity)
    n_inf = sum(1 for r in rets if r != 0.0)
    dd = current_drawdown(equity)
    base = {"n_steps": len(rets), "n_informative": n_inf,
            "dd_now": round(dd, 6), "limit": None, "room": None,
            "binding_source": None, "bars_to_loss": None,
            "tuw_limit_bars": None,
            # the two halves the worse-of chose between, so a reader can put
            # them in one unit (CL-199: the closed form is a SUM of returns,
            # the bootstrap a compounded fraction) — reported, never acted on
            # here
            "closed_form_loss": None, "bootstrap_loss": None,
            # F64 / CL-202: the unit both halves were computed in
            "returns_unit": "log"}
    if n_inf < min_informative:
        base.update({"status": "unmeasured",
                     "basis": (f"{n_inf} informative of {len(rets)} steps — "
                               f"below the ruled {min_informative}-observation "
                               f"floor; no R-CL-16 limit is computable yet")})
        return base
    if len(rets) < RESAMPLER_MIN_PERIODS:
        base.update({"status": "unmeasured",
                     "basis": (f"{len(rets)} steps — below the resampler's "
                               f"{RESAMPLER_MIN_PERIODS}-period floor for a "
                               f"drawdown distribution (R-CL-19's bootstrap "
                               f"half); {n_inf} informative")})
        return base
    try:
        from adaptive_apex.research.monte_carlo import path_risk
        from adaptive_apex.research.drawdown_limit import calculate
        lrets = log_returns_from_equity(equity)
        risk = path_risk(lrets, seed=seed, returns_kind="log")
        lim = calculate(lrets, bootstrap_p95=risk.maxdd_p95)
    except Exception as exc:                 # the ruled machinery refusing
        base.update({"status": "refused",
                     "basis": f"R-CL-16 calculator refused: {type(exc).__name__}: "
                              f"{str(exc)[:160]}"})
        return base
    limit = float(lim.binding_loss)
    base.update({"status": "measured", "limit": round(limit, 6),
                 "room": round(limit - dd, 6),
                 "binding_source": lim.binding_source,
                 "bars_to_loss": int(lim.bars_to_loss),
                 "tuw_limit_bars": float(lim.time_under_water_limit_bars),
                 "closed_form_loss": round(float(lim.closed_form_loss), 6),
                 "bootstrap_loss": (None if lim.bootstrap_loss is None
                                    else round(float(lim.bootstrap_loss), 6)),
                 "basis": (f"R-CL-16 limit {limit:.2%} ({lim.binding_source}, "
                           f"worse-of per R-CL-19; closed-form "
                           f"{lim.closed_form_loss:.2%}, bootstrap p95 "
                           f"{(lim.bootstrap_loss or 0):.2%}) on {n_inf} "
                           f"informative of {len(rets)} steps, log returns; "
                           f"seed {seed}")})
    return base


_MEMO: dict = {}
_MEMO_MAX = 256


def stopout_memo(sid: str, equity: Sequence[float], **kw) -> dict:
    """The same history projects the same figure; the resampler costs
    ~0.7 s per measured leg, so a bounded in-process memo keyed on the
    history itself keeps the emit cheap."""
    key = (sid, tuple(float(e) for e in equity if isinstance(e, (int, float))),
           tuple(sorted(kw.items())))
    hit = _MEMO.get(key)
    if hit is not None:
        return dict(hit)
    out = stopout_for_leg(equity, **kw)
    if len(_MEMO) >= _MEMO_MAX:
        _MEMO.clear()
    _MEMO[key] = dict(out)
    return out

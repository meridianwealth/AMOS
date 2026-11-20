"""THE STEPPING VIEW: every rule is handed the series as it stood at its own bar.

F199 / CL-851, RULED option (a) by Hussain (*"yes"*, ledger note 93827a16, carried in addendum
1321). His specification: *"a replay engine that hides future candles and steps forward one bar at a
time"*. Research and gate: research/R-F199-pit-replay-proofs.md Part 5. The gate
`scripts/mc_f199_cl851_stepview.py` was GREEN on seeds 851, 20261118, 5851 and 77851 (d4ae7816;
bc40ad9a ran on the pinned blob):
  * 0 position differences over 258 family x grid x series checks per seed;
  * cost at most 2.98x a whole-series loop, linear.

*Dated note, 2026-11-20 (CL-905, session A1):* that cost line was measured on the families the
gate walks, and `intraday_momentum` was not one of them. Its role memo was keyed on the series'
length, which this view changes at every bar, so it cost time QUADRATIC in bars (2,000 bars:
16.7 s viewed against 0.018 s whole, measured at b42fee28). The rule now asks
`intraday_session.role_at` for one decision; `tests/test_cl905_intraday_step_role.py` holds the
cost linear by count and the answer equal to the prefix's roles at every bar.

THE GAP (R3). Before this, every engine called `fn(series, i, params, pos)` with the WHOLE series. A
rule that read `s[i+1]`, `s[-1]` or `max(s)` saw the future in every backtest, holdout and replay,
and nothing structural stopped it. `rule_bench.causal` ran only at a family's admission.

WHAT THE VIEW IS. One object per bar, no copy:
  * `len(view)` is i+1;
  * a negative index counts back from bar i;
  * an index past i RAISES `FutureRead`, which names the bar;
  * a slice is clipped to bar i;
  * iteration stops at bar i.

THE ONE DECLARED EXCEPTION. Two causal whole-series caches compute their path once over the
underlying series and are read at bar i: `run_specifications._ema` and `_vrp_path`. This is the
hybrid every stream engine ships (step 2: Backtesting.py `init()`, Backtrader `runonce`). Only they
may call `base_of`. `tests/test_f199_stepping_view.py` holds that list closed by census. Their
causality is PROVEN per code fingerprint by `replay_proof`, with closes AND aux rows cut (O4 + O5),
not hidden by the view.

SECOND SERIES. The ruling covers leaders and basket members. Among the stepped rules
(`rs.SINGLE`) no rule is handed a second positional series today. `lead_lag`'s leader is read BY
DATE from the aux store, and that read is proven by the aux cut. `view_all` views a mapping of
series for any engine that passes one. The basket evaluators (`rs.evaluate`'s xs_momentum,
low_vol, vol_target, aux_xs, ratio, event) are date loops, not stepped rules, and are stated in the
build's addendum.
"""
from __future__ import annotations

from typing import Mapping, Sequence


class FutureRead(IndexError):
    """A rule read a bar after the one it is deciding."""


class StepView:
    __slots__ = ("_base", "_i")

    def __init__(self, s: Sequence, i: int):
        self._base, self._i = s, i

    def __len__(self) -> int:
        return self._i + 1

    def __getitem__(self, k):
        if isinstance(k, slice):
            return [self._base[j] for j in range(*k.indices(self._i + 1))]
        if k < 0:
            k += self._i + 1
            if k < 0:
                raise IndexError("before the first bar")
        if k > self._i:
            raise FutureRead(f"a rule read bar {k} while deciding bar {self._i}")
        return self._base[k]

    def __iter__(self):
        return (self._base[j] for j in range(self._i + 1))

    def __repr__(self) -> str:
        return f"StepView(bar {self._i} of {len(self._base)})"


def view(s: Sequence, i: int) -> StepView:
    return StepView(s, i)


def view_all(series_by: Mapping[str, Sequence], i: int) -> dict:
    """Every second series of an engine, viewed at the same bar (the ruling's leaders and members)."""
    return {k: StepView(v, i) for k, v in series_by.items()}


def base_of(s):
    """THE DECLARED UNWRAP: the underlying series of a view. Called ONLY by the two causal
    whole-series caches (`run_specifications._ema`, `_vrp_path`), by census."""
    return s._base if isinstance(s, StepView) else s


def step(fn, s: Sequence, i: int, params, pos):
    """One decision of a rule at bar i, through the view."""
    return fn(StepView(s, i), i, params, pos)

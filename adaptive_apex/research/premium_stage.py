"""The PREMIUM STAGE — where the creation loop hands a premium to the hold
route, and a bucket to its verdict (CL-74, CL-75, CL-46's member detail).

**THE GAP, NAMED BEFORE THE BUILD (R3).** `hold_route` and `bucket_verdict`
are functions; without a caller the gap is still open (a module no standing
loop reaches is BUILT, NOT WIRED — the health estate's own finding). This is
the one seam `scripts/loop_background.py` calls: `observe` once per prepared
instrument, `sweep_end` once per sweep. Every call is guarded by the loop: a
stage failure is logged and never breaks the sweep.

WHAT A SWEEP DOES HERE
======================
`observe(sym, interval, series, labels, cost)` — daily bars only (a hold has
no bar size of its own; BATCH-006 judged holds on 1d):
  1. asset class (`routing.asset_class_of`); fx is refused by name
     (`hold_route.HOLD_ASSET_CLASSES`, R-F15-2);
  2. the hold's dated returns, restricted to the dates the labeller covers
     (the judge's own convention), split by `holdout.boundary_for_dated`;
  3. ONCE PER INSTRUMENT, EVER: the screen registers `HOLD-SCREEN-<sym>-1d`
     BEFORE it looks, then reads the DEVELOPMENT window only
     (`hold_route.nominate_hold`, the arm rule R-D chose) and resolves the
     trial with its answer in a fixed `key=value` form this module alone
     writes and reads (`_SCREEN_FORM`);
  4. a nomination registers `HOLD-<sym>-1d` by route `hold-premium`, judges
     it on the holdout (`hold_route.judge_hold`, deflated by EVERY hold
     screen in the pool), resolves it, and writes the judged row to the loop's
     own pass or failure ledger with `route` as a field.
`sweep_end()` — per (P-R33 bucket, asset class) with at least
`MIN_BUCKET_MEMBERS` daily members observed this sweep: the members' hold
returns on their COMMON dates, split the same way, the verdict on the
DEVELOPMENT matrix (`bucket_verdict.read`) registered first as
`BUCKET-SCREEN-...`; a SINGLE_NAME verdict nominates that member's hold (the
SAME trial id as the hold route's, so one instrument is never two trials), a
BUCKET_WIDE verdict the equal-weight basket. Every verdict, and every basket
judgement, is one row of `BUCKET_RECORD`.

~~WHY A BASKET PASS DOES NOT ENTER THE TESTER (stated, a LIMIT)
=============================================================
A single-instrument hold pass is a row the tester's intake already admits
(`testing/intake.py` `verify`; `buy_and_hold` runs in `averaged_position`). A
BASKET has no paper route: R-CL-27 rules pooled conventions for a
multi-instrument strategy as a separate ruling, and none is given for a
basket hold. So a basket pass is RECORDED in `BUCKET_RECORD` with
`final_pass` and never written to the pass ledger.~~

A BASKET'S PAPER ROUTE — F115 / CL-401, R-CL401-1 RULED (addendum 1588)
=====================================================================
*(Dated 2026-12-03, session A1; the section above is struck by this ruling.)*
Hussain ruled the pooled conventions, *"yes to both"*: (b-M21) with (7) and
(3'') strict, for DAILY bars only (`basket_hold`, which carries them). So:
  * with `requirements` given (the loop passes the live one), a bucket's
    members are reduced BEFORE the verdict to the largest tradeable group
    sharing one requirement key, crypto members outside section 8 group A
    excluded first; every excluded member is recorded on the verdict row with
    its key, and a group below `MIN_BUCKET_MEMBERS` is recorded as
    `BASKET_REQUIREMENTS_REFUSED` with no look taken. `requirements` None
    reads no requirement (a direct caller with planted names);
  * a BUCKET_WIDE basket is judged as 1/N of SIMPLE returns rebalanced every
    21 bars, each member's turnover charged at its own registry fee
    (`basket_hold.judge_returns`), no longer the mean of log returns;
  * a basket's final pass is written to the pass ledger with `instruments`
    (its members) and `judged_object` (the convention), so the tester's
    intake admits it and the paper twin steps it leg by leg and scores it
    with the same convention (`scripts/t1_paper_run.py`).

WHY THE BUCKET IS CUT BY ASSET CLASS — R-F15-3 (self-resolved, PROVISIONAL)
===========================================================================
The live P-R33 bucket mixes 84 crypto, 80 US equity, 18 fx and 2 LSE names:
it groups by which timing families are PRESENT, not by what a hold is paid
for. A premium is a property of an asset class (Asness, Moskowitz & Pedersen
2013; Israel & Moskowitz 2013), and a basket must be holdable on one
calendar. So a bucket's verdict is read per asset class inside it. Reverting
is `CUT_BY_CLASS = False`.

WHICH BYTES A HOLD WAS JUDGED ON — CL-484 (F29's block at the second judge)
==========================================================================
F29 (CL-120, addendum 761) put a `data` block on every judged row the
timing judge writes; this stage writes to the SAME stores and wrote none, so
every hold row read UNRECORDED and the tester could never anchor a hold
holder JUDGED. `observe` now takes the source identity the data layer served
(`market_data.source_identity`, passed by the loop) and computes F29's own
block (`fingerprint.judged_data_block`) from the series exactly as handed in,
BEFORE the screen is registered, keyed by symbol. It rides the screen's and
the nomination's registration basis, every single-name row as `data`, and a
basket row as `data_members`. It records and gates nothing: no decision
reads it (research/R-CL484-premium-judged-bytes.md).

WHEN AND IN WHICH RUN A HOLD WAS JUDGED — CL-502 (F09's record, second judge)
============================================================================
F09 (CL-69, CL-87, addendum 693) made the timing judge's every judgement a
journaled event and every judged row carry `record` (`run_id`, `t_start`,
`t_end`, `duration_s`, `data_as_of`); this stage wrote its rows to the SAME
stores with neither, so a hold verdict could not be placed in a run or in
time, a run killed mid-hold-judge left a registered batch and silence, and
`judgement_record`, which keys every row on `batch_id`, raised on the first
hold row. Each hold judgement now goes through `loop_record.Judgement` — the
one class the timing judge's decorator also writes through — with the intent
journaled BEFORE the nomination is registered, and its row carries
`batch_id` (the pool's trial id) and `record`. `data_as_of` is the newest bar
the judge read (the last holdout date). The hold SCREEN is a look, not a
judgement: it is registered and resolved in one step with no row, and is not
journaled (research/R-CL502-hold-run-record.md).

F06'S TWO SLOTS ON EVERY HOLD TRIAL — CL-738 (F06, RULED option (a))
====================================================================
**THE GAP, NAMED BEFORE THE BUILD (R3).** F06 (CL-55, CL-78, CL-200) gave
every timing-route trial its regime label at registration and its measured
cluster at resolution, and every timing judged row `cluster_id` and
`clustering_method`. This stage registered, resolved and judged with
neither: on the live stores of 2026-11-17, 915 hold registrations (711
screens, 204 nominations) carried no label and 204 hold judged rows no keys.
So the registry could not say which regimes a hold looked at, and a hold's
deflation could not be checked against a cluster it claimed. Since CL-612's
ruling the F06 gate excluded these rows BY NAME; Hussain ruled the
follow-up, option (a): one bookkeeping for every judged row (ledger note
e0f96f52 under addendum 1256, and the regime-label extension of 2026-11-16).

  * **The label** is F06's own join (`trial_registry.join_regime_label`) on
    the instrument's causal labels as the loop hands them in, over the
    window the trial's statistic reads, exactly as the timing route: the
    hold SCREEN reads the DEVELOPMENT window, so it carries that window's
    composition; the NOMINATION is judged on the holdout, so it carries the
    held window's, as a timing batch does. Both windows are fixed by dates
    alone, so the labels are known before any return is scored.
  * **The cluster** is F06's own partition (`trial_clustering.cluster_trials`,
    `trial_registry.assign_cluster_ids`), scoped to the nomination's trial id,
    over the candidates that judgement chose among. A hold has zero
    parameters, so it chose among ONE: the clusterer reports the nominal
    count with its reason and the id reads `NOMINAL:<trial id>:1/1`. It is
    written at resolution and on the judged row, as F06 writes the timing
    batch's.

**WHAT MOVES, AND WHAT MUST NOT.** No count and no verdict: `pool_deflation`
reads `cluster_id` on SWEEP VARIANTS only and counts each hold screen by id,
and the row's `effective_trials` stays the programme's pool count. For a
one-member partition the timing judge's own formula (`eff_n` = max(K, 2),
then max(eff_n, pool + eff_n - max(K, 2))) gives that same pool count, which
is the measurement CL-738 said was missing (research/R-CL738-hold-f06-slots.md).
**WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE:** the screens carry their
dev-window label too (no gate reads a screen's cluster), and the bucket
route's single-name nominations carry their member's own label.
~~**A LIMIT, STATED:** a BASKET nomination has no one instrument's labels; it
carries no regime label, and neither does a `BUCKET-SCREEN-` look. Logged as
its own row rather than labelled by a labeller calibrated on single names.~~
*(Dated 2026-11-17, CL-758 RATIFIED by Hussain, ledger note 09c2797a:)* a basket
nomination and a `BUCKET-SCREEN-` look carry the POOLED label: each member's own
FILTERED labels joined over the common window, counted in member-bars x M
members (`trial_registry.join_pooled_regime_label`; research/R-CL758-basket-regime-label.md).

DETERMINISM: `run_on` and `seed` are threaded; nothing reads a clock.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Callable, Dict, List, Mapping, Optional, Sequence, Tuple

import numpy as np

from adaptive_apex.research import basket_hold as bh
from adaptive_apex.research import bucket_verdict as bv
from adaptive_apex.research import creation_route
from adaptive_apex.research import hold_route as hr
from adaptive_apex.research import hold_selection as hsel
from adaptive_apex.governance.locked_append import open_append

VERSION = "premium-stage-1"           # 2026-10-26, F15
HOLD_INTERVAL = "1d"
#: R1 — chosen a priori: a leave-one-out reading on two members leaves a
#: single name as "the rest"; three is the smallest bucket with a rest.
#: One owner (F115 / CL-401, session A12, 2026-12-23): read from
#: `basket_hold.MIN_MEMBERS`, whose own comment says the stage imports it
#: from there, so the floor the stage nominates with is the floor T1 retires
#: a paper basket with. Was the literal 3 until then; the value is unchanged.
MIN_BUCKET_MEMBERS = bh.MIN_MEMBERS
#: R-F15-3 (self-resolved, provisional).
CUT_BY_CLASS = True
#: CL-744 (F15, 2026-11-16): a bucket record row for a sweep whose
#: development window is below `bucket_verdict.MIN_BARS`. It is not a
#: verdict and carries no trial id: no look was taken.
DOMAIN_WAIT = "domain_wait"
BASKET_REFUSED_UNPRICED = "basket_refused_unpriced"   # CL-765
#: CL-401 (R-CL401-1 (7)): a bucket whose largest tradeable same-requirement
#: group is below `MIN_BUCKET_MEMBERS`. No look is taken and no trial registered.
BASKET_REQUIREMENTS_REFUSED = "basket_requirements_refused"
#: The words `bucket_verdict.read` puts in a below-domain reason, which the
#: stage resolved into the pool before CL-744 (`f"bucket verdict
#: {verdict}; {reason}"`). Only such a resolution is a spend without a look.
_BELOW_DOMAIN_MARK = "below the verdict's domain of"
#: The suffix of the ONE successor look a below-domain spend may take.
SUCCESSOR_SUFFIX = "-INDOMAIN"
_SCREEN_FORM = re.compile(r"hold-screen dev_sr=(-?[0-9.eE+-]+|nan) psr=(-?[0-9.eE+-]+|nan) nominate=(True|False)")


def _sr(x: Sequence[float]) -> float:
    a = np.asarray(x, dtype=float)
    sd = float(a.std(ddof=1)) if len(a) > 1 else 0.0
    return float(a.mean()) / sd if sd > 0 else 0.0


class PremiumStage:
    def __init__(self, *, pool_path, passes_path, failures_path, bucket_record,
                 run_on: str, seed: int, bucket_of: Mapping[str, str],
                 cut_version: str = "", log: Callable[[str], None] = print,
                 asset_class_of: Optional[Callable[[str], str]] = None,
                 held_book_fn: Optional[Callable[[], Sequence[tuple]]] = None,
                 g4_clocks_fn: Optional[Callable[[str, dict], tuple]] = None,
                 needs_path=None, record_fn: Optional[Callable] = None,
                 requirements: Optional["bh.Requirements"] = None):
        self.pool = Path(pool_path)
        #: CL-401 (R-CL401-1 (7), (3'')): what a bucket's members are reduced by
        #: before the verdict (`basket_hold.nominate`). None reads none.
        self.requirements = requirements
        #: F09 / CL-502: the loop's run record (`loop_background._record`).
        #: Each hold judgement is journaled write-ahead through it and its
        #: row carries `record`, as the timing judge's do; None, or a record
        #: not yet armed, journals nothing (`loop_record`'s arming rule).
        self.record_fn = record_fn or (lambda: None)
        #: F10 / CL-503: the creation loop's registration-needs store
        #: (`cell_cost.REGISTRATION_NEEDS_BASENAME`). A single-name pass the
        #: order edge cannot price names its own unblock there, exactly as the
        #: timing judge's passes have since CL-06. None writes no need row.
        self.needs = Path(needs_path) if needs_path else None
        self.passes = Path(passes_path)
        self.failures = Path(failures_path)
        self.bucket_record = Path(bucket_record)
        self.run_on = run_on
        self.seed = int(seed)
        self.bucket_of = dict(bucket_of or {})
        self.cut_version = cut_version or "uncut"
        self.log = log
        if asset_class_of is None:
            from adaptive_apex.data_vendors.routing import asset_class_of
        self.asset_class_of = asset_class_of
        #: The loop's held book (`loop_background._held_book`), read for g4 the
        #: same way every judged cell's is. None = an empty book, which g4
        #: records as the cold-start triviality.
        self.held_book_fn = held_book_fn or (lambda: ())
        #: F02 / CL-409: (symbol, held map) -> (member clocks, the candidate's
        #: own clock) for g4's daily join (`loop_background._g4_daily_clocks`).
        #: None, or a basket (no one symbol), = the files' own dates.
        self.g4_clocks_fn = g4_clocks_fn or (lambda sym, held_map: (None, None))
        #: The pool's ids, read ONCE (the pool holds tens of thousands of rows
        #: and the loop observes hundreds of instruments a sweep); every id
        #: this stage registers is added as it is written.
        _rows = list(self._pool_rows())
        self._ids = {t.trial_id for t in _rows}
        #: CL-744: bucket screens resolved UNMEASURED BELOW the domain before
        #: the fix (the live pool's two of 2026-10-29). They were registered
        #: but read no statistic, so each may take ONE successor look.
        self._spent_below_domain = {
            t.trial_id for t in _rows
            if t.trial_id.startswith("BUCKET-SCREEN-")
            and _BELOW_DOMAIN_MARK in (t.result_summary or "")
            and (t.result_summary or "").startswith(
                f"bucket verdict {bv.UNMEASURED};")}
        self._dated: Dict[str, List[Tuple[str, float]]] = {}
        self._cost: Dict[str, float] = {}
        # CL-765: each member's GROSS hold returns and last observed price, so
        # a basket charges its OWN fee at the member notional on ITS OWN window.
        self._gross: Dict[str, List[Tuple[str, float]]] = {}
        self._last_px: Dict[str, float] = {}
        self._member_fees: Dict[Tuple[str, ...], Dict[str, float]] = {}
        #: F10 / CL-503: (cost source, cost basis) per symbol, as the loop
        #: charged it (`cell_cost`); (None, None) when the caller named none.
        self._cost_src: Dict[str, Tuple[Optional[str], Optional[str]]] = {}
        #: CL-484: F29's `data` block per symbol, taken at `observe` from the
        #: series as handed in — keyed by symbol so a bucket nomination at
        #: sweep end carries its member's own block.
        self._data: Dict[str, dict] = {}
        #: CL-738: F06's regime label of each symbol's HELD window, joined at
        #: `observe` from the labels the loop handed in; a nomination of that
        #: symbol (the hold route's or the bucket route's) carries it.
        self._held_label: Dict[str, Optional[str]] = {}
        #: CL-758: each observed symbol's own FILTERED labels on its dated bars, kept for `sweep_end`,
        #: where a bucket's look and a basket's nomination join them as the POOLED label.
        self._labels: Dict[str, dict] = {}
        self.counts = {"observed": 0, "refused_class": 0, "screened": 0,
                       "already_screened": 0, "nominated": 0, "passed": 0}

    # ------------------------------------------------------------ helpers
    def _pool_rows(self):
        from adaptive_apex.research.trial_registry import read
        return read(self.pool) if self.pool.exists() else ()

    def _screen_stats(self) -> Tuple[int, float]:
        """(number of hold screens in the pool, variance of their dev Sharpe)."""
        srs = []
        for t in self._pool_rows():
            if t.trial_id.startswith("HOLD-SCREEN-") and t.result_summary:
                m = _SCREEN_FORM.search(t.result_summary)
                if m and m.group(1) != "nan":
                    srs.append(float(m.group(1)))
        n = len(srs)
        return n, (float(np.var(srs, ddof=1)) if n > 1 else 0.0)

    def _append(self, path: Path, row: dict) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open_append(path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")

    def _data_block(self, series, source: Optional[Mapping]) -> dict:
        """F29's block for the series as handed to `observe` (CL-484). A hold
        is judged once per instrument, ever, so it has no prior reads."""
        from adaptive_apex.series import fingerprint as fp
        return fp.judged_data_block(series, source=source)

    def _block_for(self, sym: str) -> dict:
        """The block `observe` took for `sym`; one that says why where none
        was taken (a direct caller that never observed it), never an empty
        identity."""
        blk = self._data.get(sym)
        if blk is not None:
            return blk
        return {"consumed": None,
                "source": {"file": None, "digest": None,
                           "why": f"premium stage took no block for {sym}: "
                                  "it was not observed this sweep"},
                "prior_reads": None,
                "basis": "CL-484: no block was taken at observe"}

    @staticmethod
    def _data_note(blk: Mapping) -> str:
        c = blk.get("consumed") or {}
        return (f"; data {c.get('digest')} ({c.get('bars')} bars "
                f"{c.get('first')}..{c.get('last')}, source "
                f"{(blk.get('source') or {}).get('digest') or 'unrecorded'})")

    def _split(self, dated):
        from adaptive_apex.research.holdout import boundary_for_dated
        dev_n = boundary_for_dated(dated).index
        return dated[:dev_n], dated[dev_n:]

    @staticmethod
    def _window_label(labels, window) -> Optional[str]:
        """CL-738: F06's join over `window`'s dates, or None where it cannot
        be joined. The loop's own convention for a window that cannot be
        joined (`loop_background`, F06): the slot is left blank rather than
        stopping the stage, and F06's gate reads the blank."""
        from adaptive_apex.research.trial_registry import join_regime_label
        try:
            return join_regime_label(labels, [d for d, _ in window])
        except Exception:                               # noqa: BLE001
            return None

    def _pooled_label(self, members, window_dates) -> Optional[str]:
        """CL-758 (RATIFIED, ledger note 09c2797a): F06's POOLED label of a multi-name window, each
        member's own labels joined over the common dates (`trial_registry.join_pooled_regime_label`),
        or None where it cannot be joined: the loop's blank-not-stop convention, read by F06's gate."""
        from adaptive_apex.research.trial_registry import join_pooled_regime_label
        try:
            return join_pooled_regime_label({m: self._labels[m] for m in members}, list(window_dates))
        except Exception:                               # noqa: BLE001
            return None

    @staticmethod
    def _hold_cluster(tid: str, dev_dates, dev) -> Tuple[str, str]:
        """CL-738: (clustering_method, cluster_id) of the nomination, from
        F06's own partition over the candidates this judgement chose among —
        one, for a hold — scoped to its trial id. What RAN is recorded:
        `NOMINAL` with the clusterer's reason, never an invented partition."""
        from adaptive_apex.research import trial_registry as tr
        from adaptive_apex.research.trial_clustering import cluster_trials
        clustered = cluster_trials({tid: dict(zip(dev_dates, dev))})
        return tr.cluster_method(clustered), tr.assign_cluster_ids(
            clustered, scope=tid)[tid]

    # ------------------------------------------------------------ per instrument
    def observe(self, *, sym: str, interval: str, series, labels, cost: float,
                source: Optional[Mapping] = None,
                cost_source: Optional[str] = None,
                cost_basis: Optional[str] = None) -> Optional[dict]:
        """`source` is the cache file's identity the data layer served this
        series from (`market_data.source_identity`); None records that the
        caller named none (CL-484). `cost_source` and `cost_basis` are where
        the loop's charge came from (`cell_cost`), so every hold row carries
        the timing judge's own cost record (CL-503)."""
        if interval != HOLD_INTERVAL:
            return None
        self.counts["observed"] += 1
        ok, why = hr.admissible_class(self.asset_class_of(sym))
        if not ok:
            self.counts["refused_class"] += 1
            return {"sym": sym, "refused": why}
        dated = [(d, r) for d, r in hr.hold_returns(series, round_trip_cost=cost)
                 if d in labels]
        if len(dated) < 60:
            return None
        self._dated[sym] = dated
        # CL-829: the named gross form, not a cost rate of 0.0 written here
        self._gross[sym] = [(d, r) for d, r in hr.gross_hold_returns(series)
                            if d in labels]
        self._last_px[sym] = float(series[-1][1])
        # `observe`'s contract asks only `d in labels`; a caller that passes a set of dates has no
        # states to pool, so the pooled slot stays blank for it (blank-not-stop).
        self._labels[sym] = ({d: labels[d] for d, _ in dated}
                             if isinstance(labels, Mapping) else {})
        self._cost[sym] = cost
        self._cost_src[sym] = (cost_source, cost_basis)
        # CL-484: the identity of the bytes, BEFORE the screen is registered.
        self._data[sym] = self._data_block(series, source)
        sid = f"HOLD-SCREEN-{sym}-{HOLD_INTERVAL}"
        if sid in self._ids:
            self.counts["already_screened"] += 1
            return None
        dev, held = self._split(dated)
        from adaptive_apex.research.trial_registry import (Trial, TrialType,
                                                           register, resolve)
        # CL-738: F06's label, the window each trial reads (module docstring).
        dev_label = self._window_label(labels, dev)
        self._held_label[sym] = self._window_label(labels, held)
        register(self.pool, Trial(
            trial_id=sid, date=self.run_on, trial_type=TrialType.EPISODE,
            instrument_bar_size=f"{sym} {HOLD_INTERVAL}",
            regime_label=dev_label,
            basis=(f"hold screen ({hr.VERSION}, nominator {hr.NOMINATOR}): "
                   f"{sym}'s buy-and-hold on its DEVELOPMENT window "
                   f"({len(dev)} bars, ending {dev[-1][0]}) only; registered "
                   "before the look; once per instrument, ever"
                   + self._data_note(self._data[sym]))))
        self._ids.add(sid)
        devr = [r for _, r in dev]
        nominate, psr, basis = hr.nominate_hold(devr)
        resolve(self.pool, sid, date=self.run_on,
                result_summary=(f"hold-screen dev_sr={_sr(devr):.6g} "
                                f"psr={psr:.6g} nominate={bool(nominate)}"))
        self.counts["screened"] += 1
        if not nominate:
            return {"sym": sym, "nominated": False, "psr": psr}
        return self._nominate_and_judge(
            sym=sym, members=(sym,), dev=devr, held=[r for _, r in held],
            dev_dates=[d for d, _ in dev],
            held_dates=[d for d, _ in held], route=creation_route.HOLD_PREMIUM,
            dev_psr=psr, basis=basis, cost=cost)

    def _nominate_and_judge(self, *, sym, members, dev, held, held_dates, route,
                            dev_psr, basis, cost, bucket=None,
                            dev_dates=None, basket_object=None) -> Optional[dict]:
        # CL-484: a single name carries its own block; a basket every member's.
        if len(members) > 1:
            data_members = {m: self._block_for(m) for m in members}
            reg_note = "; data " + ", ".join(
                f"{m} {((b.get('consumed') or {}).get('digest'))}"
                for m, b in data_members.items())
        else:
            data_block = self._block_for(sym)
            reg_note = self._data_note(data_block)
        # F09 / CL-502: the intent is journaled BEFORE the nomination is
        # registered, so a run killed anywhere after it leaves a registered
        # batch WITH its intent (recovered as abandoned at the next start),
        # never a silent one. The id is the pool's own (`hr.trial_id`).
        tid = (hr.basket_trial_id(bucket, self.cut_version, members,
                                  HOLD_INTERVAL)
               if len(members) > 1 else hr.trial_id(sym, HOLD_INTERVAL))
        if tid in self._ids:
            return {"sym": sym, "nominated": True, "duplicate": True}
        from adaptive_apex.research.loop_record import Judgement
        j = Judgement(self.record_fn(), {
            "batch_id": tid, "strategy_id": tid, "family": hr.FAMILY,
            "instrument": sym, "interval": HOLD_INTERVAL,
            "data_as_of": held_dates[-1] if held_dates else None,
            "bars": len(dev) + len(held), "route": route})
        try:
            return self._judge_nominated(
                j, sym=sym, members=members, dev=dev, held=held,
                dev_dates=dev_dates,
                held_dates=held_dates, route=route, dev_psr=dev_psr,
                basis=basis, reg_note=reg_note, cost=cost, bucket=bucket,
                basket_object=basket_object,
                data_block=None if len(members) > 1 else data_block,
                data_members=data_members if len(members) > 1 else None)
        except BaseException as exc:
            j.raised(exc)
            raise

    def _judge_nominated(self, j, *, sym, members, dev, held, held_dates,
                         route, dev_psr, basis, reg_note, cost, bucket,
                         dev_dates=None, basket_object=None,
                         data_block, data_members) -> Optional[dict]:
        from adaptive_apex.research.trial_registry import resolve
        nom = hr.register_nomination(
            self.pool, instrument=sym, bar_size=HOLD_INTERVAL, on=self.run_on,
            route=route, dev_psr=dev_psr, basis=basis + reg_note,
            members=members if len(members) > 1 else (),
            bucket=bucket, cut_version=self.cut_version,
            # CL-738: the held window's F06 label. CL-758: a basket carries
            # the POOLED label of its members over the held dates.
            # ~~a basket has no one instrument's labels and carries none~~
            regime_label=(self._pooled_label(members, held_dates) if len(members) > 1
                          else self._held_label.get(sym)))
        if nom is None:
            j.ended(final_pass=None, judgement=None,
                    not_judged="duplicate registration")
            return {"sym": sym, "nominated": True, "duplicate": True}
        self._ids.add(nom.trial_id)
        self.counts["nominated"] += 1
        # F17 / CL-07: the programme's count, the same as every rule's. The
        # running count of hold screens made a score depend on the order a
        # sweep reached the instrument (11 up to 694 on 2026-10-29). It stays
        # the fallback for a pool that cannot be read, and the row says which.
        n_screens, var = self._screen_stats()
        route_n = max(n_screens, 2)
        g2_n, g2_var, g2_pool = route_n, var, None
        try:
            from adaptive_apex.research.pool_deflation import read_pool
            _pr = read_pool(self._pool_rows(), as_of=self.run_on,
                            interval=HOLD_INTERVAL)
            g2_n = max(route_n, _pr.effective_trials)
            g2_var = _pr.variance_at(len(held))
            g2_pool = _pr.as_record(len(held))
        except Exception as exc:                        # noqa: BLE001
            g2_pool = {"state": "RAISED", "scope": "route",
                       "reason": f"{type(exc).__name__}: {str(exc)[:300]}"}
        held_map = dict(zip(held_dates, held))
        judged = hr.judge_hold(dev, held, effective_trials=g2_n,
                               trial_sr_variance=g2_var, seed=self.seed,
                               round_trip_cost=cost,
                               held_map=held_map,
                               held_book=self.held_book_fn(),
                               g4_clocks=(self.g4_clocks_fn(sym, held_map)
                                          if len(members) <= 1 else (None, None)))
        # CL-738: F06's measured cluster, written at resolution and on the
        # row as the timing batch's is. A caller that passed no dev dates
        # (none in this module) is clustered on the bar index.
        c_method, c_id = self._hold_cluster(
            nom.trial_id, dev_dates if dev_dates is not None
            else [str(i) for i in range(len(dev))], dev)
        resolve(self.pool, nom.trial_id, date=self.run_on, cluster_id=c_id,
                result_summary=(f"hold judge {judged['judgement']}; g2="
                                f"{judged['g2_creation_score']:.4f}; final "
                                f"{'PASS' if judged['final_pass'] else 'no'}")[:900])
        j.ended(final_pass=judged["final_pass"],
                judgement=judged.get("judgement"), route=route)
        row = {
            "strategy_id": nom.trial_id, "batch_id": nom.trial_id,
            "family": hr.FAMILY,
            "instrument": sym, "interval": HOLD_INTERVAL, "run_on": self.run_on,
            "route": route, "stage": VERSION, "nominator": hr.NOMINATOR,
            "dev_psr": dev_psr, "nomination_basis": basis,
            "effective_trials": g2_n, "g2_scope": g2_pool.get("scope"),
            # F06 / CL-738: what RAN (`NOMINAL` for a one-member partition)
            # and the nomination's measured cluster, the timing row's keys.
            "clustering_method": c_method, "cluster_id": c_id,
            "g2_pool": g2_pool, "cell_effective_trials": route_n,
            "holdout_first": held_dates[0] if held_dates else None,
            "holdout_note": ("the holdout is the instrument's last quarter at "
                             "nomination; a hold has no fitted parameters, so "
                             "the nomination selects on the DEVELOPMENT window "
                             "only (pre-registration MC-2)"),
            **judged,
        }
        # F15 / CL-481 (R-CL481-1): every judged hold row records whether
        # its instrument(s) entered the universe before the holdout began.
        # The verdict stands as written; the forward stage's intake reads
        # this to hold a HINDSIGHT single-name pass (`forward_holds`).
        _first = held_dates[0] if held_dates else None
        _sel = (hsel.read_basket(members, _first) if len(members) > 1
                else hsel.read(sym, _first))
        row.update(_sel.fields())
        # F10 / CL-503: the charged cost on every judged hold row, in the
        # timing judge's own form (`cell_cost.cost_record`), so a reader of
        # passes by cost source sees the hold route and not an absence.
        row["cost"] = self._cost_block(cost, members)
        # F09 / CL-502: WHEN and WHICH run, from the journal's own stamps.
        _record = j.record()
        if _record is not None:
            row["record"] = _record
        if len(members) > 1:
            row.update({"members": list(members), "bucket": bucket,
                        "cut_version": self.cut_version,
                        "data_members": data_members})
            if basket_object is not None:
                row["judged_object"] = basket_object
            self._append(self.bucket_record, {"kind": "basket_judged", **row})
            # CL-401 (R-CL401-1, addendum 1588): a basket's final pass enters
            # the pass ledger with its members as `instruments`, so the
            # tester's intake admits it and the paper twin steps it leg by leg.
            # ~~never written to the pass ledger~~ (the struck LIMIT above).
            if judged["final_pass"]:
                self._append(self.passes, {**row, "instruments": list(members)})
        else:
            row["data"] = data_block
            self._append(self.passes if judged["final_pass"] else self.failures, row)
            if judged["final_pass"]:
                self._need_for(row)
        self.counts["passed"] += int(bool(judged["final_pass"]))
        return row

    def _cost_block(self, cost: float, members: Sequence[str]) -> dict:
        """F10 / CL-503. A single name: `cell_cost.cost_record` from the
        source and basis the loop charged it. A caller that named no source
        records that, with `t2_priceable` None (unknown, never a guessed
        False or True). A basket is charged its members' mean and has no
        paper route (CL-401), so T2 cannot price it whatever its members are."""
        from adaptive_apex.research import cell_cost as cc
        fees = self._member_fees.get(tuple(members))
        if len(members) > 1 and fees is not None:
            n = float(cc.CREATION_NOTIONAL_USD) / len(members)
            return {"round_trip_bps": round(float(cost) * 1e4, 6),
                    "notional_usd": float(cc.CREATION_NOTIONAL_USD),
                    "source": "basket-member-notional",
                    "members": {m: {"round_trip_bps": round(fees[m] * 1e4, 6),
                                    "notional_usd": n, "source": "registry"}
                                for m in members},
                    "basis": ("the mean of the members' own registry round trips "
                              "at the member notional (USD 5,000 / B), each charged "
                              "on the basket's first and last common dates (CL-765), "
                              "and each 21-bar rebalance's turnover at the member's "
                              "own fee (CL-401, R-CL401-1 (4)); T2's live order "
                              "edge prices one instrument, not a basket, so T2 "
                              "cannot price it"),
                    "t2_priceable": False}
        if len(members) > 1:
            return {"round_trip_bps": round(float(cost) * 1e4, 6),
                    "notional_usd": float(cc.CREATION_NOTIONAL_USD),
                    "source": "basket-mean",
                    "members": {m: self._cost_src.get(m, (None, None))[0]
                                for m in members},
                    "basis": "the mean of the members' charged costs; T2's live "
                             "order edge prices one instrument, not a basket "
                             "(CL-401), so T2 cannot price it",
                    "t2_priceable": False}
        src, basis = self._cost_src.get(members[0], (None, None))
        if src is None:
            return {"round_trip_bps": round(float(cost) * 1e4, 6),
                    "notional_usd": float(cc.CREATION_NOTIONAL_USD),
                    "source": "unrecorded",
                    "basis": "the caller named no cost source",
                    "t2_priceable": None}
        return cc.cost_record(cost=cost, source=src, basis=basis or "")

    def _basket_member_fees(self, members: Sequence[str]
                            ) -> Tuple[Dict[str, float], List[str]]:
        """CL-765: {member: round trip at USD 5,000 / B} from the registry,
        and the members it cannot price. A US name is priced at its last
        observed close, as T2 prices a per-share schedule."""
        from datetime import date as _date
        from adaptive_apex.research import basket_lane as bl
        on = _date.fromisoformat(str(self.run_on)[:10])
        fees, unpriced = {}, []
        for m in members:
            px = self._last_px.get(m) if m.endswith(".US") else None
            r = bl.member_cost(m, basket_size=len(members), on=on, share_price_usd=px)
            if r.priced:
                fees[m] = float(r.round_trip)
            else:
                unpriced.append(m)
        return fees, unpriced

    def _need_for(self, row: dict) -> None:
        """F10 / CL-503: a single-name final pass T2 cannot price writes its
        registration need, the timing judge's own row (`cell_cost.
        registration_need`). An unrecorded source writes none: whether the
        edge can price it is unknown, and a need row is a claim it cannot."""
        if self.needs is None:
            return
        from adaptive_apex.research import cell_cost as cc
        c = row.get("cost") or {}
        if c.get("source") in (None, "unrecorded"):
            return
        need = cc.registration_need(
            run_on=self.run_on, instrument=row["instrument"],
            interval=row["interval"], strategy_id=row["strategy_id"],
            family=row["family"], source=c["source"], basis=c.get("basis", ""))
        if need is not None:
            self._append(self.needs, need)
            self.log(f"  [{row['instrument']}] HOLD PASS IS NOT PRICEABLE AT T2 "
                     f"— registration need recorded ({self.needs.name})")

    # ------------------------------------------------------------ per sweep
    def _look_id(self, base: str) -> Optional[str]:
        """CL-744: the id a bucket's ONE in-domain look registers under, or
        None where that look was already taken.

        `base` unregistered -> `base`. `base` spent by a below-domain
        resolution before CL-744 (no statistic read) -> `base` +
        SUCCESSOR_SUFFIX, once; the spent trial stays in the pool and in
        every count that reads it (conservative, never deleted). Any other
        registered `base` was a look -> None."""
        if base not in self._ids:
            return base
        succ = base + SUCCESSOR_SUFFIX
        if base in self._spent_below_domain and succ not in self._ids:
            return succ
        return None

    def groups(self) -> Dict[Tuple[str, str], List[str]]:
        out: Dict[Tuple[str, str], List[str]] = {}
        for sym in sorted(self._dated):
            b = self.bucket_of.get(sym)
            if b is None:
                continue
            cls = self.asset_class_of(sym) if CUT_BY_CLASS else "all"
            out.setdefault((b, cls), []).append(sym)
        return {k: v for k, v in out.items() if len(v) >= MIN_BUCKET_MEMBERS}

    def sweep_end(self) -> List[dict]:
        from adaptive_apex.research.trial_registry import (Trial, TrialType,
                                                           register, resolve)
        rows = []
        for (bucket, cls), members in sorted(self.groups().items()):
            # CL-401 (R-CL401-1 (3'') and (7)): reduce to the largest tradeable
            # same-requirement group BEFORE the verdict, so the verdict and the
            # judge read the group a basket could hold. Below the minimum: no
            # look, no trial, the refusal recorded with every member's key.
            req_rec = None
            if self.requirements is not None:
                nomination = bh.nominate(members, cls, self.requirements,
                                         min_members=MIN_BUCKET_MEMBERS)
                req_rec = nomination.record()
                if len(nomination.kept) < MIN_BUCKET_MEMBERS:
                    rec = {"kind": BASKET_REQUIREMENTS_REFUSED, "run_on": self.run_on,
                           "bucket": bucket, "asset_class": cls,
                           "cut_version": self.cut_version, "trial_id": None,
                           "n_members": len(members), "requirements": req_rec,
                           "reason": nomination.reason, "stage": VERSION}
                    self._append(self.bucket_record, rec)
                    rows.append(rec)
                    continue
                members = list(nomination.kept)
            common = set.intersection(*(set(d for d, _ in self._dated[m]) for m in members))
            dates = sorted(common)
            if len(dates) < 60:
                continue
            maps = {m: dict(self._dated[m]) for m in members}
            dated = [(d, 0.0) for d in dates]
            from adaptive_apex.research.holdout import boundary_for_dated
            dev_n = boundary_for_dated(dated).index
            R = np.array([[maps[m][d] for d in dates] for m in members])
            base = (f"BUCKET-SCREEN-{bucket}-{cls}-{self.cut_version}-"
                    f"{HOLD_INTERVAL}").upper()
            sid = self._look_id(base)
            if sid is None:
                continue                          # looked in the domain: once per cut
            if dev_n < bv.MIN_BARS:
                # CL-744: below the declared domain the verdict returns no
                # statistic and nominates nothing, so it is NOT a look and
                # spends no id. The wait is recorded, and the bucket is read
                # (once, registered first) at the first sweep in the domain.
                rec = {"kind": DOMAIN_WAIT, "run_on": self.run_on,
                       "bucket": bucket, "asset_class": cls,
                       "cut_version": self.cut_version, "trial_id": None,
                       "verdict": bv.UNMEASURED, "n_members": len(members),
                       "dev_bars": dev_n, "domain_bars": bv.MIN_BARS,
                       "reason": (f"{dev_n} development bars is below the "
                                  f"verdict's domain of {bv.MIN_BARS}: no look "
                                  "is taken and no trial registered (CL-744)"),
                       "stage": VERSION}
                self._append(self.bucket_record, rec)
                rows.append(rec)
                continue
            register(self.pool, Trial(
                trial_id=sid, date=self.run_on, trial_type=TrialType.EPISODE,
                instrument_bar_size=f"{bucket}:{cls} {HOLD_INTERVAL}",
                # CL-758: the POOLED label of the development window it reads.
                regime_label=self._pooled_label(members, dates[:dev_n]),
                basis=(f"bucket verdict ({bv.VERSION}) on {len(members)} {cls} "
                       f"member(s) of {bucket} ({self.cut_version}): the "
                       "equal-weight hold basket's DEVELOPMENT window "
                       f"({dev_n} common bars) only; registered before the look")))
            self._ids.add(sid)
            try:
                reading = bv.read(R[:, :dev_n], members, seed=self.seed)
            except bv.BucketVerdictMisuse as exc:
                resolve(self.pool, sid, date=self.run_on,
                        result_summary=f"bucket verdict refused: {exc}"[:900])
                continue
            resolve(self.pool, sid, date=self.run_on,
                    result_summary=(f"bucket verdict {reading.verdict}; "
                                    f"{reading.reason}")[:900])
            rec = {"kind": "verdict", "run_on": self.run_on, "bucket": bucket,
                   "asset_class": cls, "cut_version": self.cut_version,
                   "trial_id": sid, "verdict": reading.verdict,
                   "n_members": len(members), "dev_bars": dev_n,
                   "loo_ratio": reading.loo_ratio, "loo_member": reading.loo_member,
                   "equal_means_test": reading.equal_means_test,
                   "equal_means_p": reading.equal_means_p,
                   "basket_psr": reading.basket_psr, "readings": reading.readings,
                   "reason": reading.reason, "stage": VERSION}
            if req_rec is not None:
                rec["requirements"] = req_rec
            self._append(self.bucket_record, rec)
            rows.append(rec)
            nom = reading.nomination
            if nom is None:
                continue
            held_dates = dates[dev_n:]
            if nom.kind == bv.NOMINATE_MEMBER:
                m = nom.members[0]
                mdev, mheld = self._split(self._dated[m])
                self._nominate_and_judge(
                    sym=m, members=(m,), dev=[r for _, r in mdev],
                    dev_dates=[d for d, _ in mdev],
                    held=[r for _, r in mheld], held_dates=[d for d, _ in mheld],
                    route=creation_route.BUCKET_VERDICT,
                    dev_psr=float(reading.basket_psr or float("nan")),
                    basis=f"bucket verdict SINGLE_NAME in {bucket}:{cls}",
                    cost=self._cost[m])
            else:
                # CL-765: each member pays ITS OWN fee at the member notional
                # (USD 5,000 / B, `basket_lane.member_cost`), half on the
                # basket's first common date and half on its last, from GROSS
                # member returns. A member the registry cannot price refuses
                # the basket: no default, no silent zero.
                fees, unpriced = self._basket_member_fees(members)
                if unpriced:
                    rec = {"kind": BASKET_REFUSED_UNPRICED, "run_on": self.run_on,
                           "bucket": bucket, "asset_class": cls,
                           "cut_version": self.cut_version, "trial_id": None,
                           "members": list(members), "unpriced": unpriced,
                           "reason": ("a member the cost registry cannot price at "
                                      "its member notional (CL-765): the basket "
                                      "is not judged at a default"),
                           "stage": VERSION}
                    self._append(self.bucket_record, rec)
                    rows.append(rec)
                    continue
                gmaps = {m: dict(self._gross[m]) for m in members}
                Rn = np.array([[gmaps[m][d] for d in dates] for m in members])
                # CL-401 (R-CL401-1 (4)): the object judged is the object the
                # paper twin trades, 1/N of simple returns rebalanced every 21
                # bars, turnover at each member's own fee; CL-765's entry and
                # exit halves kept. ~~Rn[i, 0] -= fees[m] / 2; Rn[i, -1] -=
                # fees[m] / 2; basket = Rn.mean(0)~~ (a geometric index no
                # account holds: the mean of log returns).
                judged_path = bh.judge_returns(Rn, [fees[m] for m in members])
                basket = np.array(judged_path.returns)
                # F303 / CL-1310: the same basket at every phase of its
                # 21-bar cycle (timing luck). A RECORD carried on the judged
                # object; the verdict reads `basket` above and never this.
                from adaptive_apex.research import timing_luck as _tl
                _phase_luck = _tl.phase_sweep(
                    path_for=lambda _p, _R=Rn, _f=[fees[m] for m in members]:
                        bh.judge_returns(_R, _f, phase=_p).returns,
                    every=bh.EVERY, base_phase=bh.PHASE, dev_n=dev_n)
                self._member_fees[tuple(members)] = fees
                self._nominate_and_judge(
                    sym=f"BASKET:{bucket}:{cls}", members=tuple(members),
                    dev=list(basket[:dev_n]), held=list(basket[dev_n:]),
                    dev_dates=dates[:dev_n],
                    held_dates=held_dates, route=creation_route.BUCKET_VERDICT,
                    dev_psr=float(reading.basket_psr or float("nan")),
                    basis=f"bucket verdict BUCKET_WIDE in {bucket}:{cls}",
                    cost=float(np.mean([fees[m] for m in members])),
                    bucket=bucket,
                    basket_object={
                        "kind": "basket_m21", "members": list(members),
                        "weighting": "1/N, frozen at nomination",
                        "every": bh.EVERY, "phase": bh.PHASE, "bar": bh.BAR,
                        "turnover_cost": judged_path.turnover_cost,
                        "convention": bh.VERSION, "ruling": bh.RULING,
                        "requirements": req_rec,
                        "timing_luck": _phase_luck})
        return rows

    def line(self) -> str:
        c = self.counts
        return (f"premium stage ({VERSION}): observed {c['observed']} daily, "
                f"{c['refused_class']} refused by class, {c['screened']} hold "
                f"screen(s) new, {c['already_screened']} already screened, "
                f"{c['nominated']} nominated, {c['passed']} passed")

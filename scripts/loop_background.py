"""The background creation loop — the full station chain over the whole
screened universe, round-robin by class, exiting to report on every pass.

Operator-directed 2026-08-30: "run the strategy creation loop in the
background. pause and report when you get a pass and continue running
again."

HOW IT RUNS
============
* Universe from `config/instrument_universe.yaml`, classes visited
  ROUND-ROBIN (research_only as a peer — tradability gates deployment,
  never discovery). Per instrument visit: the effect queue (five KK
  confirmations + the Faber KU hypothesis), each cell = screen -> spawn
  -> pilot (a-priori turnover, one measured respawn on a count-kill,
  park after). Every pilot survivor faces the FULL judge immediately as
  its own one-candidate batch: dev-window sweeps (counted), eight doors
  under the amended KC1, Hansen SPA at the ruled level, creation score.
* ON A FINAL PASS the daemon APPENDS the row to
  `data/loop_state/bg_passes.jsonl` and KEEPS RUNNING (operator,
  2026-08-30: never stop the loop) — the monitoring agent watches that
  file and reports each pass. The pool, the screening register and
  `bg_progress.jsonl` keep every step idempotent for any relaunch.
* A completed full sweep with no pass exits(2) with the tally.

EVERY NUMBER'S BASIS RIDES WHERE IT ALWAYS HAS: minimum trades 30 (a
priori, addendum 99's grading), family turnovers from Phase 1 as
a-priori estimates the pilots verify, holdout 25% by count, FILTERED
labels only, costs as DECLARED per-class interims (crypto 80bps/side —
the conservative registered Kraken figure; equity/ETF forms 5.51bps/side
— the measured IBKR interim; forex 2bps/side chosen a priori
conservative for retail spot). Regime-lag dials are measured ONCE per
instrument class as counted estimator-config trials (R-CL-19), cached.
The three data-warned crypto series (TON/APT/ARB) are TRUNCATED to their
chains' launches per their warnings.

Usage:
    python scripts/loop_background.py --run-on 2026-08-30
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from typing import (Any, Dict, List, NamedTuple, Optional,    # noqa: E402
                    Tuple)                                    # noqa: E402
import yaml                                                   # noqa: E402

import scripts.run_specifications as rs                       # noqa: E402
from adaptive_apex.governance.locked_append import open_append  # noqa: E402  F200 / CL-100: every append through the lock
from adaptive_apex.data_vendors.market_data import (          # noqa: E402
    IntradayUnavailable, get_bars, get_daily)
# `F43 CR-TRUSTED-PREFIX` (fault `CL-142`). Imported HERE, beside `get_bars`,
# because the two are one act: that module's own docstring states it returns
# the series UNCHANGED and leaves the tail to *"the consumer's own rule"*,
# and this is the rule. A reader who finds one should find the other.
from adaptive_apex.series import trusted_series as tsx        # noqa: E402
from adaptive_apex.research import known_knowns               # noqa: E402
from adaptive_apex.research.creation_score import (           # noqa: E402
    CreationScoreMisuse, compute)
from adaptive_apex.research.deflated_sharpe import (          # noqa: E402
    minimum_track_record_length)
from adaptive_apex.research.drawdown_limit import calculate   # noqa: E402
from adaptive_apex.research.edge_screen import (              # noqa: E402
    ScreenMisuse, ScreenRecord, open_screen, screen_trial_id)
from adaptive_apex.research.judge import (                    # noqa: E402
    G5Annotation, g3_persisted_fields, g3_predicted_retention,
    g4_correlation_to_book, g4_persisted_fields, judge)
from adaptive_apex.research import selection_overfit as so    # noqa: E402
# CL-140, addenda 642 and 643. NOT a sibling of `so` above despite the
# adjacency: `selection_overfit` is SHADOW by R-CL-23 and its `gates` is the
# literal False, while this module's whole job is to refuse. Keeping them in
# separate modules is what stops a later reader taking the refusal for one
# more recorded reading, or the readings for a door.
from adaptive_apex.research import holdout_discipline as hdx  # noqa: E402
from adaptive_apex.research.held_book import (  # noqa: E402
    fade_rate_for, load_held_book, load_adjusted_series, load_research_series)
from adaptive_apex.research import creation_feedback as cf   # noqa: E402
from adaptive_apex.research import hunt_allocation as ha     # noqa: E402
from adaptive_apex.research.forward_feedback import RunningScoreLedger  # noqa: E402
from adaptive_apex.research import cell_prediction as cp     # noqa: E402
from adaptive_apex.research import creation_gate as _cg      # noqa: E402
# F09 (CL-49, CL-69, CL-87): the record says WHEN, WHICH and WHY, and the
# judged row carries its performance profile — recorded, never selecting.
from adaptive_apex.research import loop_record as _lr         # noqa: E402
from adaptive_apex.research import performance_profile as _pp  # noqa: E402
from adaptive_apex.research import creation_route as _rt      # noqa: E402
from adaptive_apex.research.data_gate import (        # noqa: E402
    MIN_HISTORY_BARS as _MIN_HISTORY_BARS,
    completed_trips_prior as _completed_trips_prior, turnover_basis as _turnover_basis)
from adaptive_apex.research.stepping_view import StepView as _StepView  # F199 / CL-851 (a)  # noqa: E402

#: Learning-edge memos (item 14 S2, 2026-09-18) — built ONCE per process
#: like the held book; each is a REPORT the loop carries, never a gate.
_FADE_REPORT = None          # C3: whole-family fade by family
_FORWARD_REGIME = None       # C4: regime weights from forward data only
_G3_RECORD = None            # C8: g3 resolutions (retention shortfalls)
_PERIOD_ROWS = None          # C9: the tester's period rows (live dials)
_F25_LEDGER = RunningScoreLedger()   # C1: F25 initialised at the pass
_GATE_RECORDS = {}           # C10: data-gate verdicts by (instrument@iv)
#: `F43 CR-TRUSTED-PREFIX` (fault `CL-142`, benchmark class `K09`): one
#: R-TB-4 reading per (instrument@iv) the sweep LOADED — the state, the basis
#: and how many bars the series' own record refused. A REPORT the loop
#: carries, like the four above; the slice itself happens at the loader and
#: this is only its record, folded at sweep end into one line.
_TRUSTED_READINGS = {}       # F43: R-TB-4 readings by (instrument@iv)
_OFF_SESSION_READINGS = {}   # F03 / CL-1483: the off-session bars dropped from a daily series at creation, by (symbol, interval) (PROVISIONAL, ledger 0766b79b)
_FIRST_BLOCK_READINGS = {}   # F03 / CL-941, CL-948: what `series/first_block` neutralised, by (symbol, interval) (PROVISIONAL, ledger 0766b79b)
_PRINT_REPAIR_READINGS = {}  # F18 / CL-97 (R-CL97-1): what `series/print_repair` repaired or only watched, by (symbol, interval) (PROVISIONAL, ledger 0766b79b)
_HOURLY_ROWS = {}            # F02 / CL-409: the 1h rows a 4h/8h series was resampled from, per (symbol, interval) — read by `prepare_instrument`, split into hourly P&L for g4 by `judge_survivor`
_SOURCE_READINGS = {}        # F29 (CL-120): the cache file's published identity per (symbol, interval) — read from its sidecar by `prepare_instrument`, carried onto the judged row's `data.source` by `judge_survivor`
_SOURCE_PATHS = {}           # F199 / CL-972 (R-CL972-1): the cache file the data layer served per (symbol, interval), for the PIT replay's first-print leg only; set only where `source_identity` named a file
#: Build order line 8 (item 5, 2026-09-18): the sweep's prediction seam —
#: fitted ONCE per sweep pass from the record as it stood at sweep start,
#: registers an expectation for every cell BEFORE it runs, resolves it in
#: mark(). None until main() builds it; a build failure logs and the sweep
#: runs UNPREDICTED, as before line 8 — never a gate, never a stop.
_PRED_SEAM = None
#: F15 (CL-74, CL-75): the premium stage for THIS pass — `observe` per
#: prepared instrument, `sweep_end` once. None until main() builds it; a build
#: failure logs and the sweep runs without the hold route, never a stop.
_PREMIUM = None
#: F176 / CL-697 part 2: the re-judge list's open entries,
#: {(instrument, interval, family): late batch_id}, loaded by `main` after
#: the quarantine is written and consumed by `run_cell_pipeline` once each.
_REJUDGE: dict = {}
#: F10 / CL-802 (G23 CP-RELOOK): the open cost parks,
#: {(instrument, interval, effect): park entry}, read lazily ONCE per process
#: by `run_cell_pipeline` from `cost_relook.RELOOK_BASENAME` and kept in step
#: with every row it writes there. None = not read yet.
_RELOOK = None
_CONVENTIONS = None
#: F15 (CL-46): the member of each pending (family, bucket) quota row that
#: carries the look, chosen by `presence.choose_quota_member` from the
#: per-instrument presence detail. Empty = the sweep-order behaviour.
_QUOTA_MEMBER: dict = {}
#: F283 / CL-1652 (R-CL1652-1 RULED, ledger addendum 2039): this sweep's no-learning control,
#: the plan's `control` block plus its running counts; empty = no control. `_CONTROL_ARM` maps a
#: cell key to the tag its progress rows carry ("control" or "learned"), written at admission.
_CONTROL: dict = {}
_CONTROL_ARM: dict = {}
BUCKET_RECORD = REPO / "data" / "loop_state" / "bg_bucket_verdicts.jsonl"
HUNT_PLANS = REPO / "data" / "loop_state" / "bg_hunt_allocation.jsonl"   # R-A: one plan per sweep
_EFFECT_ORDER: dict = {}     # F07 / CL-24: arm -> family priors, set only once ADOPTED


def hunt_plan(queues, run_on):
    """R-A + P-R37 (build order line 6): the sweep's cell budget across
    arms, and the coverage quota inside it. Returns (plan, cap by arm,
    pending quota keys, bucket_of). Written BEFORE the first cell runs
    (decision-time, P-R10). Guarded: a broken store yields an UNCAPPED
    sweep that says so, never a silent cap of zero."""
    from adaptive_apex.prospecting.budget_governor import (
        BudgetGovernor, Envelope, GovernorMisuse)
    from adaptive_apex.prospecting.phase_calendar import phase_of
    plans = ha.read_plans(HUNT_PLANS)
    tick = sum(1 for p in plans if p.get("kind") == "plan")
    phase = phase_of(run_on)
    rows = cf._jsonl(PROGRESS)
    cells_by_arm = {}
    for c, q in queues.items():
        for spec in q:
            arm = ha.arm_of(str(spec["symbol"]), str(spec.get("_iv", "1d")))
            cells_by_arm[arm] = cells_by_arm.get(arm, 0) + 1
    try:
        cut = json.loads((REPO / "data" / "prospecting" / "bucket_cut_v1.json"
                          ).read_text(encoding="utf-8"))
        bucket_of = dict(cut.get("bucket_of", {}))
    except Exception:
        bucket_of = {}
    try:
        odds = ha.odds_from_store(json.loads(
            (REPO / "data" / "prospecting" / "bucket_odds_v1.json"
             ).read_text(encoding="utf-8")))
    except Exception:
        odds = {}
    spent = ha.quota_spent_in_phase(plans, phase)
    quota = ha.quota_rows(PROGRESS, bucket_of=bucket_of,
                          effects=[e for e, _ in EFFECTS], odds=odds,
                          spent=spent)
    # F332 / CL-1413: a quota row is OWED only where a member of its bucket
    # queued this sweep may be created, by the creation gate's own test.
    # Guarded: an unreadable register treats every queued member as
    # creatable (the behaviour before CL-1413) and the plan says so.
    try:
        from adaptive_apex.research import screening_stage as _ss
        _scr_reg = _ss.read_register(str(REPO / _ss.REGISTER))
        _queued_ok = [(str(s["symbol"]), _ss.resolve(
            str(s["symbol"]), s, register=_scr_reg).creation_allowed)
            for q in queues.values() for s in q]
        _reach_note = ""
    except Exception as exc:                                # noqa: BLE001
        _queued_ok = [(str(s["symbol"]), True) for q in queues.values() for s in q]
        _reach_note = (f"register unreadable ({type(exc).__name__}: {exc}); every "
                       "queued member treated as creatable, as before CL-1413")[:240]
    quota = ha.split_quota(quota, bucket_of=bucket_of, queued=_queued_ok)
    if _reach_note and "error" not in quota[1]:
        quota[1]["reach_basis"] = _reach_note
    fold = ha.fold_arms(rows)
    try:
        gov = BudgetGovernor(Envelope.load(
            REPO / "data" / "prospecting" / "envelope_phase1.json"))
        gate = gov.authorise_grid_expansion(
            active_patches=max(1, len(fold) or len(cells_by_arm)),
            looks_in_window=float(sum(v["looks"] for v in fold.values())))
    except (GovernorMisuse, Exception) as exc:
        gate = (False, f"density gate unevaluable: {type(exc).__name__}: {exc}"[:160])
    # F07 / CL-53 + R-CL48-1: the phase's split, decided once per phase
    # from cumulative per-tier counts, and this sweep's switchback arm.
    # Guarded: a broken record runs the OPENING split and says so.
    global _EFFECT_ORDER
    tier_rec_path = STATE / "bg_tier_rerule.json"
    try:
        from adaptive_apex.research import tier_budget as _tb
        try:
            _trec = json.loads(tier_rec_path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            _trec = {}
        _sp, _sv, _ = cf.tier_counts(rows)
        _in_phase = sum(1 for p in plans if p.get("kind") == "plan"
                        and p.get("phase") == phase)
        _tp = _tb.phase_plan(_trec, spawned=_sp, survived=_sv, phase=phase,
                             sweep_in_phase=_in_phase)
        if _tp["new_decisions"]:
            _trec["decisions"] = list(_trec.get("decisions", [])) + _tp["new_decisions"]
            from adaptive_apex.runtime import durable_replace as _dr
            _dr.write_text(tier_rec_path, json.dumps(_trec, indent=1), encoding="utf-8")
        _split, _cap_split = _tp["split_in_force"], _tp["run_split"]
        _tier_block = {"switchback_arm": _tp["switchback_arm"],
                       "since": _tp["since"], "run_split": _tp["run_split"],
                       "decision": (_tp["new_decisions"] or [{}])[-1].get("action")}
    except Exception as exc:                                # noqa: BLE001
        _split = _cap_split = None
        _tier_block = {"error": f"{type(exc).__name__}: {exc}"[:200],
                       "note": "the opening split runs"}
    # F07 / CL-24: the pooled family prior, computed every sweep and acting
    # only once its registered criterion reads ADOPTED (D7 Section 3.2).
    _EFFECT_ORDER = {}
    try:
        from adaptive_apex.research import spawn_priors as _spp
        _reg = next((p["family_prior"]["registered_after_row"] for p in plans
                     if p.get("kind") == "plan" and isinstance(p.get("family_prior"), dict)
                     and isinstance(p["family_prior"].get("registered_after_row"), int)),
                    len(rows))
        _fpr = _spp.family_prior_reading(rows, registered_after_row=_reg)
        _fp = _spp.pooled_family_prior(rows)
        if _fpr["acts"]:
            _EFFECT_ORDER = _fp["priors"]
        _family_block = dict(_fpr, basis=_fp["basis"])
    except Exception as exc:                                # noqa: BLE001
        _family_block = {"error": f"{type(exc).__name__}: {exc}"[:200],
                         "acts": False}
    # F07 / R-CL475-1 (addendum 1024): the budget is DAILY, the daily arms at
    # capacity from the live arm table, and this sweep spends what the run
    # day has left. Guarded: a failure runs the retired per-sweep estimator
    # and the plan says so (its `budget_day` is then None).
    _day = None
    if ha.BUDGET_MODE == "daily":
        try:
            _bday, _bday_basis = ha.day_budget(cells_by_arm, n_effects=len(EFFECTS))
            _spent_day, _spent_basis = ha.spent_on_day(rows, plans, on=run_on)
            _day = {"budget": _bday, "basis": _bday_basis, "spent": _spent_day,
                    "spent_basis": _spent_basis}
        except Exception as exc:                            # noqa: BLE001
            log(f"day budget UNAVAILABLE ({type(exc).__name__}: {exc}); this "
                "sweep runs the retired per-sweep estimator, said on the plan")
    # F283 / CL-1691 (R-CL1652-2 RULED, addendum 2048): the control share is
    # R's tier on the progress record, read as of the run day. Guarded: an
    # unreadable tier runs the START tier (0.35, addendum 2039), said on the plan.
    try:
        _ctl_share, _ctl_tier = ha.control_share_now(rows, on=run_on)
    except Exception as exc:                                # noqa: BLE001
        _ctl_share = ha.CONTROL_SHARE
        _ctl_tier = {"error": f"{type(exc).__name__}: {exc}"[:200],
                     "note": "tier unreadable; the start tier 0.35 runs"}
        log(f"control tier UNAVAILABLE ({type(exc).__name__}: {exc}); the "
            "start tier runs, said on the plan")
    plan = ha.build_plan(progress_rows=rows, cells_by_arm=cells_by_arm,
                         n_effects=len(EFFECTS), tick_ordinal=tick,
                         on=run_on, phase=phase, density_gate=gate,
                         quota=quota, split=_split, cap_split=_cap_split,
                         split_basis="R-CL48-1 decision record (bg_tier_rerule.json)",
                         day=_day, control_share=_ctl_share)
    plan["control_tier"] = _ctl_tier
    # F283 / CL-1652 (addendum 2039): the control's draw for this sweep, read
    # at the defer gate; its counts are written on the sweep-end record.
    global _CONTROL, _CONTROL_ARM
    _CONTROL = {**plan.get("control", {}), "run": 0, "truncated": 0}
    _CONTROL_ARM = {}
    plan["tier_switchback"] = _tier_block
    plan["family_prior"] = _family_block
    plan["progress_rows_at_start"] = len(rows)
    ha.append(HUNT_PLANS, plan)
    cap = {a: v["cells"] for a, v in plan["arms"].items()}
    pending = {(r["family"], r["bucket"]) for r in plan["quota"]["rows"]}
    # F15 / CL-46: the MEMBER that carries each pending look. Presence detail
    # per (family, instrument) crosses the seam here; the look goes to the
    # least-looked member still UNDECIDED among those queued this pass (MC-3,
    # rule R-F: FEWEST). A settled bucket keeps no look; a broken store falls
    # back to sweep order and says so.
    global _QUOTA_MEMBER
    _QUOTA_MEMBER = {}
    try:
        from adaptive_apex.prospecting import presence as _pres
        _recs = _pres.load_records(REPO / "data" / "prospecting" / "presence_records.json")
        for fam, bkt in sorted(pending):
            # F332 / CL-1413: creatable members only, keyed as the spend site keys
            members = ha.quota_members(bkt, bucket_of=bucket_of, queued=_queued_ok)
            if not members:
                continue
            rows = _pres.member_presence(_recs, family=fam, members=members)
            pick = _pres.choose_quota_member([(m, h, a) for m, h, a, _st in rows])
            if pick is not None:
                _QUOTA_MEMBER[(fam, bkt)] = pick
        log(f"quota members (F15 / CL-46, {_pres.QUOTA_POLICY}): "
            f"{len(_QUOTA_MEMBER)} of {len(pending)} pending row(s) assigned a member; "
            f"{plan['quota'].get('unreachable_count', 0)} row(s) unreachable "
            "(no creatable queued member, F332 / CL-1413)")
    except Exception as exc:
        _QUOTA_MEMBER = {}
        log(f"quota members UNAVAILABLE ({type(exc).__name__}: {exc}); the quota "
            "look falls to sweep order, as before F15")
    log(f"hunt allocation (R-A) tick {tick} phase {phase}: budget "
        f"{plan['budget_per_sweep']} ({plan['budget_basis'][:60]}); day "
        f"{(plan.get('budget_day') or {}).get('budget')} spent before "
        f"{(plan.get('budget_day') or {}).get('spent_before')}; focus "
        f"{plan['focus']}; shadow {plan['shadow']['cells']} cells on "
        f"{plan['shadow']['arms']}; cells/arm {cap}; quota {len(pending)} "
        f"row(s) (density gate {'ok' if gate[0] else 'REFUSED'}); tier split "
        f"{plan['tier_split']} ({_tier_block.get('decision')}, switchback "
        f"{_tier_block.get('switchback_arm')}); family prior "
        f"{_family_block.get('state')}")
    return plan, cap, pending, bucket_of


def _conventions(on=None):
    """F17 / CL-50: the versions the record holds, read once per process. A record
    that cannot be read is logged and reads as the book, version 1: every later
    version exists only by Hussain's ruling, so the book is the safe reading.

    `on` (F17 / CL-1624): the run day. The record AS IT STOOD that day
    (`family_convention.in_force`), so a ruled version takes effect on its
    `effective` date, the day the forward and the mechanism check read, and not
    at the next process start. Every creation path passes its `run_on`."""
    global _CONVENTIONS
    if on:
        return _fc_record.in_force(_conventions(), on)
    if _CONVENTIONS is None:
        try:
            _CONVENTIONS = _fc_record.read_versions(REPO)
        except Exception as exc:                        # noqa: BLE001
            _CONVENTIONS = {}
            log(f"family conventions UNREADABLE ({type(exc).__name__}: {exc}); "
                "reading the book")
    return _CONVENTIONS


def _fade_report():
    global _FADE_REPORT
    if _FADE_REPORT is None:
        try:
            _FADE_REPORT = cf.family_fade_report(REPO)
        except Exception as exc:
            _FADE_REPORT = {"error": f"{type(exc).__name__}: {exc}"[:200]}
        fading = [f for f, v in _FADE_REPORT.items()
                  if isinstance(v, dict) and v.get("whole_family_fade")]
        log(f"family fade (C3): {len(_FADE_REPORT)} famil(ies) reported; "
            f"whole-family fade: {fading or 'none'}")
    return _FADE_REPORT


def _forward_regime():
    global _FORWARD_REGIME
    if _FORWARD_REGIME is None:
        try:
            _FORWARD_REGIME = cf.forward_regime_weights(
                REPO,
                label_fn=lambda series: filtered_labels(
                    [{"ts": d, "close": px} for d, px in series]),
                # F47 (CL-147): REGISTRY instruments, so the DECLARED research
                # series — the one the paper returns these labels join were
                # earned on. `load_adjusted_series` keyed ISUS on itself and
                # read nothing.
                series_fn=lambda inst: load_research_series(
                    inst, REPO / "data" / "cache").rows)
        except Exception as exc:
            _FORWARD_REGIME = {"error": f"{type(exc).__name__}: {exc}"[:200]}
        est = sum(1 for v in _FORWARD_REGIME.values()
                  if isinstance(v, dict) and v.get("weights"))
        log(f"forward regime weights (C4): {len(_FORWARD_REGIME)} "
            f"strateg(ies), {est} with an estimable cell")
    return _FORWARD_REGIME


def _g3_record():
    global _G3_RECORD
    if _G3_RECORD is None:
        _G3_RECORD = cf._jsonl(REPO / "data" / "forward" / "g3_resolutions.jsonl")
    return _G3_RECORD


def _period_rows():
    global _PERIOD_ROWS
    if _PERIOD_ROWS is None:
        _PERIOD_ROWS = [r for r in cf._jsonl(REPO / "data" / "tester" /
                                              "telemetry.jsonl")
                        if r.get("shape") == "period"]
    return _PERIOD_ROWS


def min_trades_for(family):
    """C8: the pilot floor for a family, its provenance naming the
    retention evidence. The number is MIN_TRADES unchanged (v21 line 24:
    a threshold is ruled before the batch that uses it)."""
    return cf.min_trades_for(family, _g3_record(), base=MIN_TRADES,
                             base_basis=MIN_TRADES_BASIS)

#: The held book, built ONCE per process from the tester's stores (item 14
#: S2, addendum 308) — every admitted strategy's replayed history, weighted
#: by its declared running score. Before: `held_book=()` on every cell.
_HELD_BOOK = None
_HELD_BOOK_REPORT = None
_HELD_BOOK_CLOCKS = None
_LESSONS = None


def _held_book():
    global _HELD_BOOK, _HELD_BOOK_REPORT
    if _HELD_BOOK is None:
        try:
            _HELD_BOOK, _HELD_BOOK_REPORT = load_held_book(REPO)
        except Exception as exc:              # a broken store must not stop creation
            _HELD_BOOK, _HELD_BOOK_REPORT = [], {"error": f"{type(exc).__name__}: {exc}"[:200]}
        log(f"held book: {len(_HELD_BOOK)} member(s); excluded "
            f"{list((_HELD_BOOK_REPORT or {}).get('excluded', {}))}")
    return _HELD_BOOK


def _held_book_clocks():
    """F02 / CL-409: each held-book member's daily returns on the trading
    days they summarise, once per process, through CL-410's clock reader
    (`g4_clock.member_clocks`). Read only for an INTRADAY candidate; a member
    the reader cannot place reads UNMEASURED with cause `clock`, named."""
    global _HELD_BOOK_CLOCKS
    if _HELD_BOOK_CLOCKS is None:
        from adaptive_apex.research import g4_clock
        book = _held_book()
        series = (_HELD_BOOK_REPORT or {}).get("series", {}) or {}
        symbols = {sid: (rec or {}).get("series_symbol")
                   for sid, rec in series.items()}
        try:
            _HELD_BOOK_CLOCKS = g4_clock.member_clocks(book, symbols)
        except Exception as exc:              # named, never silent (R4 (b))
            why = f"member clocks raised: {type(exc).__name__}: {exc}"[:240]
            _HELD_BOOK_CLOCKS = {sid: g4_clock.unmeasured_clock(why)
                                 for sid, _, _ in book}
        states = {}
        for mc in _HELD_BOOK_CLOCKS.values():
            states[mc.state] = states.get(mc.state, 0) + 1
        log(f"held book clocks (CL-409): {states}")
    return _HELD_BOOK_CLOCKS


def _g4_daily_clocks(symbol, held_map):
    """F02 / CL-409 (amendment 7): (member clocks, the candidate's own clock)
    for a DAILY g4 join once CL-410's reader exists and R-CL409-1's policy
    says "reader", else (None, None)."""
    from adaptive_apex.research import g4_clock as _g4c
    if not _g4c.daily_join_on():
        return None, None
    return _held_book_clocks(), _g4c.clock_one(dict(held_map), symbol)


def _g4_disaggregate(family, params, series, cost, held_map, inst_key, interval,
                     fill_plan=None):
    """F02 / CL-409 (amendment 6): the candidate's 4h/8h block P&L split into
    hourly P&L from the rule's positions and the hourly rows the blocks were
    taken from. The positions are recomputed exactly as
    `run_specifications.single_returns` keeps them; the split checks every
    block against its own net, so a recomputation that drifted is REFUSED,
    never used.

    CL-476 (R-CL476-1): under the judge's fill plan a block's P&L is earned
    by the position decided one block EARLIER wherever the plan fell back to
    the next close, so the split reads the positions lagged one block, which
    reproduces the plan's net exactly. A plan with any executable fill moves
    the position INSIDE a block, which one position per block cannot carry:
    that split is refused by name and g4 keeps the blocks."""
    from adaptive_apex.research import g4_clock as _g4c
    hourly = _HOURLY_ROWS.get((inst_key, interval))
    if not hourly:
        return _g4c.Disaggregation(None, 0, "the hourly rows were not read")
    if fill_plan is not None and fill_plan.n_executable:
        return _g4c.Disaggregation(None, 0, (
            f"the fill plan executes {fill_plan.n_executable} decisions inside "
            "a block (CL-476); one position per block cannot split them"))
    try:
        fn = rs.SINGLE[family]
        pos, positions = 0, {}
        for i in range(rs.WARMUP, len(series)):
            pos = fn(_StepView(series, i), i, params, pos)
            positions[i] = pos
        if fill_plan is not None:
            positions = {i: positions.get(i - 1, 0)
                         for i in range(rs.WARMUP, len(series))}
        return _g4c.disaggregate_blocks(series, hourly, positions, cost, held_map)
    except Exception as exc:                            # noqa: BLE001
        return _g4c.Disaggregation(None, 0, f"split raised: {type(exc).__name__}: "
                                            f"{str(exc)[:160]}")


def _judge_fill_plan(sym, series, interval, run_on, *, continuous=False):
    """CL-476 (R-CL476-1, ledger addendum 1019): the fill every decision of
    this cell is JUDGED at, from the data this tree already holds. Never
    raises, and every bar it cannot price falls back to the next close with
    the reason on the row.

    SESSION venue: the next open, from the vendor's OHLCV file through the
    data door (`market_data.get_daily_ohlcv`), carried onto the judged
    series' own price scale by that day's ratio of the series' close to the
    file's raw close (so a split or dividend adjustment on either side cancels
    within the day). Under `--continuous` a file older than the series is
    refreshed through the fetch memory, as `prepare_instrument` refreshes the
    series; otherwise the file is read as it stands and later bars fall back.

    CONTINUOUS venue: the close plus the execution delay
    `runtime/execution_delay.py` BOUNDS for the venue
    (`fill_convention.measured_latency_s`), priced from the series' cached 1h
    file at the bar close the series clock confirms
    (`series/series_clock.py`). No bound, no delay: every bar falls back, and
    nothing else is read."""
    from adaptive_apex.research import fill_convention as fc
    closes = [c for _, c in series]
    vc = fc.venue_class_for(sym)
    target = fc.NEXT_OPEN if vc == fc.SESSION else fc.CLOSE_PLUS_LATENCY
    try:
        if vc == fc.SESSION and interval == "1d":
            return _session_plan(sym, series, run_on, continuous=continuous)
        # CL-517: a session venue's INTRADAY bar is priced as a continuous
        # venue's inside its session (R-CL517-4), at the venue's own delay;
        # every equity suffix the estate reads is routed through IBKR.
        venue = ("ibkr" if vc == fc.SESSION else
                 next((v for suf, v in fc.LATENCY_VENUE.items()
                       if sym.endswith(suf)), None))
        # F235 / CL-869: the delay record derived from the order journal at
        # this read, as of the run's own day; never the hand-run snapshot
        from adaptive_apex.runtime import execution_delay as _ed
        rec = _ed.reading(REPO / "data" / "live", as_of=run_on)
        lat, basis = fc.measured_latency_s(rec, venue or "?")
        inputs = (("execution_delay", "data/live/order_events.jsonl "
                                      "(execution_delay.reading, CL-869)"),)
        bounded = False
        if lat is None and interval != "1d":
            # R-CL517-2 (ledger addendum 1057): where the venue's delay is
            # unmeasured, a SUB-DAY decision is priced at the venue's DECLARED
            # bound (`fill_convention.DELAY_BOUNDS`, one policy word reverts
            # it); every plan priced on it is CLOSE_PLUS_BOUND and says so
            _b, _bb = fc.declared_latency_s(venue or "?", interval)
            if _b is not None:
                lat, basis, bounded = _b, f"{_bb} (measured: {basis})", True
                inputs = (("execution_delay", "fill_convention.DELAY_BOUNDS "
                                              "(A PRIORI, R-CL517-2)"),)
        if vc == fc.SESSION:
            if lat is None:
                return fc.plan_fills(series, venue_class=vc, interval=interval)
            return _intraday_session_plan(sym, series, interval, run_on, lat,
                                          basis, inputs, bounded=bounded)
        if lat is None:
            return fc.plan_fills(series, venue_class=vc, interval=interval,
                                 latency_s=None, latency_basis=basis,
                                 why_no_inputs=basis, inputs=inputs)
        return _continuous_plan(sym, series, interval, run_on, lat, basis,
                                inputs, bounded=bounded)
    except Exception as exc:                            # noqa: BLE001
        return fc.next_close_plan(
            closes, venue_class=vc, target=target,
            reason=f"plan raised: {type(exc).__name__}: {str(exc)[:160]}")


def _session_plan(sym, series, run_on, *, continuous):
    """`_judge_fill_plan`'s session branch: the next open, rescaled."""
    from adaptive_apex.data_vendors import market_data as _md
    from adaptive_apex.research import fill_convention as fc
    safe = sym.replace("/", "-").replace(".", "_")
    path = _md.CACHE / f"{safe}_ohlcv.csv"
    spec = {"symbol": sym}
    rows, how = None, "cache"
    if path.exists():
        rows = _md.get_daily_ohlcv(spec, fetched_on=run_on)
    if continuous and (not rows or rows[-1][0] < series[-1][0]):
        from adaptive_apex.data_vendors import fetch_memory as _fm
        mem, now = _fm.shared(str(REPO)), _fm.orchestration_now()
        key = f"{sym}@1d-ohlcv@eodhd"
        if mem.decide(key, vendor="eodhd", now=now).ask:
            try:
                rows = _md.get_daily_ohlcv(spec, fetched_on=run_on, refresh=True)
                mem.record_success(key, vendor="eodhd", now=now)
                how = "refreshed"
            except Exception as exc:                    # noqa: BLE001
                mem.record_failure(key, vendor="eodhd", now=now,
                                   refusal=_refusal_row(exc, sym, "1d"),
                                   exc_type=type(exc).__name__,
                                   detail=str(exc)[:160])
    inputs = (("opens", f"data/cache/{safe}_ohlcv.csv ({how})"),)
    if not rows:
        return fc.plan_fills(series, venue_class=fc.SESSION,
                             why_no_inputs="no OHLCV file for the series",
                             inputs=inputs)
    by = {r[0]: (r[1], r[4]) for r in rows}
    opens = {}
    for d, c in series:
        o_c = by.get(d)
        if o_c and o_c[0] > 0 and o_c[1] > 0 and c > 0:
            opens[d] = o_c[0] * (c / o_c[1])
    return fc.plan_fills(series, venue_class=fc.SESSION, opens=opens,
                         inputs=inputs)


def _intraday_close_instants(sym, series, interval):
    """CL-517: each intraday bar's CLOSE instant, by its vendor's convention
    (`research/intraday_session.close_instant`), and its trading day. Before
    this the plan added the interval to the stamp, which is wrong for every
    positional bar: a 4h or 8h bar is the 4th or 8th 1h bar by position and
    closes ONE hour after its stamp, and an EODHD 15m bar closes five
    minutes after its stamp (and had no instant at all)."""
    from adaptive_apex.research import intraday_session as _isn
    clock = _isn.SessionClock(sym)
    close_utc, day = {}, {}
    for d, _ in series:
        t = _isn.close_instant(sym, interval, d, clock)
        close_utc[d] = t
        day[d] = clock.day_of(t)
    return close_utc, day


def _fine_for(sym, interval, run_on):
    """The finer bars a fill inside one bar is priced from: the minute store
    for a sub-hour bar (`series/minute_bars.py`, filled only by its own fetch
    act), else the cached 1h file. (list of (close instant, price), the
    input's name)."""
    import datetime as _dt
    from adaptive_apex.data_vendors import market_data as _md
    from adaptive_apex.research import intraday_session as _isn
    safe = sym.replace("/", "-").replace(".", "_")
    if interval in _isn.BAR_STEP and _isn.BAR_STEP[interval] < _dt.timedelta(hours=1):
        from adaptive_apex.series import minute_bars as _mb
        return _mb.read(sym), f"data/cache/minutes/{safe}_1m.csv"
    if not (_md.CACHE / f"{safe}_1h.csv").exists():
        return [], f"data/cache/{safe}_1h.csv (absent)"
    utc = _dt.timezone.utc
    fine = []
    for k, v in get_bars({"symbol": sym}, interval="1h", fetched_on=run_on):
        if v > 0:
            t = _dt.datetime.strptime(k[:16], "%Y-%m-%d %H:%M").replace(tzinfo=utc)
            fine.append((t + _dt.timedelta(hours=1), float(v)))   # its CLOSE
    fine.sort()
    return fine, f"data/cache/{safe}_1h.csv"


def _intraday_session_plan(sym, series, interval, run_on, lat, basis, inputs,
                           bounded=False):
    """CL-517 (R-CL517-4): an intraday bar on a session venue, reached only
    with a bounded delay: its close plus the delay from the finer bars, inside
    the same session; across a session boundary, the next close, named."""
    from adaptive_apex.research import fill_convention as fc
    fine, src = _fine_for(sym, interval, run_on)
    close_utc, day = _intraday_close_instants(sym, series, interval)
    from adaptive_apex.research import intraday_session as _isn
    return fc.plan_fills(series, venue_class=fc.SESSION, interval=interval,
                         close_utc=close_utc, fine=fine, latency_s=lat,
                         latency_basis=basis, session_day=day, bounded=bounded,
                         closure=fc.session_closures(_isn.SessionClock(sym), close_utc),
                         inputs=inputs + (("fine", src),
                                          ("clock", "research/intraday_session.py")))


def _continuous_plan(sym, series, interval, run_on, lat, basis, inputs,
                     bounded=False):
    """`_judge_fill_plan`'s continuous branch, reached only with a bounded
    delay: the first finer close at or after the bar's confirmed close plus
    it (1h closes for a bar of an hour or more and for daily bars; the minute
    store's for a sub-hour bar, CL-517)."""
    import datetime as _dt
    from adaptive_apex.data_vendors import market_data as _md
    from adaptive_apex.research import fill_convention as fc
    safe = sym.replace("/", "-").replace(".", "_")
    if interval != "1d":
        fine, src = _fine_for(sym, interval, run_on)
        close_utc, _day = _intraday_close_instants(sym, series, interval)
        from adaptive_apex.research import intraday_session as _isn
        return fc.plan_fills(series, venue_class=fc.CONTINUOUS, interval=interval,
                             close_utc=close_utc, fine=fine, latency_s=lat,
                             latency_basis=basis, bounded=bounded,
                             closure=fc.session_closures(_isn.SessionClock(sym), close_utc),
                             inputs=inputs + (("fine", src),
                                              ("clock", "research/intraday_session.py")))
    if not (_md.CACHE / f"{safe}_1h.csv").exists():
        return fc.plan_fills(series, venue_class=fc.CONTINUOUS, latency_s=lat,
                             latency_basis=basis, interval=interval,
                             why_no_inputs="no cached 1h file for the series",
                             inputs=inputs)
    utc = _dt.timezone.utc
    fine = []
    for k, v in get_bars({"symbol": sym}, interval="1h", fetched_on=run_on):
        if v > 0:
            t = _dt.datetime.strptime(k[:16], "%Y-%m-%d %H:%M").replace(tzinfo=utc)
            fine.append((t + _dt.timedelta(hours=1), float(v)))   # its CLOSE
    fine.sort()
    close_utc = {}
    if interval == "1d":
        from adaptive_apex.series import series_clock as _sc
        reading = _sc.reading_for(sym)
        for d, _ in series:
            lag = reading.lag_on(d[:10])
            if lag is not None:
                day = _dt.date.fromisoformat(d[:10]) + _dt.timedelta(days=lag)
                close_utc[d] = _sc.anchor_close_utc(sym, day)
    return fc.plan_fills(series, venue_class=fc.CONTINUOUS, interval=interval,
                         close_utc=close_utc, fine=fine, latency_s=lat,
                         latency_basis=basis,
                         inputs=inputs + (("fine", f"data/cache/{safe}_1h.csv"),
                                          ("clock", "series/series_clock.py")))


_LESSON_RES = None
_LIVE_REG = None


def _lesson_resolutions():
    """F17 / CL-1138: the second store a lesson closes in, read once a run
    like `_lessons` (`lesson_resolution.RESOLUTIONS`)."""
    global _LESSON_RES
    if _LESSON_RES is None:
        from adaptive_apex.testing.lesson_resolution import RESOLUTIONS
        p = REPO / RESOLUTIONS
        _LESSON_RES = []
        if p.exists():
            for l in _jsonl_rows.lines(p.read_text(encoding="utf-8").splitlines()):
                if l.strip():
                    try:
                        _LESSON_RES.append(json.loads(l))
                    except ValueError:
                        continue
    return _LESSON_RES


def _live_registry():
    """F17 / CL-1138: the tester registry's LIVE rows (a ruled-void id is
    not evidence, CL-395), which carry each strategy's `family`."""
    global _LIVE_REG
    if _LIVE_REG is None:
        from adaptive_apex.testing.forward_registry import live_rows
        _LIVE_REG = list(live_rows(REPO))
    return _LIVE_REG


def _lessons():
    global _LESSONS
    if _LESSONS is None:
        p = REPO / "data" / "forward" / "lessons.jsonl"
        _LESSONS = []
        if p.exists():
            for l in _jsonl_rows.lines(p.read_text(encoding="utf-8").splitlines()):
                if l.strip():
                    try:
                        _LESSONS.append(json.loads(l))
                    except ValueError:
                        continue
    return _LESSONS
from adaptive_apex.research.monte_carlo import path_risk      # noqa: E402
from adaptive_apex.research.parameter_plateau import (        # noqa: E402
    ParameterPlateauMisuse)
from adaptive_apex.research.parameter_plateau import evaluate as plateau_eval  # noqa: E402
from adaptive_apex.research.pilot_test import (               # noqa: E402
    PilotRefused, run_pilot, window_bars_for)
from adaptive_apex.research.regime_lag import (               # noqa: E402
    measure_lag, stale_share_shadow)
from adaptive_apex.research.robustness_gate import assemble, door_records   # noqa: E402
from adaptive_apex.research.spawn import respawn, spawn       # noqa: E402
from adaptive_apex.research.trial_clustering import cluster_trials  # noqa: E402
from adaptive_apex.research import family_convention as _fc_record  # noqa: E402
from adaptive_apex.research.trial_registry import (           # noqa: E402
    Trial, TrialType, read, register, resolve)
from adaptive_apex.runtime.regime_estimator import (          # noqa: E402
    filtered_labels, smoothed_labels)
from adaptive_apex.strategy_testing.kill_criteria import (    # noqa: E402
    evaluate_kill_criteria)
# F12 (CL-51, CL-326; addendum 814): the station and its door readings
from adaptive_apex.strategy_testing.kill_criteria import (    # noqa: E402
    evaluate_kill_criteria_exposure)
from adaptive_apex.research import spec_ensemble as _se       # noqa: E402
from adaptive_apex.research import station_doors as _sd       # noqa: E402
from adaptive_apex.research.holdout import boundary_for_dated
from adaptive_apex.research import pit_replay as _pit   # CL-721

#: CL-721: the pool's first looks and the replay ledger's looks, each folded
#: incrementally for the life of the process (the pool is ~147 MB).
_FIRST_LOOKS = _pit.FirstLookIndex()
_REPLAY_LOOKS = _pit.ReplayLedgerIndex()
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672

POOL = REPO / "data" / "trials" / "kc4_pool.jsonl"
#: CL-721 (R-L02-1, RATIFIED 1f14895b): the holdout reservations, written at a
#: cell's first visit, and the point-in-time replay ledger the judge records
#: one look into. Both beside the pool, as their modules place them.
RESERVATIONS = REPO / "data" / "trials" / "holdout_reservations.jsonl"
REPLAY_LEDGER = REPO / "data" / "trials" / "pit_replays.jsonl"
STATE = REPO / "data" / "loop_state"
PROGRESS = STATE / "bg_progress.jsonl"
PASSES = STATE / "bg_passes.jsonl"
#: The per-cell prediction record (item 5): `fitted` once per sweep,
#: `registered` before each cell, `resolved` after, `campaign` at sweep end.
PRED_RECORD = STATE / "bg_predictions.jsonl"
#: Failure evidence, kept 2026-09-01. Before this, a failed candidate's
#: full row — WHICH door failed, KC1 ratio, SPA p, g2 — was dropped and
#: only the word "FAILED" survived: 103 SPA-passing candidates died with
#: no record of what killed them. Same defect shape as "a measurement
#: got lost" (commit b0bfc7f); append-only like every evidence file.
FAILURES = STATE / "bg_failures.jsonl"
#: F176 / CL-697 (RULED f5c169cc): passes waiting for their ISO week's BHY batch
#: control, and the record of each closed week (`batch_control`).
PENDING = STATE / "bg_pending.jsonl"
BATCH_CONTROL = STATE / "bg_batch_control.jsonl"
DIALS = STATE / "bg_regime_dials.json"
SEED = 20260830
MIN_TRADES = 30
MIN_TRADES_BASIS = ("chosen a priori: the 30-trade CLT rule of thumb "
                    "(grade B/C, addendum 99); MinTRL binds at gate 1")

EFFECTS = (("trend", "ts_momentum"), ("value", "stretch_reversion"),
           ("seasonality", "seasonality"),
           ("short_term_reversal", "rsi_reversion"),
           ("breakout", "breakout"), ("faber_sma", "ma_cross"),
           # WIDENED 2026-09-01 (operator: "widen families, not lower
           # bars" — 4 passes in 2,104 cells, all from 2 of 6 families).
           # Ten close-only library families the daemon never spawned;
           # all enter as known_unknown with stated mechanisms below.
           ("ma_crossover", "ma_crossover"), ("stoch_rsi", "stoch_rsi"),
           ("bollinger_squeeze", "bollinger_squeeze"), ("macd", "macd"),
           ("hull_ma", "hull_ma"), ("log_corridor", "log_corridor"),
           ("vcp", "vcp"), ("divergence", "divergence"),
           ("dead_cat", "dead_cat"), ("martingale_dca", "martingale_dca"),
           # F04 (2026-10-13). CL-11 (ruled 2026-10-12, addendum 665): the
           # four implemented non-price families, "each tried only where its
           # mechanism applies and its data exists" (`research/family_scope`).
           # CL-23 (same sitting): the volatility risk premium and low
           # volatility, the two known-knowns that could never spawn. Which of
           # ALL these run on a cell is the closed set per theme, addendum 533
           # R3 (`research/theme_variants`, `config/theme_variants.yaml`).
           ("aux_trend", "aux_trend"), ("lead_lag", "lead_lag"),
           ("aux_extreme", "aux_extreme"), ("volume_spike", "volume_spike"),
           ("volatility_risk_premium", "vrp_timing"),
           ("low_volatility", "low_vol_rank"),
           # CL-473 (2026-11-02): the SWING HORIZON — Connors & Alvarez's
           # RSI(2) on daily equity cells, with the trend filter as an
           # element (R-CL473-1, self-resolved and PROVISIONAL;
           # `research/family_scope.SWING_FAMILIES`, `config/theme_variants.yaml`).
           ("rsi2_trend", "rsi2_trend"),
           # CL-517 (2026-11-03): the first SUB-DAY family — Gao, Han, Li &
           # Zhou's (2018) intraday momentum, long only, on 15m cells of any
           # venue whose trading day the estate owns (R-CL517-3, self-resolved
           # and PROVISIONAL; `research/family_scope.INTRADAY_FAMILIES`,
           # `config/theme_variants.yaml`).
           ("intraday_momentum", "intraday_momentum"),
           # CL-577 (2026-11-06, R-CL577-1): the programme's first admissions, each on its own cells
           # (`research/rule_library.ADMITTED_SCOPE`, `config/rule_programme.yaml`).
           ("opex_week", "opex_week"), ("nr7_close", "nr7_close"),
           ("abnormal_drop", "abnormal_drop"),
           # CL-777 (2026-11-18, R-CL577-1): wave 3, on fx 1d and 8h (`rule_library.ADMITTED_SCOPE`).
           ("abnormal_fall_fx", "abnormal_fall_fx"),
           # CL-777 wave 4 (2026-11-20, R-CL577-1): fx 1d and 8h, and fx 8h (`rule_library.ADMITTED_SCOPE`).
           ("abnormal_rise_fx", "abnormal_rise_fx"),
           ("abnormal_day_momentum", "abnormal_day_momentum"))
# R1 — BASIS for every figure: derived from data. ~~Trips/bar measured
# 2026-09-01 as position flips per bar of each family's GRID candidate
# over six cached series (AMD, AAPL, MSFT, XOM, BTC, ETH), the same
# definition as addendum 99's Phase-1 measurement (validated: ma_cross
# re-measures 0.0246 on this basket vs the 0.0221 recorded then).~~
# *(Struck 2026-12-04, F260 / CL-965, R-CL955-1 RULED by Hussain, ledger
# addendum 1609, "yes":)* six entries were addendum 99's Phase-1 RUN STARTS
# on the ETF basket, not flips (R-CL955 F2), and the validation compared the
# two units. Every entry is now in position FLIPS per bar of its GRID
# candidate, and its basket, bar size, date and reproducing script are DATA
# in `TURNOVER_BASIS` below, which a converter reads; `TURNOVER_TRACE` pins
# the code each figure was measured on. The six ~~0.0176, 0.0207, 0.0483,
# 0.0125, 0.0271, 0.0221~~ (run starts) are re-measured in flips on their OWN
# basket, the ETFs (`scripts/measure_turnover_table.py`).
TURNOVER = {"ts_momentum": 0.0250, "stretch_reversion": 0.0383,
            "seasonality": 0.0954, "rsi_reversion": 0.0205,
            "breakout": 0.0478, "ma_cross": 0.0339,
            "ma_crossover": 0.0054, "stoch_rsi": 0.0743,
            "bollinger_squeeze": 0.0153, "macd": 0.0827,
            "hull_ma": 0.1079, "log_corridor": 0.0024,
            "vcp": 0.0215, "divergence": 0.0334, "dead_cat": 0.0084,
            "martingale_dca": 0.6464,
            # CL-473 (2026-11-02), measured the same way on the same six
            # series, longer by two months (ma_cross re-measures 0.0260 on
            # them, against the 0.0221 recorded above).
            "rsi2_trend": 0.0560,
            # CL-517 (2026-11-03): measured the same way (flips per bar of the
            # candidate) on the same six names' 15m files, the last 20,000
            # bars, PER 15m BAR: AAPL 0.0405, AMD 0.0410, MSFT 0.0392, XOM
            # 0.0407, BTC 0.0102, ETH 0.0106; the median
            # (artifacts/cl517_intraday_2026-11-03/mechanics.json).
            "intraday_momentum": 0.0399,
            # CL-577 (2026-11-06): measured the same way, flips per bar of the candidate, the median over the
            # names each is hunted on among the six (AMD, AAPL, MSFT, XOM; BTC, ETH), last 6,000 bars.
            "opex_week": 0.0953, "nr7_close": 0.1314, "abnormal_drop": 0.0907,
            # CL-777 (2026-11-18): measured the same way on the four FX reference names (EURUSD, USDJPY,
            # GBPUSD, CHFZAR), none of which is among the six, last 6,000 daily bars: 0.0543, 0.0672, 0.0598,
            # 0.0445, the median. At 8h the same names read 0.0492.
            "abnormal_fall_fx": 0.0571,
            # CL-777 wave 4 (2026-11-20): measured the same way on the same four FX reference names, from the
            # bench records under artifacts/rule_programme_wave4_2026-11-20/bench. abnormal_rise_fx, daily
            # bars: 0.0487, 0.0525, 0.0501, 0.0708, the median (8h reads 0.0522). abnormal_day_momentum, PER 8h
            # BAR, its only cell: 0.0124, 0.0084, 0.0058, 0.0128, the median.
            "abnormal_rise_fx": 0.0513, "abnormal_day_momentum": 0.0104}
#: F260 / CL-955, CL-965 (R-CL955-1 RULED, ledger addendum 1609): what each
#: `TURNOVER` figure IS, as data a converter reads (VIM 1.19: a number and its
#: reference together), never a comment alone. R1 - BASIS: each label is read
#: from the measurement that made the figure (the comments above, the commits
#: they cite); `scripts/measure_turnover_table.py` re-ran every entry it can
#: on 2026-12-04 (artifacts/cl965_turnover/remeasure_2026-12-04.json).
from adaptive_apex.research.turnover_basis import (  # noqa: E402
    TurnoverBasis as _TB, withheld as _turnover_withheld)
_SIX_NAMES = ("AMD.US", "AAPL.US", "MSFT.US", "XOM.US", "BTC-USD.CC", "ETH-USD.CC")
_ETF5 = ("EFA", "GSG", "IEF", "SPY", "VNQ")
_FX4 = ("EURUSD.FOREX", "USDJPY.FOREX", "GBPUSD.FOREX", "CHFZAR.FOREX")
_MEASURE = "scripts/measure_turnover_table.py"
_ETF_FILE = "artifacts/gtaa5_basket_prices_raw.csv"
_SIX_0901 = ("measured 2026-09-01 with no script committed (8529976b): the mean of the six names' rates on "
             "the series cut at 2026-09-01; reproduced on this basis by " + _MEASURE + " (2026-12-04, "
             "artifacts/cl965_turnover/remeasure_2026-12-04_r2.json, CL-1067)")
TURNOVER_BASIS = {
    # R-CL955-1: re-measured 2026-12-04 in flips on addendum 99's own basket,
    # the frozen ETF prices, aligned (`run_specifications.series_for`), 4,800
    # bars per name after warm-up. Replaces Phase-1 run starts (CL-965).
    **{_f: _TB(unit="flips", basket=_ETF5, source="frozen", bar_size="1d", window=None,
               aggregate="pooled", measured="2026-12-04", script=_MEASURE,
               note=("re-measured in flips on addendum 99's ETF basket (" + _ETF_FILE + "), R-CL955-1; "
                     "the Phase-1 run-start figure it replaces is not a fixed fraction of a trip (R-CL955 E1)"))
       for _f in ("breakout", "ma_cross", "rsi_reversion", "seasonality", "stretch_reversion",
                  "ts_momentum")},
    # F260 / CL-1067 (2026-12-04): ~~`aggregate="pooled"` over the whole
    # series~~ for these ten, which read dead_cat 0.0073 and martingale_dca
    # 0.6272 against 0.0084 and 0.6464 and was logged as two figures that do
    # not reproduce. They do: the 2026-09-01 figures are the MEAN of the six
    # names' rates on the series cut at 2026-09-01 (8 of 10 equal to four
    # decimals, divergence and martingale_dca 0.0001 off), so the defect was
    # this label, not the table. ~~dead_cat and martingale_dca: the same basis
    # does NOT reproduce the recorded figure ... logged through the door as
    # CL-1067 (F260, needs a ruling).~~
    **{_f: _TB(unit="flips", basket=_SIX_NAMES, source="cache", bar_size="1d", window=None,
               aggregate="mean", measured="2026-09-01", script=_MEASURE, note=_SIX_0901,
               through="2026-09-01")
       for _f in ("ma_crossover", "stoch_rsi", "bollinger_squeeze", "macd", "hull_ma", "log_corridor",
                  "vcp", "divergence", "dead_cat", "martingale_dca")},
    "rsi2_trend": _TB(unit="flips", basket=_SIX_NAMES, source="cache", bar_size="1d", window=None,
                      aggregate="pooled", measured="2026-11-02", script=_MEASURE,
                      note="CL-473 (0e1ead1f), measured the same way on the six names"),
    "intraday_momentum": _TB(unit="flips", basket=_SIX_NAMES, source="cache", bar_size="15m",
                             window=20000, aggregate="median", measured="2026-11-03",
                             script="scripts/measure_cl517_mechanics.py",
                             note=("CL-517; artifacts/cl517_intraday_2026-11-03/mechanics.json; not re-run "
                                   "by " + _MEASURE + ", which reads daily closes only")),
    "opex_week": _TB(unit="flips", basket=_SIX_NAMES[:4], source="cache", bar_size="1d", window=6000,
                     aggregate="median", measured="2026-11-06", script=_MEASURE,
                     note="CL-577 (cee38277), the names it is hunted on among the six"),
    "nr7_close": _TB(unit="flips", basket=_SIX_NAMES[:4], source="cache", bar_size="1d", window=6000,
                     aggregate="median", measured="2026-11-06", script="scripts/run_rule_bench.py",
                     note=("CL-577 (cee38277): the bench's position paths over its last 6,000 bars (TAIL); "
                           "the bench records trades per year, not this figure, and the rule reads each bar's "
                           "range, so " + _MEASURE + " (closes only) cannot reproduce it: it reads 0 flips")),
    "abnormal_drop": _TB(unit="flips", basket=_SIX_NAMES[4:], source="cache", bar_size="1d", window=6000,
                         aggregate="median", measured="2026-11-06", script=_MEASURE,
                         note="CL-577 (cee38277), the names it is hunted on among the six"),
    "abnormal_fall_fx": _TB(unit="flips", basket=_FX4, source="cache", bar_size="1d", window=6000,
                            aggregate="median", measured="2026-11-18", script=_MEASURE,
                            note="CL-777 wave 3 (111def18); 8h reads 0.0492, not this entry"),
    "abnormal_rise_fx": _TB(unit="flips", basket=_FX4, source="cache", bar_size="1d", window=6000,
                            aggregate="median", measured="2026-11-20", script=_MEASURE,
                            note="CL-777 wave 4 (016c6e5f); 8h reads 0.0522, not this entry"),
    "abnormal_day_momentum": _TB(unit="flips", basket=_FX4, source="cache", bar_size="8h", window=None,
                                 aggregate="median", measured="2026-11-20",
                                 script="scripts/run_rule_bench.py",
                                 note=("CL-777 wave 4 (016c6e5f), from the bench records under artifacts/"
                                       "rule_programme_wave4_2026-11-20/bench (the bench records trades per "
                                       "year, not this figure); not re-run by " + _MEASURE + ", which reads "
                                       "daily closes only")),
}
#: F260 / CL-965 (R-CL955-1, "the sealed trace test"): R-CL955 E2's trace TF
#: (`turnover_basis.rule_trace`) of the code each figure describes, pinned
#: 2026-12-04 when every reproducible entry was re-run on it. A rule, helper
#: or candidate edit moves it and `tests/test_cl965_turnover_remeasure.py`
#: fails until the entry is re-measured with its script and re-pinned.
#: F67 / CL-1131, CL-1132, CL-1133 (2026-12-21, session A11): breakout, macd and stoch_rsi re-pinned after
#: their rules gained the legacy-default form keys and the MACD docstring; each re-measured SAME by
#: scripts/measure_turnover_table.py (artifacts/cl1131_turnover/remeasure_2026-12-21.json).
TURNOVER_TRACE = {
    "abnormal_day_momentum": "655b43e83f9df86d73a6bb7df3a028e8b05808bcf15787473a8a7656470e2c14",
    "abnormal_drop": "76ba75534359c5131fe26cceb7524079c10e59ae8645d787cad68cdc9d379d1c",
    "abnormal_fall_fx": "7b20cdb4dd13d7509f515f989877fa0398943c11675893690b480558dff96667",
    "abnormal_rise_fx": "5d7cd18d7ee63b8ef27687f0be1760945374f632ab337e28848649a4d24720cb",
    "bollinger_squeeze": "96a96ef6a8f586fc79b971a0b992783526b7f1cd2755da816a1a995505415863",
    "breakout": "af4488cf3a35feb18f3cb5d3650dfef1f3eab8d7f8080a18b12704c748b6a22e",
    "dead_cat": "6f3a375392e269af04ad9043a4dc242c7c1aed5f03dfe41ae9972a4f4b0e9068",
    "divergence": "ba560e52abe8793e7bf5aa83501ebe169cc018d0f3139350417b7b8a5fab5200",
    "hull_ma": "a79b230836b28f68c22d1fceb386ee66b89e6f129144860955519f7bfe44b4b1",
    "intraday_momentum": "efdbb0652949060a9e208810d096752c54d905957c5fd2c16cfde47d3f0b2798",
    "log_corridor": "406f43964ba3c7501e1879da5a0e4cd2cd341f63b0b1a7a237254329a695c3b2",
    "ma_cross": "130505edc66a570a0007c1a787ea04e127ada032906faa447a7d098e60991d76",
    "ma_crossover": "735b64115a4e231c14a28ed5ef5095899b959dc7f835c9a2610a5f2b30e0104a",
    "macd": "d4187f75ddd36920a3c93827fad9913f51ae7a46a6ee22d915dce185be18861c",
    "martingale_dca": "0ae1fac89893a78dd3acdca9c50e1e5ee5181e2b5191111b679fa805ceeca23f",
    "nr7_close": "4c13f3aa01cb6357f69cbbecdf6852976245eddca200130b8dcba5b841901259",
    "opex_week": "e62a00c0155cb9c38d63343c0e1d107696e6804ac12ab36e5840835f492996ca",
    "rsi2_trend": "caa9e6113f4f1cb23670fd8e9dd2e1aeaecf864caa36d9aff7bfcc1d167620e3",
    "rsi_reversion": "c2f9926b8bfffada8d98c525c3854082db33642e6b81e1441dda898bb680ab50",
    "seasonality": "0b14415f49586362ec2c91e88cf1a1d96502e6b7d33a6c6c43c1c7df96498f09",
    "stoch_rsi": "09ae66832cbd4b53e4d23839f37cde51f8f6993a547102ba33b294d04047b6e5",
    "stretch_reversion": "a294a2bca83d06bb131aad0cf8c44c0171af4d11060762089a61aa8100b0556c",
    "ts_momentum": "7b08ffdee1e331c705fa00e81c1ce1bf9f3e460c7e7e5c0aa7ce6f47508248f0",
    "vcp": "69c77d71f2e505c144fc7cc5417a1991ceb24f945c82e5c9987b5f5cbc09402e",
}
#: F254 / CL-937 (R-CL895-1 option C, PROVISIONAL, ledger 0766b79b): the data
#: gate's a-priori prior in COMPLETED round trips per bar, the ONE figure the
#: loop and `health/drill_real` hand `data_gate.evaluate`. ~~`min(TURNOVER.
#: values())`~~ handed flips (two per completed trip) against a minimum counted
#: in completed trips. R1 - BASIS: derived from data, TURNOVER's minimum
#: (log_corridor, 0.0024 flips) halved by `data_gate.FLIPS_PER_COMPLETED_TRIP`
#: (F198's measured 2.00). Measured on DAILY bars: not conservative intraday
#: (R-CL895-1 E1), which `data_gate.turnover_basis` writes on the record.
GATE_TRIPS_PER_BAR = _completed_trips_prior(min(TURNOVER.values()))
#: F258 / CL-949 (R-CL949-1 PF-S, PROVISIONAL): the bar size each `TURNOVER`
#: figure was MEASURED on, so the data gate marks a family can-test only at
#: that bar size (`data_gate.family_cell_reading`). R1 - BASIS: read from the
#: table's own comments above: every entry daily except `intraday_momentum`
#: ("PER 15m BAR", CL-517) and `abnormal_day_momentum` ("PER 8h BAR", CL-777
#: wave 4). No figure is new.
#: ~~`{**{_f: "1d" for _f in TURNOVER}, "intraday_momentum": "15m",
#: "abnormal_day_momentum": "8h"}`~~ *(F260 / CL-965, 2026-12-04: the same
#: values, read now from each entry's basis, so the two cannot disagree)*
TURNOVER_MEASURED_ON = {_f: _b.bar_size for _f, _b in TURNOVER_BASIS.items()}
#: F258 / CL-949: the entries that get NO can-test reading while their unit is
#: in dispute. R1 - BASIS: derived from data, R-CL955 F2 (research/R-CL955-
#: turnover-table-four-steps.md): these six reproduce to four decimals as
#: Phase-1 RUN STARTS on the ETFs, not flips, so halving them understates the
#: family 2x (the CL-949 gate's P-UNIT plant: missed 31% to 38%). Lifted when
#: CL-965 or CL-955 makes the table's unit true of every entry.
#: ~~`{_f: "turnover unit in dispute (CL-965): ..." for _f in ("breakout",
#: "ma_cross", "rsi_reversion", "seasonality", "stretch_reversion",
#: "ts_momentum")}`~~ *(lifted 2026-12-04, F260 / CL-965: the six are
#: re-measured in flips, R-CL955-1. The set is now READ from the bases: any
#: entry whose unit is not flips is withheld, so a future one cannot be
#: halved silently.)*
TURNOVER_UNIT_IN_DISPUTE = _turnover_withheld(TURNOVER_BASIS)
#: per-class declared cost interims, round-trip fraction
#: `G09 CP-FABRIC-COST` (2026-10-02) — the published cost blocks, loaded ONCE
#: per run and keyed by instrument.
#:
#: **Why a module-level cache and not a per-cell read:** the targeting table and
#: the venue-measurement store are files, and reading them inside the cell loop
#: would make a 120-row pass into thousands of reads. The cache is keyed by the
#: resolution DATE, so a run for a different date re-resolves rather than reusing
#: another date's answer — the registry's own bitemporal rule, kept here.
#:
#: **Determinism:** `as_of` is the cell's own `run_on`, which is the DATA's date
#: and never the wall clock. A cost resolved for a date cannot see a measurement
#: taken after it (`measured_index` enforces that), so a decision is reproducible
#: from the same stores.
_COST_BLOCKS: dict = {}


def _fx_targeting_rows():
    """The targeted fx instruments as targeting rows, or [] with the reason
    recorded on the row map's error sentinel.

    `G20` (2026-10-03). The hand file is senior everywhere and no fx row has
    ever come from a machine file, so this reads
    `config/instrument_universe.yaml` only.

    **It raises rather than returning [] on a malformed file.** The caller
    already wraps this in the one `except` that records its failure on
    `__error__`, and that except exists because an earlier silent one turned a
    NameError into an empty map and made the whole feature look wired while
    doing nothing (measured at the time: 0 blocks where 120 exist). Returning
    [] here would reinstate exactly that.
    """
    import yaml as _yaml
    path = REPO / "config" / "instrument_universe.yaml"
    uni = _yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    out = []
    for r in (uni.get("forex") or []):
        sym = r.get("symbol")
        if sym:
            out.append({"instrument": sym, "venue": "ibkr",
                        "asset_class": "forex"})
    return out


def _as_of_date(as_of):
    """`as_of` as a `datetime.date`, whatever shape the caller held it in.

    **THE BUG THIS CLOSES, measured 2026-10-03 (ledger addendum 549).** This
    loop's `run_on` is a STRING and in continuous mode it carries a TIME
    (`"2026-10-03 04:00"` — see any row of `data/loop_state/bg_failures.jsonl`).
    `cost_coverage.measured_index` is typed `as_of: date` and opens with
    `cutoff = as_of.isoformat()`, so **every call from this loop raised
    `AttributeError`**, the broad `except` below replaced all 148 published
    blocks with the error sentinel, and every cell fell back to its per-class
    constant. `G09`'s R6 NOT SURE park never executed once and `G20`'s fx
    measurement never reached a verdict.

    **Coerced HERE, at this module's own boundary into the library, and NOT by
    widening `measured_index`.** The library's contract is correct: `as_of`
    also flows to `coverage_for`'s registry resolve, which is bitemporal and
    needs a real date. The caller was violating a right contract, so the
    caller is what changes.

    **Raises on anything unparseable rather than defaulting to today.** A
    silently wrong date would resolve the wrong fee schedule, which is the
    whole class of defect `R-002` and the bitemporal registry exist to close;
    and a swallowed failure here is precisely how this bug survived.
    """
    import datetime as _dt

    if isinstance(as_of, _dt.datetime):      # before `date` — it subclasses it
        return as_of.date()
    if isinstance(as_of, _dt.date):
        return as_of
    # **TYPE-CHECKED, not stringified, and the probe found this.** The first
    # spelling did `str(as_of)[:10]`, and `date.fromisoformat` accepts the
    # BASIC form, so the int `20261003` coerced silently to 2026-10-03.
    # Accidentally right is still type confusion, which is the very class of
    # defect this function exists to close — so anything that is not a date
    # or a string is refused by name.
    if not isinstance(as_of, str):
        raise TypeError(
            f"cost_blocks_for: as_of must be a date, datetime or str, got "
            f"{type(as_of).__name__} ({as_of!r})")
    text = as_of.strip()
    if not text:
        raise ValueError("cost_blocks_for: as_of is empty")
    # "2026-10-03", "2026-10-03 04:00", "2026-10-03T04:00:00Z" all carry the
    # date in their first ten characters, and `fromisoformat` is what rejects
    # anything that is not a date rather than a regex guessing.
    return _dt.date.fromisoformat(text[:10])


def cost_blocks_for(as_of):
    """`instrument -> cost block` for every targeted row, as of `as_of`.

    Where a store is missing or unreadable it returns the one-key sentinel
    `{"__error__": {"reason": "<ExceptionType>: <message>"}}`, never an empty
    dict (F22 / CL-1684: this docstring said EMPTY until 2026-12-24, while the
    code below has recorded the failure since its first build). `.get(sym)`
    never returns the sentinel, so every cell falls back to the per-class
    interim with its reason stated; a caller that asks whether the map holds
    blocks must skip keys that begin `__`. That is the declared behaviour
    rather than a crash: the creation loop must keep running on a machine that
    has never fetched a targeting table. An fx-only failure leaves the other
    blocks and adds `__fx_error__` beside them.

    `as_of` may be a `date`, a `datetime` or a string with or without a time —
    see `_as_of_date`, which is where this loop's string `run_on` is reconciled
    with the library's bitemporal `date`. **The cache is keyed on the COERCED
    date**, so every intraday `run_on` of the same day shares one entry, which
    is correct: a cost block is dated by the day, not by the bar.
    """
    as_of = _as_of_date(as_of)
    key = as_of.isoformat()
    if key in _COST_BLOCKS:
        return _COST_BLOCKS[key]

    blocks: dict = {}
    fx_error = None
    try:
        import json as _json

        from adaptive_apex.prospecting.cost_coverage import publish_cost_blocks

        tt = REPO / "data" / "prospecting" / "targeting_table.json"
        store = REPO / "data" / "health" / "per_instrument_cost.jsonl"
        raw = _json.loads(tt.read_text(encoding="utf-8"))
        rows = raw if isinstance(raw, list) else raw.get(
            "rows", raw.get("table", []))
        # `G20 CP-FX-JUDGE` (2026-10-03): the targeting table is the FABRIC's,
        # and the fabric prospects crypto — so no fx instrument has ever
        # appeared in it, and every fx cell fell back to
        # `CLASS_COST["forex"]` = 2 x 2.00 bps no matter what was measured.
        #
        # Measured at the cost block's own notional (USD 1,000), the all-in
        # round trip on the 21 targeted fx pairs whose spread is identifiable
        # runs 41.67 to 45.16 bps — **10.4x to 11.3x the constant** — and 97%
        # of that is IBKR's flat USD 2.00 per-order minimum, 20 bps a side at
        # this notional, not the spread. `scripts/measure_fx_spread_cost.py`
        # is the measurement and carries the full provenance.
        #
        # The fx rows are appended to the SAME `rows` list the crypto
        # targeting table supplies, so they travel the identical path:
        # `publish_cost_blocks` -> `coverage_for`, where a measured row is
        # consulted only where the registry refuses and is strictly JUNIOR to
        # a PRICED schedule. Nothing about the crypto path changes.
        # Its own try, and that isolation is the point. `_fx_targeting_rows`
        # RAISES rather than returning [] so it cannot hide a broken file —
        # but the one `except` below replaces the WHOLE map on any exception,
        # so an fx failure would otherwise cost the 120 CRYPTO blocks too and
        # send every crypto cell back to its class constant in silence. No
        # yaml was read on this path before `G20`, so that blast radius is
        # one this build would have introduced.
        try:
            rows = list(rows) + _fx_targeting_rows()
        except Exception as _fx_exc:
            fx_error = f"{type(_fx_exc).__name__}: {_fx_exc}"
            rows = list(rows)
        # CL-439 (RULED, ledger addendum 970): the traded majors are not the
        # fabric's prospects, so no row named them and no block was ever
        # published for them. They travel the same path; a read is EVIDENCE
        # (an ABSENT block saying so) until a second read on a later day
        # agrees, and the registry still outranks it, so BTC-USD stays
        # registry-priced. A row the table already holds is not duplicated.
        from adaptive_apex.prospecting.cost_coverage import TRADED_MAJOR_ROWS
        _have = {(r.get("instrument"), r.get("venue")) for r in rows}
        _added = [dict(r) for r in TRADED_MAJOR_ROWS
                  if (r["instrument"], r["venue"]) not in _have]
        rows = rows + _added
        measured = []
        if store.exists():
            with open(store, encoding="utf-8") as fh:
                for line in _jsonl_rows.lines(fh):
                    line = line.strip()
                    if line:
                        try:
                            measured.append(_json.loads(line))
                        except ValueError:
                            continue
        published = publish_cost_blocks(rows, as_of=as_of,
                                        measured_rows=measured)
        # Key by instrument. The targeting table's instruments are unique today
        # (120 rows, 120 distinct), so this is unambiguous — but it is CHECKED
        # rather than assumed, and a collision drops BOTH rather than picking a
        # venue arbitrarily. A cost silently taken from the wrong venue is worse
        # than no cost, because no cost is declared.
        blocks.update(_key_and_reconcile(rows, published))
        # A major the REGISTRY prices (BTC-USD) is priced by creation's own
        # registry step through T2's oracle (`cell_cost`), which is the one
        # source; a second, fee-only block for it here would be a second
        # figure for the same cost (R-002's shape), so none is published.
        from adaptive_apex.prospecting.cost_coverage import REGISTRY as _REG
        for _r in _added:
            if (blocks.get(_r["instrument"]) or {}).get("source") == _REG:
                del blocks[_r["instrument"]]
    except Exception as exc:
        # A missing or unreadable store must not stop creation. Every cell then
        # falls back to the per-class interim.
        #
        # **BUT THE FAILURE IS RECORDED, because hiding it cost this feature a
        # whole build.** The first spelling of this loader referred to `ROOT`,
        # which does not exist in this module; the NameError was swallowed here
        # and turned into an empty map, so every cell fell back to the constant
        # and the wiring LOOKED done while doing nothing. Measured at the time:
        # 0 blocks where 120 exist. A silent except around a feature's only
        # entry point is indistinguishable from the feature being absent.
        blocks = {"__error__": {"reason": f"{type(exc).__name__}: {exc}"}}

    if fx_error and "__error__" not in blocks:
        # A DISTINCT sentinel: the crypto blocks are intact and must stay
        # readable, but the fx universe is missing and that may not be
        # silent. `.get(sym)` can never return it — no venue lists a symbol
        # with underscores at both ends.
        blocks["__fx_error__"] = {"reason": fx_error}

    _COST_BLOCKS[key] = blocks
    return blocks


def _key_and_reconcile(rows, published) -> dict:
    """`instrument -> block` from `publish_cost_blocks`'s `(instrument, venue)`
    map, RECONCILED row by row against the rows it was given (F74 / CL-317,
    2026-10-19).

    Keyed by instrument; a collision drops BOTH rather than picking a venue
    arbitrarily (a cost silently taken from the wrong venue is worse than no
    cost, because no cost is declared). **The drop is now DECLARED** under
    `__clash_dropped__`: it was a local set nobody could read, so a reader
    counting blocks could not tell a deliberate drop from a loss.

    **A targeted instrument that published no block and was not a declared
    clash is a PARTIAL LOAD**, recorded under `__missing__` and reported by
    `cost_blocks_error` as a partial failure, on the `__fx_error__` precedent:
    a partial failure that reads as success is the shape the loader's own
    `except` records having cost a whole build. Before this, nothing caught it:
    the span test's literal floor (`> 50`) caught only a near-total loss, and
    only while the targeting table was large."""
    out: dict = {}
    clashes = set()
    for (inst, _venue), b in published.items():
        if inst in out:
            clashes.add(inst)
        out[inst] = b
    for inst in clashes:
        out.pop(inst, None)
    expected = {str(r.get("instrument")) for r in rows if r.get("instrument")}
    missing = sorted(expected - set(out) - clashes)
    if clashes:
        out["__clash_dropped__"] = {
            "instruments": sorted(clashes),
            "reason": "listed at more than one venue; both dropped by design, never a venue guessed"}
    if missing:
        out["__missing__"] = {
            "instruments": missing,
            "reason": (f"{len(missing)} targeted instrument(s) published no block and are not a "
                       f"declared clash: {', '.join(missing[:8])}")}
    return out


def cost_blocks_error(as_of):
    """The reason the block map is empty, or None if it loaded cleanly.

    Separate from `cost_blocks_for` so a caller cannot read the sentinel as an
    instrument: the key `"__error__"` is not a symbol any venue lists, and
    `.get(sym)` can never return it.
    """
    blocks = cost_blocks_for(as_of)
    err = blocks.get("__error__")
    if err:
        return (err or {}).get("reason")
    fx = blocks.get("__fx_error__")
    if fx:
        # Reported, and deliberately NOT None: the crypto blocks loaded, so
        # this is a partial failure rather than a total one, and a partial
        # failure that reads as success is the shape this module's own
        # comment above records having cost a whole build.
        return ("fx targeting rows absent (the crypto blocks loaded): "
                + (fx or {}).get("reason", ""))
    miss = blocks.get("__missing__")
    if miss:
        # F74 / CL-317: a PARTIAL load is reported like the fx one — never None.
        return "partial cost-block load: " + (miss or {}).get("reason", "")
    return None

CLASS_COST = {"crypto": 2 * 80.0 / 1e4, "forex": 2 * 2.0 / 1e4}
#: Bars per year for annualisation, per hunted interval. "1d" keeps the
#: 252 every existing verdict was judged at (session convention, and
#: consistency beats precision for crypto's 365); intraday crypto is
#: 24/7 so its grains count real hours. R1: arithmetic, stated.

#: `X18 / R7` (2026-10-02, addendum 493) — ratified DEFERRED and superseded by
#: this. **The creation hunt gate was INTERVAL-BLIND**: a bare `len(series) <
#: 504` applied at every interval, which `health/data_need.py` already named as
#: *"a BARE LITERAL with no constant ... applied at every interval the loop
#: hunts"* and the nightly report already printed as *"504 bars is two years
#: daily and five days at 15m"*.
#:
#: 504 bars at 15m is **5.25 days**, so the gate admitted a coin with a working
#: week of intraday history. Addendum 378 measured the consequence: 23,058
#: intraday cells, **98.1% dying on DATA and ZERO ever reaching a gate**, while
#: the six liquid majors (215,238–319,415 fifteen-minute bars each) had never
#: been tried.
#:
#: **THE DURATION IS UNCHANGED AND THAT IS THE POINT.** The daily floor's own
#: basis is 252 + 252 — one trading year plus the standard warm-up, in equity
#: TRADING days. What is carried to each interval is the SPAN those 504 bars
#: covered on the same series — 504 days on a continuous venue — so the
#: evidential standard is identical and only its expression in bars differs.
#: Nothing is relaxed: the daily floor still resolves to exactly 504.
#: **DERIVED, never a second literal.** `research/data_gate.py` OWNS this
#: figure and declares its basis (252 + 252). A local `= 504` here would be
#: a THIRD copy of it — R-002's shape — which is exactly what
#: `tests/test_data_need.py` caught when the bare inline literal was
#: replaced by one. The daily floor IS the data gate's floor; what this
#: module adds is the per-interval expression of it.
HUNT_FLOOR_DAILY_BARS = _MIN_HISTORY_BARS
#: Bars per trading day at each hunted interval. Crypto trades continuously, so
#: a "day" is 24h at every intraday interval; daily is 1 by definition.
HUNT_BARS_PER_DAY = {"15m": 96.0, "1h": 24.0, "4h": 6.0, "8h": 3.0,
                     "1d": 1.0, "daily": 1.0}


def hunt_floor_bars(interval: str) -> int:
    """The minimum series length for a cell at `interval`, same DURATION.

    `X18 / R7`. An unknown interval returns the daily floor rather than zero:
    a gate that silently vanished for an un-mapped interval would admit
    everything, which is the failure this replaced facing the other way.
    """
    per_day = HUNT_BARS_PER_DAY.get(str(interval))
    if per_day is None:
        return HUNT_FLOOR_DAILY_BARS
    return int(round(HUNT_FLOOR_DAILY_BARS * per_day))

def session_floor_bars(series, interval: str) -> int:
    """The hunt floor in bars for an intraday series, measured on the series.

    F14 / CL-16. `hunt_floor_bars` carries 504 days at 24 trading hours a
    day. A session venue trades a fraction of that, so its floor in bars is
    504 times the series' own MEDIAN bars per trading date (derived from the
    data, never assumed per venue), capped at the 24-hour figure so a
    continuous venue reads exactly what it always read."""
    from collections import Counter
    per_date = Counter(str(d)[:10] for d, _ in series)
    full = hunt_floor_bars(interval)
    if not per_date:
        return full
    counts = sorted(per_date.values())
    median = counts[len(counts) // 2]
    per_day = HUNT_BARS_PER_DAY.get(str(interval))
    if per_day is None:
        return full
    return min(full, int(round(HUNT_FLOOR_DAILY_BARS * min(per_day, median))))


BARS_PER_YEAR = {"15m": 4 * 24 * 365, "1h": 24 * 365,
                 "4h": 6 * 365, "8h": 3 * 365, "1d": 252}
#: *Dated note, 2026-12-04 (F217 / CL-1063, session A10):* the sub-day entries
#: above are the 24/7 count, true of crypto only (the comment this table carried
#: said so) and read for every class. A session venue's own count is measured by
#: `series_bars_per_year`, which the cell pipeline now hands the judge; this
#: table stays as its 24/7 CAP and as the 1d convention.


def series_bars_per_year(series, interval: str) -> int:
    """Bars a year for `series` at `interval`, measured on the series itself.

    F217 / CL-1063. Sub-day: the median bar count over the series' FULL calendar
    years (its first and last calendar years are partial by construction and are
    not read), capped at the 24/7 count in `BARS_PER_YEAR`, so a continuous
    venue reads exactly what it always read. Measured on the live cache
    2026-12-04: AMD.US 1h 1,994 / 2,004 / 1,950 a year, EURUSD 1h ~6,200,
    BTC-USD 1h 8,760. A series with no full calendar year reads the table,
    never a guess; 1d (and any interval without a sub-day count) reads the
    table's own convention. The same data-derived pattern as
    `session_floor_bars` (F14 / CL-16)."""
    table = BARS_PER_YEAR.get(str(interval), BARS_PER_YEAR["1d"])
    per_day = HUNT_BARS_PER_DAY.get(str(interval))
    if per_day is None or per_day <= 1.0:
        return table
    from collections import Counter
    per_year = Counter(str(d)[:4] for d, _ in series)
    years = sorted(per_year)
    full = [per_year[y] for y in years[1:-1]]
    if not full:
        return table
    full.sort()
    return min(table, int(full[len(full) // 2]))
#: The hunt configuration — WHAT to search (intervals per class, the
#: toll gate multiple, the frequency cap). Research-lane file the
#: future UI writes; read once per sweep (operator directive
#: 2026-09-01, addendum 162).
HUNT_CONFIG = REPO / "config" / "hunt_config.yaml"
DEFAULT_COST = 2 * 5.51 / 1e4
#: instrument-class for the regime-lag dial (R-CL-19: one config each)
CLASS_OF = {"crypto": "24-7", "forex": "24-5"}
TRUNCATE = {"TON-USD.CC": "2021-08-01", "APT-USD.CC": "2022-10-19",
            "ARB-USD.CC": "2023-03-23"}
FABER_HYP = ("Faber (2007): a slow moving-average filter sidesteps "
             "prolonged drawdowns; crash avoidance, the edge shape KC1 "
             "rewards")

#: The widened known-unknown effects: eff_name -> (shape from the map's
#: closed vocabulary, screen window bars, stated hypothesis WITH its
#: source grade — none is grade A, and each says so rather than
#: laundering. The judges hold the bar; this list only widens the search.
KU_HYPS = {
    "ma_crossover": ("ma_cross", 200,
                     "Dual-MA golden cross (practitioner convention, "
                     "grade C): fast average above slow confirms trend "
                     "with fewer whipsaws than price-vs-average"),
    "stoch_rsi": ("oscillator_extreme", 14,
                  "Chande & Kroll 1994 (grade B, authors sell "
                  "indicators): stochastic of Wilder RSI reaches real "
                  "extremes routinely; oversold cross-up as short-term "
                  "reversal"),
    "bollinger_squeeze": ("breakout", 20,
                          "Bollinger (grade B, sells books): band-width "
                          "contraction to its own lowest quintile "
                          "precedes expansion; trade the upper-band "
                          "break"),
    "macd": ("ma_cross", 26,
             "Appel's MACD (grade B/C practitioner): fast-slow EMA "
             "differential above its signal marks momentum inflection"),
    "hull_ma": ("ma_cross", 20,
                "Hull 2005 (grade B, sells the indicator): reduced-lag "
                "weighted MA; positive slope as trend state"),
    "log_corridor": ("stretch", 504,
                     "Informal log-regression corridor literature "
                     "(grade C): enter below -k sd of the fitted "
                     "channel, exit above +k sd"),
    "vcp": ("breakout", 20,
            "Minervini VCP (grade B, sells books): successively "
            "tighter ranges then breakout; the volume half is "
            "untestable on closes and stated in the rule"),
    "divergence": ("stretch", 20,
                   "Practitioner exhaustion divergence (grade C): "
                   "local low on falling volatility as seller "
                   "exhaustion; exit at the mean"),
    "dead_cat": ("stretch", 40,
                 "Practitioner dead-cat fade (grade C), long-only "
                 "inversion per the rule's own docstring: flat through "
                 "the bounce, long only when full recovery voids the "
                 "continuation-down thesis"),
    "martingale_dca": ("stretch", 63,
                       "S268's martingale as DCA-with-take-profit "
                       "(grade C); the sizing ladder is unexpressible "
                       "under E13 full-or-flat — a severe approximation, "
                       "stated in the rule itself"),
    # F04 (CL-11, ruled 2026-10-12). Shapes per `shape-family-map-2`
    # (R-F04-2, provisional); every grade is the literature's, read for F04
    # (research/R-F04-shape-map-coverage.md), and each says so.
    "aux_trend": ("trend", 126,
                  "Bitcoin hash-rate expansion as network security (S276's "
                  "timing half; Capriole's Hash Ribbons, grade B/C, sells a "
                  "fund). Against: Fantazzini-Kolodin 2020 and Kristoufek 2020 "
                  "find causality runs price -> hash rate"),
    "lead_lag": ("trend", 10,
                 "Bitcoin leads altcoins (S147; Guo et al. 2024 JEDC, grade "
                 "A-1, out of sample after costs but long-short). Against: "
                 "Chordia-Roll-Subrahmanyam 2005, daily dependence arbitraged "
                 "within minutes"),
    "aux_extreme": ("threshold", 756,
                    "NYSE TRIN at its own 95th percentile as breadth panic, "
                    "faded (S012; Simon-Wiggins 2001, grade A-1). Against: "
                    "Brown-Cliff 2004, sentiment does not predict at short "
                    "horizons"),
    "volume_spike": ("threshold", 63,
                     "High-volume return premium on the instrument's OWN "
                     "volume (Gervais-Kaniel-Mingelgrin 2001, Kaniel-Ozoguz-"
                     "Starks 2012, grade A). Against: the same 2012 paper — "
                     "not significant after institutional costs in the G-7"),
    # CL-473 (2026-11-02). Grades are the literature's, read for CL-473
    # (research/R-CL473-swing-horizon.md), each with its argument against.
    "rsi2_trend": ("oscillator_extreme", 200,
                   "Connors & Alvarez 2008 RSI(2) (grade B, sell books and a "
                   "subscription): a 2-day oversold close inside a 200-day "
                   "uptrend reverts within days; post-2000 daily index "
                   "reversal is grade A (Baltussen-van Bekkum-Da 2019). "
                   "Against: McLean-Pontiff 2016, returns 58% lower after "
                   "publication; Bajgrowicz-Scaillet 2012, offset by low costs"),
    # CL-517 (2026-11-03), research/R-CL517-intraday-horizon.md. The window
    # is the furthest bar the signal reads: the previous trading day's close,
    # at most two days of 15m bars on a 24-hour venue.
    # CL-577 (2026-11-06), research/R-CL577-rule-programme.md. Each grade is the literature's as read.
    "opex_week": ("calendar", 21,
                  "Stivers & Sun 2013 (JBF, grade A-, abstract): large stocks earn more in the week of the third "
                  "Friday, through option hedging and falling implied volatility. Against: no peer-reviewed test "
                  "found after 2010; CXO to 2022, 'variability swamps the averages'"),
    "nr7_close": ("breakout", 7,
                  "Crabel 1990 (book, not read): a narrow bar precedes a wide one. The close entry and exit are a "
                  "practitioner's, read as a snippet (grade C). Against: that is a claim about range, and no grade "
                  "A source says the range predicts direction; admitted for what it measures, not its evidence"),
    "abnormal_fall_fx": ("stretch", 63,
                         "Caporale & Plastun 2020 (J. Economic Studies 48(1), grade A-, full text): on five FX pairs "
                         "2008-2018 a day below mean less 2 sd reverses the next day; no cost charged, 2 of 5 pairs "
                         "pass for long-after-fall. The window is 63 DAYS (189 bars at 8h). Against: Caporale, "
                         "Gil-Alana & Plastun 2018 read reversal unprofitable in FX; Zarrabi et al. 2017 read FX "
                         "technical rules not consistently profitable after costs"),
    "abnormal_rise_fx": ("breakout", 63,
                         "Caporale, Gil-Alana & Plastun (Computational Economics, ABSTRACT only, grade E for our "
                         "use): after an overreaction day the inertia rule, same direction, is the one reported "
                         "profitable in FOREX; its k, window and hold were not read, so k 2.0 is the same "
                         "authors' stated FX value and the rest is abnormal_fall_fx's. The window is 63 DAYS "
                         "(189 bars at 8h). Against: the same authors' 2020 JES paper trades the OPPOSITE side "
                         "of this event the next day; Zarrabi et al. 2017 and Hutchinson et al. 2022 read FX "
                         "technical rules unprofitable after costs and out of sample"),
    "abnormal_day_momentum": ("breakout", 63,
                              "Caporale & Plastun 2020 (J. Economic Studies 48(1), grade A-, full-text HTML), "
                              "Strategy 1, long side: on five FX pairs 2008-2018 a position opened once the day "
                              "is abnormal and closed at the day's end; in sample, no cost charged, 55 to 76 "
                              "trades a pair in 11 years. The window is 63 DAYS (189 bars at 8h). Against: Neely "
                              "& Weller 2003 find no intraday FX excess return at realistic costs"),
    "abnormal_drop": ("stretch", 63,
                      "Caporale & Plastun 2020 (FMPM, grade A-, read): long after a day below mean less 1.5 sd, "
                      "ETH 3.96% a trade, no cost charged. Against: direction chosen after the sample; Zaremba et "
                      "al. 2021 read daily momentum, not reversal, on the largest coins"),
    "intraday_momentum": ("trend", 192,
                          "Gao, Han, Li & Zhou 2018 (JFE, grade A): the first "
                          "half-hour's return predicts the last half-hour's, "
                          "about 3 bps a day on SPY, on up-days only; Bitcoin "
                          "too (Shen-Urquhart-Wang 2022, grade A). Against: "
                          "out-of-sample SPY work after 2022 reads it flat or "
                          "regime-dependent (grade C), and the edge is smaller "
                          "than every round trip the registry charges"),
}

E_FIELDS = {
    "ts_momentum": {"E9_entry": "trailing 252-bar return > 0 (E15a)",
                    "E10_exit": "trailing 252-bar return <= 0",
                    "E12_lookback": "N=252, the convention candidate"},
    "stretch_reversion": {"E9_entry": "close < SMA(20) - 2sd (E15a)",
                          "E10_exit": "close >= SMA(20)",
                          "E12_lookback": "N=20 k=2.0 candidate"},
    "seasonality": {"E9_entry": "the last trading day of the month (E15a): "
                                "decided at the close before it",
                    "E10_exit": "after trading day 3 of the new month",
                    # F88 / CL-298: the form's E11 is the rule's, never the
                    # common "while entry holds" beside an E10 read as a time
                    # exit -- one of the form's four contradictions.
                    # F89 / CL-299: the window is E15a's; the words changed
                    # with the rule, so a birth's form names what it tested.
                    "E11_holding": "the last trading day and the first d of "
                                   "the new month; out at the close of day d",
                    "E12_lookback": "d=3 candidate"},
    "rsi_reversion": {"E9_entry": "Wilder RSI(14) < 30 (E15a)",
                      "E10_exit": "Wilder RSI(14) > 70",
                      "E12_lookback": "n=14 30/70 candidate"},
    "breakout": {"E9_entry": "close >= 20-bar high (E15a)",
                 "E10_exit": "close <= 10-bar low",
                 "E12_lookback": "N=20 M=10 candidate"},
    "ma_cross": {"E9_entry": "close > SMA(200) (E15a; Faber daily "
                             "analogue)",
                 "E10_exit": "close <= SMA(200)",
                 "E12_lookback": "N=200 candidate"},
    # The widened families, 2026-09-01 — entries transcribed from each
    # rule's own implementation in run_specifications.py, approximations
    # included where the rule states them.
    "ma_crossover": {"E9_entry": "SMA(50) > SMA(200) (golden cross)",
                     "E10_exit": "SMA(50) <= SMA(200)",
                     "E12_lookback": "fast=50 slow=200 sma candidate"},
    "stoch_rsi": {"E9_entry": "StochRSI(14) K < 0.2 (oversold)",
                  "E10_exit": "StochRSI(14) K > 0.8",
                  "E12_lookback": "n=14 0.2/0.8 candidate"},
    "bollinger_squeeze": {"E9_entry": "band width in lowest quintile "
                                      "of its trailing year AND close "
                                      "> upper band",
                          "E10_exit": "close < SMA(20)",
                          "E12_lookback": "N=20 k=2.0 pct=0.20 "
                                          "candidate"},
    "macd": {"E9_entry": "MACD(12,26) above signal(9)",
             "E10_exit": "MACD(12,26) at or below signal(9)",
             "E12_lookback": "12/26/9 candidate"},
    "hull_ma": {"E9_entry": "HMA(20) slope positive",
                "E10_exit": "HMA(20) slope non-positive",
                "E12_lookback": "N=20 candidate"},
    "log_corridor": {"E9_entry": "log-OLS residual z <= -2.0 over 504 "
                                 "bars",
                     "E10_exit": "log-OLS residual z >= +2.0",
                     "E12_lookback": "N=504 k=2.0 candidate"},
    "vcp": {"E9_entry": "3 successively tighter 20-bar ranges then "
                        "close > 20-bar high (volume leg untestable "
                        "on closes, stated)",
            "E10_exit": "close < 20-bar low",
            "E12_lookback": "N=20 contractions=3 candidate"},
    "divergence": {"E9_entry": "close at 20-bar low with sd(21) "
                               "falling vs prior window",
                   "E10_exit": "close >= SMA(20)",
                   "E12_lookback": "N=20 vol_window=21 candidate"},
    "dead_cat": {"E9_entry": "after a >=15% 20-bar decline, long only "
                             "on FULL recovery (thesis-void re-entry; "
                             "long-only inversion of the fade)",
                 "E10_exit": "close below the decline's trough",
                 "E12_lookback": "N=20 drop=0.15 bounce=0.5 candidate"},
    "martingale_dca": {"E9_entry": "enter when flat (baseline buy, "
                                   "immediate)",
                       "E10_exit": "take-profit +10% above the 63-bar "
                                   "trough (entry-price proxy, stated)",
                       # F88 / CL-298: the rule's own hold, and why it is
                       # never spawned (R-F67-1, addendum 797).
                       "E11_holding": "held until the take-profit test "
                                      "passes; PARKED under R-F67-1 "
                                      "(untestable under E13), never spawned",
                       "E12_lookback": "step=0.05 take=0.10 look=63 "
                                       "candidate"},
    # F04 (2026-10-13) — transcribed from each rule's own implementation in
    # run_specifications.py, its stated gaps included.
    "aux_trend": {"E9_entry": "Bitcoin hash rate above its value 126 bars "
                              "earlier (revised series, stated)",
                  "E10_exit": "hash rate at or below its value 126 bars "
                              "earlier",
                  "E12_lookback": "N=126 candidate"},
    "lead_lag": {"E9_entry": "leader BTC-USD.CC up >= 5% over 10 bars",
                 "E10_exit": "leader's 10-bar move <= 0",
                 "E12_lookback": "N=10 threshold=0.05 candidate"},
    "aux_extreme": {"E9_entry": "TRIN >= its own trailing 95th percentile "
                                "(756 bars, strictly prior)",
                    "E10_exit": "TRIN <= its trailing median",
                    "E12_lookback": "look=756 pct=0.95 candidate"},
    "volume_spike": {"E9_entry": "own daily volume >= 3x its 63-bar mean on "
                                 "an up close",
                     "E10_exit": "fixed 10-bar hold (convention: a spike has "
                                 "no natural end)",
                     # F88 / CL-298: `_Held` counts the hold down; the entry
                     # is not re-read while it runs.
                     "E11_holding": "a fixed `hold` bars from entry, the "
                                    "entry not re-read while it runs",
                     "E12_lookback": "mult=3 look=63 hold=10 candidate"},
    "vrp_timing": {"E9_entry": "VIX(t-1)^2/12 - RV21(t) above its trailing "
                               "252-bar median (BTZ 2009 units; threshold "
                               "grade E)",
                   "E10_exit": "fixed 63-bar hold (BTZ's quarterly horizon), "
                               "then re-read",
                   # F88 / CL-298: `_Held` counts the hold down, then re-reads.
                   "E11_holding": "a fixed `hold` bars from entry, then the "
                                  "entry is re-read",
                   "E12_lookback": "look=252 hold=63 candidate"},
    "low_vol_rank": {"E9_entry": "in the lowest quintile of 252-bar "
                                 "volatility among Sharia-PASS equities "
                                 "(>= 10 ranked), at the month's first bar",
                     "E10_exit": "out of that quintile at a month's first "
                                 "bar",
                     "E12_lookback": "N=252 q=0.2 candidate"},
    # CL-473 (2026-11-02), transcribed from each rule's own implementation.
    "rsi2_trend": {"E9_entry": "Wilder RSI(2) < 10 with the close above its "
                               "200-bar SMA (the trend filter element)",
                   "E10_exit": "close above its 5-bar SMA (no stop, no time "
                               "exit, as published)",
                   "E12_lookback": "trend=200 entry=10 exit_ma=5 candidate"},
    # CL-517 (2026-11-03), transcribed from the rule's own implementation.
    # CL-577 (2026-11-06), transcribed from each rule's own implementation.
    "opex_week": {"E9_entry": "at the close of the Friday before the week of the month's option expiry",
                  "E10_exit": "flat at the close of expiry, the third Friday or the trading day before it "
                              "when that is a US market holiday",
                  "E12_lookback": "exit_offset=0 candidate; a calendar, no price lookback"},
    "nr7_close": {"E9_entry": "the bar's high-low range is the narrowest of the last 7, with an up close; a "
                              "bar with no range read gives no entry",
                  "E10_exit": "a close above the prior bar's high",
                  "E12_lookback": "n=7 candidate"},
    "abnormal_fall_fx": {"E9_entry": "a bar's log return below the mean of the bars of its prior 63 days less 2 "
                                     "standard deviations",
                         "E10_exit": "flat once one day of bars passes with no further such bar",
                         "E12_lookback": "n_days=63 k=2.0 hold_days=1 candidate"},
    "abnormal_rise_fx": {"E9_entry": "a bar's log return above the mean of the bars of its prior 63 days plus 2 "
                                     "standard deviations",
                         "E10_exit": "flat once one day of bars passes with no further such bar",
                         "E12_lookback": "n_days=63 k=2.0 hold_days=1 candidate"},
    "abnormal_day_momentum": {"E9_entry": "the day's log return so far, this bar's close over the previous "
                                          "day's last close, above the mean of the prior 63 daily returns "
                                          "plus 2 standard deviations",
                              "E10_exit": "flat at the day's last bar, read from the bar's own stamp",
                              "E12_lookback": "n_days=63 k=2.0 candidate"},
    "abnormal_drop": {"E9_entry": "a bar's log return below its prior 63-bar mean less 1.5 standard deviations",
                      "E10_exit": "flat once 3 bars pass with no further such bar",
                      "E12_lookback": "n=63 k=1.5 hold=3 candidate"},
    "intraday_momentum": {"E9_entry": "at the bar closing 30 minutes before "
                                      "the venue's day ends, when the day's "
                                      "first 30 minutes rose from the "
                                      "previous day's close",
                          "E10_exit": "flat on the first bar outside the "
                                      "hold (the day's last bar on a 24-hour "
                                      "venue, the one before it on an "
                                      "exchange)",
                          "E12_lookback": "open_min=30 hold_min=30 confirm=0 "
                                          "candidate"},
}
E_COMMON = {"E11_holding": "while entry holds, re-evaluated each bar",
            "E13_sizing": "full notional long/flat (w_form flat)",
            "E14_benchmark": "holding the instrument, never cash"}

#: F88 / CL-298 (RULED by Hussain, ledger addendum 799): the R1
#: basis of each family's pre-registered CANDIDATE (its E12 and E15), per
#: family, TRANSCRIBED from the comment above its `run_specifications.GRIDS`
#: entry or from its Section E15a convention, and citing which. A family
#: whose candidate basis is stated in neither place carries NONE: the form
#: then reads NO_BASIS on E12 and E15 for its author to fill, never an
#: invented reason. `"E11"` is the basis of a family's OWN E11, where its rule
#: holds otherwise than "while entry holds". Read by `form_record`; gates
#: nothing.
_E15A = ("E15a {} convention (Strategy-Intake-Feasibility-Checklist.md, "
         "ratified 2026-08-25): ")
FORM_BASIS = {
    "ts_momentum": {"candidate": (
        "primary source cited", _E15A.format("ts_momentum")
        + "Moskowitz, Ooi & Pedersen (2012), JFE: a 12-month lookback")},
    "stretch_reversion": {"candidate": (
        "primary source cited", _E15A.format("stretch_reversion")
        + "Bollinger Bands, the standard 20-period SMA +/- 2 sd (no page "
          "citation held, stated there)")},
    "seasonality": {
        "candidate": (
            "primary source cited", _E15A.format("seasonality")
            + "Ariel (1987) JFE; Lakonishok & Smidt (1988) RFS: the "
              "last-day-plus-first-three window (original papers not read "
              "directly, stated there)"),
        "E11": ("chosen a priori",
                "the rule's own hold (run_specifications.r_seasonality): E15a's "
                "last trading day plus the first d, in trading days (F89)")},
    "rsi_reversion": {"candidate": (
        "primary source cited", _E15A.format("rsi_reversion")
        + "Wilder (1978), New Concepts in Technical Trading Systems: RSI(14) "
          "with the 30/70 lines")},
    "breakout": {"candidate": (
        "primary source cited", _E15A.format("breakout")
        + "Donchian channels as the Turtle rules operationalise them (Dennis "
          "& Eckhardt 1983), System 1 = 20-day entry / 10-day exit"),
        # F67 / CL-1133 (2026-12-21): recorded; the strict form exists
        # (r_breakout `tie`) and reaches a spawn only by a ruled version.
        "contradiction": (
            "E15a writes the entry 'close >= highest close' while the Turtle "
            "rules it cites enter on the price EXCEEDING the high; ties "
            "enter under the rule as run (7,658 of 54,965 cache entries, 77% "
            "a stale repeated close; research/R-CL1131-library-rule-"
            "fidelity.md 1.1): the owners disagree (R4 clause (a))")},
    "ma_cross": {"candidate": (
        "primary source cited", _E15A.format("ma_cross")
        + "Faber (2007), a 10-month SMA on monthly data; the 200-day daily "
          "analogue is chosen a priori, stated there")},
    "ma_crossover": {"candidate": (
        "primary source cited",
        "the spec's own pair (run_specifications.GRIDS comment: THE CANDIDATE "
        "IS THE SPEC'S OWN PAIR): S172's 50/200 golden cross")},
    "bollinger_squeeze": {"candidate": (
        "primary source cited",
        "run_specifications.GRIDS comment: Bollinger uses 20 periods at 2 sd; "
        "the squeeze percentile is chosen a priori at the lowest quintile, "
        "since Bollinger states no threshold for 'narrow'")},
    "macd": {"candidate": (
        "primary source cited",
        "run_specifications.GRIDS comment: Appel's original MACD is 12/26/9"),
        # F67 / CL-1132 (2026-12-21): recorded; behaviour unchanged.
        "contradiction": (
            "KU_HYPS names 'Appel's MACD'; the rule's signal line is an SMA "
            "of the last `signal` MACD values (a platform convention, "
            "MetaTrader 5), not the EMA signal of the peer-reviewed tests "
            "(Chong, Ng & Liew 2014) or, as reported, of Appel: stated in "
            "r_macd's docstring, never switched without a ruling")},
    "hull_ma": {"candidate": (
        "chosen a priori",
        "run_specifications.GRIDS comment: Hull (2005) publishes no canonical "
        "period; 20 is the common default")},
    "log_corridor": {"candidate": (
        "chosen a priori",
        "run_specifications.GRIDS comment: the power-law literature is "
        "informal and publishes no standard; 504 bars is two years, 2 sd the "
        "conventional band")},
    "vcp": {"candidate": (
        "primary source cited",
        "run_specifications.GRIDS comment: Minervini describes 2-4 "
        "contractions; 3 is his typical illustration")},
    "dead_cat": {"candidate": (
        "chosen a priori",
        "run_specifications.GRIDS comment: a sharp decline is chosen at 15% "
        "over 20 bars; 'sharp' is not quantified anywhere in the spec")},
    "martingale_dca": {
        "candidate": (
            "chosen a priori",
            "run_specifications.GRIDS comment: the take-profit is chosen a "
            "priori; the ladder is not expressible under E13 (PARKED, "
            "R-F67-1)"),
        "E11": ("chosen a priori",
                "the rule's own hold (run_specifications.r_martingale_dca): "
                "until the take-profit test passes")},
    "aux_trend": {"candidate": (
        "chosen a priori",
        "run_specifications.GRIDS comment: hash rate is slow-moving and a "
        "sub-quarterly window would read mining noise rather than security")},
    "aux_extreme": {"candidate": (
        "chosen a priori",
        "run_specifications.GRIDS comment: TRIN above its own 95th percentile "
        "is the conventional 'panic' reading, the 90th the looser variant")},
    "volume_spike": {
        "candidate": (
            "primary source cited",
            "run_specifications.GRIDS comment: the 3x multiple is the SPEC'S "
            "OWN; `hold` is convention, a volume spike being a point event "
            "with no natural exit"),
        "E11": ("chosen a priori",
                "run_specifications.GRIDS comment: a volume spike has no "
                "natural exit, so a fixed horizon is supplied (the `_Held` "
                "countdown)")},
    "vrp_timing": {
        "candidate": (
            "chosen a priori",
            "run_specifications.GRIDS comment (F04, CL-23): `look` one and two "
            "years, `hold` one month and BTZ's quarter; candidate a year and a "
            "quarter"),
        "E11": ("chosen a priori",
                "r_vrp_timing's docstring: the hold is the horizon, a fixed "
                "`hold` bars then re-read (BTZ's quarterly horizon)")},
    "low_vol_rank": {"candidate": (
        "primary source cited",
        "run_specifications.GRIDS comment (F04, CL-23): window and quintile "
        "per Baker, Bradley & Wurgler's form")},
    # CL-473 (2026-11-02): the candidate is the rule's published default;
    # the books were not read directly (research note §2, CITED AND NOT
    # QUOTED, secondary sources agreeing).
    "rsi2_trend": {"candidate": (
        "primary source cited",
        "run_specifications.GRIDS comment (CL-473): Connors & Alvarez (2008) "
        "RSI(2) below 10 above the 200-day SMA, exit above the 5-day SMA")},
    # CL-577 (2026-11-06): research/R-CL577-rule-programme.md and the pre-registration beside the bench.
    "opex_week": {"candidate": (
        "primary source cited",
        "rule_library: Stivers & Sun (2013), the week of the third Friday; exit at expiry's close")},
    "nr7_close": {"candidate": (
        "primary source cited",
        "rule_library: Crabel (1990) for the seven-bar narrow range; the close entry and exit are a practitioner's "
        "form, read as a snippet")},
    "abnormal_fall_fx": {"candidate": (
        "primary source cited",
        "rule_library: k 2.0 from Caporale & Plastun (2020, JES) on five FX pairs; the one-day hold is that paper's "
        "next-day reversal; the window of 63 days is abnormal_drop's a priori one")},
    "abnormal_rise_fx": {"candidate": (
        "chosen a priori",
        "rule_library: the mirror of abnormal_fall_fx at its own settings; k 2.0 is Caporale & Plastun's stated "
        "FX value (2020, JES), the inertia source states none that was read")},
    "abnormal_day_momentum": {"candidate": (
        "primary source cited",
        "rule_library: k 2.0, the entry and the day-end exit are Caporale & Plastun (2020, JES) Strategy 1; the "
        "window of 63 days is abnormal_drop's a priori one, the paper states none")},
    "abnormal_drop": {"candidate": (
        "chosen a priori",
        "rule_library: k 1.5 from Caporale & Plastun (2020) for ETH; the window of 63 and the hold of 3 chosen a "
        "priori, since the paper closes the same day by fitted timing")},
    # CL-517 (2026-11-03): the paper was read; its eta(r1) is the candidate.
    "intraday_momentum": {"candidate": (
        "primary source cited",
        "run_specifications.GRIDS comment (CL-517): Gao, Han, Li & Zhou "
        "(2018) eta(r1), the first half-hour and the last half-hour")},
    # F92 / CL-328 (2026-10-19): stoch_rsi's basis was in the Section E
    # library all along (data/specifications/section_e_library_2026-08-25.json,
    # ratified 2026-08-25, "WRITTEN BEFORE ANY DATA WAS EXAMINED"), S226's
    # E15 record; F88 missed that owner.
    "stoch_rsi": {"candidate": (
        "primary source cited",
        "Section E library (ratified 2026-08-25, written before any data), "
        "S226's E15: n=14 is the spec's own ('StochRSI(14)'); the 0.2/0.8 "
        "band is Chande & Kroll (1994)'s trigger lines for StochRSI, which "
        "spans 0-1 by construction, so RSI's 30/70 band does not carry over "
        "(the levels are consistently reported in secondary sources; the "
        "book was not read directly)"),
        # F67 / CL-1131 (2026-12-21, R-CL1131-1 PROVISIONAL): recorded, never
        # rewritten; the cross-up form exists (run_specifications r_stoch_rsi
        # `entry`) and reaches a spawn only by a ruled convention version.
        "contradiction": (
            "S226 ('oversold cross-up') and KU_HYPS ('oversold cross-up as "
            "short-term reversal') state a cross UP through the lower line; "
            "the rule as run enters on K below it (the legacy level form, "
            "E9 transcribed from the code) and S226's E9 is labelled SPEC: "
            "the owners disagree (R4 clause (a)); until Hussain rules "
            "R-CL1131-1 every row is judged on the level form")},
    # divergence and lead_lag: NO reason for the numbers exists in any owner.
    # CL-328 (RULED by Hussain 2026-10-19, "yes", option C): the reason is
    # written now, LABELLED as written after use; the numbers are unchanged
    # because the Section E library fixed them before any data
    # (tests/test_f92_candidate_basis.py pins them to it). The library's
    # "SPEC" label on both is false and is recorded as an owner
    # contradiction on every row, never rewritten (the library is ratified).
    "divergence": {
        "candidate": (
            "chosen a priori",
            "one trading month for the low and for the volatility window: "
            "the horizon of stretch_reversion's Bollinger 20 (E15a), so the "
            "two reversion families read the same span; " + 'recorded retrospectively 2026-10-19 (CL-328 RULED by Hussain "yes"); the numbers were fixed in the Section E library 2026-08-25, before any data'),
        "contradiction": (
            "the Section E library (S266's E15) marks this candidate "
            "precedence SPEC, but S266's text names no values ('lookback for "
            "lows; volume-decline threshold'): the label is false (R4 clause "
            "(a)); recorded, never rewritten")},
    "lead_lag": {
        "candidate": (
            "chosen a priori",
            "two trading weeks for the leader's move, and 5% as a move larger "
            "than one daily standard deviation of BTC, so a single day's noise "
            "cannot trigger it; " + 'recorded retrospectively 2026-10-19 (CL-328 RULED by Hussain "yes"); the numbers were fixed in the Section E library 2026-08-25, before any data'),
        "contradiction": (
            "the Section E library (S147's E15) marks this candidate "
            "precedence SPEC, but S147's text names no values ('lead-lag "
            "windows; trigger asset'): the label is false (R4 clause (a)); "
            "recorded, never rewritten")},
}


#: F67 / CL-1131, CL-1133 (R-CL1131-1, RULED by Hussain 2026-12-23, ledger addendum 1926): the
#: statement a RULED rule form carries on the form record, keyed by the exact (family, key, value)
#: a ruled convention version in `config/family_conventions.yaml` puts on the candidate. `E_FIELDS`
#: and `FORM_BASIS` describe the book (version 1) and stay as written, because rows judged on it
#: still exist; a row run on the ruled form records THIS E9 and no owner contradiction, since the
#: ruling settled the disagreement for it. Without this the record named the legacy rule as the one
#: the row was judged on. Each value quotes the owner whose words the form implements.
RULED_FORMS = {
    ("stoch_rsi", "entry", "cross_up"): {
        "E9_entry": ("StochRSI(14) K crosses up through 0.2: K[i-1] < 0.2 <= K[i] "
                     "(S226 'oversold cross-up'; R-CL1131-1, addendum 1926)")},
    ("breakout", "tie", "strict"): {
        "E9_entry": ("close > 20-bar high, a tie does not enter (the Turtle rules "
                     "E15a cites enter on the price EXCEEDING the high; "
                     "R-CL1131-1, addendum 1926)")},
}


def ruled_form(family: str, candidate) -> Optional[dict]:
    """The `RULED_FORMS` entry the candidate carries, or None: only the exact value a ruling
    named is ruled, so the legacy value, an absent key or another family's key reads the book."""
    if not isinstance(candidate, dict):
        return None
    for (fam, key, value), entry in RULED_FORMS.items():
        if fam == family and candidate.get(key) == value:
            return entry
    return None


def e_fields_for(family: str, candidate) -> dict:
    """The family's §E fields AS RUN at `candidate`: `E_FIELDS` (the book), with a ruled form's
    statement over it (F67, R-CL1131-1). The one reading every spawn, screen and form record
    writes, so a row on a ruled form never records the book's rule as its own."""
    return {**E_FIELDS.get(family, {}), **(ruled_form(family, candidate) or {})}


def spawn_candidate(family: str, sym: str, interval: str, run_on: str) -> dict:
    """The candidate a spawn or re-judge of `family` on the cell (sym, interval) runs on
    `run_on`: the convention version IN FORCE that day with the cell's scope
    (`family_scope.cell_convention`). F17 / CL-1625: the one reading for every creation
    path outside the hub, which before took the book's candidate (`GRIDS`, entry 1) and so ran
    the rule a ruled version had replaced. Pair it with `e_fields_for` for the §E fields."""
    from adaptive_apex.research import family_scope as fs
    return fs.cell_convention(rs, family, sym, interval, _conventions(run_on),
                              on=run_on).candidate


def form_record(family: str, run_on=None) -> dict:
    """F88 / CL-298: this family's §E form as the loop runs it, and its
    shadow assessment (`research/creation_form.py`). Recorded on every judged
    row and, by digest, on the spawn trial's basis; read by no decision.
    Never raises: an unbuildable form is a record that says so.

    `run_on` (F17 / CL-1624): the form of the version in force that day."""
    from adaptive_apex.research import creation_form as _cf
    from adaptive_apex.research import known_knowns as _kk
    effect = next((e for e, f in EFFECTS if f == family), family)

    def _cit(name):
        try:
            return _kk.by_name(name).citation
        except Exception:                               # noqa: BLE001
            return None
    fb = FORM_BASIS.get(family, {})
    try:
        _conv = _fc_record.convention(family, rs.GRIDS, _conventions(run_on), on=run_on)
        grid, cand = list(_conv.grid), _conv.candidate
    except _fc_record.FamilyConventionMisuse:
        grid, cand = [], {}
    # F67 (R-CL1131-1, addendum 1926): a candidate on a ruled form states that form, not the book's.
    ruled = ruled_form(family, cand)
    return _cf.record(family=family, effect=effect, e_common=E_COMMON,
                      e_fields=e_fields_for(family, cand),
                      candidate_basis=fb.get("candidate"),
                      e11_basis=fb.get("E11"),
                      grid=grid if isinstance(grid, list) else [],
                      candidate=cand if isinstance(cand, dict) else {},
                      ku_hyps=KU_HYPS, kk_citation=_cit,
                      owner_contradictions=(
                          [fb["contradiction"]]
                          if fb.get("contradiction") and not ruled else []))


#: F09 / CL-69: the run's record — one `run_id` per process and one `seq`
#: across every row it writes. Created on first use so a test or a script
#: that imports this module gets stamps without a journal; the journal is
#: written only once `main()` ARMS the run (`loop_record.RunRecord.arm`).
#: The path is read from `STATE` at write time, so a caller that redirects
#: `STATE` redirects the journal with it.
_RECORD = None


def _record():
    global _RECORD
    if _RECORD is None:
        _RECORD = _lr.RunRecord(lambda: STATE / _lr.EVENTS_BASENAME)
    return _RECORD


def log(msg):
    """F09 / CL-69: every line carries WHEN (`t`, UTC) and WHICH process
    (`run_id`) — the prose log was untimed, so an incident in it could be
    placed only by adjacency. Leading blank lines stay leading."""
    text = str(msg)
    body = text.lstrip(chr(10))
    print(f"{text[:len(text) - len(body)]}{_lr.iso(_lr.clock())} "
          f"{_record().run_id} {body}", flush=True)


def sharpe(xs):
    m = sum(xs) / len(xs)
    v = sum((x - m) ** 2 for x in xs) / (len(xs) - 1)
    return m / math.sqrt(v) if v > 0 else 0.0


def moments(xs):
    n = len(xs)
    m = sum(xs) / n
    v = sum((x - m) ** 2 for x in xs) / n
    if v == 0:
        return 0.0, 3.0
    sd = math.sqrt(v)
    return (sum((x - m) ** 3 for x in xs) / n / sd ** 3,
            sum((x - m) ** 4 for x in xs) / n / sd ** 4)


def median(xs):
    s = sorted(xs)
    return None if not s else (s[len(s) // 2] if len(s) % 2 else
                               (s[len(s) // 2 - 1] + s[len(s) // 2]) / 2)


def needs_reask(prior_ask_dates, series_dates, floor):
    """The information-increment floor (hunt_config.reask_min_new_bars,
    2026-09-07): a cell whose data advanced is a new question ONLY when
    it advanced by at least `floor` bars of its own interval since the
    last asked date. One new bar re-answering a >=504-bar verdict is
    numerical noise wearing a new date. Pure: dates in, bool out."""
    if not prior_ask_dates:
        return True
    last = sorted(prior_ask_dates)[-1]
    if series_dates and series_dates[-1] <= last:
        return False                      # data has not advanced at all
    new_bars = sum(1 for d in series_dates if d > last)
    return new_bars >= floor


def progress_done():
    from adaptive_apex.governance import jsonl_rows as _jr  # CL-544: a crash's NUL tail is not a row
    done = set()
    for row in _jr.rows(PROGRESS):
        done.add(row["cell"])
    return done


_REF_CACHE = {}


def _reference_prices():
    """The venue reference snapshot (edge-fetched by
    scripts/fetch_kraken_reference.py) — loaded once per process,
    instrument -> price; empty dict when absent (identity gate then
    skips, a named gap, not a verdict)."""
    if "prices" not in _REF_CACHE:
        _REF_CACHE["prices"] = {}
        p = REPO / "data" / "cache" / "kraken_reference_prices.json"
        if p.exists():
            try:
                import json as _json
                from adaptive_apex.runtime.durable_replace import read_shared_text  # CL-351: shares delete
                raw = _json.loads(read_shared_text(p, encoding="utf-8"))
                # Keys stay full instruments ("AUSD-USD") — the gate
                # looks up sym with its vendor suffix stripped.
                _REF_CACHE["prices"] = dict(raw.get("prices") or {})
                _REF_CACHE["fetched_on"] = raw.get("fetched_on")  # CL-552: a refusal says its age
            except (OSError, ValueError):
                pass
    return _REF_CACHE["prices"]


def _refusal_row(exc, symbol, interval):
    """HC-DQ-0's structured discriminator, or None if it cannot be built.

    **The vendor comes from `market_data.vendor_for`, never from a rule
    restated here.** By the time this runs the exception has travelled out
    of the branch that chose the vendor, and a second copy of the routing
    rule in this loop would be R-002's shape — it would drift the first time
    a vendor moved, and the drift would be invisible because both copies
    would still "work".

    A record failure never stops a cell: recording is evidence, and losing a
    cell to a bookkeeping error would cost more than the row is worth.
    """
    try:
        from adaptive_apex.data_vendors.market_data import vendor_for
        from adaptive_apex.data_vendors.refusal import refusal_from_exception
        return refusal_from_exception(
            exc, vendor=vendor_for(symbol, interval), symbol=symbol,
            interval=interval).as_row()
    except Exception:
        return None


def mark(cell, outcome, *, tier=None, family=None, judged=None,
         refusal=None, kind=None, trial_id=None):
    """One progress row. `tier`/`family` (item 14 S2, C5): the audit found
    0 of 107,579 rows carried a tier, so the hit-rate per tier — R-CL-14's
    input — could not be computed from this loop's own record. Rows
    written before this field are counted as untiered, never guessed.

    `judged` (item 5, line 8): the judged row at the one site that has
    one, so the cell's G1 state and KC4 band resolve against it. Every
    terminal cell outcome passes through here, so this is where an OPEN
    registration resolves; a mark with no open registration (an
    instrument-level gate mark, a seeded credit) resolves nothing."""
    STATE.mkdir(parents=True, exist_ok=True)
    # F119 / CL-1302 (R-CL1302-1 RULED, addendum 1863): creation's rows carry
    # the release id as the tester's and the fabric's do (CL-244, addendum
    # 717 ruling 1), so loop_error.attribute joins on a field for all three
    # loops; None in the working tree. Written FIRST so a later key never
    # hides it (stamp_row only fills an absent key).
    from adaptive_apex.governance.live_root import stamp_row
    row = stamp_row({"cell": cell, "outcome": outcome})
    # F10 / CL-802, pin 8 of G23 CP-RELOOK: EVERY row a relook cell writes
    # carries a distinct KIND, decided here from the key so no mark site
    # can forget it, and a reader counting rows can tell a relook apart.
    if kind is None:
        from adaptive_apex.research import cost_relook as _crk
        if _crk.is_relook_cell(cell):
            kind = _crk.PROGRESS_KIND
    if kind is not None:
        row["kind"] = kind
    if tier is not None:
        row["tier"] = tier
    if family is not None:
        row["family"] = family
    if refusal is not None:
        # HC-DQ-0: the discriminator as FIELDS, beside the sentence and
        # never instead of it. Measured 2026-09-25: 23,159 of 28,494
        # refusal rows carried no extractable status and NONE carried the
        # vendor, so no gate was computable over either. The sentence stays
        # for a reader; these are what a gate reads.
        row["refusal"] = refusal
    # F09 / CL-69: WHEN (`t`, minted by this run), WHICH (`run_id`, `seq`;
    # on a judged cell the `strategy_id` and `batch_id` that join it to the
    # judged row and the trial pool) and the DATA's own time (`data_as_of`,
    # the newest bar the cell read) — two different times, never one.
    _rec = _record()
    row.update(_rec.stamp())
    if "data_as_of" in _rec.context:
        row["data_as_of"] = _rec.context["data_as_of"]
    if judged:
        row["strategy_id"] = judged.get("strategy_id")
        row["batch_id"] = judged.get("batch_id")
    # F333 / CL-1414: the SCREEN's registered KC4 trial, the trial that asked
    # this attempt's presence question, written at the act (it was in scope
    # at every attempt mark and written nowhere on the row).
    if trial_id is not None:
        row["trial_id"] = trial_id
    # F283 / CL-1652 (addendum 2039): which arm looked, learned or the
    # no-learning control, so the weekly comparison reads it off the row.
    if cell in _CONTROL_ARM:
        row["control"] = dict(_CONTROL_ARM[cell])
    from adaptive_apex.governance.locked_append import open_append
    with open_append(PROGRESS, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    # F03 / CL-1349: the variant cap counts a variant HERE, when its trial
    # outcome is on disk, never when the cell merely passed the gate.
    from adaptive_apex.research import creation_gate as _cg_count
    _cg_count.note_outcome(cell, outcome)
    if _PRED_SEAM is not None and _PRED_SEAM.is_open(cell):
        try:
            _PRED_SEAM.resolve(cell=cell, outcome=outcome, judged_row=judged,
                               run_on=_PRED_SEAM.run_on)
        except Exception as exc:      # a record failure never stops a cell
            log(f"  prediction resolve failed for {cell}: "
                f"{type(exc).__name__}: {exc}")


LIVE_LAG = STATE / "bg_regime_lag_live.json"

#: CL-719 (F01, ruled option (A) by Hussain, ledger 37c72257): the reason the
#: judge records on its vacuous regime_lag door. It names the one place the
#: creation loop DOES read a filtered label, so the scope is stated honestly.
#: Measured in research/R-CL719-regime-lag-door.md (dated correction of
#: 2026-11-16).
REGIME_LAG_SCOPE_REASON = (
    "vacuous: this strategy consumes no regime label, so a late label cannot "
    "reach its position (CL-719, ruled option (A)). The creation loop's pilot "
    "(pilot_test) does count FILTERED labels and kills a window spanning fewer "
    "than two; a late label can move that count (10 of 96 two-state synthetic "
    "windows read one label), a selection check outside this door. The "
    "stale-share shadow below is recorded on the cell's own dev window"
)

#: F02 / CL-03 (addendum 623): one stale-share shadow reading per
#: (instrument, interval, last dev bar). Keyed on the dev window's END so a
#: `--continuous` sweep that has rolled forward measures again, and a second
#: family on the same window reads the same figure instead of re-measuring.
_STALE_SHADOW = {}


def stale_share_shadow_for(inst_key, interval, dev_series):
    """The ruled stale-share door, in SHADOW, on THIS cell's own series.

    **The candidate's own instrument, not the class dial, and that was
    measured, not assumed** (`scripts/mc_f02_gates.py`): within one class the
    stale share runs 0.010 to 0.185 across real instruments, so a per-class
    figure would pass or fail a whole class on its first instrument's
    reading. It is the SAME registered estimator config R-CL-19 counts per
    class (`filtered_labels` / `smoothed_labels` at their defaults) — a new
    measurement, not a new config, so no trial is registered for it.

    **The DEV window only.** Smoothed labels are hindsight by construction —
    that is what makes them the truth the lag is measured against — and a
    reading of them over the holdout would put held-out prices into a
    gate-1 record. Never raises: a shadow reading may not take the judge
    down (the F01 rule), and a failure is RECORDED as one.
    """
    key = (inst_key, interval, dev_series[-1][0] if dev_series else None)
    if key in _STALE_SHADOW:
        return _STALE_SHADOW[key]
    basis = (f"{inst_key} {interval}, dev window, {len(dev_series)} bars, "
             "filtered vs smoothed labels at the registered defaults")
    m, exc = _dev_lag(inst_key, interval, dev_series)
    if exc is None:
        out = stale_share_shadow(m, basis=basis)
    else:
        out = stale_share_shadow(None, basis=basis)
        out["reason"] = f"RAISED {type(exc).__name__}: {str(exc)[:200]}"
    _STALE_SHADOW[key] = out
    return out


#: (inst_key, interval, last dev date) -> (LagMeasurement or None, exception
#: or None). F11 / CL-782: the ONE lag measurement on a cell's development
#: window, read by the stale-share shadow and by the nested regime-weight
#: station alike, so the station never measures lag a second way.
_DEV_LAG = {}


def _dev_lag(inst_key, interval, dev_series):
    """The development window's regime lag (filtered labels against
    smoothed ones, at the registered defaults), measured once per cell and
    cached. Never raises: a failure comes back as (None, exc)."""
    key = (inst_key, interval, dev_series[-1][0] if dev_series else None)
    if key not in _DEV_LAG:
        try:
            window = [{"ts": d, "close": p} for d, p in dev_series]
            _DEV_LAG[key] = (measure_lag(filtered_labels(window),
                                         smoothed_labels(window)), None)
        except Exception as exc:                    # noqa: BLE001
            _DEV_LAG[key] = (None, exc)
    return _DEV_LAG[key]


from adaptive_apex.research import regime_weight_test as _rwt  # noqa: E402  F11 / CL-782


def _regime_weight_station(strategy, *, dev_dated, series, dev_end_i,
                           inst_key, interval, pool_rets, median_hold,
                           run_on, cost, cost_basis, pool_ids,
                           regime_labels=None):
    """F11 / CL-782 (register row L21, CL-52's call site): the nested
    regime-weight station on the JUDGED object's own development stream.

    It runs after KC4 on the same stream and the same pool as KC4. The
    benchmark differs: KC4 tests against cash, and this station tests
    against buy-and-hold of the same instrument (the spec's E14), as log
    returns on the development dates only. The lag is `_dev_lag`'s one
    measurement and the hold is the judge's own gate-1 hold. It GATES
    NOTHING: the row carries the record and no verdict reads it.

    `strategy` None is every direct caller of the judge (the gates and the
    re-judge script): the record is NOT_CONSULTED and nothing is written to
    any pool. The seam never raises. An exception becomes a RAISED record,
    so a cell is never ended here.

    F06 / CL-1469: `regime_labels` is the judge's own FILTERED `labels`; the
    station joins the nested trial's composition from the dates its
    statistic reads, and refuses with a record (registering nothing) when
    none are handed in.
    """
    if strategy is None:
        return {"status": "NOT_CONSULTED", "gates": False,
                "reason": "no strategy passed (a direct judge caller or a "
                          "test); no nested trial is registered"}
    try:
        ix = {d: i for i, (d, _) in enumerate(series[:dev_end_i])}
        bench = {}
        for d, _ in dev_dated:
            i = ix.get(d)
            if i is not None and i > 0 and series[i - 1][1] > 0 \
                    and series[i][1] > 0:
                bench[d] = math.log(series[i][1] / series[i - 1][1])
        m, exc = _dev_lag(inst_key, interval, series[:dev_end_i])
        if m is None:
            return {"status": "REFUSED", "gates": False,
                    "reason": "no lag measurement on the development window"
                              + (f" ({type(exc).__name__}: {str(exc)[:200]})"
                                 if exc is not None else "")}
        basis = (f"candidate net of the judge's cost ({cost_basis or 'declared per-class interim'}"
                 f", rate {cost}); buy-and-hold benchmark gross (one entry, no exits)")
        rec = _rwt.run_station(
            POOL, strategy=strategy, dated_returns=dict(dev_dated),
            benchmark_returns=bench, lag=m, median_hold_bars=median_hold,
            pool_returns=pool_rets, run_on=run_on, seed=rs.KC4_SEED,
            cost_basis=basis, registered_ids=pool_ids,
            regime_labels=regime_labels)        # F06 / CL-1469
        return rec.as_record()
    except Exception as exc:                        # noqa: BLE001
        log(f"  regime-weight station RAISED {type(exc).__name__}: {exc}")
        return {"status": "RAISED", "gates": False,
                "reason": f"{type(exc).__name__}: {str(exc)[:300]}"}


def class_dial(cls, series, run_on, pool_ids):
    """The dial, then the C9 comparison: the live regime lag (the tester's
    period rows, `dials_vs_f28.regime_lag`) against it — recorded beside
    the dials, a declared absence until the live twin writes one.

    **RETIRED 2026-11-16 (CL-719, ruled option (A); CL-715 resolved by
    retirement).** `judge_survivor` no longer calls this: the door it fed is
    scoped to regime consumers and none is judged. Kept defined, unchanged,
    because the counterfactual harness's seed is pinned to its measurement
    (`loop_sandbox.loop_dial_statistic`) and the dial store it wrote is the
    record of what the door once read. Nothing in the loop calls it."""
    dial = _class_dial_measure(cls, series, run_on, pool_ids)
    try:
        live = json.loads(LIVE_LAG.read_text(encoding="utf-8")) \
            if LIVE_LAG.exists() else {}
        live[cls] = cf.live_lag_vs_dial(cls=cls, dial=dial,
                                        period_rows=_period_rows())
        from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
        _dr.write_text(LIVE_LAG, json.dumps(live, indent=1), encoding="utf-8")
    except Exception:
        pass                       # the comparison never blocks the dial
    return dial


def _class_dial_measure(cls, series, run_on, pool_ids):
    """The class's regime-lag dial: measured once, counted (R-CL-19)."""
    dials = json.loads(DIALS.read_text(encoding="utf-8")) \
        if DIALS.exists() else {}
    if cls in dials:
        return dials[cls]
    if cls == "session":
        base = json.loads((REPO / "data" / "forward" /
                           "regime_lag_dial.json").read_text(
            encoding="utf-8"))["regime_lag_dial_bars"]
        dials[cls] = base
    else:
        tid = f"ESTIMATOR-CONFIG-{cls.upper()}-DAILY-{run_on}"
        if tid not in pool_ids:
            register(POOL, Trial(
                trial_id=tid, date=run_on,
                trial_type=TrialType.ESTIMATOR_CONFIG,
                basis=("R-CL-19: one estimator config per instrument "
                       f"class, counted. Class {cls}, registered "
                       "defaults, daily bars; measured on the class's "
                       "first instrument in the background sweep, before "
                       "any label was computed for it.")))
            pool_ids.add(tid)
        window = [{"ts": d, "close": p} for d, p in series]
        m = measure_lag(filtered_labels(window), smoothed_labels(window))
        dials[cls] = m.median_lag
        row = next(t for t in read(POOL) if t.trial_id == tid)
        if not row.is_resolved:
            resolve(POOL, tid, date=run_on,
                    result_summary=(f"{cls} dial = {m.median_lag} bars "
                                    f"median ({m.unresolved} unresolved "
                                    f"of {m.transitions})"))
    from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
    _dr.write_text(DIALS, json.dumps(dials, indent=1), encoding="utf-8")
    return dials[cls]


#: (instrument, family, interval) -> judgements already on the stores, and
#: the (passes, failures) byte sizes the count was read at.
#:
#: **WHY A SIZE AND NOT A CLOCK.** `--continuous` keeps this process alive for
#: days, so a count cached once would silently under-report by the end of a
#: run. The stores are append-only, so their byte size changes exactly when a
#: row lands and never otherwise: it is a cache key, not a time input, and no
#: decision reads it — the count it guards is SHADOW (F01).
_PRIOR_READS: "dict" = {}
_PRIOR_READS_AT: "tuple" = ()


def _prior_cell_reads():
    """How many times each cell has already been judged, from the stores.

    Counted over `bg_passes.jsonl` and `bg_failures.jsonl` together, because a
    cell whose earlier judgements all FAILED has still had its holdout read:
    measured 2026-10-08, 897 of 3,199 distinct cells carry more than one
    judgement (up to 19), each on its own `run_on`, each registering its own
    `HELD_OUT_BATCH` trial, and `effective_trials` reads the within-sweep grid
    on every one of them.
    """
    global _PRIOR_READS, _PRIOR_READS_AT
    try:
        sizes = tuple(f.stat().st_size if f.exists() else -1
                      for f in (PASSES, FAILURES, PENDING))
    except OSError:
        return _PRIOR_READS
    if sizes == _PRIOR_READS_AT and _PRIOR_READS_AT:
        return _PRIOR_READS
    counts = {}
    # F176 / CL-697: unresolved PENDING passes are judgements too (643 (1)
    # reads them as a pass until their week's batch control resolves them);
    # a resolved one is counted once, in the store it was resolved to.
    _resolved = set()
    for f in (PASSES, FAILURES, PENDING):
        if not f.exists():
            continue
        try:
            with f.open(encoding="utf-8") as fh:
                for line in _jsonl_rows.lines(fh):
                    if not line.strip():
                        continue
                    try:
                        r = json.loads(line)
                    except ValueError:
                        continue
                    if f is PENDING and r.get("batch_id") in _resolved:
                        continue
                    if (r.get("batch_control") or {}).get("decision"):
                        _resolved.add(r.get("batch_id"))
                    key = (r.get("instrument"), r.get("family"),
                           r.get("interval"))
                    counts[key] = counts.get(key, 0) + 1
        except OSError:
            return _PRIOR_READS
    _PRIOR_READS, _PRIOR_READS_AT = counts, sizes
    return counts


#: (instrument, family, interval) -> the MINIMAL prior rows CL-140's gate
#: needs, and the byte sizes they were read at. Same cache key as
#: `_PRIOR_READS` and for the same reason.
_PRIOR_ROWS: "dict" = {}
_PRIOR_ROWS_AT: "tuple" = ()

#: The only fields `holdout_discipline.read_prior` reads. Kept to a literal
#: because `--continuous` holds this process for days and the two stores are
#: 5,461 rows of deep JSON at 2026-10-08: caching the whole rows would carry
#: tens of megabytes to answer a question about five fields, and the cache is
#: rebuilt on every append.
_DISCIPLINE_FIELDS = ("run_on", "final_pass")


def _prior_cell_rows():
    """Every earlier judgement of each cell, reduced to the gate's fields.

    **CL-140, addenda 642 and 643.** Both stores, because a cell's verdict of
    record may be a pass (`bg_passes.jsonl`) or a fail (`bg_failures.jsonl`)
    and which one it is IS the decision — 643 (1) refuses a re-read of a
    pass outright while 643 (2) permits a retry of a fail. The two files are
    separately append-only, so their concatenation is not chronological;
    `holdout_discipline.read_prior` sorts by `run_on` and this function
    deliberately does not duplicate that.

    A row that cannot be parsed is SKIPPED rather than defaulted, which the
    gate then reads as `UNDECIDABLE` through the missing field rather than as
    a licence to re-read.
    """
    global _PRIOR_ROWS, _PRIOR_ROWS_AT
    try:
        sizes = tuple(f.stat().st_size if f.exists() else -1
                      for f in (PASSES, FAILURES, PENDING))
    except OSError:
        return _PRIOR_ROWS
    if sizes == _PRIOR_ROWS_AT and _PRIOR_ROWS_AT:
        return _PRIOR_ROWS
    rows: "dict" = {}
    # F176 / CL-697: unresolved PENDING passes are judgements too (643 (1)
    # reads them as a pass until their week's batch control resolves them);
    # a resolved one is counted once, in the store it was resolved to.
    _resolved = set()
    for f in (PASSES, FAILURES, PENDING):
        if not f.exists():
            continue
        try:
            with f.open(encoding="utf-8") as fh:
                for line in _jsonl_rows.lines(fh):
                    if not line.strip():
                        continue
                    try:
                        r = json.loads(line)
                    except ValueError:
                        continue
                    if f is PENDING and r.get("batch_id") in _resolved:
                        continue
                    if (r.get("batch_control") or {}).get("decision"):
                        _resolved.add(r.get("batch_id"))
                    key = (r.get("instrument"), r.get("family"),
                           r.get("interval"))
                    slim = {k: r.get(k) for k in _DISCIPLINE_FIELDS
                            if k in r}
                    door = ((r.get("g1_door_values") or {})
                            .get("sample_sufficiency"))
                    if door:
                        slim["g1_door_values"] = {
                            "sample_sufficiency": {
                                "value": door.get("value"),
                                "threshold": door.get("threshold"),
                                "reason": door.get("reason")}}
                    sel = r.get("selection_overfit") or {}
                    if sel.get("max_hold_bars_raw") is not None:
                        slim["selection_overfit"] = {
                            "max_hold_bars_raw": sel["max_hold_bars_raw"]}
                    disc = r.get("holdout_discipline") or {}
                    if disc.get("decision") is not None:
                        slim["holdout_discipline"] = {
                            "decision": disc["decision"]}
                    # F29 (CL-120): the consumed digest, so a later read can
                    # count the prior reads that stood on another vintage.
                    # Absent on rows written before F29; they count as
                    # unrecorded, never as the same vintage.
                    # R-CL774-1 (d) Rd-1, RATIFIED (ledger addendum 1542 item 10): the holdout moments the
                    # retry block is sized with (`holdout_discipline.mintrl_at_target`); `decide`
                    # reads them as its bar, so dropping them here reads UNDECIDABLE.
                    _mh = ((r.get("performance") or {}).get("holdout") or {})
                    if _mh.get("bars_per_year"):
                        slim["performance"] = {"holdout": {
                            k: _mh.get(k) for k in
                            ("bars_per_year", "skewness", "kurtosis")}}
                    _dg = ((r.get("data") or {}).get("consumed") or {}).get("digest")
                    if _dg:
                        slim["data"] = {"consumed": {"digest": _dg}}
                    rows.setdefault(key, []).append(slim)
        except OSError:
            return _PRIOR_ROWS
    _PRIOR_ROWS, _PRIOR_ROWS_AT = rows, sizes
    return rows


def holdout_note_for(sel_record) -> str:
    """The judged row's holdout note, reporting the cell's REAL read count.

    **RULED, CL-140 (a), ledger addendum 642 (Hussain, 2026-10-08, "adopt"):**
    *"every judged row's holdout note reports the cell's real read count."*

    ~~`"background sweep; holdout read once, here"`~~ — struck. That string
    was written on EVERY read, and 642's own measurement says it was false for
    **899 of 3,199 cells**, up to **19** reads on one cell, with **14 of the
    23 final-pass rows** coming from re-read cells. The count it needs was
    already computed one block above by F01's shadow reading; this only stops
    the row asserting the opposite of it.

    **UNKNOWN IS NOT ONE.** Where the caller supplied no prior count the note
    says the count is unknown rather than falling back to "once" — the same
    rule the shadow block's own refusal follows, and the reason the old string
    went unnoticed for so long.

    What this does NOT do: change any verdict. 642 also rules that a later
    read can never turn a fail into a pass, and 643 that a PASSED cell is not
    re-judged at all while a FAILED cell retries only behind a MinTRL-sized
    block and an embargo, each retry a counted trial. **None of that is built
    here** — those change what the judge DOES and are their own act.
    """
    block = (sel_record or {}).get("holdout") or {}
    if block.get("state") == "MEASURED":
        n = block.get("reads_of_this_holdout")
        prior = block.get("prior_judgements_of_this_cell")
        if n == 1:
            return ("background sweep; this cell's FIRST holdout read — the "
                    "verdict of record (CL-140 (a), addendum 642)")
        return (f"background sweep; read {n} of this cell's holdout "
                f"({prior} earlier read(s)). The FIRST read is the verdict of "
                "record and a later read cannot turn a fail into a pass; "
                "re-reads are NOT added to effective_trials "
                "(CL-140 (a), addendum 642)")
    return ("background sweep; the number of reads of this cell's holdout is "
            "UNKNOWN — no prior count was supplied, and unknown is not one "
            "(CL-140 (a), addendum 642)")


#: F12 (CL-51, CL-326; RULED by Hussain, ledger addendum 814, "yes,
#: recommendation taken"): the object the creation judge's doors judge — the
#: spec's averaged rule over the family's whole pre-registered grid, R-F12-4
#: option (A). A pass carrying it WAITS ON AVERAGED TRADING at the forward
#: intake (`testing/forward_holds.py`) until the forward stage can trade an
#: averaged position (R-F12-B4 (a), self-resolved, provisional). "candidate"
#: restores the cited grid point.
JUDGED_OBJECT = "station"


def _registration_record(batch_id, run_on, family, inst_key, interval,
                         window_dates, bars_per_year, pool_trials_before,
                         registered_day=None, reservation=None):
    """F24 / CL-99: write the batch's §18 registration row beside the pool.

    `window_dates` is the batch's labelled window, the same dates the judge
    cuts. The held-out count is read from the cut of those dates alone, so no
    return is looked at. A window the boundary cannot cut writes nothing here
    and the caller raises where it always did. Returns the row, or None.

    `run_on` is the date on the batch's pool row, which in continuous mode is
    the cell's DATA date. `registered_day` is the run's own day, threaded from
    the loop's edge (CL-916). A caller that has none (a re-judge, a planted
    world) leaves it None, and the row says the day was not given.

    F243 / CL-910, R-CL99-2 RULED (ledger 7ac0670a), 2c as the ruled note
    words it ("The row carries `stamp()`: `t`, `run_id`, `seq`"): the armed
    run record's own stamp (`research/loop_record.py`, the estate's one clock
    owner; no second clock read here). It writes no journal row, so the seam
    stays no judgement of its own; the seq it takes is one the journal never
    shows, and a reader orders by seq, never by contiguity. Unarmed, the stamp
    is None and the row says so. The SESOI inputs (R-CL99-1) are not supplied
    here: a creation batch belongs to no book, so the framework gives it no
    deployed size, and the row names that input as missing.

    `reservation` (F62 / CL-1269, addendum 1743): the cell's holdout
    reservation, so the held-out count is read at the boundary the judge
    cuts (`holdout.visit_boundary`); None is the rolling cut, as before.
    """
    try:
        from adaptive_apex.research import family_mechanism as _fm
        from adaptive_apex.research.holdout import visit_boundary as _vb
        from adaptive_apex.research import registration_record as _rr
        _rec = _record()
        _stamp = (_rec.stamp() if _rec is not None and _rec.armed else None)
        cut = _vb([(d, 0.0) for d in window_dates], reservation).index
        try:
            mech, mech_version = _fm.mechanism_of(family)
            mech_note = ""
        except _fm.MechanismMisuse as exc:
            mech, mech_version, mech_note = None, _fm.MECHANISM_VERSION, str(exc)
        row = _rr.build(
            trial_id=batch_id, registered_on=registered_day,
            pool_date=run_on, family=family,
            instrument_bar_size=f"{inst_key} {interval}",
            planned_holdout_bars=len(window_dates) - cut,
            bars_per_year=int(bars_per_year),
            pool_trials_before=int(pool_trials_before),
            mechanism=mech, mechanism_version=mech_version,
            mechanism_note=mech_note, stamp=_stamp)
        _rr.append(_rr.beside_pool(POOL), row)
        return row
    except Exception as exc:                            # noqa: BLE001
        log(f"  registration record NOT written for {batch_id}: "
            f"{type(exc).__name__}: {exc}")
        return None


def _arrival_block(inst_key, interval, fill_block):
    """R-F14L-3's record for one judged row; a failure is the block, never a raise."""
    try:
        from adaptive_apex.research import arrival_record as _ar
        return _ar.block(inst_key, interval, fill_block, root=str(REPO))
    except Exception as exc:                            # noqa: BLE001
        return {"state": "RAISED", "gates": False,
                "reason": f"{type(exc).__name__}: {str(exc)[:200]}"}


def cost_door_reading(dev, gdev, *, trips, cost, bars_per_year):
    """The cost door's three annualised terms, at ONE ``bars_per_year``.

    F10 / CL-1061 (session A13, 2026-12-04): `judge_survivor` annualised the
    net development volatility with ``math.sqrt(252)`` at every bar size while
    the cost it divides and the gross Sharpe whose third is the ceiling used
    ``bars_per_year``, so a sub-day cell's cost in SR a year read
    sqrt(bars_per_year / 252) times its value (5.9x at 1h, 11.8x at 15m).
    Every term here takes the one basis it is handed, so the door's ratio is
    cost_sr / ceiling = 3 * trips * cost * sd(gdev) / (sd(dev) * mean(gdev)):
    the basis cancels, and no annualisation figure (a literal, or a
    ``BARS_PER_YEAR`` entry: crypto 1d's 252 convention, the 24/7 count the
    table carries for every class at sub-day) can move the verdict. The
    recorded figures stay in SR a year at the basis handed. sqrt(q) scaling
    is the iid one (Lo 2002); it scales both vol terms alike.

    `dev` is the per-bar NET development returns, `gdev` the per-bar GROSS
    ones, `trips` completed round trips per bar, `cost` one round trip.
    Unchanged from the judge's own lines: ``cost_sr`` is None at zero
    volatility (robustness_gate reads CANNOT_EVALUATE), the ceiling is 0.0
    at a non-positive gross Sharpe."""
    m_dev = sum(dev) / len(dev)
    v_dev = sum((x - m_dev) ** 2 for x in dev) / (len(dev) - 1)
    vol_ann = math.sqrt(v_dev) * math.sqrt(bars_per_year)
    sr_g = sharpe(gdev) * math.sqrt(bars_per_year)
    cost_sr = (trips * bars_per_year * cost) / vol_ann if vol_ann > 0 else None
    ceiling = sr_g / 3.0 if sr_g > 0 else 0.0
    return {"vol_ann": vol_ann, "sr_g": sr_g, "cost_sr": cost_sr,
            "ceiling": ceiling}


@_lr.journaled_judge(lambda: _record())
def judge_survivor(sid, family, inst_key, series, labels, cost, trips,
                   candidate, run_on, pool_ids, screening_note,
                   interval="1d", bars_per_year=252,
                   capture_per_trip_bps=None, cost_basis=None,
                   prior_judgements=None, discipline=None, cross_rule=None,
                   prior_rows=None, judged_object="candidate", fill_plan=None,
                   fold_select=None, order_charge=None, registered_day=None,
                   station_strategy=None, reservation=None):
    """One-candidate held-out batch: sweeps, eight doors, SPA, g2.

    `reservation` (F62 / CL-1269, RULED by Hussain, addendum 1743): the cell's
    holdout reservation (`holdout_reservation.lookup`). Every cut below (the
    regime-label windows, the registration row, each sweep variant, the
    station) reads ONE boundary, `holdout.visit_boundary`: the reservation
    located by its DATE, so a revisit never trains on bars its first visit
    reserved. The row's `holdout_boundary` block states where it came from.
    None (a direct caller, a test) is the rolling cut, as before, and the
    block says UNRESERVED.

    `station_strategy` (F11 / CL-782): the frozen `SpawnedStrategy` the cell
    pipeline judged. With it the nested regime-weight station runs once
    after KC4 (`_regime_weight_station`) and the row carries
    `regime_weight_station`. It gates nothing. None, which is every direct
    caller, records NOT_CONSULTED and writes no `-NESTED` trial.

    `registered_day` (F24 / CL-916): the run's own day, for the §18
    registration row only. No verdict reads it. `run_on` may be the cell's
    data date (continuous mode), which cannot date a registration.

    `order_charge` (F12 / CL-361 (a+), RATIFIED 2026-11-17, ledger
    3070381a): what the STATION charges each change of p-bar, one order at
    its running equity (`cell_cost.order_charge`); None charges `cost` as a
    rate, the old arithmetic.

    `fold_select` (F176 / CL-697, RULED f5c169cc): the pipeline's own
    selection (toll gate, cost band, screen, window feasibility) re-asked on
    a fold's training dates, `fold_refit.SelectFn`. With it and a station,
    the sample-size door reads `fold_refit.refit_reading` — the walk-forward
    with per-fold refit plus the holdout, as one look — and the holdout-only
    reading is kept on the row beside it, gating nothing. `None` (a direct
    caller, a test, the candidate object) reads the holdout alone, as before
    the ruling, and the row's `sample_reading` block says so.

    `fill_plan` (CL-476, RULED by Hussain, R-CL476-1, ledger addendum 1019)
    is the `fill_convention.FillPlan` this cell's decisions are PRICED at:
    the venue-executable fill bar by bar, the next close wherever the series
    cannot price it. Every return the doors read — the sweep variants, the
    station, the gross stream, the timing pairs, the kill criteria's trades
    and the cross-rule pool the caller built with the same plan — is then
    priced there; the criterion (which passes survive) is unchanged, only the
    price a decision is scored at. The row's `fill_convention` block names
    the plan and the verdict's sensitivity to the paper twin's fill, and
    gates nothing. `None` (a direct caller, a test) is the same close, as
    before the ruling, and the block says so.

    `judged_object` (F12, CL-51 / CL-326, RULED by Hussain in ledger addendum
    814) names WHICH object the doors judge: "candidate", the cited grid point
    the loop judged until 2026-10-20, or "station", the spec's averaged rule —
    `spec_ensemble.ensemble` over the family's whole grid, one averaged
    position carried forward and charged c/2 * |delta p-bar|, its members
    merged at 0.95 on the development span. Every door reads the station from
    its own owner (`research/station_doors.py` says which reading each takes);
    the trial registrations, the clustering, the cross-rule pool and the
    composition below are ONE path for both objects. The loop passes
    `JUDGED_OBJECT`; a direct caller gets "candidate", as before.

    `prior_rows` (F29, CL-120) are this cell's earlier judged rows in store
    order — the same list the holdout discipline reads — so the row's `data`
    block can say how many prior reads stood on ANOTHER vintage of the
    series. `None` reads as "not supplied" and counts nothing; it reaches no
    verdict either way.

    `cross_rule` is CL-219's `cross_rule_door.RulePool` — every other rule
    the plan admits on this instrument, as dated returns. With it, KC4's bar
    counts the rules tried here (`cross_rule_door`, R-F08-2 GATE: it can only
    lower `final`). `None` — a direct caller, a test — records the door NOT
    CONSULTED and moves nothing.

    `prior_judgements` is how many times this cell has been judged BEFORE
    this call, for the SHADOW selection-overfit block only. `None` is reported
    as unknown and never as zero — the two are different facts and the
    difference is the field's whole purpose. Nothing it feeds reaches `final`.

    `discipline` is CL-140's `holdout_discipline.HoldoutDecision` for this
    cell (addenda 642 and 643), and unlike `prior_judgements` it DOES reach
    `final` — in one direction only, and from a ruled input rather than a
    recorded reading. Two things it does here:

    * **642's floor.** A read of a cell whose verdict of record is a FAIL
      cannot be recorded as a pass. The caller's gate normally refuses such a
      read outright, so this is defence in depth at the point the verdict is
      formed — see `holdout_discipline.clamp` for why that is worth having.
    * **643 (3)'s counted trial.** A retry the gate ALLOWED, because the
      holdout rolled forward by a MinTRL-sized block behind an embargo, is a
      genuinely new look at the data, so this cell's earlier allowed retries
      enter `effective_trials`. An overlapping re-read contributes zero, by
      642: *"re-reads are not added to effective_trials"*.

    `None` means no gate was consulted, which is how the tests and any
    direct caller see it: nothing is clamped and nothing is added, and the
    row says so rather than implying a first read.
    """
    batch_id = f"BG-{sid}"
    # F09 / CL-827: the inputs manifest's module, and the labeller this
    # process's `filtered_labels` is (the version a label set was made by).
    from adaptive_apex.research import judged_replay as _jr
    from adaptive_apex.research import validation_shadow as _vs   # F01 / CL-1294
    try:
        from adaptive_apex.runtime.regime_estimator import (
            LABELLER_VERSION as _jr_lab)
    except ImportError:                                 # pragma: no cover
        _jr_lab = None
    # F29 (CL-120): the IDENTITY of the bytes this batch is scored on, taken
    # from `series` exactly as handed in (after the trusted-prefix cut and
    # the on-read split adjustment) BEFORE any holdout statistic exists, so
    # the batch trial's registration can name it. The cache file's own
    # published digest was read at fetch time (`prepare_instrument`).
    from adaptive_apex.series import fingerprint as _fpm
    _data_block = _fpm.judged_data_block(
        series, source=_SOURCE_READINGS.get((inst_key, interval)),
        prior_rows=prior_rows)
    _data_note = (f"; data {_data_block['consumed']['digest']} "
                  f"({_data_block['consumed']['bars']} bars "
                  f"{_data_block['consumed']['first']}..{_data_block['consumed']['last']}"
                  f", source {_data_block['source'].get('digest') or 'unrecorded'})")
    # F06 (CL-55, CL-78, CL-200; addendum of 2026-10-09). The regime label
    # JOINS here, as the FILTERED composition of the window each trial's
    # statistic reads: the development window for a sweep variant, the
    # held-out window for the batch. Both windows are fixed by the dates
    # alone — the same `rs.WARMUP` offset and `d in labels` filter as the
    # `dated` below, and the same `boundary_for_dated` — so they are known
    # BEFORE any return is scored and the label rides the registration. A
    # window the boundary cannot cut leaves the label blank, and the loop
    # below raises exactly where it always did.
    from adaptive_apex.research import trial_registry as _tr
    _win = [series[i][0] for i in range(rs.WARMUP, len(series))
            if series[i][0] in labels]
    from adaptive_apex.research.holdout import visit_boundary as _visit_boundary
    try:
        _wn = _visit_boundary([(d, 0.0) for d in _win], reservation).index
        dev_label = _tr.join_regime_label(labels, _win[:_wn])
        held_label = _tr.join_regime_label(labels, _win[_wn:])
    except Exception:                                   # noqa: BLE001
        dev_label = held_label = None
    if batch_id not in pool_ids:
        register(POOL, Trial(
            trial_id=batch_id, date=run_on,
            trial_type=TrialType.HELD_OUT_BATCH,
            basis=(f"background sweep: {sid} ({family} on {inst_key}) "
                   "faces the full judge; registered before any holdout "
                   "statistic was computed" + _data_note),
            held_out_batch_id=batch_id, regime_label=held_label))
        # F24 / CL-99: ARCH-06 §18's four registration fields, written WITH
        # the registration and before any holdout statistic exists. It
        # records and never refuses: a failure is logged and the batch is
        # judged exactly as before. The count is the pool BEFORE this batch.
        _registration_record(batch_id, run_on, family, inst_key, interval,
                             _win, bars_per_year, len(pool_ids),
                             reservation=reservation,
                             registered_day=registered_day)
        pool_ids.add(batch_id)

    # CL-671 (F17): the version in force WITH this cell's scope, never a ruled
    # version read without it
    from adaptive_apex.research import family_scope as fs
    # F17 / CL-1624: the version in force on the judged day
    _conv = fs.cell_convention(rs, family, inst_key, interval, _conventions(run_on), on=run_on)
    grid = list(_conv.grid)
    resolved = {t.trial_id for t in read(POOL) if t.is_resolved}
    # CL-476 (R-CL476-1): the plan every return below is priced at; `_fpath`
    # is the same fills indexed by decision, for the trade-shaped readers.
    _fills = {inst_key: fill_plan} if fill_plan is not None else None
    _fpath = fill_plan.fill_path() if fill_plan is not None else None
    variants = []
    # F06: a variant's cluster is a property of its development RETURNS, so
    # it is measured below and arrives with the variant's answer — the
    # resolution is deferred until the partition exists. The answer itself
    # is unchanged: the same dev Sharpe over the same bars.
    pending = []
    _holdout_boundary = None      # F62 / CL-1269: the candidate's, set below
    for params in grid:
        vid = (f"SWEEP-{family}-{inst_key}-"
               + "-".join(f"{k}{v}" for k, v in sorted(params.items()))
               + f"-BG-{run_on}").upper()[:120]
        is_cand = params == candidate
        if not is_cand and vid not in pool_ids:
            register(POOL, Trial(
                trial_id=vid, date=run_on,
                trial_type=TrialType.SWEEP_VARIANT, family=family,
                instrument_bar_size=f"{inst_key} {interval}",
                basis=(f"pre-registered sweep member {params}, dev window "
                       f"only, for {batch_id}; registered before scoring"),
                regime_label=dev_label))
            pool_ids.add(vid)
        net = rs.single_returns({inst_key: series}, family, params, cost,
                                fills=_fills)
        dated = [(series[i][0], net[i - rs.WARMUP])
                 for i in range(rs.WARMUP, len(series))]
        dated = [(d, r) for d, r in dated if d in labels]
        _vbd = _visit_boundary(dated, reservation)
        dev_n = _vbd.index
        if is_cand:
            _holdout_boundary = _vbd.as_dict()
        key = ",".join(f"{k}={v}" for k, v in sorted(params.items()))
        if not is_cand and vid not in resolved:
            vals = [r for _, r in dated[:dev_n]]
            pending.append((key, vid, f"dev Sharpe {sharpe(vals):.4f} over "
                                      f"{len(vals)} bars"))
        variants.append((params, dated, dev_n))

    cl_in, dev_sh = {}, []
    for params, dated, dev_n in variants:
        key = ",".join(f"{k}={v}" for k, v in sorted(params.items()))
        dev_map = dict(dated[:dev_n])
        cl_in[key] = dev_map
        dev_sh.append(sharpe(list(dev_map.values())))
    clustered = cluster_trials(cl_in)
    # F06: the MEASURED cluster of every grid member, scoped to this batch
    # so a cell-local partition can never read as a pool-wide one; the
    # candidate's id rides the batch trial (the look it consumed) and the
    # judged row. The method is what RAN (`NOMINAL` on a fallback), which is
    # what R-CL-18 asks logged (CL-200).
    cluster_of = _tr.assign_cluster_ids(clustered, scope=batch_id)
    cand_key = ",".join(f"{k}={v}" for k, v in sorted(candidate.items()))
    for key, vid, summary in pending:
        resolve(POOL, vid, date=run_on, result_summary=summary,
                cluster_id=cluster_of.get(key))
    # CL-140 (b) (3), addendum 643: *"each such retry is registered and
    # counted as a trial"*. `retry_trials` is 0 for a first read, 0 for a
    # refused read and 0 when no gate was consulted, so on the estate's
    # present book this adds nothing to any hurdle — measured 2026-10-08: no
    # pair on the stores clears the retry bar, so `counted_retries` is 0 on
    # every cell and every recorded `effective_trials` is unmoved. The wiring
    # is therefore a provable no-op today and live for the first cell that
    # ever earns a legitimate retry.
    _retries = hdx.retry_trials(discipline) if discipline is not None else 0
    # F04 / CL-11 (4): the library's earlier looks at this (family,
    # instrument), zero wherever it never looked. CORRECTED 2026-10-13: this
    # moves g2's count, and g2 is a RANKING score that gates nothing since
    # addendum 621 -- so the earlier looks reach no gate yet. Which gate
    # must count them is logged through the door (CL-219).
    eff_n = (max(clustered.effective_trials, 2) + _retries
             + f04_prior_looks(family, inst_key))
    ms = sum(dev_sh) / len(dev_sh)
    var_sh = (sum((s - ms) ** 2 for s in dev_sh) / (len(dev_sh) - 1)
              if len(dev_sh) > 1 else 0.0)

    _, dated, dev_n = next(v for v in variants if v[0] == candidate)
    # F12 (CL-51): the station, built over the same grid on the same dates.
    _sb = None
    if judged_object == "station":
        _sb = _sd.build(series, rs.SINGLE[family], grid, cost=cost,
                        labels=labels, warmup=rs.WARMUP,
                        registered=_conv.grid,  # F147 / CL-584
                        charge=order_charge,    # F12 / CL-361 (a+)
                        reservation=reservation,  # F62 / CL-1269
                        fills=fill_plan)
        if ([d for d, _ in _sb.dated] != [d for d, _ in dated]
                or _sb.dev_n != dev_n):
            raise RuntimeError(
                f"{sid}: the station's scored dates differ from the grid's — "
                "the two objects would not face the same holdout")
        dated, dev_n = list(_sb.dated), _sb.dev_n
    elif judged_object != "candidate":
        raise ValueError(f"judged_object={judged_object!r}: 'candidate' or "
                         "'station'")
    dev = [r for _, r in dated[:dev_n]]
    held = [r for _, r in dated[dev_n:]]
    held_map = dict(dated[dev_n:])

    sr_h = sharpe(held)
    if sr_h <= 0:
        mintrl, why = float("inf"), "holdout Sharpe <= 0"
    else:
        sk, ku = moments(held)
        try:
            mintrl, why = minimum_track_record_length(
                sharpe=sr_h, threshold=0.0, skewness=sk, kurtosis=ku), ""
        except Exception as exc:
            mintrl, why = None, str(exc)

    plateau_ok, plateau_why = None, ""
    if _sb is not None:
        # F12 (R-F12-B3): an average's "one step" is one merged member out
        _pr = _sd.leave_one_bet_out(_sb, labels=labels)
        plateau_ok, plateau_why = _pr.passed, _pr.reason
    else:
        try:
            scores = [(p, sum(r for _, r in d[:n]) / n)
                      for p, d, n in variants if n >= 60]
            pv = plateau_eval(grid, candidate, scores)
            plateau_ok, plateau_why = pv.passed, pv.reason or "evaluated"
        except ParameterPlateauMisuse as exc:
            plateau_why = str(exc)

    fn = rs.SINGLE[family]
    pos, episodes, run = 0, [], 0
    dev_end = dated[dev_n - 1][0]
    # F01: the same walk yields the SIGNAL/RETURN pair Masters' timing test
    # needs, and taking it here rather than recomputing it is what keeps the
    # permutation on exactly the series the judge scored. `pos` at the TOP of
    # iteration i is `fn(series, i-1, ...)`, which is the position
    # `run_specifications.single_returns` earns bar i's return on
    # (`held = positions[t].get(i - 1, 0)`) — decide at i-1, earn at i, read
    # from that function rather than assumed.
    _timing = []
    # CL-476: under a fill plan the return paired with a position is the one
    # it was EXPOSED to, fill to fill (`_fpath[i-1]` to `_fpath[i]`), and a
    # pair whose second fill lies past the development window is left out.
    _dev_last = (max((i for i, (d, _) in enumerate(series) if d <= dev_end),
                     default=-1) if _fpath is not None else None)
    for i in range(rs.WARMUP, len(series)):
        if series[i][0] > dev_end:
            break
        if _fpath is None:
            if i >= 1 and series[i - 1][1] > 0 and series[i][1] > 0:
                _timing.append((series[i][0], float(pos),
                                math.log(series[i][1] / series[i - 1][1])))
        elif i + 1 <= _dev_last and _fpath[i - 1] and _fpath[i]:
            _timing.append((series[i][0], float(pos),
                            math.log(_fpath[i] / _fpath[i - 1])))
        nxt = fn(_StepView(series, i), i, candidate, pos)
        if nxt:
            run += 1
        elif run:
            episodes.append(run)
            run = 0
        pos = nxt
    if run:
        episodes.append(run)
    _dev_raw = None
    if _sb is not None:
        # F12: the station's own walk — p-bar held into each bar, and its
        # holding runs (the shadow block's embargo reads their maximum)
        _dev_raw = sum(1 for d in _sb.station.dates if d <= dev_end)
        _timing = _sd.timing_tuples(series, _sb, dev_end, labels,
                                    fill_path=_fpath)
        episodes, run = [], 0
        for _p in _sb.station.positions[:_dev_raw]:
            if _p > 0:
                run += 1
            elif run:
                episodes.append(run)
                run = 0
        if run:
            episodes.append(run)
    # The label filter is the judge's own: `dated` is filtered to the dates in
    # `labels`, so the permutation must be too or its p-value would refer to
    # bars no score was taken on.
    _tim = [(d, h, r) for d, h, r in _timing if d in labels]
    # **AND THE EMBARGO'S UNITS ARE THE FOLD'S, NOT THE CALENDAR'S.**
    # `episodes` counts RAW bars; the fold rows are label-FILTERED returns, so
    # an embargo of `max(episodes)` fold rows is not one holding period of
    # calendar wherever the filter drops bars — `holdout.py`'s count-versus-
    # span trap in a second place. The holding period is therefore re-measured
    # in the SAME units the folds index and both figures go on the row.
    #
    # **THE DIVERGENCE IS REAL IN PRINCIPLE AND NEGLIGIBLE TODAY, MEASURED.**
    # The first draft of this comment said the filter drops "roughly a
    # quarter" of the bars. It does not: measured 2026-10-08 on AMD.US,
    # ATEYY.US and MXNZAR.FOREX, `filtered_labels` drops **20 bars on each —
    # 0.2% to 0.3%** of the post-warmup span, so the two figures coincide on
    # every cell seen so far. The quarter was `holdout.py`'s figure for the
    # HOLDOUT fraction, restated here about a different filter without being
    # checked. Both figures stay on the row because they are different units
    # and a future label filter could separate them; the claim about their
    # size is now the measured one.
    _hold_rows, _hr = [], 0
    for _, h, _r in _tim:
        if h:
            _hr += 1
        elif _hr:
            _hold_rows.append(_hr)
            _hr = 0
    if _hr:
        _hold_rows.append(_hr)

    p95, dd_lim, dd_why = None, None, ""
    _dd_detail = None
    try:
        p95 = path_risk(dev, seed=SEED).maxdd_p95
        _dd = calculate(dev, bootstrap_p95=p95)
        dd_lim = _dd.binding_loss
        # F09 / CL-49: computed and dropped until now — time under water and
        # the exact recovery are the limit's own fields.
        _dd_detail = {k: getattr(_dd, k) for k in (
            "closed_form_loss", "bars_to_loss", "time_under_water_limit_bars",
            "exact_recovery_bars", "bootstrap_loss", "binding_loss",
            "binding_source", "mean", "innovation_sd", "autocorrelation")}
    except Exception as exc:
        dd_why = f"{type(exc).__name__}: {exc}"

    m_dev = sum(dev) / len(dev)
    # F10 / CL-1061: ~~`v_dev = ...`; `vol_ann = math.sqrt(v_dev) * math.sqrt(252)`~~
    # struck: the volatility read a daily basis at every bar size. The door's
    # terms are `cost_door_reading`'s, at the one `bars_per_year` (below).
    gross =rs.single_returns({inst_key: series}, family, candidate, 0.0,
                              fills=_fills)
    gdated = [(series[i][0], gross[i - rs.WARMUP])
              for i in range(rs.WARMUP, len(series))]
    gdev = [r for d, r in gdated if d in labels][:dev_n]
    if _sb is not None:
        # F12: the station's own gross stream and its own turnover — its
        # trips are the averaged position's, never the pilot's point
        gdev = [r for _, r in _sb.dated_gross][:dev_n]
        trips = _sd.round_trips_per_bar(_sb, _dev_raw)
    elif trips is None:
        # F240 / CL-895 (2026-11-20, session A4): a caller with no measured
        # rate of its own (the re-judges) hands None and the judge measures
        # the candidate's COMPLETED round trips per bar over ITS OWN
        # development span, the unit `cost` is charged in (a round trip).
        # The re-judges handed ~~`TURNOVER.get(family, 0.02)`~~, a basket
        # table in position flips, doubling `cost_sr` (measured 1.87x-2.10x).
        from adaptive_apex.research.pilot_test import cell_dev_unit as _cdu
        trips = _cdu(series, rs.SINGLE[family], candidate,
                     [d for d, _ in dated[:dev_n]],
                     warmup=rs.WARMUP)[1].trips_per_bar
    # F10 / CL-1061: ~~`sr_g = sharpe(gdev) * math.sqrt(bars_per_year)`;
    # `cost_sr = (trips * bars_per_year * cost) / vol_ann ...`; `ceiling = ...`~~
    # moved, the same arithmetic but the volatility's basis, into one reader.
    _door = cost_door_reading(dev, gdev, trips=trips, cost=cost,
                              bars_per_year=bars_per_year)
    sr_g, cost_sr, ceiling = _door["sr_g"], _door["cost_sr"], _door["ceiling"]

    dev_end_i = next(i for i, (d, _) in enumerate(series)
                     if d == dev_end) + 1
    # CL-476: the kill criteria read the FILL path; its development part
    # stops one decision short of the window's end, whose fill lies in the
    # first holdout bar.
    trades, closes = rs.trades_for(
        {inst_key: series[:dev_end_i]}, inst_key, family, candidate, cost,
        fill_path=(_fpath[:dev_end_i - 1] if _fpath is not None else None),
        plan=fill_plan)
    kc = evaluate_kill_criteria(candidate=sid, validator_asset=inst_key,
                                trades=trades, closes=closes)
    if _sb is not None:
        # F12 (R-F12-B3): the ratified comparisons over the averaged position
        kc = evaluate_kill_criteria_exposure(
            candidate=sid, validator_asset=inst_key,
            exposure=_sd.exposure_for_kc(_sb, len(closes)), closes=closes,
            cost=cost)

    # CL-719 (ruled option (A), ledger 37c72257): no family judged here reads a
    # regime label, so the regime_lag door is recorded vacuous with its reason,
    # and the class dial is no longer measured or read here (CL-715: it read
    # the holdout). ~~`dial = class_dial(cls ..., series, run_on, pool_ids)`~~
    # struck; `class_dial` stays defined, retired, for the record it wrote.
    lag_shadow = stale_share_shadow_for(inst_key, interval,
                                        series[:dev_end_i])
    # CL-721 (R-L02-1, RATIFIED by Hussain, 1f14895b): the point-in-time
    # replay, in the same act as the holdout read just above, on the same
    # bars, through the live paper engine. RECORDED ONLY: `_paper_replay` is
    # written onto the row and read by no verdict here (CL-721 "a": decide only
    # once the owed simulations show it should). Never forward evidence
    # (R-L02-2). The judged object is replayed: the station when one was judged.
    from adaptive_apex.research import pit_companion as _pit_companion
    _paper_replay = _pit.replay_judged(
        sid=sid, family=family, instrument=inst_key, bar_size=interval,
        series=series, dev_end_i=dev_end_i, params=candidate,
        # F199 Part 2: no declared basis; replay_judged derives it from the selection
        cost_side=cost / 2.0, labels=labels,
        pool_path=POOL, reservation_path=RESERVATIONS, ledger_path=REPLAY_LEDGER,
        run_on=run_on, first_looks=_FIRST_LOOKS, looks=_REPLAY_LOOKS,
        station_record=(_sb.station.record() if _sb is not None else None),
        # F199 / CL-59 R1 (RULED, addendum 1316): the label reads the family's last fix,
        # the convention version in force included
        conventions=_conventions(run_on),     # F17 / CL-1624: never a version not yet in force
        # F199 / CL-58 (b): the point-in-time companion reads the live breadth cache, never fetches
        companion_provider=_pit_companion.live_provider(),
        # F199 / CL-972 (R-CL972-1, ledger 1445): the served file and digest, so the replay's
        # first-print leg reads that file's vintage ledger (record-only)
        first_print_source=({"path": _SOURCE_PATHS[(inst_key, interval)],
                             "digest": (_SOURCE_READINGS.get((inst_key, interval)) or {}).get("digest")}
                            if (inst_key, interval) in _SOURCE_PATHS else None))

    # F176 / CL-697 (RULED f5c169cc): the sample-size door reads the
    # walk-forward WITH per-fold refit plus the holdout, as one look; purge
    # and embargo at the maximum holding period. ~~`observations=len(held),
    # min_track_record=mintrl`~~ — the holdout-only reading, struck as the
    # door's input; it stays on the row as `sample_reading.holdout_only`.
    _door_obs, _door_mintrl, _door_why = len(held), mintrl, why
    _sample_reading = {"reading": "holdout_only",
                       "reason": ("no fold selector was supplied (a direct "
                                  "caller or a test)" if fold_select is None
                                  else "the judged object is not the station")}
    # F01 / CL-1294: the anchored reading the door read, and a thunk for the
    # ROLLING one, for the recorded-only `validation` block on the row below.
    _val_anch, _val_roll = None, None
    # F300 / CL-1304: a thunk for the CPCV path distribution (the same re-fit on every split of the
    # development span, the door's purge and embargo), recorded beside the anchored reading.
    _val_cpcv = None
    if fold_select is not None and _sb is not None:
        from adaptive_apex.research import fold_refit as _fr
        _hold = _fr.max_hold_bars(_sb.positions, _dev_raw)
        _rr = _fr.refit_reading(_sb, fold_select, purge=_hold, embargo=_hold)
        _val_anch = _rr
        _val_roll = (lambda _s=_sb, _f=fold_select, _h=_hold: _fr.refit_reading(
            _s, _f, purge=_h, embargo=_h, anchored=False))
        _val_cpcv = (lambda _s=_sb, _f=fold_select, _h=_hold: _fr.cpcv_reading(
            _s, _f, purge=_h, embargo=_h))
        _wr = list(_rr.returns)
        _sr_w = sharpe(_wr) if len(_wr) > 1 else 0.0
        if _sr_w <= 0:
            _door_mintrl, _door_why = float("inf"), "walk-forward plus holdout Sharpe <= 0"
        else:
            _skw, _kuw = moments(_wr)
            try:
                _door_mintrl, _door_why = minimum_track_record_length(
                    sharpe=_sr_w, threshold=0.0, skewness=_skw,
                    kurtosis=_kuw), ""
            except Exception as exc:                    # noqa: BLE001
                _door_mintrl, _door_why = None, str(exc)
        _door_obs = _rr.observations
        _sample_reading = _rr.record()
        _sample_reading["sharpe_per_bar"] = _sr_w
        _sample_reading["min_track_record"] = _door_mintrl
    _sample_reading["holdout_only"] = {
        "observations": len(held), "min_track_record": mintrl,
        "passed": (None if mintrl is None
                   else (len(held) >= mintrl)), "gates": False}
    # F176 / CL-697 (RULED f5c169cc): the door's one-sided p on the series it
    # read, for the weekly BHY batch control (`batch_control.close_due`).
    from adaptive_apex.research import batch_control as _bc
    _door_series = (_wr if _sample_reading.get("reading")
                    != "holdout_only" else held)
    if len(_door_series) > 2:
        _skd, _kud = moments(_door_series)
        _door_p = _bc.door_p(sharpe=sharpe(_door_series),
                             observations=len(_door_series),
                             skewness=_skd, kurtosis=_kud)
    else:
        _door_p = None
    _sample_reading["door_p"] = _door_p

    g1 = assemble(
        observations=_door_obs, min_track_record=_door_mintrl,
        mintrl_reason=_door_why, plateau_passed=plateau_ok,
        plateau_reason=plateau_why, median_lag_bars=None,
        median_hold_bars=(_sd.median_hold(_sb, _dev_raw) if _sb is not None
                          else median(episodes)),
        regime_consumer=None, lag_reason=REGIME_LAG_SCOPE_REASON,
        resampled_p95_drawdown=p95, drawdown_limit=dd_lim,
        drawdown_reason=dd_why, cost_sr_per_year=cost_sr,
        family_cost_ceiling=ceiling,
        # R1 — the basis of the cost figure ACTUALLY used, not a standing
        # sentence. `G09` (2026-10-02): before the cost block existed the only
        # possible basis WAS the per-class interim and this string was true. A
        # measured figure recorded as an interim is a lie about provenance
        # written into every judged row.
        cost_reason=((str(cost_basis) + "; ceiling = pre-cost SR/3")
                     if cost_basis else
                     "declared per-class interim; ceiling = pre-cost SR/3"),
        kc1_pass=kc.kc1_pass, kc1_ratio=kc.kc1_ratio,
        kc2_pass=kc.kc2_pass, kc2_ratio=kc.kc2_ratio,
        kc3_pass=kc.kc3_pass if kc.kc3_evaluated else None,
        kc_reason="" if kc.kc3_evaluated else "no closed-trade ledger",
        # L05 `CR-DOOR-SELF-STATING` (2026-10-05, faults CL-36 and CL-79):
        # WHAT each KC door compared, under which arm of §6's rule, on what
        # scale — the branch note on the EMITTER's row that addendum 238
        # ruled the route for on 2026-09-09. Without it the row stored the
        # ratio against its nominal threshold whichever arm decided, so 354
        # KC1 and 342 KC2 of 2,192 records could not replay their own
        # verdict, and the reason read "not evaluated" on 4,298 that were.
        kc1_record=kc.kc1_door.as_record() if kc.kc1_door else None,
        kc2_record=kc.kc2_door.as_record() if kc.kc2_door else None,
        kc3_record=kc.kc3_door.as_record() if kc.kc3_door else None)

    pool_rets = {",".join(f"{k}={v}" for k, v in sorted(p.items())):
                 [r for _, r in d[:n]]
                 for p, d, n in variants
                 if _sb is not None or p != candidate}
    spa = rs.spa_test(candidate=sid, candidate_returns=dev,
                      pool_returns=pool_rets,
                      block_length=rs.KC4_BLOCK_LENGTH,
                      resamples=rs.KC4_RESAMPLES, seed=rs.KC4_SEED)
    kc4 = rs.kc4_verdict(spa, alpha=rs.KC4_SIGNIFICANCE_LEVEL)
    # ---- F302 / CL-1309: KC4's p beside its own Monte Carlo error, and the SPA
    # rerun on the fixed seeds `performance_resampling.rerun_seeds` names, with
    # nothing else changed. EVERY row is rerun (`always=True`): the binomial
    # band is a FLOOR for the SPA, whose omega is estimated from the same
    # draws, and measured 1.34x too narrow at p near 0.05 (gate G3(a),
    # research/R-F302-performance-resampling.md s10), so it cannot choose which
    # rows to rerun. A RECORD: `kc4` above stands, and nothing below reads it.
    from adaptive_apex.research import performance_resampling as _prs
    try:
        _kc4_seed = _prs.seed_stability(
            spa.p_consistent, draws=rs.KC4_RESAMPLES,
            line=rs.KC4_SIGNIFICANCE_LEVEL, base_seed=rs.KC4_SEED,
            inclusive=True, always=True,
            rerun=lambda _s: rs.spa_test(
                candidate=sid, candidate_returns=dev, pool_returns=pool_rets,
                block_length=rs.KC4_BLOCK_LENGTH, resamples=rs.KC4_RESAMPLES,
                seed=_s).p_consistent).as_record()
    except Exception as exc:                        # noqa: BLE001
        _kc4_seed = {"state": "RAISED", "gates": False,
                     "reason": f"{type(exc).__name__}: {str(exc)[:300]}"}
    # ---- F11 / CL-782: the nested regime-weight station, on KC4's own stream
    # and pool, against buy-and-hold. Recorded on the row, gates nothing.
    _rw_station = _regime_weight_station(
        station_strategy, dev_dated=dated[:dev_n], series=series,
        dev_end_i=dev_end_i, inst_key=inst_key, interval=interval,
        pool_rets=pool_rets,
        median_hold=(_sd.median_hold(_sb, _dev_raw) if _sb is not None
                     else (median(episodes) if episodes else None)),
        run_on=run_on, cost=cost, cost_basis=cost_basis, pool_ids=pool_ids,
        regime_labels=labels)                   # F06 / CL-1469
    # ---- CL-219 (F08): KC4's bar, counted across the rules on this instrument.
    # The candidate's own studentised mean against the bootstrapped maximum
    # over its grid AND every other admitted rule (`cross_rule_door`), at
    # R-KILL-4's level, block, resamples and seed. A rule whose dates do not
    # match the development window is UNSEEN, named and counted, never padded.
    from adaptive_apex.research import cross_rule_door as _xrd
    if cross_rule is None:
        _xr = _xrd.not_consulted("no cross-rule pool was passed (a direct "
                                 "caller or a test)")
    elif isinstance(cross_rule, _xrd.PoolUnavailable):
        # the loop tried and could not build it: refused under GATE, never
        # waved through (break test 2026-10-14)
        _xr = _xrd.CrossRuleVerdict(
            _xrd.CANNOT_EVALUATE, None, None, None,
            rs.KC4_SIGNIFICANCE_LEVEL, 0, (), (), 0, None,
            _xrd.CROSS_RULE_POLICY, "pool unavailable: " + cross_rule.reason)
    else:
        try:
            _dev_dates = [d for d, _ in dated[:dev_n]]
            _xser, _xuns = {}, list(cross_rule.unseen)
            for _k, _dl in cross_rule.series.items():
                if [d for d, _ in _dl[:dev_n]] == _dev_dates:
                    _xser[_k] = [r for _, r in _dl[:dev_n]]
                else:
                    _xuns.append((_k, "dates do not align with the candidate's "
                                      "development window"))
            # R-F08-2 limit (i): each family's visible grid, on the same
            # development dates; the candidate's own family's is the judge's
            # own pool plus the candidate.
            _xgrids = {family: {**pool_rets, sid: dev}}
            for _f, _g in (getattr(cross_rule, "prior_grids", None) or {}).items():
                _xgrids[_f] = {_gk: [r for _, r in _gd[:dev_n]]
                               for _gk, _gd in _g.items()
                               if [d for d, _ in _gd[:dev_n]] == _dev_dates}
            # R-F08-2 limit (ii): the instrument's own return on the same
            # development bars, so a refusal can be classed DRIFT-REFUSED
            _bh = dict((d, r) for d, _h, r in _tim)
            if _fpath is not None:
                # CL-476: the timing pairs are fill-to-fill under a plan; the
                # instrument's own return on a bar is still close to close
                _bh = {series[i][0]: math.log(series[i][1] / series[i - 1][1])
                       for i in range(1, len(series))
                       if series[i - 1][1] > 0 and series[i][1] > 0
                       and series[i][0] in labels}
            _bh_dev = ([_bh[d] for d in _dev_dates]
                       if all(d in _bh for d in _dev_dates) else None)
            _xr = _xrd.evaluate(
                candidate=sid, candidate_dev=dev, own_grid_dev=pool_rets,
                rules=_xrd.RulePool(
                    _xser, tuple(_xuns), cross_rule.prior_looks,
                    cross_rule.admitted,
                    prior_by_family=tuple(getattr(cross_rule, "prior_by_family", ())),
                    prior_grids=_xgrids),
                alpha=rs.KC4_SIGNIFICANCE_LEVEL,
                block_length=rs.KC4_BLOCK_LENGTH,
                resamples=rs.KC4_RESAMPLES, seed=rs.KC4_SEED,
                buy_and_hold_dev=_bh_dev)
        except Exception as exc:                        # noqa: BLE001
            _xr = _xrd.CrossRuleVerdict(
                _xrd.CANNOT_EVALUATE, None, None, None,
                rs.KC4_SIGNIFICANCE_LEVEL, 0, (), (), 0, None,
                _xrd.CROSS_RULE_POLICY,
                f"{type(exc).__name__}: {str(exc)[:300]}")

    # ---- F01: the four selection-overfit validators, SHADOW -------------
    # R-CL-23 rules PBO *"recorded, not gated"*; addendum 620 rules the
    # per-fold signs recorded and explicitly NOT a door. Nothing below
    # reaches `final`, `state` or any g1 door, and `SelectionOverfit.gates`
    # is the literal False rather than a flag a caller could flip.
    #
    # **THE TRIAL MATRIX INCLUDES THE CANDIDATE.** `pool_rets` below excludes
    # it, correctly, because the SPA needs the pool without the candidate in
    # it; PBO measures the SELECTION, so a call over the losers alone would
    # answer a different question and look right doing it.
    _trial_rets = [[r for _, r in d[:n]] for _, d, n in variants]
    if _sb is not None:
        _trial_rets.append(list(dev))     # F12: the judged object is a trial row too
    try:
        _sel = so.assemble(
            trial_returns=_trial_rets,
            positions=[h for _, h, _r in _tim],
            asset_returns=[r for _, _h, r in _tim],
            development=dev,
            max_hold_bars=max(_hold_rows) if _hold_rows else None,
            median_hold_bars=median(_hold_rows) if _hold_rows else None,
            seed=SEED, prior_judgements=prior_judgements)
        _sel_rec = _sel.as_record()
        _sel_rec["max_hold_rows_filtered"] = (max(_hold_rows)
                                              if _hold_rows else None)
        _sel_rec["max_hold_bars_raw"] = max(episodes) if episodes else None
        _sel_rec["units_note"] = (
            "the embargo and purge are in FOLD ROWS (label-filtered returns), "
            "which is the unit the fold structure indexes; the raw-bar figure "
            "beside it is g1's own and is longer wherever the label filter "
            "dropped bars")
    except Exception as exc:                        # noqa: BLE001
        # A shadow reading may never take the judge down with it. The failure
        # is RECORDED as a failure — never swallowed into a silence, which is
        # the thing that let four validators sit dark for a month.
        _sel_rec = {"state": "RAISED", "gates": False,
                    "reason": f"{type(exc).__name__}: {str(exc)[:300]}"}

    g2, g2_why = None, ""
    # F17 / CL-07: R-CL-23's count is the programme's, s18's, read from the pool
    # as of this judgement, and the variance is set at this holdout's own length
    # (`pool_deflation`). The cell's own count and score stay on the row beside
    # it. The score gates nothing (addendum 621), so no verdict moves. A pool
    # that cannot be read falls back to the cell and says so.
    from adaptive_apex.research import pool_deflation as _pd
    g2_n, g2_var, _g2_pool, g2_cell = eff_n, var_sh, None, None
    try:
        _pr = _pd.read_pool(read(POOL), as_of=run_on, interval=interval)
        g2_n = max(eff_n, _pr.effective_trials + eff_n
                   - max(clustered.effective_trials, 2))
        g2_var = _pr.variance_at(len(held))
        _g2_pool = _pr.as_record(len(held))
    except Exception as exc:                            # noqa: BLE001
        _g2_pool = {"state": "RAISED", "scope": "cell",
                    "reason": f"{type(exc).__name__}: {str(exc)[:300]}"}
    try:
        g2 = compute(held, effective_trials=g2_n,
                     trial_sr_variance=g2_var)
        g2_cell = compute(held, effective_trials=eff_n,
                          trial_sr_variance=var_sh)
    except CreationScoreMisuse as exc:
        g2_why = str(exc)
    g3 = g3_predicted_retention(in_sample_score=m_dev,
                                out_of_sample_score=sum(held) / len(held))
    # F02 / CL-409: an intraday candidate is compounded to UTC days inside
    # g4, and each member is paired on its own trading days.
    from adaptive_apex.research import g4_clock as _g4c
    _g4_cand, _g4_iv, _g4_split = held_map, interval, None
    if interval in _g4c.RESAMPLED_FROM_1H:
        _g4_split = _g4_disaggregate(family, candidate, series, cost,
                                     held_map, inst_key, interval,
                                     fill_plan=fill_plan)
        if _g4_split.returns is not None:
            _g4_cand, _g4_iv = _g4_split.returns, "1h"
    _g4_intraday = any(_g4c.is_intraday_key(k) for k in _g4_cand)
    # amendment 7: a daily candidate goes through the reader only once it
    # exists; then the candidate's own clock and every member's are applied
    _g4_daily_clock = (not _g4_intraday and _g4c.daily_join_on())
    g4 = g4_correlation_to_book(
        _g4_cand, held_book=_held_book(),
        member_clocks=(_held_book_clocks()
                       if _g4_intraday or _g4_daily_clock else None),
        candidate_interval=_g4_iv,
        candidate_clock=(_g4c.clock_one(dict(_g4_cand), inst_key)
                         if _g4_daily_clock else None))
    # F17 / CL-1138: the class joined through the registry, both closing stores
    _fade_rate, _fade_why = fade_rate_for(family, _lessons(), registry=_live_registry(),
                                          resolutions=_lesson_resolutions())
    from adaptive_apex.research.robustness_gate import DoorState
    verdict = None
    if g2 is not None or g1.state is not DoorState.PASSED:
        verdict = judge(g1=g1, g2=g2, g3=g3, g4=g4,
                        g5=G5Annotation(edge_class=family,
                                        historical_fade_rate=_fade_rate,
                                        note=_fade_why))
    state = verdict.state.value if verdict else "CANNOT_EVALUATE"
    final = state == "PASSED" and kc4
    # CL-219 (F08), R-F08-2 GATE (ratified, addendum 715): KC4's cross-rule
    # bar lowers `final` only. It reads the door's own verdict and nothing from
    # the shadow block; the DRIFT-REFUSED class it records decides nothing.
    final, _xr_note = _xrd.apply(_xr, final)
    # CL-140 (a), addendum 642: the verdict of record is a floor the judge
    # may lower and never raise. Deliberately a SEPARATE statement from the
    # line above, which is the one `test_final_in_the_judge_does_not_read_
    # the_shadow_block` reads: that guard exists because R-CL-23 rules the
    # selection-overfit readings RECORDED, and nothing here reads them. What
    # it reads is a prior row's own `final_pass`, which addendum 642 rules.
    # `test_the_clamp_reads_the_gate_and_not_the_shadow_block` holds that
    # distinction so the two cannot be confused later.
    _clamp_note = ""
    if discipline is not None:
        final, _clamp_note = hdx.clamp(discipline, final)
    # Learning edges on the judged row (item 14 S2). Each is a RECORD;
    # none reaches `final`. The judge has already spoken above.
    # F02 / CL-02 (addendum 622): the bad-luck dial reads the RETIRED
    # drawdown record — still computed, never gating — so F28 keeps R-CL-12's
    # fifth dial. ~~`g1_doors=g1.doors`~~ alone would have dropped it.
    # F196 / CL-762: the delay sweep, RECORDED in F28 and never read by
    # `final` above. The cited candidate's own walk, the development dates,
    # the cost dial's one statistic at each delay; never raises.
    from adaptive_apex.research import delay_sweep as _dsw
    try:
        _delay = _dsw.record(
            series, _dsw.walk(rs.SINGLE[family], series, candidate,
                              rs.WARMUP, view=_StepView),
            [d for d, _ in dated[:dev_n]], warmup=rs.WARMUP,
            trips_per_bar=trips, cost=cost, interval=interval,
            object_note=("the cited grid point's walk; the station averages "
                         "the grid" if _sb is not None else ""))
    except Exception as exc:                            # noqa: BLE001
        _delay = {"state": "UNMEASURED", "dial_bars": None, "gates": False,
                  "reason": f"{type(exc).__name__}: {str(exc)[:200]}"}
    f28 = cf.f28_block(capture_per_trip_bps=capture_per_trip_bps,
                       g1_doors=tuple(g1.doors) + tuple(g1.retired_doors),
                       delay=_delay)
    regime_is = cf.regime_weights(
        cf.regime_returns_from(labels, dated[:dev_n]), window_kind="in_sample")
    fade = (_fade_report() or {}).get(family)
    simplicity = cf.simplicity_for_row(
        strategy_id=sid, instrument=inst_key, pool_path=POOL, on=run_on,
        seed=SEED, verdict_store=STATE / "simplicity_verdicts.jsonl")
    # F09 / CL-49: the performance profile, RECORDED and never read by any
    # verdict above — `final` is already formed. Both windows, each with its
    # n beside its drawdown; trades are the closed round trips ENTERED in the
    # window. Never raises: a record may not take the judge down.
    try:
        _all_trades, _ = rs.trades_for({inst_key: series}, inst_key, family,
                                       candidate, cost, fill_path=_fpath,
                                        plan=fill_plan)
        _dates = [d for d, _ in series]
        _dv = _pp.trades_in_window(trades, _dates[:dev_end_i],
                                   first=dated[0][0], last=dev_end)
        _hv = _pp.trades_in_window(_all_trades, _dates,
                                   first=dated[dev_n][0] if len(dated) > dev_n
                                   else "~", last=dated[-1][0])
        if _sb is not None:
            # F12: an averaged position has no whole-trade ledger; the
            # profile omits trade statistics rather than report the point's
            _dv = _hv = (None, None)
        _performance = _pp.record(
            development=_pp.profile(dev, bars_per_year=bars_per_year,
                                    interval=interval, trade_returns=_dv[0],
                                    holding_bars=_dv[1], window="development"),
            holdout=_pp.profile(held, bars_per_year=bars_per_year,
                                interval=interval, trade_returns=_hv[0],
                                holding_bars=_hv[1], window="holdout"))
        _performance["drawdown_limit"] = _dd_detail
        _performance["g2_detail"] = ({
            "sharpe": g2.sharpe, "probabilistic_sharpe": g2.probabilistic_sharpe,
            "haircut_sharpe": g2.haircut_sharpe,
            "haircut_fraction": g2.haircut_fraction,
            "observations": g2.observations, "skewness": g2.skewness,
            "kurtosis": g2.kurtosis, "kurtosis_convention": "raw",
            "skewness_convention": "g1-corrected (return_shape.measure)",
            "expected_max_sharpe": g2.expected_max_sharpe,
            "effective_trials": g2.effective_trials} if g2 else None)
    except Exception as exc:                        # noqa: BLE001
        _performance = {"state": "RAISED", "gates": False,
                        "reason": f"{type(exc).__name__}: {str(exc)[:300]}"}
    # ---- F302 / CL-1307, CL-1308: each window's Sharpe and mean WITH a 95%
    # interval, and its closed trades' order distribution, in the one shape
    # `performance_resampling.resampling_persisted_fields` defines. Formed
    # after `final`; a RECORD that gates nothing and never raises.
    try:
        _rs_dv, _rs_hv = _dv[0], _hv[0]
    except NameError:
        _rs_dv = _rs_hv = None
    _resampling = {
        "role": "record", "gates": False,
        "development": _prs.resampling_persisted_fields(
            held_returns=dev, trade_returns=_rs_dv, seed=rs.KC4_SEED,
            bars_per_year=bars_per_year, trade_returns_kind="log"),
        "holdout": _prs.resampling_persisted_fields(
            held_returns=held, trade_returns=_rs_hv, seed=rs.KC4_SEED,
            bars_per_year=bars_per_year, trade_returns_kind="log")}
    try:
        from adaptive_apex.research import fill_convention as _fc
        _fill_block = _fc.judged_record(
            series, rs.SINGLE[family], candidate, cost, rs.WARMUP,
            dated[dev_n][0] if len(dated) > dev_n else "~", plan=fill_plan)
        if _sb is not None:
            _fill_block["object_note"] = (
                "the readings are the cited grid point's; the station's own "
                "returns are priced at the same plan")
    except Exception as exc:                            # noqa: BLE001
        _fill_block = {"state": "RAISED", "gates": False,
                       "reason": f"{type(exc).__name__}: {str(exc)[:300]}"}
    # F306 / CL-1315: the judged object's free parameters -- counted, varied,
    # FIXED before registration (no trial holds those) -- recorded, never
    # gating; the reader is complexity_record.profile (R-CL1315 note).
    try:
        from adaptive_apex.research import complexity_record as _cx
        _complexity = _cx.record(
            grid, judged_object=("station" if _sb is not None else "candidate"),
            members=(len(_sb.station.bets) if _sb is not None else 1))
    except Exception as exc:                            # noqa: BLE001
        _complexity = {"state": "RAISED", "gates": False,
                       "reason": f"{type(exc).__name__}: {str(exc)[:300]}"}
    # F303 / CL-1310, CL-1311: a calendar rule's timing luck (the same rule,
    # its calendar lagged k trading days, `timing_luck`) and the judged
    # object's path through each named crisis window (`stress_replay`).
    # Formed after `final`; RECORDS that gate nothing and never raise
    # (research/R-F303-stress-scenarios.md).
    _f303_dev_end = dated[dev_n][0] if len(dated) > dev_n else None
    try:
        from adaptive_apex.research import timing_luck as _tl
        _timing_luck = _tl.reading(
            family=family, interval=interval, series=series,
            step=lambda _s: rs.single_returns({inst_key: _s}, family,
                                              candidate, cost,
                                              fills=_fills),
            first_index=rs.WARMUP, dates=[d for d, _ in dated],
            dev_end_date=_f303_dev_end)
        if _sb is not None:
            _timing_luck["object_note"] = (
                "the cited grid point's rule at the cell's fill plan; the "
                "judged station averages the grid")
    except Exception as exc:                            # noqa: BLE001
        _timing_luck = {"state": "RAISED", "gates": False,
                        "reason": f"{type(exc).__name__}: {str(exc)[:300]}"}
    try:
        from adaptive_apex.research import stress_replay as _sr
        try:
            from adaptive_apex.testing import asset_access as _aa
            _f303_class = _aa.asset_class_of(inst_key)
        except Exception:                               # noqa: BLE001
            _f303_class = None
        _stress_replay = _sr.replay(
            dated=dated, closes=[(b[0], b[1]) for b in series],
            dev_end_date=_f303_dev_end, asset_class=_f303_class)
    except Exception as exc:                            # noqa: BLE001
        _stress_replay = {"state": "RAISED", "gates": False,
                          "reason": f"{type(exc).__name__}: {str(exc)[:300]}"}
    f25 = (cf.initialise_f25(_F25_LEDGER, strategy_id=sid,
                             creation_score=g2.deflated_sharpe if g2 else None,
                             judged_on=run_on)
           if final else {"initialised": False, "note": "not a final pass"})
    row = {
        "batch_id": batch_id, "strategy_id": sid, "family": family,
        "instrument": inst_key, "interval": interval,
        "run_on": run_on,
        "regime_weight_station": _rw_station,    # F11 / CL-782, gates nothing
        "g1_state": g1.state.value,
        "g1_doors": {d.name: d.state.value for d in g1.doors},
        # C8b (2026-09-19): what each door FACED — value, threshold, reason
        # — so the ±1-step replay is computable from the row (C8 ruling).
        "g1_door_values": door_records(g1.doors),
        # F02 / CL-02 (addendum 622): the RETIRED drawdown door's reading —
        # what it would have said, never gating; R-CL-31's evidence.
        "g1_retired_door_values": door_records(g1.retired_doors),
        # F02 / CL-03 (addendum 623): the stale-share door in SHADOW — what
        # it WOULD reject; `gates` is False and nothing below reads it.
        "regime_lag_shadow": lag_shadow,
        # CL-721: the replay's record, never a verdict input (R-L02-1, R-L02-2)
        "paper_replay": _paper_replay,
        # F176 / CL-697: what the sample-size door read, and the holdout-only
        # reading beside it (gates nothing)
        "sample_reading": _sample_reading,
        # F62 / CL-1269 (addendum 1743): which boundary every stage read --
        # the reservation located by DATE, its offset from the recorded
        # index, the rolling cut beside it, and the holdout's share
        "holdout_boundary": _holdout_boundary,
        "door_p": _door_p,
        "kc1_ratio": kc.kc1_ratio,
        "kc1_benchmark_met": kc.kc1_benchmark_met,
        "kc4_spa_p": spa.p_consistent, "kc4_pass": kc4,
        # F302 / CL-1309: the p's Monte Carlo band and, if it straddles, reruns
        "kc4_seed_stability": _kc4_seed,
        # F302 / CL-1307, CL-1308: intervals and trade-order risk, both windows
        "resampling": _resampling,
        # F303 / CL-1310, CL-1311: timing luck and the crisis replay (records)
        "timing_luck": _timing_luck, "stress_replay": _stress_replay,
        # CL-219 (F08): the cross-rule door — what it compared, at what
        # level, which rules it could not see, and whether it decided.
        "kc4_cross_rule": _xr.as_record(),
        "kc4_cross_rule_note": _xr_note,
        "g2_creation_score": g2.deflated_sharpe if g2 else None,
        # F02 / CL-01 (addendum 621): the score RANKS and gates nothing.
        "g2_role": (g2.stamp() if g2 else
                    {"role": None, "gates": False,
                     "reason": "no creation score computed for this cell"}),
        **g3_persisted_fields(g3), "judgement": state,
        # F02 / CL-396 (2026-10-26): g4 was computed on every cell and
        # persisted nowhere; the record now carries every member accounted,
        # each unmeasured one named, and the weight the mean does not rest
        # on. A RECORD: `final` above is already formed and reads none of it.
        **g4_persisted_fields(g4),
        "g4_candidate_split": None if _g4_split is None else _g4_split.as_record(),
        "final_pass": final, "effective_trials": g2_n,
        # F17 / CL-50: which version of the family convention this was built from
        "convention_version": _conv.version,
        # F17 / CL-07: what `effective_trials` and g2 stood on, the inputs a
        # reader needs to re-read the score at another count, and today's cell
        # scope beside it. A row without `g2_scope` was written at cell scope.
        "g2_scope": _g2_pool.get("scope"), "g2_pool": _g2_pool,
        "cell_effective_trials": eff_n,
        "g2_cell_score": g2_cell.deflated_sharpe if g2_cell else None,
        "g2_inputs": ({"sharpe": g2.sharpe, "observations": g2.observations,
                       "skewness": g2.skewness, "kurtosis": g2.kurtosis,
                       "expected_max_sharpe": g2.expected_max_sharpe}
                      if g2 else None),
        # F06 / CL-200: WHICH estimator produced `effective_trials` (R-CL-18
        # requires the choice logged) — `NOMINAL` where the clusterer fell
        # back to the nominal count — and the candidate's own measured
        # cluster, the judge's "F21 final cluster id" (v21 line 59).
        "clustering_method": _tr.cluster_method(clustered),
        "cluster_id": cluster_of.get(cand_key),
        # F12 (CL-51, CL-326; addendum 814): WHICH object the doors judged.
        # `cluster_id` above stays the SPAWNED convention's cluster under
        # either object — it is the batch trial's, and moving it would move
        # the pool's trial accounting; the station's own clusters are below.
        # The station carries its merged members (the bets), each bet's
        # trial count — the clusters its members occupy (ruled) — and how
        # many bets single linkage would have formed instead (B1, reported).
        "judged_object": (_station_record(_sb, cluster_of)
                          if _sb is not None else
                          {"kind": "candidate", "params": dict(candidate)}),
        # CL-140 (a), addendum 642: the REAL read count, never "once"
        "holdout_note": holdout_note_for(_sel_rec),
        # CL-140, addenda 642 and 643: why this read was ALLOWED to happen,
        # what the verdict of record is, and whether the verdict above was
        # clamped to it. Unlike `selection_overfit` beside it, this one
        # GATES — the key says so and the record carries `may_judge`.
        "holdout_discipline": (
            {**discipline.as_record(), "clamped": bool(_clamp_note),
             "clamp_note": _clamp_note}
            if discipline is not None else
            {"decision": "NOT_CONSULTED",
             "may_judge": True, "clamped": False,
             "reason": "no holdout-discipline gate was supplied to this "
                       "call, so no verdict of record was read. This is NOT "
                       "a first read and must not be read as one (CL-140, "
                       "addenda 642 and 643)"}),
        "screening_note": screening_note,
        "f28": f28,
        "regime_weights_in_sample": regime_is,
        "regime_weights_forward": (_forward_regime() or {}).get(sid, {
            "window_kind": "forward", "weights": {},
            "note": "no forward data for a strategy judged this sweep"}),
        "family_fade": fade or {"whole_family_fade": None,
                                "note": "family has no admitted members"},
        "simplicity_gate": simplicity,
        "complexity": _complexity,               # F306 / CL-1315, gates nothing
        "f25": f25,
        # F01 (CL-25..CL-29): PBO/CSCV, Masters' timing permutation, the
        # per-fold signs, and how many times this cell's holdout has been
        # read. Recorded, never gating; `gates` inside it is False.
        "selection_overfit": _sel_rec,
        # F09 / CL-49: what the window DID — recorded; `gates` is False.
        "performance": _performance,
        # F29 / CL-120: WHICH BYTES this verdict stood on — the consumed
        # series' digest, the cache file's published digest and vintage, and
        # how many of this cell's prior reads stood on another vintage.
        # Recorded, never gating; the holdout discipline reads nothing here.
        "data": _data_block,
        # F03 / CL-941, CL-948: what the series this verdict stood on had
        # neutralised at its start (state, block, original values). Recorded,
        # never gating. None: the series was not prepared here.
        "first_block": _FIRST_BLOCK_READINGS.get((inst_key, interval)),
        # F18 / CL-97 (R-CL97-1): the daily bad prints the series had set to
        # the previous close (each with its original value and the 1h day
        # return that refuted it) and the flags left alone, with why.
        # Recorded, never gating. None: the series was not prepared here.
        "print_repair": _PRINT_REPAIR_READINGS.get((inst_key, interval)),
        # CL-476 (R-CL476-1, ledger addendum 1019): the fill this verdict was
        # PRICED at — the plan, bar counts executable and fallback with the
        # reasons — and its sensitivity to the paper twin's next close.
        # Recorded; `gates` is False and nothing above reads it.
        "fill_convention": _fill_block,
        # F14 / R-F14L-3 (PROVISIONAL, ledger 0766b79b): the reader this verdict
        # assumes, its fill offset and that reader's measured arrival. REPORT
        # ONLY: no pass or fail word, `gates` False, nothing reads it.
        "arrival": _arrival_block(inst_key, interval, _fill_block),
        # F88 / CL-298 (RULED, addendum 799): the §E form this verdict was
        # judged under, every field with its value, source and R1 basis, and
        # its shadow assessment. RECORDED; nothing below reads it.
        "form": form_record(family, run_on),
        # F05 / CL-143, CL-47: the candidate's RULED structural mechanism as
        # the judge read it from `family_mechanism` (F24, CL-99) — on the row,
        # where before it reached no store (0 of 5,486 judged rows carried the
        # key, measured 2026-10-17). `None` with its note is a state: no
        # mechanism ruled for this family. Recorded, never gating.
        "mechanism": ({"mechanism": verdict.mechanism,
                       "version": verdict.mechanism_version,
                       "note": verdict.mechanism_note}
                      if verdict is not None else
                      {"mechanism": None, "version": None,
                       "note": "no verdict was formed (CANNOT_EVALUATE before "
                               "the judge), so no mechanism was read"}),
        # F09 / CL-827: WHAT ELSE this verdict stood on — every judge input
        # that can move a door, by identity, and an input NOT supplied named
        # as not supplied. With `data` above and the run's code (the journal's
        # run_start, joined by `record.run_id`) a verdict can be replayed and
        # a disagreement attributed (`research/judged_replay.py`). Recorded;
        # `gates` is False and nothing above reads it.
        "inputs": _jr.inputs_block(
            labels=labels, cost=cost, trips=trips, candidate=candidate,
            interval=interval, bars_per_year=bars_per_year,
            capture_per_trip_bps=capture_per_trip_bps, cost_basis=cost_basis,
            prior_judgements=prior_judgements, discipline=discipline,
            cross_rule=cross_rule, prior_rows=prior_rows,
            judged_object=judged_object, fill_plan=fill_plan,
            fold_select=fold_select, order_charge=order_charge,
            reservation=reservation, labeller=_jr_lab),
        # F01 / CL-1294: the testing components this verdict never saw (rolling
        # walk-forward, sub-period decay; KC5, the plateaus and the durability
        # check as stated absences), built AFTER every door above from values
        # they already hold. Recorded; `gates` is False and nothing above reads
        # it (`research/validation_shadow.py`; its reader `judged_validation`).
        "validation": _vs.block(
            family=family, inst_key=inst_key,
            dev_returns=[r for _, r in dated[:dev_n]],
            anchored=_val_anch, rolling=_val_roll,
            dev_dated=list(dated[:dev_n]),           # F01 / CL-1673: the plateaus
            cpcv=_val_cpcv),                         # F300 / CL-1304: the CPCV paths
    }
    resolve(POOL, batch_id, date=run_on,
            result_summary=(f"{state}; SPA p={spa.p_consistent:.4f} "
                            f"({'p' if kc4 else 'f'}); "
                            f"g2={row['g2_creation_score']}; "
                            f"final {'PASS' if final else 'no'}"
                            + ("; object station" if _sb is not None else ""))[:600],
            cluster_id=cluster_of.get(cand_key))
    return final, row


def _station_record(sb, cluster_of) -> dict:
    """The judged row's `judged_object` block for a station (F12)."""
    rec = sb.station.record()
    counts = _se.bet_trial_counts(sb.station.bets, cluster_of)
    rec["bet_trial_counts"] = [{"bet": list(b), "clusters": list(c),
                                "count": n} for b, c, n in counts]
    rec["single_linkage_bets"] = len(sb.single_linkage_bets)
    rec["complete_linkage_bets"] = len(sb.station.bets)
    return rec


def opening_split_str(tier_record) -> str:
    sp = tier_record.get("opening_split", {})
    return "/".join(f"{int(round(100 * sp.get(t, 0)))}" for t in
                    ("known_known", "known_unknown", "unknown_unknown"))


def effective_run_on(flag_value: str, continuous: bool) -> str:
    """The sweep's orchestration date. One-shot mode: the flag, verbatim
    (reproducible reruns). Continuous mode: the wall-clock day — the same
    carve-out as the refresh block (clock use is ORCHESTRATION: when to
    ask the vendor, never a decision input; cells stay dated by the
    DATA's own last bar). Without this, run_on stayed pinned to the
    launch flag across every hourly re-entry of main(), so the refresh
    refetched a window ENDING at the launch date and the sentinel
    measured staleness against that same pinned day: every daily cache
    froze at 2026-09-01 for ten days while the refresh burned a full
    refetch per sweep (addendum 263)."""
    if not continuous:
        return flag_value
    import datetime as _dt
    return _dt.date.today().isoformat()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    ap.add_argument("--continuous", action="store_true",
                    help="never exit: sweep, sleep, sweep again; cells "
                         "re-key by each instrument's latest bar date, so "
                         "a new data day is a NEW dated question and a "
                         "same-day relaunch re-asks nothing")
    args = ap.parse_args()
    run_on = effective_run_on(args.run_on, args.continuous)
    # F09 / CL-69 and CL-87: ARM the run's journal. Recovery first — any judge
    # an earlier, now-dead run started and never ended is recorded as
    # abandoned (the trial pool's batch stays unresolved, by its own rule) —
    # then `run_start` naming the run before this one. Guarded: the record
    # never stops the loop.
    try:
        _rec = _record()
        if _rec.armed:
            # `--continuous` calls `main()` once per sweep in ONE process:
            # the run is armed once; each later pass is a sweep of that run.
            _rec.event("sweep_start", run_on=run_on)
            raise _lr.AlreadyArmed()
        _rec.install_run_end()
        _ct = None
        try:
            import os as _os
            import psutil as _ps
            _ct = _ps.Process(_os.getpid()).create_time()
        except Exception:                               # noqa: BLE001
            _ct = None
        import hashlib as _hl
        from adaptive_apex.governance.live_root import release_id_here as _rih
        _arm = _rec.arm(argv=sys.argv[1:], create_time=_ct,
                        # CL-244 (addendum 717 ruling 1): the release id, or the
                        # file digest alone in the working tree, as before
                        code=(_rih() + ':' if _rih() else '') + _hl.sha256(pathlib.Path(__file__).read_bytes())
                        .hexdigest()[:16])
        log(f"run record (F09): run {_rec.run_id}; prior run "
            f"{_arm['prior_run_id']}; {_arm['abandoned']} abandoned judge(s) "
            f"recovered into {_lr.EVENTS_BASENAME}")
    except _lr.AlreadyArmed:
        pass
    except Exception as exc:                            # noqa: BLE001
        log(f"run record UNAVAILABLE ({type(exc).__name__}: {exc}); this "
            "run's journal is not written, its progress rows are still stamped")
    universe = yaml.safe_load(
        (REPO / "config" / "instrument_universe.yaml").read_text(
            encoding="utf-8"))
    # The Look->Make bridge (addendum 210): merge the fabric's synced
    # universe — derived from the screened graph — with the operator's
    # hand-ruled file. Hand entries win on any symbol collision; a
    # missing synced file just means the fabric has not written one yet.
    # R-CL244-5 (2026-10-17): the machine-written files live under data/,
    # never config/ (a release's config/ is the commit's frozen copy).
    from adaptive_apex.prospecting import universe_files as _UF
    synced_path = _UF.machine_path(_UF.SYNCED, REPO)
    if synced_path.exists():
        from adaptive_apex.prospecting.creation_universe_sync import (
            merge_universes)
        synced = yaml.safe_load(synced_path.read_text(encoding="utf-8"))
        if synced:
            universe = merge_universes(universe, synced)
    # Catalogue-discovered instruments (addendum 231) merge UNDER both:
    # hand file wins, then the crypto sync, then discovery — the same
    # precedence the fabric applies.
    discovered_path = _UF.machine_path(_UF.DISCOVERED, REPO)
    if discovered_path.exists():
        from adaptive_apex.prospecting.creation_universe_sync import (
            merge_universes as _mu)
        discovered = yaml.safe_load(
            discovered_path.read_text(encoding="utf-8"))
        if discovered:
            universe = _mu(universe, discovered)
    # F04: the merged universe, for the low-volatility ranking's PASS peers.
    global _F04_UNIVERSE
    _F04_UNIVERSE = universe
    done = progress_done()
    pool_ids = {t.trial_id for t in read(POOL)}
    # F11 / CL-782: a strategy's nested regime-weight trial is
    # `<sid>-NESTED`. Like its pilot, it is not another strategy.
    n_next = 1 + sum(1 for t in pool_ids
                     if t.startswith("S-BG-") and "-PILOT" not in t
                     and not t.endswith("-NESTED"))

    # F14 / CL-10, CL-214: the aux feeds the F04 families read had no
    # producer; each is refreshed here when its newest date is a day old,
    # into data/aux (the artifacts originals stay frozen). Orchestration
    # clock; a failed producer is a recorded row, never a stopped sweep.
    try:
        from adaptive_apex.data_vendors import aux_feeds as _AF
        from adaptive_apex.data_vendors import fetch_memory as _fm
        for _r in _AF.refresh_due(str(REPO), _fm.orchestration_now()):
            if _r.get("due"):
                log(f"aux feed {_r['feed']}: {_r['why']} -> "
                    + ("ok" if _r.get("ok") else _r.get("error", "?")))
    except Exception as exc:                            # noqa: BLE001
        log(f"aux feed refresh unavailable: {type(exc).__name__}: {exc}")
    # F14 / CL-552: the identity gate's reference ages by the day, at this same edge
    try:
        from adaptive_apex.data_vendors import kraken_reference as _KR
        _kr = _KR.refresh_due(str(REPO), run_on)
        if _kr.get("due"):
            log(f"venue reference: {_kr.get('age_days')}d old -> "
                + (f"{_kr.get('prices')} prices" if _kr.get("ok") else _kr.get("error", "?")))
            _REF_CACHE.clear()
    except Exception as exc:                            # noqa: BLE001
        log(f"venue reference refresh unavailable: {type(exc).__name__}: {exc}")

    hunt = yaml.safe_load(HUNT_CONFIG.read_text(encoding="utf-8")) \
        if HUNT_CONFIG.exists() else {}
    hunt_ivs = hunt.get("intervals", {})
    toll_multiple = float(hunt.get("min_capture_toll_multiple") or 1.0)
    max_trips_yr = hunt.get("max_trips_per_year")
    reask_floor = int(hunt.get("reask_min_new_bars") or 21)
    classes = list(universe)
    # every (instrument, interval) pair is its own round-robin cell —
    # the walk interleaves timeframes the same way it interleaves
    # classes (operator directive 2026-09-01: hunt ALL timeframes)
    # F131 / CL-1179 (R-CL1179-1 O1', PROVISIONAL): each class's bar sizes from their one
    # reader, which refuses BY NAME a size the config excludes (1w, 1mo, with their evidence)
    # or `get_bars` does not serve; every refusal is logged, never dropped silently.
    from adaptive_apex.research.hunt_intervals import class_intervals as _class_ivs
    _ivs = {c: _class_ivs(hunt, c) for c in classes}
    for _why in sorted({w for _, ws in _ivs.values() for w in ws}):
        log(f"hunt interval {_why}")
    queues = {c: [dict(spec, _iv=iv)
                  for spec in universe[c]
                  for iv in _ivs[c][0]]
              for c in classes}
    # The ATTENTION half of Look->Make (addendum 225): cells whose
    # instrument sits in the fabric's CURRENT targeting table move to
    # the front of their class queue, ranked by the table's own index —
    # a reordering, never a filter (coverage, timeframes, reask floors
    # and every gate untouched). Re-read each pass, so attention follows
    # the fabric. Before this, the table had no consumer on the Make
    # side: 2 of 86 instruments tried in four days were table rows
    # (measured 2026-09-09; the health replay's 20-of-21 finding).
    # F336 / CL-1416 (R-CL1416-1 Q1 = B, addendum 1757; PROVISIONAL): the
    # SOURCE half. Creation is bound to the table ONLY when its mode is
    # `sole_source` with a `cutover_ref` (the pre-registered comparison, Q3).
    # In shadow, the table reorders and filters nothing. Read each pass and
    # logged each pass, so a cutover or a rollback shows in bg_run.log.
    from adaptive_apex.prospecting.creation_universe_sync import (
        attention_order, bind_to_table, load_targeting_view, source_binding)
    _tview = load_targeting_view(
        str(REPO / "data" / "prospecting" / "targeting_table.json"))
    _trows = _tview["rows"]
    _bind, _bind_why = source_binding(_tview)
    if _bind:
        _dropped = {}
        for c in classes:
            queues[c], _d = bind_to_table(queues[c], _trows)
            if _d:
                _dropped[c] = _d
        log(f"source binding: {_bind_why}; dropped {sum(_dropped.values())} "
            f"cell(s) across {sorted(_dropped)}")
    else:
        log(f"source binding: {_bind_why}")
    _fronted = {}
    for c in classes:
        queues[c], _n = attention_order(queues[c], _trows)
        if _n:
            _fronted[c] = _n
    if _fronted:
        log(f"attention handoff: {sum(_fronted.values())} cell(s) "
            f"front-loaded from the targeting table ({len(_trows)} rows) "
            f"across {sorted(_fronted)}")
    # R-CL-30 (item 14 S2, C13): the spawner consumes P-R38 stamps — a
    # stable reorder of each class queue by the stamp prior. NEVER a
    # filter; the judge never sees it. Near-inert while 63 of 64 table
    # rows carry UNMEASURED labels, and that is recorded.
    # F283 / CL-1443 (R-CL1443-1 O2r, PROVISIONAL): P-R40's class weights
    # are read whole here and multiply each STAMPED cell's prior; absent or
    # unreadable reads every class at 1.0, with the reason logged.
    _cw, _cw_why = cf.read_class_weights(
        REPO / "data" / "prospecting" / "stamp_weights.json")
    log(f"stamp class weights (P-R40, CL-1443): {_cw_why}")
    _moved, _labels = 0, {}
    for c in classes:
        queues[c], _m, _l = cf.prior_order(queues[c], _trows,
                                           class_weights=_cw)
        _moved += _m
        for k, v in _l.items():
            _labels[k] = _labels.get(k, 0) + v
    log(f"stamp priors (R-CL-30): {_moved} cell(s) moved; labels {_labels}")
    # R-A + P-R37 (build order line 6): the sweep's BUDGET across arms.
    # A cap per arm per pass; a deferred cell is never marked, so it is
    # picked up on the next pass — nothing is filtered, only moved in
    # time. Quota cells are exempt (charged to the KU+UU share).
    try:
        _plan, _cap_by_arm, _quota_pending, _bucket_of = hunt_plan(queues, run_on)
    except Exception as exc:
        log(f"hunt allocation UNAVAILABLE ({type(exc).__name__}: {exc}); "
            "this sweep runs UNCAPPED, as before line 6")
        _plan, _cap_by_arm, _quota_pending, _bucket_of = None, {}, set(), {}
    _run_by_arm, _deferred_by_arm, _quota_spent = {}, {}, []
    # F07 / R-CL475-1 (addendum 1024): an intraday instrument whose arm has
    # spent this sweep's cells is not prepared (`sweep_preparation`), so the
    # gate record must not depend on preparation to stay whole: the previous
    # file is carried in under this process's records, each flagged with the
    # day it was last gated. Guarded: a failure carries nothing and says so.
    from adaptive_apex.research import sweep_preparation as _swp
    _skipped_by_arm = {}
    try:
        try:
            _prev_gate = json.loads((STATE / "bg_data_gate.json").read_text(encoding="utf-8"))
        except FileNotFoundError:
            _prev_gate = {}
        _carried = _swp.carry_in(_GATE_RECORDS, _prev_gate)
        log(f"gate records (R-CL475-1): {len(_GATE_RECORDS)} held at sweep start, "
            f"{_carried} carried in from the file")
    except Exception as exc:                                # noqa: BLE001
        log(f"gate records carry-in FAILED ({type(exc).__name__}: {exc}); "
            "records not re-measured this sweep may be absent from the file")
    # F07 / CL-53: the plan's per-tier caps, spent by `ha.tier_admit`.
    _tier_caps = ({a: v.get("tier_cells", {}) for a, v in _plan["arms"].items()}
                  if _plan else None)
    _tier_state, _deferred_by_tier = ha.new_tier_state(), {}
    # F08 / CL-975 (R-CL975-1, PROVISIONAL, no adoption act): the stage-head
    # queue A/B. Each capped arm's instruments are split for the A/B's life;
    # each half spends half the cap. The control half runs in the present
    # order in the walk below; the treatment half is walked after it, cell by
    # cell, in the stage head's probability-proportional draw.
    from adaptive_apex.research import queue_ab as _qab
    _AB = (_qab.SweepAB(_cap_by_arm, _tier_caps)
           if (_qab.ENABLED and _cap_by_arm) else None)
    _ab_treatment: list = []          # (spec, cls) of treatment-half instruments
    # F17 / CL-50 (R-CL50-1, addendum 1075): this sweep's share of the yearly
    # check on the conventions, at most one family, a whole-family fade first. It
    # writes its own record and, on a new proposal, one trial; it changes no
    # convention. Guarded: it may never take a sweep down.
    try:
        # a family whose candidate is scoped per cell has no one book point to check
        from adaptive_apex.research.family_scope import F04_FAMILIES as _conv_skip
        _cv_row = _fc_record.step(
            repo=REPO, run_on=run_on, grids=rs.GRIDS, single=rs.SINGLE,
            warmup=rs.WARMUP, pool_path=POOL,
            record_path=STATE / _fc_record.RECORD_NAME, fade=_fade_report(),
            versions=_conventions(run_on), skip=_conv_skip)
        if _cv_row:
            log(f"convention check: {_cv_row['family']} ({_cv_row['trigger']}) "
                f"{_cv_row.get('state')} t={_cv_row.get('t')}")
    except Exception as exc:                            # noqa: BLE001
        log(f"convention check UNAVAILABLE ({type(exc).__name__}: {exc})")
    # F15 (CL-74, CL-75): the premium stage for this pass. Guarded.
    global _PREMIUM
    try:
        from adaptive_apex.research.premium_stage import PremiumStage
        from adaptive_apex.research import cell_cost as _cc_needs
        from adaptive_apex.research import basket_hold as _basket_hold
        from adaptive_apex.prospecting.kraken_listing_feed import CACHE_PATH as _kraken_cache
        try:
            _cutv = json.loads((REPO / "data" / "prospecting" / "bucket_cut_v1.json"
                                ).read_text(encoding="utf-8")).get("version", "")
        except Exception:
            _cutv = ""
        _PREMIUM = PremiumStage(pool_path=POOL, passes_path=PASSES,
                                failures_path=FAILURES, bucket_record=BUCKET_RECORD,
                                run_on=run_on, seed=SEED, bucket_of=_bucket_of,
                                cut_version=_cutv, log=log,
                                held_book_fn=_held_book,
                                g4_clocks_fn=_g4_daily_clocks,
                                # F10 / CL-503: a hold pass T2 cannot price
                                # names its registration, as a timing pass does
                                needs_path=STATE / _cc_needs.REGISTRATION_NEEDS_BASENAME,
                                # F09 / CL-502: a hold judgement is journaled
                                # and its row carries `record`, as a timing one
                                record_fn=_record,
                                # F115 / CL-401 (R-CL401-1 (7), (3''), addendum
                                # 1588): a bucket is reduced to its largest
                                # tradeable same-requirement group before the
                                # verdict, Kraken's pairs read from the feed's cache
                                requirements=_basket_hold.Requirements.from_cache(
                                    REPO / _kraken_cache))
    except Exception as exc:
        _PREMIUM = None
        log(f"premium stage UNAVAILABLE ({type(exc).__name__}: {exc}); this "
            "sweep runs without the hold route, as before F15")
    # Build order line 8 (item 5): the prediction seam for THIS pass —
    # the predictor is fitted from the record as it stands NOW, before any
    # cell of this pass runs, so no cell's outcome can inform its own
    # expectation (§25: registered before, never after). One `fitted` row
    # per pass carries the snapshot every registration cites.
    global _PRED_SEAM
    try:
        _PRED_SEAM = cp.CellPredictionSeam(
            PRED_RECORD, cp.fit_from_repo(REPO), run_on=run_on,
            tick_ordinal=(_plan or {}).get("tick_ordinal"))
        log(f"cell predictions (item 5): fitted from "
            f"{_PRED_SEAM.predictor.fitted_from}; record {PRED_RECORD.name}")
    except Exception as exc:
        _PRED_SEAM = None
        log(f"cell predictions UNAVAILABLE ({type(exc).__name__}: {exc}); "
            "this sweep runs UNPREDICTED, as before line 8")
    # F176 / CL-697 (RULED f5c169cc): close every earlier ISO week's judged
    # batch under BHY at q 0.05 BEFORE this pass judges anything; promoted
    # passes reach PASSES only here. Fail-safe: a close that cannot run
    # leaves its passes PENDING (read as passes by the holdout discipline),
    # never promoted, and says so.
    try:
        from adaptive_apex.research import batch_control as _bc
        from adaptive_apex.research import cell_cost as _ccm

        def _rows(p):
            if not p.exists():
                return []
            out = []
            for _l in _jsonl_rows.lines(
                    p.read_text(encoding="utf-8").splitlines()):
                if _l.strip():
                    try:
                        out.append(json.loads(_l))
                    except ValueError:
                        pass
            return out
        _due = _bc.close_due(run_on=run_on, pending=_rows(PENDING),
                             passes=_rows(PASSES), failures=_rows(FAILURES),
                             controls=_rows(BATCH_CONTROL))
        for _wc in _due.closes:
            STATE.mkdir(parents=True, exist_ok=True)
            # one record per open and per write (F98 / CL-336: a kill
            # mid-close leaves whole rows; the unresolved rest re-close)
            for _store, _r in ([(PASSES, _r) for _r in _wc.promoted]
                               + [(FAILURES, _r) for _r in _wc.refused]):
                with open_append(_store, "a", encoding="utf-8") as fh:
                    fh.write(json.dumps(_r, ensure_ascii=False) + "\n")
            for _r in _wc.promoted:
                # F10 / CL-06's registration need, on the PROMOTED pass
                _need = _ccm.registration_need(
                    run_on=run_on, instrument=_r.get("instrument"),
                    interval=_r.get("interval"),
                    strategy_id=_r.get("strategy_id"),
                    family=_r.get("family"),
                    source=_r.get("batch_cost_source"),
                    basis=_r.get("batch_cost_basis"))
                if _need is not None:
                    with open_append(STATE / _ccm.REGISTRATION_NEEDS_BASENAME,
                            "a", encoding="utf-8") as fh:
                        fh.write(json.dumps(_need, ensure_ascii=False) + "\n")
            with open_append(BATCH_CONTROL, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(_wc.record(closed_on=run_on),
                                    ensure_ascii=False) + "\n")
            log(f"batch control {_wc.week}: {_wc.control.summary()}; "
                f"{len(_wc.promoted)} promoted, {len(_wc.refused)} refused")
        # QUARANTINE (CL-697 (b), CL-759; ruled 389323d5): a judgement dated
        # into a closed week is never evidence. Its pending copy is REFUSED_LATE
        # to FAILURES, every late row is named once beside the week records,
        # and its cell goes on the re-judge list for one fresh on-time look.
        for _r in _due.quarantined:
            STATE.mkdir(parents=True, exist_ok=True)
            with open_append(FAILURES, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(_r, ensure_ascii=False) + "\n")
        for _r in _due.rejudge:
            with open_append((STATE / _bc.REJUDGE_BASENAME), "a", encoding="utf-8") as fh:
                fh.write(json.dumps(_r, ensure_ascii=False) + "\n")
        if _due.quarantine_record is not None:
            with open_append(BATCH_CONTROL, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(_due.quarantine_record, ensure_ascii=False)
                         + "\n")
            log(f"batch control: {len(_due.quarantine_record['quarantined'])} "
                "row(s) judged into a closed week QUARANTINED (never evidence; "
                "cell queued for one fresh judgement)")
        # F176 / CL-697 part 2: the list is READ. Each open entry's cell is
        # admitted once by `run_cell_pipeline`, under its own key, as an
        # ordinary on-time judgement (389323d5).
        global _REJUDGE
        _REJUDGE = _bc.open_rejudges(_rows(STATE / _bc.REJUDGE_BASENAME))
        if _REJUDGE:
            log(f"re-judge list: {len(_REJUDGE)} cell(s) open for one fresh "
                "judgement")
    except Exception as exc:                            # noqa: BLE001
        log(f"batch control UNAVAILABLE ({type(exc).__name__}: {exc}); "
            "pending passes stay PENDING, none promoted")
    # F176 / CL-697 part 2b (R-2, RULED c1703b0e): both ruled baskets are
    # REFUSED at KC, recorded and never judged. Each basket trial (one per
    # member set) is appended once, with its members' costs at N/B; nothing
    # here reaches a judge. Fail-safe: a refusal that cannot be recorded is
    # logged, and no basket is judged either way.
    try:
        from datetime import date as _bdate
        from adaptive_apex.research import basket_lane as _bl
        _bl_store = STATE / _bl.REFUSALS_BASENAME
        _bl_seen = []
        if _bl_store.exists():
            for _l in _jsonl_rows.lines(
                    _bl_store.read_text(encoding="utf-8").splitlines()):
                if _l.strip():
                    try:
                        _bl_seen.append(json.loads(_l))
                    except ValueError:
                        pass
        _bl_due = _bl.refusals_due(
            on=_bdate.fromisoformat(str(run_on)),
            universe_rows=_bl.universe_rows_from(REPO), recorded=_bl_seen)
        for _br in _bl_due:
            STATE.mkdir(parents=True, exist_ok=True)
            # one record per open and per write (F98 / CL-336)
            with open_append(_bl_store, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(_br, ensure_ascii=False) + "\n")
            log(f"basket lane: {_br['lane']} {_br['members']} "
                f"{_br['state']} ({_br['trial_key']}); never judged")
    except Exception as exc:                            # noqa: BLE001
        log(f"basket lane refusals UNAVAILABLE ({type(exc).__name__}: {exc}); "
            "no basket is judged either way")
    idx = {c: 0 for c in classes}
    cells_run = 0

    while any(idx[c] < len(queues[c]) for c in classes):
        for cls in classes:
            if idx[cls] >= len(queues[cls]):
                continue
            spec = queues[cls][idx[cls]]
            idx[cls] += 1
            _iv_s = str(spec.get("_iv", "1d"))
            _arm_s = ha.arm_of(str(spec["symbol"]), _iv_s)
            # F08 / CL-975: which half's counters this instrument spends.
            _half = (_AB.half(str(spec["symbol"]), _arm_s)
                     if _AB is not None else None)
            if _half == _qab.TREATMENT and _PRED_SEAM is not None:
                _ab_treatment.append((spec, cls))
                continue          # walked after this loop, in draw order
            if _half is not None:
                _h_run, _h_cap = _AB.run[_half], _AB.cap[_half]
                _h_def = _AB.deferred[_half]
                _h_tcaps = (_AB.tier_caps[_half]
                            if _AB.tier_caps is not None else None)
                _h_tstate = _AB.tier_state[_half]
                _h_dtier = _AB.deferred_by_tier[_half]
            else:
                _h_run, _h_cap, _h_def = _run_by_arm, _cap_by_arm, _deferred_by_arm
                _h_tcaps, _h_tstate, _h_dtier = (_tier_caps, _tier_state,
                                                 _deferred_by_tier)
            _prep, _ = _swp.should_prepare(
                interval=_iv_s, arm=_arm_s, run_by_arm=_h_run,
                cap_by_arm=_h_cap,
                quota_ok=_swp.quota_candidate(
                    str(spec["symbol"]), bucket_of=_bucket_of,
                    quota_pending=_quota_pending, quota_member=_QUOTA_MEMBER))
            if not _prep:
                _skipped_by_arm[_arm_s] = _skipped_by_arm.get(_arm_s, 0) + 1
                continue          # not prepared, NOT marked: next sweep
            cell_ctx = prepare_instrument(
                spec, cls=cls, args=args, run_on=run_on, hunt_ivs=hunt_ivs)
            if cell_ctx is None:
                continue
            _premium_observe(cell_ctx)
            n_next, cells_run = run_cell_pipeline(
                cell_ctx,
                args=args, run_on=run_on, done=done, pool_ids=pool_ids,
                n_next=n_next, cells_run=cells_run, reask_floor=reask_floor,
                toll_multiple=toll_multiple, max_trips_yr=max_trips_yr,
                _bucket_of=_bucket_of, _quota_pending=_quota_pending,
                _quota_spent=_quota_spent, _run_by_arm=_h_run,
                _cap_by_arm=_h_cap, _deferred_by_arm=_h_def,
                _tier_caps=_h_tcaps, _tier_state=_h_tstate,
                _deferred_by_tier=_h_dtier)
            done.add(f"{cell_ctx.sym}|*")

    # F08 / CL-975 (R-CL975-1, PROVISIONAL): the TREATMENT half, cell-major.
    # Every (instrument, family) cell of the half is keyed by the stage
    # head's P(judged) with a seeded Gumbel draw (probability-proportional,
    # without replacement, the gate's draw); the cells are walked high key
    # first and each runs through the same pipeline, the same gates and the
    # same tier admission, against the half's own cap. Skipping a cell the
    # pipeline finds ineligible and taking the next key IS the draw over the
    # eligible set. An instrument is prepared only when one of its cells is
    # reached, as before (the preparation-cost rule, sweep_preparation).
    if _AB is not None and _ab_treatment:
        try:
            n_next, cells_run = _ab_treatment_walk(
                _AB, _ab_treatment, args=args, run_on=run_on,
                hunt_ivs=hunt_ivs, done=done, pool_ids=pool_ids,
                n_next=n_next, cells_run=cells_run, reask_floor=reask_floor,
                toll_multiple=toll_multiple, max_trips_yr=max_trips_yr,
                _bucket_of=_bucket_of, _quota_pending=_quota_pending,
                _quota_spent=_quota_spent)
        except Exception as exc:                            # noqa: BLE001
            log(f"queue A/B treatment walk FAILED ({type(exc).__name__}: "
                f"{exc}); the treatment half ran no further cells this sweep"[:300])
    if _AB is not None:
        _run_by_arm = _AB.merged_run(_run_by_arm)
        _deferred_by_arm = _AB.merged_deferred(_deferred_by_arm)
        _tier_state = _AB.merged_tier_state(_tier_state)
        _deferred_by_tier = _AB.merged_deferred_by_tier(_deferred_by_tier)

    # F15: the bucket verdicts of this pass, and the stage's one line.
    if _PREMIUM is not None:
        try:
            _bv_rows = _PREMIUM.sweep_end()
            log(_PREMIUM.line() + f"; bucket verdicts {[r['verdict'] for r in _bv_rows]}")
        except Exception as exc:                            # noqa: BLE001
            log(f"premium stage sweep end: {type(exc).__name__}: {exc}"[:240])

    # F14 / CL-66: what the fetch memory parked, paused and deferred this
    # sweep — every deferral is counted here, so nothing is thinned silently.
    try:
        from adaptive_apex.data_vendors import fetch_memory as _fm
        log(_fm.shared(str(REPO)).line())
    except Exception as exc:                            # noqa: BLE001
        log(f"fetch memory line unavailable: {type(exc).__name__}: {exc}")

    # Sweep-end learning records (item 14 S2). Guarded: a record never
    # breaks the sweep, and a failure is written as such.
    try:
        if _plan is not None:
            ha.append(HUNT_PLANS, {
                "kind": "sweep_end", "run_on": run_on,
                "tick_ordinal": _plan["tick_ordinal"], "phase": _plan["phase"],
                "run_by_arm": _run_by_arm, "deferred_by_arm": _deferred_by_arm,
                "run_by_tier": _tier_state, "deferred_by_tier": _deferred_by_tier,
                "quota_spent": _quota_spent,
                "not_prepared_by_arm": _skipped_by_arm,
                "not_prepared_policy": _swp.SKIP_POLICY,
                # F08 / CL-975: what each half spent (R-CL975-1, provisional)
                "queue_ab": (_AB.record(predicted=_PRED_SEAM is not None)
                             if _AB is not None else None),
                # F283 / CL-1652 (addendum 2039): the control's spend this
                # sweep; `truncated` > 0 says the walk order touched the sample
                "control": {k: _CONTROL.get(k) for k in
                            ("share", "cells", "p", "run", "truncated", "seed")},
                "note": "deferred cells were not marked; they are eligible "
                        "on the next pass"})
            log(f"hunt allocation sweep end: run {_run_by_arm}; deferred "
                f"{_deferred_by_arm}; quota spent {_quota_spent}; not "
                f"prepared {_skipped_by_arm}")
    except Exception as exc:
        log(f"hunt allocation sweep-end record failed: {type(exc).__name__}: {exc}")
    # Item 5: the pass's campaign row — resolved count, OPEN registrations
    # (a cell that raised mid-run leaves one; the nightly reads it), skill
    # per head against the pool, §25 class tally. Guarded.
    try:
        if _PRED_SEAM is not None:
            _camp = _PRED_SEAM.sweep_summary(
                run_on=run_on,
                tick_ordinal=(_plan or {}).get("tick_ordinal"))
            log(f"cell predictions sweep end: resolved {_camp['resolved']}, "
                f"open {_camp['open']}, skill {_camp['skill']}, "
                f"stage classes {_camp['classes'].get('stage')}")
    except Exception as exc:
        log(f"cell predictions sweep-end record failed: {type(exc).__name__}: {exc}")
    # Item 3 (build order line 9, 2026-09-19): the shadow-proposal seam.
    # From the loop's OWN measurements — the funnel as of this run and
    # this sweep's plan — resolve every proposal whose horizon this run
    # reached (offered to the A4 gate: REFUSED at A1, recorded), then
    # raise what the evidence supports (a D7 Stage-1 universe response,
    # only when STARVING), else write why nothing was raised. Applies
    # nothing: the human act is scripts/proposal_decide.py. Guarded.
    try:
        from adaptive_apex.health.creation_funnel import (
            measure_creation_funnel as _mcf)
        from adaptive_apex.research import shadow_proposals as spx
        _funnel = _mcf(str(REPO), run_on)
        _seam = spx.ShadowProposalSeam(
            REPO / spx.RECORD_REL, root=REPO, run_on=run_on,
            tick_ordinal=(_plan or {}).get("tick_ordinal"))
        _sc = _seam.step(funnel=_funnel, plan=_plan, hunt_config=hunt)
        log(f"shadow proposals (item 3): raised now {_sc['raised_now']}, "
            f"resolved now {_sc['resolved_now']}, totals {_sc['totals']}")
    except Exception as exc:
        log(f"shadow proposals sweep-end record failed: {type(exc).__name__}: {exc}")
    # F32 / CL-195, CL-733: D7's REGIME-threshold class, the second Stage-1
    # adaptation class, swept once per run day (`sweep_once` refuses a day the
    # record already holds, so `--continuous` does not repeat it). Its series
    # are the regime loop's own universe through the ruled data layer. Applies
    # nothing (authority A1). Guarded: a failure is a log line, never a stopped sweep.
    try:
        from adaptive_apex.research import regime_proposals as _rpx
        from scripts.regime_loop import PAIRS as _RL_PAIRS
        _rp = _rpx.sweep_once(REPO / _rpx.RECORD_REL, run_on=run_on,
                              instruments=sorted(set(_RL_PAIRS.values())))
        if _rp["skipped"]:
            log(f"regime proposals: {_rp['why']} ({_rp['run_on']})")
        else:
            _rc = _rp["campaign"]
            log(f"regime proposals: raised now {_rc['raised_now']}, resolved now "
                f"{_rc['resolved_now']}, awaiting bars {_rc.get('awaiting_bars_now')}, "
                f"series missing {_rp['missing']}, totals {_rc['totals']}")
    except Exception as exc:
        log(f"regime proposals sweep-end record failed: {type(exc).__name__}: {exc}")
    # `F43 CR-TRUSTED-PREFIX` (fault `CL-142`): what R-TB-4 actually did this
    # sweep, folded. The line says what the rule could not REACH as a count
    # per state, never as a silence — a sweep in which the rule reached
    # nothing and one in which it reached everything and excluded nothing are
    # different runs, and this tells them apart. Guarded: a record never
    # breaks the sweep.
    try:
        if _TRUSTED_READINGS:
            # The store holds the RECORDED form, not the readings: a reading
            # carries `kept`, and retaining those across a `--continuous`
            # sweep would hold every bar the loop had loaded.
            _tf = tsx.fold(_TRUSTED_READINGS.values())
            log(tsx.line(_tf, run_on))
            STATE.mkdir(parents=True, exist_ok=True)
            from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
            _dr.write_text(STATE / "bg_trusted_prefix.json", json.dumps({"run_on": run_on, "fold": _tf,
                            "readings": _TRUSTED_READINGS},
                           indent=1, sort_keys=True), encoding="utf-8")
    except Exception as exc:
        log(f"trusted-prefix sweep-end record failed: {type(exc).__name__}: {exc}")
    try:
        STATE.mkdir(parents=True, exist_ok=True)
        from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
        _swp.stamp_out(_GATE_RECORDS, run_on)   # R-CL475-1: date this sweep's measurements
        _dr.write_text(STATE / "bg_data_gate.json", json.dumps({"run_on": run_on, "records": _GATE_RECORDS},
                       indent=1, sort_keys=True), encoding="utf-8")
        _tier = cf.tier_rerule(cf._jsonl(PROGRESS))
        _tier["run_on"] = run_on
        # F07 / R-CL48-1: the decision history and the switchback's sweep rows
        # are CARRIED forward (this file is rewritten each sweep), and this
        # sweep's row is added while a switchback runs.
        try:
            _old = json.loads((STATE / "bg_tier_rerule.json").read_text(encoding="utf-8"))
        except Exception:                                   # noqa: BLE001
            _old = {}
        _tier["decisions"] = list(_old.get("decisions", []))
        _tier["sweeps"] = list(_old.get("sweeps", []))
        _tsw = (_plan or {}).get("tier_switchback") or {}
        if _plan is not None and _tsw.get("switchback_arm"):
            _new_rows = cf._jsonl(PROGRESS)[int(_plan.get("progress_rows_at_start", 0)):]
            _ns, _nk, _ = cf.tier_counts(_new_rows)
            _tier["sweeps"].append({
                "phase": _plan["phase"], "tick_ordinal": _plan["tick_ordinal"],
                "since": _tsw.get("since"), "arm": _tsw["switchback_arm"],
                "run_split": _tsw.get("run_split"),
                "tries": sum(_ns.values()), "survived": sum(_nk.values()),
                "by_tier": {"tries": _ns, "survived": _nk}})
        from adaptive_apex.research import tier_budget as _tb
        _tier["split_in_force"] = _tb.current_split(_tier["decisions"])
        _tier["switchback_reading"] = (
            _tb.assess(**{a: {"tries": sum(int(r.get("tries", 0)) for r in _tier["sweeps"]
                                           if r.get("arm") == a and r.get("since") == _tsw.get("since")),
                              "survived": sum(int(r.get("survived", 0)) for r in _tier["sweeps"]
                                              if r.get("arm") == a and r.get("since") == _tsw.get("since"))}
                          for a in ("applied", "baseline")})
            if _tsw.get("since") else
            {"reading": "NO SPLIT APPLIED",
             "reason": "the opening split is in force; nothing to assess"})
        from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
        _dr.write_text(STATE / "bg_tier_rerule.json", json.dumps(_tier, indent=1), encoding="utf-8")
        log(f"tier budget (R-CL-14): opening {opening_split_str(_tier)}; "
            + (f"re-ruling REFUSED: {_tier['refused'][:90]}"
               if _tier.get("refused") else
               f"re-ruled {_tier.get('re_ruled_split')} (recorded, not applied)"))
    except Exception as exc:
        log(f"sweep-end learning records failed: {type(exc).__name__}: {exc}")
    # Lineage probe (addendum 210): one coarse record per sweep so the
    # S-R5 measured graph sees this loop's reads and writes. Guarded —
    # can never break the sweep.
    try:
        from adaptive_apex.health.lineage_probe import (
            CREATION_READS, CREATION_WRITES, record_cycle)
        record_cycle("creation.loop", run_on, CREATION_READS,
                     CREATION_WRITES)
    except Exception:
        pass

    if not args.continuous:
        log(f"\nsweep complete: {cells_run} cells run this pass, no "
            "further pass found")
        sys.exit(2)
    log(f"\nsweep pass complete: {cells_run} cells run; sleeping, then "
        "sweeping again on whatever new data days have arrived")




# --------------------------------------------------------------- the stages
#: `L13 CR-SWEEP-STAGES` (fault `CL-19`, benchmark class `K18`). What crosses
#: the PROLOGUE -> CELL seam, and nothing else.
#:
#: MEASURED, not chosen: `scripts/measure_loop_main_stages.py` found 19 locals
#: crossing this one seam, 15 of them written on the prologue side and read
#: only on the cell side. That one-way flow is why the carrier is FROZEN — a
#: stage that cannot write back cannot be the K18 defect. `cost_band` is the
#: single rename (`_cost_band` is a local spelling, not a field name); every
#: other field keeps the name it had as a local, so the moved body reads
#: unchanged and the text-reading checks still find their literals.
#:
#: Why a dataclass and not a dict: the field list IS the declaration of what
#: a stage depends on, which is the thing `CL-19` says does not exist. A dict
#: would carry the same values and declare nothing.
class InstrumentCell(NamedTuple):
    """One instrument at one interval, prepared and gated, ready for cells.

    A `NamedTuple` AND NOT A FROZEN DATACLASS, and the reason is measured.
    This module carries `from __future__ import annotations`, and nineteen
    estate tests load it with `spec_from_file_location` + `exec_module`
    WITHOUT registering it in `sys.modules` (for example
    `tests/test_hunt_floor_interval_aware.py::_loop`). Under exactly that
    combination `@dataclass` raises at import time —
    `AttributeError: 'NoneType' object has no attribute '__dict__'` out of
    `dataclasses.py`, because it resolves string annotations through
    `sys.modules[cls.__module__]`, which is absent. The first build of this
    carrier WAS a frozen dataclass and it took 19 tests red; the four
    carriers were then measured against that loader rather than argued
    about. `NamedTuple` loads, is immutable, and still declares its fields
    and their types, which is the whole point of the carrier: the field
    list IS the statement of what a stage depends on.

    THE RULE THIS LEAVES BEHIND: do not add a dataclass to this file.
    `tests/test_sweep_stages.py` pins the import under that loader.
    """

    sym: str
    hunt_iv: str
    series: List[Tuple[str, float]]
    labels: Dict[str, str]
    data_date: str
    cell_run_on: str
    cost: float
    cost_source: str
    cost_basis: str
    cost_band: Any
    screening_note: str
    #: F03: station 1's instrument-level answer, read by the per-cell
    #: shortfalls (fields, park line, variant cap). None = not gated by F03.
    f03: Any = None
    #: F10 / CL-802: the cost block's `measured_on` where (and only where)
    #: the block supports a band, i.e. a venue measurement with a width.
    #: "" = no measured band: no park can record a basis, no relook fires.
    cost_measured_on: str = ""

# ---------------------------------------------------------------- F04 gate
#: F04 (2026-10-13): the merged universe `main()` built this sweep, for the
#: low-volatility ranking's Sharia-PASS peers. None outside `main()` (a test
#: driving `run_cell_pipeline` directly): the ranking then has no peers and
#: reads out of scope, never a guessed peer set.
_F04_UNIVERSE = None
_F04_STATE: dict = {}


def _f04_state(run_on: str):
    """Once per sweep date: the theme plan and the scope context, with the
    sweep's series registered into the library's auxiliary store."""
    st = _F04_STATE.get(run_on)
    if st is not None:
        return st
    try:
        st = _F04_STATE[run_on] = _f04_build(run_on)
    except Exception as exc:                            # noqa: BLE001
        # NEVER RAISES (the creation gate's rule, F03): an estate copy or a
        # seeded world without `config/theme_variants.yaml` must not stop the
        # sweep. It degrades to the behaviour BEFORE F04 -- every pre-F04
        # family runs uncapped, and the six F04 families do NOT run, because
        # they never ran before and running them unscoped is the measured
        # harm (CL-11's break test) -- with the error on the record.
        log(f"F04 UNAVAILABLE ({type(exc).__name__}: {exc}); theme cap OFF, "
            "F04 families withheld -- the pre-F04 behaviour")
        st = _F04_STATE[run_on] = {"plan": None, "ctx": None,
                                   "error": f"{type(exc).__name__}: {exc}",
                                   "withheld": 0, "out_of_scope": 0,
                                   "parked": 0}
    return st


def _f04_build(run_on: str) -> dict:
    from adaptive_apex.research import family_scope as fs
    from adaptive_apex.research import screening_stage as ss
    from adaptive_apex.research import theme_variants as tv
    # CL-575: a lost record of the library's looks stops here, so the F04
    # families are withheld by the state's error path and never count zero
    fs.prior_library_looks(str(REPO))
    plan = tv.load(str(REPO))
    try:
        register = ss.read_register(str(REPO / ss.REGISTER))
    except Exception:                                   # noqa: BLE001
        register = {}
    peers = fs.pass_equities(_F04_UNIVERSE or {}, register)
    ctx = fs.ScopeContext(root=str(REPO), pass_equities=peers,
                          aux=rs.load_aux(), vix=fs.live_vix(str(REPO)))
    reg = fs.register_sweep_series(rs, ctx)
    census = plan.census([f for _, f in EFFECTS])
    log(f"F04 theme cap ({plan.vocabulary}, cap {plan.cap}): "
        + "; ".join(f"{th} runs {v['run']} withholds {v['withheld']}"
                    for th, v in sorted(census.items()))
        + f" | scope: {len(peers)} PASS equities, feeds last "
        + ", ".join(f"{k} {v or 'absent'}" for k, v in
                    sorted(ctx.feed_last.items()))
        + f" | registered {reg}")
    return {"plan": plan, "ctx": ctx, "error": None,
            "withheld": 0, "out_of_scope": 0, "parked": 0,
            "intraday": _intraday_order(run_on, ctx)}


def _intraday_order(run_on: str, ctx) -> dict:
    """R-CL517-1 (iv), ledger addendum 1056: the sub-day family's FIRST LOOK
    is ordered by measured net edge per venue class, re-read every sweep, and
    printed on the sweep's record with its basis
    (`research/intraday_scope.look_order`); the looks each class already holds
    decide which classes are open (`intraday_scope.opened`). Never raises: a
    failure opens NO class and says so, because an unordered first look is the
    act the ruling replaced."""
    from adaptive_apex.research import family_scope as fs
    from adaptive_apex.research import intraday_scope as isc
    out = {}
    for fam in fs.INTRADAY_FAMILIES:
        try:
            scope = ctx.intraday_scope()
            rows = isc.judged_rows([str(PASSES), str(FAILURES)], fam)
            order = isc.look_order(scope, rows, as_of=run_on, root=str(REPO))
            looks = isc.looks_by_class(scope, str(PROGRESS), fam)
            out[fam] = {"order": order, "looks": looks, "error": None}
            log(f"{fam} look order (R-CL517-1 (iv)): " + "; ".join(
                f"{r.rank}. {r.name} [{r.basis}] looks {looks.get(r.name, 0)}"
                for r in order))
        except Exception as exc:                        # noqa: BLE001
            out[fam] = {"order": [], "looks": {},
                        "error": f"{type(exc).__name__}: {exc}"[:200]}
            log(f"{fam} look order UNAVAILABLE ({out[fam]['error']}); no venue "
                "class is open to it this sweep")
    return out


_F04_PRIOR: dict = {}


def f04_prior_looks(family: str, inst_key: str) -> int:
    """CL-11 (4), ruled 2026-10-12: configurations the LIBRARY already
    compared on this (family, instrument) before the hunt admitted the
    family, added to the cell's deflation count. Zero for every cell the
    library never looked at — measured 2026-10-13: lead_lag on ETH-USD (6),
    aux_trend on BTC-USD (3), aux_extreme on GLD (6) among hunted cells.
    ~~An unreadable record counts nothing here and is logged, never guessed.~~
    *(struck 2026-11-06, CL-575: that read a lost record as no looks.)* A family
    outside F04 has no entry and needs no read. For an F04 family a lost record
    raises; `_f04_build` reads it first, so the sweep withholds the F04 families
    with the reason on its record, and the count is never read as zero."""
    from adaptive_apex.research import family_scope as fs
    if family not in fs.F04_FAMILIES:
        return 0
    if "table" not in _F04_PRIOR:
        _F04_PRIOR["table"] = fs.prior_library_looks(str(REPO))
    return fs.prior_looks_for(_F04_PRIOR["table"], family, inst_key)


def f04_gate(*, run_on: str, eff_name: str, family: str, sym: str,
             interval: str, data_date: str, cell: str):
    """None = the cell may proceed (its grid scoped to it where the family
    is F04's); otherwise why it does not run. CL-44's closed set per theme
    first, then CL-11 / CL-23's scope, then a stale feed PARKS.

    A withheld or out-of-scope cell is NOT marked: the decision is a pure
    function of `config/theme_variants.yaml`, the map and the cell, logged
    once per sweep with its census, so a progress row per withheld cell
    would add volume and no information -- and a marked row would be counted
    as a TRIED cell by the hunt allocator and the MinBTL spend, which it is
    not. A stale feed is a data gap and IS recorded, in the park store.
    """
    from adaptive_apex.research import family_scope as fs
    try:
        return _f04_gate(run_on=run_on, family=family, sym=sym,
                         interval=interval, data_date=data_date, cell=cell)
    except Exception as exc:                            # noqa: BLE001
        if family in fs.F04_FAMILIES:
            return f"F04 gate error ({type(exc).__name__}): withheld"
        return None                     # the pre-F04 behaviour


def _f04_gate(*, run_on: str, family: str, sym: str, interval: str,
              data_date: str, cell: str):
    from adaptive_apex.research import creation_gate as _cg
    from adaptive_apex.research import family_scope as fs
    st = _f04_state(run_on)
    if st.get("error"):
        return ("F04 unavailable: withheld" if family in fs.F04_FAMILIES
                else (fs.out_of_interval(family, interval)  # F89: not an F04 rule
                      or fs.out_of_class(family, sym)))  # CL-576
    verdict = st["plan"].allowed(family)
    if not verdict.allowed:
        st["withheld"] += 1
        return verdict.reason
    scope = st["ctx"].decide(family, sym, interval, data_date)
    if family in fs.F04_FAMILIES:
        fs.apply_grid(rs, family, None)          # never inherit a scope
    if not scope.applies:
        if scope.stale_feed is not None:
            feed, last, path, producer = scope.stale_feed
            st["parked"] += 1
            return _cg.park_aux(run_on=run_on, cell=cell, symbol=sym,
                                interval=interval, family=family, feed=feed,
                                last=last, path=path, producer=producer,
                                root=str(REPO)) or "parked: aux feed stale"
        st["out_of_scope"] += 1
        return scope.reason
    if family in fs.INTRADAY_FAMILIES:
        # R-CL517-1 (iv): a venue class opens only once every class ahead of
        # it in this sweep's look order holds a look
        from adaptive_apex.research import intraday_scope as _isc
        io = (st.get("intraday") or {}).get(family) or {}
        if io.get("error") or not io.get("order"):
            st["out_of_scope"] += 1
            return f"{family}: no look order this sweep ({io.get('error')})"
        _state, _why, cls = st["ctx"].intraday_scope().decide(sym)
        is_open, why = _isc.opened(cls, io["order"], io.get("looks") or {})
        if not is_open:
            st["out_of_scope"] += 1
            return why
    if family in fs.F04_FAMILIES:
        if family == "volume_spike":
            rs.register_aux(f"vol.{sym}", st["ctx"].volume(sym))
        fs.apply_grid(rs, family, scope.params)
    return None


def cross_rule_pool(*, run_on: str, sym: str, interval: str, data_date: str,
                    series, labels, cost, family: str, fill_plan=None):
    """CL-219 (F08): every OTHER rule the plan admits on this cell, at the
    configuration it is screened at, as dated returns — the rest of R-KILL-4's
    pool, *"its own grid plus every other configuration the same act
    evaluated"*.

    **THE PLANNED SET, NEVER THE SURVIVORS.** A rule is in the pool when the
    F04 plan and scope ADMIT it here — the same pure decisions `f04_gate` makes,
    read without its counters or its parking — whether or not this pass has
    reached it yet, re-asked it, or already marked it done. Pre-registered and
    measured (`scripts/mc_cl219_design.py`, round 2): a pool of only the rules
    that reached the judge breached KC4's rate; the planned set held it. An
    admitted rule whose returns cannot be produced is NAMED as unseen and
    counted by the door's level split, never dropped and never invented.
    """
    from adaptive_apex.research import cross_rule_door as _xrd
    from adaptive_apex.research import family_scope as fs
    st = _f04_state(run_on)
    out, unseen, admitted, seen = {}, [], [], set()
    # CL-476: the other rules are priced at the candidate's own fill plan, so
    # the door compares returns earned at one price
    _xfills = {sym: fill_plan} if fill_plan is not None else None
    prior = f04_prior_looks(family, sym)
    # R-F08-2 limit (i), addendum 715: earlier looks are counted by effective
    # breadth, read from each family's VISIBLE grid on this instrument. The
    # candidate's own family's grid is the judge's own pool, added there.
    by_fam = [(family, prior)] if prior else []
    grids: dict = {}
    for _eff, fam in EFFECTS:
        if fam == family:
            continue                    # its own grid is the judge's pool already
        params = None
        if st.get("error"):
            if (fam in fs.F04_FAMILIES or fs.out_of_interval(fam, interval)
                    or fs.out_of_class(fam, sym)):
                continue                # withheld, as the gate withholds it
        else:
            if not st["plan"].allowed(fam).allowed:
                continue
            scope = st["ctx"].decide(fam, sym, interval, data_date)
            if not scope.applies:
                continue
            params = scope.params if fam in fs.F04_FAMILIES else None
        try:
            # CL-671 (F17): the version in force with the cell's scope, for
            # every rule (the scoped book alone ignored a ruled version)
            # F17 / CL-1624: the version in force on the run day
            cand = fs.cell_convention(rs, fam, sym, interval, _conventions(run_on), on=run_on).candidate
        except Exception as exc:                        # noqa: BLE001
            unseen.append((fam, f"no candidate: {type(exc).__name__}: {str(exc)[:120]}"))
            continue
        key = fam + "|" + ",".join(f"{k}={v}" for k, v in sorted(cand.items()))
        if key in seen:
            continue
        seen.add(key)
        admitted.append(key)
        k_fam = f04_prior_looks(fam, sym)
        prior += k_fam                        # CL-11 (4): every earlier look
        try:
            if fam == "volume_spike" and not st.get("error"):
                rs.register_aux(f"vol.{sym}", st["ctx"].volume(sym))
            net = rs.single_returns({sym: series}, fam, cand, cost,
                                    fills=_xfills)
            dated = [(series[i][0], net[i - rs.WARMUP])
                     for i in range(rs.WARMUP, len(series))]
            out[key] = [(d, r) for d, r in dated if d in labels]
        except Exception as exc:                        # noqa: BLE001
            unseen.append((key, f"{type(exc).__name__}: {str(exc)[:120]}"))
        if k_fam:
            # after the aux registration above, so a volume rule's grid reads
            # THIS instrument's volume
            by_fam.append((fam, k_fam))
            try:
                g_out = {}
                for gp in fs.scoped_grid(rs, fam, params):
                    g_net = rs.single_returns({sym: series}, fam, gp, cost,
                                              fills=_xfills)
                    g_out[",".join(f"{a}={b}" for a, b in sorted(gp.items()))] = [
                        (series[i][0], g_net[i - rs.WARMUP])
                        for i in range(rs.WARMUP, len(series))
                        if series[i][0] in labels]
                grids[fam] = g_out
            except Exception as exc:                    # noqa: BLE001
                # counted raw by the door, which names it
                log(f"CL-219 prior-look grid for {fam} on {sym} not produced "
                    f"({type(exc).__name__}); its {k_fam} looks count raw")
    return _xrd.RulePool(series=out, unseen=tuple(unseen), prior_looks=prior,
                         admitted=tuple(admitted),
                         prior_by_family=tuple(by_fam), prior_grids=grids)


def _premium_observe(cell_ctx) -> None:
    """The premium stage's per-instrument observation (F15), one copy for both walks."""
    if _PREMIUM is None:
        return
    try:
        # CL-484: the served file's identity, so a hold row names
        # its bytes as the timing judge's rows do (F29).
        _PREMIUM.observe(sym=cell_ctx.sym, interval=cell_ctx.hunt_iv,
                         series=cell_ctx.series, labels=cell_ctx.labels,
                         cost=cell_ctx.cost,
                         source=_SOURCE_READINGS.get(
                             (cell_ctx.sym, cell_ctx.hunt_iv)),
                         # F10 / CL-503: where the charge came from
                         cost_source=cell_ctx.cost_source,
                         cost_basis=cell_ctx.cost_basis)
    except Exception as exc:                    # noqa: BLE001
        log(f"premium stage observe {cell_ctx.sym}: "
            f"{type(exc).__name__}: {exc}"[:240])


def _ab_treatment_walk(ab, treatment, *, args, run_on: str, hunt_ivs, done: set,
                       pool_ids: set, n_next: int, cells_run: int,
                       reask_floor: int, toll_multiple: float, max_trips_yr,
                       _bucket_of: dict, _quota_pending: set,
                       _quota_spent: list) -> Tuple[int, int]:
    """F08 / CL-975 (R-CL975-1, PROVISIONAL): the treatment half, cell-major in
    the stage head's probability-proportional draw (`queue_ab.pp_keys`).

    Per arm, every (instrument, family) cell of the half gets a seeded Gumbel
    key on log P(judged); cells are walked high key first. Each runs through
    `run_cell_pipeline` restricted to its one family, so every gate, the
    re-ask floor, the tier admission and the cap check are the SAME code the
    control half meets, on the half's own counters. A cell the pipeline finds
    ineligible spends nothing and the next key is taken, which is the draw
    over the eligible set. Once the half cap is spent the walk goes on only
    for cells that can carry a pending quota look (quota looks are cap-exempt
    and their member was chosen in the present order, P-R37 untouched).
    Daily instruments the draw never reached are still prepared and observed
    by the premium stage, as `sweep_preparation` always prepares them."""
    from adaptive_apex.research import queue_ab as _qab
    from adaptive_apex.research import sweep_preparation as _swp
    T = _qab.TREATMENT
    cands = {}                     # arm -> [(sym, eff_name), ...]
    probs = {}                     # arm -> [p, ...]
    spec_of = {}
    for spec, cls in treatment:
        sym = str(spec["symbol"])
        iv = str(spec.get("_iv", "1d"))
        arm = ha.arm_of(sym, iv)
        spec_of[sym] = (spec, cls, iv)
        # (`_eff`, not `eff_name`: the pipeline's own `for` is the one binding
        # of that name, tests/test_spawn_provenance.py)
        for _eff, _fam in EFFECTS:
            p = _qab.p_judged(_PRED_SEAM.predictor.predict(
                effect=_eff, family=_fam, sym=sym, iv=iv))
            cands.setdefault(arm, []).append((sym, _eff))
            probs.setdefault(arm, []).append(p)
    ctx_cache = {}                 # one arm's prepared instruments; cleared per arm
    prepared, usable = set(), set()

    def _ctx(sym):
        if sym in prepared and sym not in ctx_cache:
            return None            # prepared under an earlier arm and released
        if sym not in ctx_cache:
            spec, cls, _iv = spec_of[sym]
            ctx_cache[sym] = prepare_instrument(
                spec, cls=cls, args=args, run_on=run_on, hunt_ivs=hunt_ivs)
            prepared.add(sym)
            if ctx_cache[sym] is not None:
                usable.add(sym)
                _premium_observe(ctx_cache[sym])
        return ctx_cache[sym]

    tcaps = ab.tier_caps[T] if ab.tier_caps is not None else None
    for arm in sorted(cands):
        keys = _qab.pp_keys(cands[arm], probs[arm], run_on=str(run_on),
                            arm=arm, tier="*")
        order = sorted(keys, key=lambda c: (-keys[c], repr(c)))
        reached = 0
        for sym, _eff in order:
            spent = ab.run[T].get(arm, 0) >= ab.cap[T].get(arm, 10 ** 9)
            if spent and not _swp.quota_candidate(
                    sym, bucket_of=_bucket_of, quota_pending=_quota_pending,
                    quota_member=_QUOTA_MEMBER):
                continue
            reached += 1
            cell_ctx = _ctx(sym)
            if cell_ctx is None:
                continue
            n_next, cells_run = run_cell_pipeline(
                cell_ctx, args=args, run_on=run_on, done=done,
                pool_ids=pool_ids, n_next=n_next, cells_run=cells_run,
                reask_floor=reask_floor, toll_multiple=toll_multiple,
                max_trips_yr=max_trips_yr, _bucket_of=_bucket_of,
                _quota_pending=_quota_pending, _quota_spent=_quota_spent,
                _run_by_arm=ab.run[T], _cap_by_arm=ab.cap[T],
                _deferred_by_arm=ab.deferred[T], _tier_caps=tcaps,
                _tier_state=ab.tier_state[T],
                _deferred_by_tier=ab.deferred_by_tier[T],
                only_effects=frozenset({_eff}))
        ab.unreached[arm] = len(order) - reached
        for sym in [s for s, (_sp, _c, iv) in sorted(spec_of.items())
                    if ha.arm_of(s, iv) == arm]:
            if sym not in prepared and _swp.ALWAYS_PREPARED_INTERVAL == spec_of[sym][2]:
                _ctx(sym)
        ctx_cache.clear()
    for sym in sorted(usable):
        done.add(f"{sym}|*")
    return n_next, cells_run


def run_cell_pipeline(cell_ctx: "InstrumentCell", *, args, run_on: str,
                      done: set, pool_ids: set, n_next: int, cells_run: int,
                      reask_floor: int, toll_multiple: float, max_trips_yr,
                      _bucket_of: dict, _quota_pending: set,
                      _quota_spent: list, _run_by_arm: dict,
                      _cap_by_arm: dict, _deferred_by_arm: dict,
                      _tier_caps: Optional[dict] = None,
                      _tier_state: Optional[dict] = None,
                      _deferred_by_tier: Optional[dict] = None,
                      only_effects: Optional[frozenset] = None,
                      ) -> Tuple[int, int]:
    """Every cell of ONE prepared instrument: budget, feasibility, toll,
    screen, spawn, pilot, freeze gate, judge.

    LIFTED OUT OF `main()` 2026-10-07 AND PROVED A NO-OP, not asserted to be
    one: `scripts/mc_loop_stage_noop.py` drives HEAD's `main()` and this one
    over the same seeded estate in BOTH one-shot and continuous mode and
    compares three things (BERT's: state, calls, outputs) — 167 recorded
    calls and 20 ledgers identical, with four planted defects each caught.

    **The six mutable accumulators are passed BY REFERENCE and mutated in
    place**, exactly as they were when they were `main()`'s own locals;
    `n_next` and `cells_run` are integers and so are returned. That
    asymmetry is deliberate and is the honest shape of this seam rather
    than a tidier one that would have changed behaviour.

    The leading underscores on six parameters are kept ON PURPOSE. Three
    tests read this file as TEXT and one of them takes a 400-character
    window from `_run_by_arm.get(_arm, 0) >= _cap_by_arm.get(_arm` and
    requires a `continue` inside it with no `mark(` before. Renaming them to
    something prettier would make that check read a defect that is not
    there, and R3 forbids changing the check to suit the build.
    """
    sym = cell_ctx.sym
    hunt_iv = cell_ctx.hunt_iv
    series = cell_ctx.series
    labels = cell_ctx.labels
    data_date = cell_ctx.data_date
    cell_run_on = cell_ctx.cell_run_on
    cost = cell_ctx.cost
    cost_source = cell_ctx.cost_source
    cost_basis = cell_ctx.cost_basis
    _cost_band = cell_ctx.cost_band
    screening_note = cell_ctx.screening_note
    # F10 / CL-802 (G23 CP-RELOOK; pins in `research/cost_relook.py`): the
    # open cost parks, read once per process and kept in step on each write.
    from adaptive_apex.research import cost_relook as _crl

    def _relooks():
        global _RELOOK
        if _RELOOK is None:
            from adaptive_apex.governance import jsonl_rows as _jrl
            _RELOOK = _crl.open_relooks(
                _jrl.rows(STATE / _crl.RELOOK_BASENAME, strict=False))
        return _RELOOK

    def _relook_write(row, key, entry_after):
        """Append one relook-store row; `entry_after` is the key's open
        entry once the row is written (None = no longer open)."""
        _open = _relooks()
        STATE.mkdir(parents=True, exist_ok=True)
        with open_append((STATE / _crl.RELOOK_BASENAME), "a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        if entry_after is None:
            _open.pop(key, None)
        else:
            _open[key] = entry_after
    # F07 / CL-24: the families' order inside this cell — EFFECTS as before
    # unless the pooled family prior's registered reading is ADOPTED.
    _effects = EFFECTS
    if _EFFECT_ORDER.get(ha.arm_of(sym, hunt_iv)):
        from adaptive_apex.research.spawn_priors import order_effects as _oe
        _effects = _oe(EFFECTS, _EFFECT_ORDER[ha.arm_of(sym, hunt_iv)])
    for eff_name, family in _effects:
        # F08 / CL-975 (R-CL975-1, PROVISIONAL): the treatment half walks its
        # cells one at a time in the stage head's draw order, so a call may
        # name the one family it runs. None = every family, as before.
        if only_effects is not None and eff_name not in only_effects:
            continue
        tier = ("known_unknown"
                if (eff_name == "faber_sma" or eff_name in KU_HYPS)
                else "known_known")
        base = (f"{sym}|{eff_name}" if hunt_iv == "1d"
                else f"{sym}|{eff_name}|@{hunt_iv}")
        cell = (f"{base}|{data_date}" if args.continuous
                else base)
        # F176 / CL-697 part 2 (QUARANTINE, 389323d5): a cell on the re-judge
        # list runs once under its own key, past the re-ask gate below (its
        # late look's key and the dated keys cannot swallow it).
        _rj = _REJUDGE.get((sym, hunt_iv, family))
        if _rj is not None:
            from adaptive_apex.research import batch_control as _bcm
            cell = _bcm.rejudge_cell_key(cell, _rj)
        # F10 / CL-802: a base PARKED on its cost band is re-asked ONCE before
        # the 21-bar floor when its cost carries a strictly LATER measurement
        # (pins 1-3), under its own key with the data date last.
        _rl = None
        if _rj is None and cell_ctx.cost_measured_on:
            _rl_entry = _relooks().get((sym, hunt_iv, eff_name))
            if _rl_entry is not None:
                # CL-838: the one reader of a done key's asked date
                from adaptive_apex.research import batch_control as _bck
                _asked = [_bck.asked_date(d) for d in done
                          if d.startswith(base + "|")
                          and not _crl.is_relook_cell(d)
                          and (hunt_iv != "1d" or "|@" not in d[len(base):])]
                _asked = [d for d in _asked if d]
                if _crl.relook_due(_rl_entry, cell_ctx.cost_measured_on,
                                   last_asked_date=(max(_asked) if _asked
                                                    else None)):
                    _rl = _rl_entry
                    cell = _crl.relook_cell_key(
                        base, _rl_entry, cell_ctx.cost_measured_on,
                        data_date if args.continuous else None)
        # F04 (CL-44, CL-11, CL-23): the closed set per theme, then where
        # the family's mechanism and data apply; a stale feed parks. Before
        # the re-ask logic, so a withheld cell is never seeded or marked.
        if f04_gate(run_on=run_on, eff_name=eff_name, family=family,
                    sym=sym, interval=hunt_iv, data_date=data_date,
                    cell=cell) is not None:
            continue
        if args.continuous and _rj is None and _rl is None:
            # A cell re-runs ONLY when its data has genuinely
            # advanced past every date already asked — including
            # the first sweep's undated legacy cells, which are
            # SEEDED at the current data date on first sight
            # rather than re-asked. Same data = same question =
            # the register rule: never search the same
            # instrument over and over. (Defect caught by the
            # monitor 2026-08-30: a weekend pass duplicated the
            # AMD verdicts to twelve decimals; addendum 141.)
            # F10 / CL-802: a relook is an extra look at a PARKED window, not
            # an ask on new data; it never moves the base's re-ask cadence.
            prior = [d for d in done
                     if (d == base or d.startswith(base + "|"))
                     and not _crl.is_relook_cell(d)]
            # CL-838 (K14): never the raw last token. A re-judge admission's
            # `|rejudge-<id>` sorted above every date and blocked the base's
            # re-asks forever; `asked_date` reads it on its own data date and
            # never reads a non-date token as a date.
            from adaptive_apex.research import batch_control as _bck
            dated = sorted(x for x in (_bck.asked_date(d) for d in prior
                                       if "|" in d[len(base):] and
                                       d != base) if x)
            if base in done and not dated:
                mark(cell, "seeded: legacy cell credited at "
                           "this data date, not re-asked")
                done.add(cell)
                continue
            if dated and not needs_reask(
                    dated, [d for d, _ in series], reask_floor):
                continue    # same question until the data has
                # moved by >= reask_min_new_bars (hunt config)
        if cell in done:
            continue
        # F03 (CL-41 (i) and (ii); CL-39 sub-ruling 7): the cell's OWN
        # shortfalls — the fields its rule reads, the park line at Sharpe 1.5
        # and the MinBTL variant cap. A parked cell is recorded in the park
        # store with its route and is NOT marked done, so the gate asks again
        # on every sweep: that is the knock-again. It spends no budget.
        if cell_ctx.f03 is not None:
            _park = _cg.gate_cell(run_on=run_on, gate=cell_ctx.f03, cell=cell,
                                  symbol=sym, effect=eff_name, family=family,
                                  interval=hunt_iv)
            if _park:
                continue
        _arm = ha.arm_of(sym, hunt_iv)
        _qkey = (eff_name, _bucket_of.get(sym, "unbucketed"))
        # F15 / CL-46: a pending look is spent only on ITS member when one was
        # assigned; with no assignment, the first queued member (as before).
        _is_quota = (_qkey in _quota_pending
                     and _QUOTA_MEMBER.get(_qkey, sym) == sym)
        # F283 / CL-1652 (R-CL1652-1 RULED, addendum 2039): the no-learning
        # control. A cell is a CONTROL look with probability p by a seeded hash
        # of its dateless key, wherever it sits in the learned walk; it skips
        # the learner's arm and tier caps and stops at the control's own cells
        # (a designated cell the control budget refuses is counted and goes to
        # the learner's path). Quota looks are neither arm.
        _ctl = False
        if not _is_quota and _CONTROL.get("p"):
            from adaptive_apex.health.learning_control import control_uniform as _cu
            if _cu(int(_CONTROL["seed"]), int(_CONTROL["tick_ordinal"]), base) < _CONTROL["p"]:
                if _CONTROL["run"] < _CONTROL["cells"]:
                    _ctl = True
                else:
                    _CONTROL["truncated"] += 1
        if (not _ctl and not _is_quota
                and _run_by_arm.get(_arm, 0) >= _cap_by_arm.get(_arm, 10 ** 9)):
            _deferred_by_arm[_arm] = _deferred_by_arm.get(_arm, 0) + 1
            continue          # deferred, NOT marked: next pass
        # F07 / CL-53: R-CL-14's split SPENT — the cell's tier share inside its
        # arm (R-F07-1 releases the UU share while no UU lane runs). Deferred
        # the same way: not marked, eligible next pass. Quota cells exempt.
        if (not _ctl and not _is_quota and _tier_caps is not None and _tier_state is not None
                and not ha.tier_admit(_tier_state, _arm, tier,
                                      _tier_caps.get(_arm, {}),
                                      uu_lane=ha.UU_LANE_IN_LOOP)[0]):
            if _deferred_by_tier is not None:
                _deferred_by_tier[f"{_arm}|{tier}"] = (
                    _deferred_by_tier.get(f"{_arm}|{tier}", 0) + 1)
            continue          # deferred by its tier share, NOT marked
        if _ctl:
            _CONTROL["run"] += 1
            _CONTROL_ARM[cell] = {"arm": "control", "c": _CONTROL["share"], "p": _CONTROL["p"],
                                  "seed": _CONTROL["seed"], "tick": _CONTROL["tick_ordinal"]}
        else:
            _run_by_arm[_arm] = _run_by_arm.get(_arm, 0) + 1
            if not _is_quota and _CONTROL.get("p"):
                # CL-1691: the sweep, so R reads each find at its sweep's share
                _CONTROL_ARM[cell] = {"arm": "learned", "c": _CONTROL["share"], "tick": _CONTROL["tick_ordinal"]}
        if _is_quota:
            _quota_pending.discard(_qkey)
            _quota_spent.append(list(_qkey))
        cells_run += 1
        if _rj is not None:
            # the entry is consumed when the cell RUNS, never when deferred
            STATE.mkdir(parents=True, exist_ok=True)
            with open_append((STATE / _bcm.REJUDGE_BASENAME), "a", encoding="utf-8") as fh:
                fh.write(json.dumps(_bcm.admitted_row(
                    late_batch_id=_rj, cell=cell, run_on=run_on),
                    ensure_ascii=False) + "\n")
            _REJUDGE.pop((sym, hunt_iv, family), None)
            log(f"  re-judge admitted: {cell} (late batch {_rj})")
        if _rl is not None:
            # pin 1: the park's one look is SPENT when the cell RUNS; only an
            # inconclusive look (below, at the cost door) gives it back
            _relook_write(_crl.looked_row(
                entry=_rl, cell=cell, measured_on=cell_ctx.cost_measured_on,
                looked_on=run_on), (sym, hunt_iv, eff_name), None)
            log(f"  cost relook admitted: {cell} (parked "
                f"{_rl['park_data_date']} on a cost measured "
                f"{_rl.get('last_measured_on')}, now "
                f"{cell_ctx.cost_measured_on})")
        # Item 5: the expectation, ON DISK before the cell's first
        # computation. Refused-by-the-ledger or failed writes are
        # logged and the cell runs unpredicted — never skipped.
        # F10 / CL-802, pin 6: a relook cell registers NO prediction, so it
        # leaves the skill measure rather than re-baselining it.
        if _PRED_SEAM is not None and _rl is None:
            try:
                _PRED_SEAM.register(
                    cell=cell, effect=eff_name, family=family, sym=sym,
                    iv=hunt_iv, tier=tier, run_on=cell_run_on)
            except Exception as exc:
                log(f"  prediction register failed for {cell}: "
                    f"{type(exc).__name__}: {exc}")
        # CL-671 (F17): the version in force with the cell's scope
        from adaptive_apex.research import family_scope as fs
        # F17 / CL-1624: the version in force on the run day
        candidate = fs.cell_convention(rs, family, sym, hunt_iv, _conventions(run_on), on=run_on).candidate
        net = rs.single_returns({sym: series}, family, candidate,
                                cost)
        dated = [(series[i][0], net[i - rs.WARMUP])
                 for i in range(rs.WARMUP, len(series))]
        dated = [(d, r) for d, r in dated if d in labels]
        # CL-721 (R-L02-1, RATIFIED 1f14895b): the holdout RESERVATION at the
        # cell's first visit, before its first holdout read, RECORDING only.
        # Once per (instrument, interval): an existing reservation is never
        # re-written, and a failure is logged, never the cell's end.
        from adaptive_apex.research.holdout import reserve_dated, visit_boundary
        from adaptive_apex.research.holdout_reservation import lookup as _res_lookup
        if _res_lookup(str(RESERVATIONS), sym, hunt_iv) is None:
            try:
                reserve_dated(str(RESERVATIONS), dated, instrument=sym,
                              bar_size=hunt_iv, reserved_on=cell_run_on)
            except Exception as exc:              # noqa: BLE001 - a record only
                log(f"  holdout reservation not written for {sym} {hunt_iv}: "
                    f"{type(exc).__name__}: {exc}"[:300])
        # F62 / CL-1269 (RULED by Hussain, addendum 1743): the visit's ONE
        # boundary, the reservation located by its DATE (`visit_boundary`).
        # The screen, the regime join, the pilot and the judge all read it, so
        # a revisit never trains on bars its first visit reserved. Where the
        # reservation cannot be placed the rolling cut stands, and says so.
        try:
            _reservation = _res_lookup(str(RESERVATIONS), sym, hunt_iv)
        except Exception:                         # noqa: BLE001 - a record only
            _reservation = None
        _visit = visit_boundary(dated, _reservation)
        dev_n = _visit.index
        # positions ONCE per cell: turnover and per-trip capture
        # are MEASURED on this instrument at this interval, not
        # read from a global constant (addendum 162's toll rule)
        fn = rs.SINGLE[family]
        pos, posmap, flips = 0, {}, 0
        for i in range(rs.WARMUP, len(series)):
            nxt = fn(_StepView(series, i), i, candidate, pos)
            if nxt != pos:
                flips += 1
            pos = nxt
            posmap[i] = pos
        # F198 / CL-37, CL-38 (2026-11-19, session A1;
        # research/R-F198-pilot-trade-unit-wiring.md): ONE trade unit, COMPLETED
        # round trips, read off the DEVELOPMENT span's positions (`pilot_test.
        # trade_unit`), the unit `window_bars_for`, the pilot's count and the
        # toll gate all state. ~~`trips_bar = (flips / len(posmap)) if posmap
        # else 0.0`~~ was position FLIPS per bar (two per round trip) over the
        # WHOLE series, holdout included; ~~`trips_bar = trips_bar or
        # TURNOVER.get(family, 0.02)`~~ filled a zero with a table in flips. A
        # cell with no completed round trip in its development span is refused
        # here, ex ante: no pilot window can count one (`window_bars_for`'s own
        # docstring), and measured, every such cell stopped before the spawn
        # anyway (toll gate or infeasible window), so no trial is lost.
        iidx = {d: i for i, (d, _) in enumerate(series)}
        from adaptive_apex.research.pilot_test import trade_unit as _trade_unit
        _dev_idx = [iidx[d] for d, _ in dated[:dev_n]]
        dev_positions = [posmap.get(i, 0) for i in _dev_idx]
        dev_unit = _trade_unit(
            dev_positions,
            prior=posmap.get(_dev_idx[0] - 1, 0) if _dev_idx else 0)
        trips_bar = dev_unit.trips_per_bar
        if not dev_unit.completed:
            mark(cell, "no completed round trip in the development span: "
                       "no pilot window can count one (F198)",
                 tier=tier, family=family)
            continue
        min_trades, min_trades_basis = min_trades_for(family)
        need = window_bars_for(minimum_trades=min_trades,
                               trips_per_bar=trips_bar)
        if need > dev_n:
            mark(cell, "infeasible window ex ante", tier=tier, family=family)
            continue
        # F217 / CL-1063: the series' OWN bars a year (a session venue is not 24/7)
        bpy = series_bars_per_year(series, hunt_iv)
        # ~~`trips_yr = trips_bar / 2 * bpy`~~: the halving converted flips
        trips_yr = trips_bar * bpy
        if max_trips_yr and trips_yr > float(max_trips_yr):
            mark(cell, f"hunt-config: {trips_yr:.0f} trips/yr "
                       f"over the {max_trips_yr} cap",
                 tier=tier, family=family)
            continue
        # the toll gate: dev GROSS capture per round trip must
        # clear the registry round-trip cost x the ruled multiple
        # (F198: `iidx` is built above, with the development unit)
        # F176 / CL-697: ONE copy of the statistic, so a fold's refit re-asks
        # exactly this gate on its training span. ~~the inline sum of
        # `gross_dev` over `dated[:dev_n]` divided by `trips_dev`~~ — moved,
        # same arithmetic, to `fold_refit.capture_per_trip`.
        from adaptive_apex.research import fold_refit as _fr
        capture_per_trip = _fr.capture_per_trip(
            series, posmap, iidx, [d for d, _ in dated[:dev_n]],
            warmup=rs.WARMUP, trips_per_bar=trips_bar)
        # `G09` / R6's THIRD VERDICT (2026-10-02). Where the
        # instrument's cost carries a measured WIDTH, a capture that
        # sits INSIDE the cost band is NOT a failure — it is a cell
        # whose answer depends on which figure inside the band is true.
        # It PARKS as NOT SURE, which is a different record from "too
        # dear", because a refusal is evidence about the cell and NOT
        # SURE is evidence about what we can measure.
        #
        # **THE TRIAL STILL COUNTS.** This gate compares the EDGE to
        # the cost, and `scripts/break_cost_screen_selection.py`
        # measured that dividing the multiple-testing hurdle by the
        # survivors of such a comparison inflates FWER to 0.1865
        # against alpha 0.05 (0.3380 at a 10% keep rate).
        # `CostVerdict.counts_as_trial` is unconditionally True and
        # this branch does nothing to route around it: the cell is
        # marked and skipped exactly as a toll-gate refusal is, so it
        # stays in the candidate count either way.
        if _cost_band is not None:
            from adaptive_apex.research.cost_abstain import cost_verdict
            _cv = cost_verdict(edge_bps=capture_per_trip * 1e4,
                               band=_cost_band)
            if _cv.not_sure:
                mark(cell,
                     f"cost abstain (R6 NOT SURE): "
                     f"{capture_per_trip*1e4:.1f}bps/trip is INSIDE "
                     f"the cost band "
                     f"[{_cv.best_case_bps:.1f}, "
                     f"{_cv.worst_case_bps:.1f}]bps "
                     f"({cost_source}) — parked, trial COUNTS",
                     tier=tier, family=family)
                # F10 / CL-802: record the park's cost basis so a LATER
                # measurement can re-ask it; a relook that parks again is
                # INCONCLUSIVE and gives its look back (pin 2).
                _rk = (sym, hunt_iv, eff_name)
                try:
                    if _rl is not None:
                        _relook_write(_crl.inconclusive_row(
                            entry=_rl, cell=cell,
                            measured_on=cell_ctx.cost_measured_on,
                            edge_bps=capture_per_trip * 1e4,
                            band=_cost_band), _rk,
                            dict(_rl, last_measured_on=cell_ctx.cost_measured_on))
                    elif cell_ctx.cost_measured_on:
                        _pr = _crl.parked_row(
                            instrument=sym, interval=hunt_iv,
                            effect=eff_name, family=family, cell=cell,
                            park_data_date=data_date,
                            edge_bps=capture_per_trip * 1e4,
                            band=_cost_band,
                            measured_on=cell_ctx.cost_measured_on,
                            source=cost_source, parked_on=run_on)
                        _relook_write(_pr, _rk, dict(
                            _pr, last_measured_on=_pr["measured_on"]))
                    else:
                        log(f"  cost park NOT recorded for relook: {cell} "
                            "has a band but no measured_on")
                except Exception as exc:          # noqa: BLE001 - a record
                    log(f"  cost park record failed for {cell}: "
                        f"{type(exc).__name__}: {exc}"[:300])
                continue
        if capture_per_trip < toll_multiple * cost:
            mark(cell, f"toll gate: {capture_per_trip*1e4:.1f}bps"
                       f"/trip < {toll_multiple:.1f}x cost "
                       f"{cost*1e4:.0f}bps ({cost_source})",
                 tier=tier, family=family)
            continue

        # screen (registered, then computed; idempotent)
        use_run_on = cell_run_on if args.continuous else run_on
        # F62 / CL-96: each screen states the development span it reads
        # (`dated[:dev_n]`, the boundary owner's), so I45's bound applies: a
        # window the span cannot hold is refused at the screen and MARKED on
        # the cell, never computed on a slice it does not fit.
        try:
            if eff_name == "faber_sma":
                srec = ScreenRecord(
                    instrument=f"{sym} {hunt_iv}",
                    position="close > SMA(200)",
                    window_bars=200, direction="positive",
                    shape="ma_cross", tier="known_unknown",
                    hypothesis=FABER_HYP, rule=eff_name,
                    development_bars=dev_n)
            elif eff_name in KU_HYPS:
                ku_shape, ku_window, ku_hyp = KU_HYPS[eff_name]
                srec = ScreenRecord(
                    instrument=f"{sym} {hunt_iv}",
                    position=e_fields_for(family, candidate)["E9_entry"],
                    window_bars=ku_window, direction="positive",
                    shape=ku_shape, tier="known_unknown",
                    hypothesis=ku_hyp, rule=eff_name,
                    development_bars=dev_n)
            else:
                effect = known_knowns.by_name(eff_name)
                srec = ScreenRecord(
                    instrument=f"{sym} {hunt_iv}",
                    position=e_fields_for(family, candidate)["E9_entry"],
                    window_bars=int(candidate.get("N")
                                    or candidate.get("n")
                                    or candidate.get("d")
                                    or candidate.get("look") or 1),
                    direction="positive", shape=effect.shape,
                    tier="known_known", effect=effect.name, rule=eff_name,
                    development_bars=dev_n)
        except ScreenMisuse as exc:
            if "development span" not in str(exc):
                raise         # a malformed record is a code fault, not a cell outcome
            mark(cell, f"screen refused: {exc}"[:300], tier=tier,
                 family=family)
            continue
        # CL-113 (2026-10-07): the id carries the RULE, spelled once by
        # `screen_trial_id` for the opener and this probe alike. A hit is
        # now this same rule's own earlier screen (same positions, same
        # date), never another rule of the same shape.
        probe = screen_trial_id(srec, date=use_run_on)
        # F08 / CL-22, CL-76 (ratified 1095, recorded 1581): the per-shape
        # screen's two refusals that need no data read come BEFORE a trial is
        # opened, so neither spends one (the core's rule): a shape with no
        # declared statistic (SPEC SILENT, CL-189: `threshold` today) and a
        # shape whose required mark the cached files do not hold (addendum
        # 492: the oscillator's volume, a HARD fail). Marked, not opened; the
        # cell is asked again on new data, as any refused cell.
        if probe not in pool_ids:
            from adaptive_apex.research import screen_core as _sc
            from adaptive_apex.research.shape_family_map import SpecSilent as _SpecSilent
            try:
                _sc.statistic_for(srec.shape)
                _sc.require_data(srec.shape, _cg.fields_held(str(REPO), sym, hunt_iv))
            except (_SpecSilent, _sc.ScreenRefused) as exc:
                mark(cell, f"screen refused before the look: "
                           f"{type(exc).__name__}: {exc}"[:300],
                     tier=tier, family=family)
                continue
        # F06 (CL-55): the regime label JOINS the trial here — the FILTERED
        # composition of `dated[:dev_n]`, the window the screen reads and
        # the in-sample window the spawn is piloted on. Never an input to
        # the screen itself (v21). A window that cannot be joined leaves
        # the slot blank rather than stopping the cell.
        from adaptive_apex.research import trial_registry as _tr
        try:
            _dev_label = _tr.join_regime_label(
                labels, [d for d, _ in dated[:dev_n]])
        except Exception:                               # noqa: BLE001
            _dev_label = None
        # F08 / R-CL22-1 (PROVISIONAL, O1): the calibration the sweep's look
        # and every fold's refit re-ask hand `_fr.screen`: one copy, one
        # statistic, keyed on the REGISTERED trial (a fold opens none).
        _screen_cal = _fr.Calibration(
            shape=srec.shape, instrument=sym, trial_id=probe,
            total_bars=len(dated),
            # F62 / CL-1447: the visit's own holdout (CL-1269), and a real
            # attribute; `getattr(boundary_for_dated(dated), "thin", False)`
            # read one DatedBoundary never had, so it was False on every cell
            holdout_is_thin=_visit.thin,
            available_marks=tuple(_cg.fields_held(str(REPO), sym, hunt_iv)))
        if probe in pool_ids:
            row = next(t for t in read(POOL)
                       if t.trial_id == probe)
            present = "edge present" in (row.result_summary or "")
        else:
            trial = open_screen(POOL, srec, date=use_run_on,
                                regime_label=_dev_label)
            pool_ids.add(trial.trial_id)
            # posmap and iidx already computed for this cell's
            # toll gate — one position pass per cell, reused. F176 / CL-697:
            # ~~the inline on/off split~~ moved, same arithmetic, to
            # `fold_refit.screen`, the one copy a fold's refit re-asks.
            # ~~`_fr.screen(...)`, the bare mean comparison `m_on > m_off`~~
            # F08 / CL-22, CL-76: the per-shape calibrated screen
            # (`fold_refit.calibrated_screen` -> `screen_core.run_screen`) at
            # the ruled 5% false-pass level; the result line carries the look's
            # p-value first, the input CL-77's phase-end BHY needs.
            # ~~`_fr.calibrated_screen(...)` called directly~~ R-CL22-1: through
            # the one copy, `_fr.screen(..., calibrate=...)`, which the fold's
            # refit re-asks below with the same calibration.
            import dataclasses as _dc
            _screen_cal = _dc.replace(_screen_cal, trial_id=trial.trial_id)
            # F08 / CL-77, R-CL77-2 W1b (PROVISIONAL): the sweep's OWN look
            # asks for its phase p at the verdict's 999 draws (no draw more),
            # which snapshots a stream whose p is at or below 0.010. Only this
            # call: the cap is taken off again at once, so the `_screen_cal`
            # the folds re-ask carries none.
            from adaptive_apex.research import screen_core as _SC
            _screen_cal = _dc.replace(_screen_cal,
                                      phase_cap=_SC.CALIBRATION_DRAWS)
            _scr = _fr.screen(series, posmap, iidx,
                              [d for d, _ in dated[:dev_n]],
                              warmup=rs.WARMUP, calibrate=_screen_cal)
            _screen_cal = _dc.replace(_screen_cal, phase_cap=None)
            result = _scr.line
            present = _scr.present
            resolve(POOL, trial.trial_id, result_summary=result,
                    date=use_run_on)
            # R-CL77-2 W1b: every registered look indexed under its RUN date's
            # phase (a refused one with no p: it counts in m), for the nightly
            # `scripts/run_phase_ledger.py`. Record-only: no verdict reads it.
            try:
                from adaptive_apex.research import phase_ledger as _pl
                from adaptive_apex.research.look_ledger import p_from_summary
                _pl.record_look(STATE, trial_id=trial.trial_id,
                                run_on=run_on, phase=_scr.phase,
                                p999=p_from_summary(result),
                                shape=srec.shape, instrument=sym)
            except Exception as _exc:                   # noqa: BLE001
                log(f"phase ledger: look {trial.trial_id} NOT indexed "
                    f"({type(_exc).__name__}: {_exc}); the phase-end m "
                    "will be short by it")
        if not present:
            mark(cell, "screen: absent", tier=tier, family=family,
                 trial_id=probe)
            continue

        sid = f"S-BG-{n_next:04d}"
        n_next += 1
        # ~~a second `tier = (...)` derivation, identical to the one at
        # the top of this loop body~~ — STRUCK 2026-10-06 (L07
        # `CR-SPAWN-PROVENANCE`). `eff_name` is bound only by this
        # loop's own `for`, so re-deriving it here was provably a
        # no-op; the tier rule was written out five times and this was
        # one of them.
        shape = srec.shape
        # L07 `CR-SPAWN-PROVENANCE` (faults CL-80, CL-81). THE SCREEN
        # RECORD OWNS THIS STRATEGY'S PROVENANCE — it was built from
        # `KU_HYPS` / `known_knowns` a few lines above and already
        # carries the right tier and the family's OWN hypothesis.
        # Before this, the call passed `origin="mechanism-cited"` for
        # every family and Faber's hypothesis for every known-unknown,
        # so 38,540 of 38,540 frozen records read `tier known_known`
        # and 23,406 cited a moving-average paper — 13,924 of those on
        # shapes that are not `ma_cross`.
        #
        # WHY THE ORIGIN AND NOT THE TIER: `R-CL-05` (ledger addendum
        # 111) rules that *"the tier is DERIVED and cannot be
        # supplied ... A caller who could pass `tier=` would upgrade
        # its own deflation hurdle; the parameter does not exist, and a
        # test pins the signature."* So what the caller owes is a
        # TRUTHFUL ORIGIN, which is the rule's own input. `lab-found`
        # with a stated mechanism derives `known_unknown`, which is
        # what all three correct owners already say.
        #
        # THE DIRECTION IS WHY THIS IS ENGINEERING'S: `known_known`
        # carries 0.50 of the research budget against `known_unknown`'s
        # 0.35 (`tier_budget.OPENING_SPLIT`), so the old literal was
        # claiming the MORE favourable tier. Correcting it is
        # self-penalising, the opposite of the gaming R-CL-05 guards
        # against.
        origin = ("mechanism-cited" if srec.tier == "known_known"
                  else "lab-found")
        # `ScreenRecord.hypothesis` is REQUIRED for a known_unknown and
        # blank for a known_known, whose inventory effect carries the
        # citation instead.
        basis = (srec.hypothesis
                 or known_knowns.by_name(eff_name).citation)
        # F05 / CL-56: F20's regime weight VALUES, fitted in sample on the
        # development window BEFORE the spawn (v21 line 54: the edge_map
        # station precedes spawn and writes "recorded, not acted on"), so the
        # birth record carries the map and not only the word "flat". The same
        # estimate the judge records on the judged row; nothing acts on it.
        _f20_values = cf.regime_weights(
            cf.regime_returns_from(labels, dated[:dev_n]),
            window_kind="in_sample")
        _form_rec = form_record(family, run_on)
        if _form_rec.get("verdict") != "COMPLETE":
            log(f"  §E form {_form_rec.get('verdict')} for {family} (shadow, "
                f"gates nothing): " + ", ".join(
                    f"{x['field']} {x['kind']}"
                    for x in _form_rec.get("findings") or ())
                + (f" {_form_rec['error']}" if _form_rec.get("error") else ""))
        strategy = spawn(
            POOL, strategy_id=sid, spawned_on=use_run_on, shape=shape,
            convention_cutoff="2026-08-25", instrument=sym,
            bar_size=hunt_iv, origin=origin,
            origin_reference=(f"background sweep; screen {probe}; "
                              + basis),
            mechanism_stated=True,
            e_fields={**E_COMMON, **e_fields_for(family, candidate)},
            regime_label=_dev_label,
            # F04 / CL-30 (`shape-family-map-2`): the RULE's family, so the
            # KC4 trial row files `macd` as `macd`, never as `ma_cross`.
            family=family,
            # F05 / CL-42, CL-43: this loop is the fixed sweep, and says so
            # as a FIELD of the frozen record and the KC4 row.
            route=_rt.SWEEP,
            regime_weight_values=_f20_values,
            # F335 / CL-1415: `use_run_on` is the cell's BAR date in
            # continuous mode; the day of the act is this pass's `run_on`.
            registered_on=run_on,
            # F88 / CL-298: the form, assessed in SHADOW before the pilot and
            # the judge; its digest rides on the trial's hashed basis.
            form=_form_rec)
        pool_ids.add(sid)

        in_sample = dated[:dev_n]
        plabels = {d: labels[d] for d, _ in in_sample}
        trips = trips_bar          # measured on THIS cell
        outcome = None
        # F62 / CL-96: the reservation this cell's first visit wrote, handed to
        # the pilot RECORD-ONLY (R-L02-1); CL-1269: with the visit's located
        # boundary, so a date-located offset reads LOCATED, not MISMATCH.
        for attempt in ("apriori", "measured"):
            try:
                pilot = run_pilot(
                    POOL, strategy=strategy,
                    in_sample_returns=[r for _, r in in_sample],
                    holdout_start_index=dev_n,
                    minimum_trades=min_trades,
                    minimum_trades_provenance=min_trades_basis,
                    trips_per_bar=trips, regime_labels=plabels,
                    run_on=use_run_on,
                    reservation=_reservation, reservation_mode="record",
                    located=_visit,           # F62 / CL-1269
                    # F198 / CL-38: the pilot counts COMPLETED round trips
                    # off the positions, aligned bar for bar with
                    # `in_sample`, never off net-return runs
                    in_sample_positions=dev_positions)
            except PilotRefused as exc:
                resolve(POOL, strategy.strategy_id,
                        result_summary=f"pilot REFUSED: {exc}"[:400],
                        date=run_on)
                outcome = "refused"
                break
            if pilot.outcome == "continue":
                resolve(POOL, strategy.strategy_id,
                        result_summary=("pilot continue: "
                                        + pilot.reason)[:400],
                        date=run_on)
                outcome = "continue"
                trips = pilot.completed_trades / pilot.window_bars
                break
            if (attempt == "measured"
                    or pilot.regimes_spanned < 2
                    or pilot.completed_trades == 0):
                resolve(POOL, strategy.strategy_id,
                        result_summary=("pilot kill: "
                                        + pilot.reason
                                        + ". PARKS.")[:400],
                        date=run_on)
                outcome = "killed"
                break
            measured = pilot.completed_trades / pilot.window_bars
            resolve(POOL, strategy.strategy_id,
                    result_summary=(f"pilot kill: {pilot.reason}."
                                    f" measured respawn "
                                    f"{measured:.5f}")[:400],
                    date=run_on)
            sid2 = f"S-BG-{n_next:04d}"
            n_next += 1
            strategy = respawn(
                POOL, predecessor=strategy, new_strategy_id=sid2,
                spawned_on=run_on,
                origin_reference=(strategy.origin_reference
                                  + f"; measured respawn "
                                    f"{measured:.5f}"),
                regime_label=_dev_label,
                registered_on=run_on)   # F335 / CL-1415
            pool_ids.add(sid2)
            trips = measured
        if outcome != "continue":
            mark(cell, f"pilot: {outcome}", tier=tier, family=family,
                 trial_id=probe)
            continue

        # I27 HC-FREEZE (2026-10-03, R-7): the health checker's
        # freeze board is read before the judge. Fail-open — an
        # absent, unreadable or stale board freezes nothing; a
        # freeze on spawn_and_judge skips THIS cell's judgement,
        # recorded, and the loop continues.
        try:
            from adaptive_apex.health.freeze_board import frozen, record_refusal
            _frz, _why = frozen("spawn_and_judge", health_root=str(REPO / "data" / "health"), today=use_run_on)
        except Exception as _exc:                       # noqa: BLE001
            _frz, _why = False, f"freeze board unreadable ({_exc}); fail-open"
        if _frz:
            log(f"  [{sym}|{eff_name}] {_why}")
            record_refusal("spawn_and_judge", "CREATION LOOP", _why, use_run_on,
                           detail=f"{strategy.strategy_id} not judged",
                           health_root=str(REPO / "data" / "health"))
            mark(cell, "frozen: judge skipped (health freeze board)",
                 tier=tier, family=family)
            continue
        # CL-140 HOLDOUT DISCIPLINE (2026-10-08, addenda 642 and 643). Asked
        # BEFORE the judge, because 643 (1) is a refusal to re-judge and not
        # a correction applied afterwards: *"a cell whose verdict of record
        # is PASSED is not re-judged on held-out data"*.
        #
        # **FAIL-CLOSED, and the freeze board two blocks above is fail-OPEN
        # — the difference is deliberate.** A freeze board that cannot be
        # read says nothing about this cell, so proceeding is the safe
        # reading. A missing prior-read figure is different: under 642 a
        # re-read of a FAILED cell can never grant a pass, so the only
        # outcome it can produce is one the record already has, and refusing
        # loses nothing the estate may act on. Where the stores cannot be
        # read at all the dict is empty, the gate sees no prior rows, and the
        # cell is judged as a FIRST READ — which is the correct reading of
        # "no record exists to contradict".
        _hd_obs = len(dated) - dev_n
        _hd = hdx.decide(
            hdx.read_prior(_prior_cell_rows().get((sym, family, hunt_iv), [])),
            new_observations=_hd_obs)
        if not _hd.may_judge:
            log(f"  [{sym}|{eff_name}] holdout discipline: "
                f"{_hd.decision} — {_hd.reason[:160]}")
            mark(cell, f"holdout discipline: {_hd.decision}",
                 tier=tier, family=family)
            continue
        log(f"  [{sym}|{eff_name}] pilot survivor "
            f"{strategy.strategy_id} — judging")
        # CL-219 (F08): the other rules the plan admits here, for KC4's bar.
        # Never raises: a pool that cannot be built is handed on as
        # PoolUnavailable and the judge REFUSES under GATE with the reason.
        # CL-476 (R-CL476-1, addendum 1019): the fill the judge prices this
        # cell's decisions at. Never raises; a bar it cannot price falls back
        # to the next close, named on the row.
        _fill_plan = _judge_fill_plan(sym, series, hunt_iv, run_on,
                                      continuous=bool(getattr(args, "continuous",
                                                              False)))
        try:
            _xr_pool = cross_rule_pool(
                run_on=run_on, sym=sym, interval=hunt_iv, data_date=data_date,
                series=series, labels=labels, cost=cost, family=family,
                fill_plan=_fill_plan)
        except Exception as exc:                        # noqa: BLE001
            log(f"  [{sym}|{eff_name}] cross-rule pool unavailable: "
                f"{type(exc).__name__}: {exc}")
            from adaptive_apex.research import cross_rule_door as _xrd0
            _xr_pool = _xrd0.PoolUnavailable(
                f"{type(exc).__name__}: {str(exc)[:300]}")
        # F176 / CL-697 (RULED f5c169cc): the pipeline's dev-fitted selection,
        # re-asked on a walk-forward fold's TRAINING dates only — the same
        # window test, cost band, toll gate and screen, through the same one
        # copy of each statistic. The pilot is not re-asked: it reads trade
        # counts and regimes, never a return (fold_refit's docstring).
        # F198 / CL-37: a fold's turnover is ITS training span's, in completed
        # round trips; ~~`_tb=trips_bar`~~ handed every fold the whole series'
        # flips, holdout bars included.
        # F176 / CL-976 (K11, 2026-11-20, session A3): the fold's window need is
        # ITS training span's too. ~~`_need=need`~~ bound the DEVELOPMENT span's
        # need, read off a turnover that holds every fold's test window, so a
        # fold's "infeasible window" verdict read the bars it is tested on. The
        # need is now `window_bars_for` at the same minimum trades, on the
        # fold's own completed round trips; a span with none is refused first.
        # F08 / R-CL22-1 (PROVISIONAL, O1): the fold re-asks the SAME
        # calibrated screen as the sweep's registered look (`_screen_cal`),
        # its null seeded per fold ("#fold<k>"); no trial is opened. ~~the
        # coin, `_fr.screen(series, _pm, _ix, train_dates, warmup=rs.WARMUP)`~~
        # read a screen that admits 0.478 of null fold spans where the
        # sweep's admits 0.057-0.062 (the note's step 1, M2). The calibration
        # and the fold counter are BOUND where the selector is handed to the
        # judge (`functools.partial` below); unbound, `_cal` is None and the
        # fold reads the coin, as a direct caller of HEAD's selector did.
        def _fold_select(train_dates, _pm=posmap, _ix=iidx,
                         _mt=min_trades, _band=_cost_band, _mult=toll_multiple,
                         _cost=cost, _cal=None, _k=None):
            _tu = _trade_unit([_pm.get(_ix[d], 0) for d in train_dates],
                              prior=(_pm.get(_ix[train_dates[0]] - 1, 0)
                                     if train_dates else 0))
            if not _tu.completed:
                return False, ("no completed round trip on the training span: "
                               "no per-trip capture to gate")
            _need = window_bars_for(minimum_trades=_mt,
                                    trips_per_bar=_tu.trips_per_bar)
            if _need > len(train_dates):
                return False, (f"infeasible window: {_need} bars needed, "
                               f"{len(train_dates)} in the training span")
            _cap = _fr.capture_per_trip(series, _pm, _ix, train_dates,
                                        warmup=rs.WARMUP,
                                        trips_per_bar=_tu.trips_per_bar)
            if _band is not None:
                from adaptive_apex.research.cost_abstain import cost_verdict
                if cost_verdict(edge_bps=_cap * 1e4, band=_band).not_sure:
                    return False, "cost abstain (R6 NOT SURE) on the training span"
            if _cap < _mult * _cost:
                return False, (f"toll gate: {_cap*1e4:.1f}bps/trip < "
                               f"{_mult:.1f}x cost on the training span")
            _fcal = None
            if _cal is not None:
                import dataclasses as _dc
                _k[0] += 1
                _fcal = _dc.replace(_cal, look=f"#fold{_k[0]}")
            _s = _fr.screen(series, _pm, _ix, train_dates, warmup=rs.WARMUP,
                            calibrate=_fcal)
            if not _s.present:
                return False, ("screen: " + (_s.undecidable or "absent")
                               + " on the training span")
            return True, ""

        # R-CL22-1 (PROVISIONAL, O1): the fold re-asks the sweep's own
        # calibration, seeded per fold; no trial is opened
        _fold_select = __import__("functools").partial(
            _fold_select, _cal=_screen_cal, _k=[0])
        from adaptive_apex.research import cell_cost as _ccs
        final, row = judge_survivor(
            strategy.strategy_id, family, sym, series, labels,
            cost, trips, candidate, use_run_on, pool_ids,
            screening_note, interval=hunt_iv, cross_rule=_xr_pool,
            registered_day=run_on,          # CL-916: the run's day, not the data's
            station_strategy=strategy,      # F11 / CL-782: the nested station
            reservation=_reservation,       # F62 / CL-1269: one boundary
            fold_select=_fold_select,
            bars_per_year=bpy,
            capture_per_trip_bps=capture_per_trip * 1e4,
            cost_basis=cost_basis,
            # F01: judgements of THIS cell already on the stores, for the
            # shadow block's holdout re-read count. Read before this row is
            # appended, so it is the count BEFORE this judgement.
            prior_judgements=_prior_cell_reads().get(
                (sym, family, hunt_iv), 0),
            # F29 (CL-120): the same prior rows the discipline read, so the
            # row can count the reads that stood on another vintage.
            prior_rows=_prior_cell_rows().get((sym, family, hunt_iv), []),
            # CL-140: the gate's own decision, read above. It reaches
            # `final` in one direction (642's floor) and `effective_trials`
            # for an allowed retry (643 (3)); nothing else.
            discipline=_hd,
            # F12 (CL-51): the averaged rule is the judged object (814)
            judged_object=JUDGED_OBJECT,
            # CL-476 (R-CL476-1): the venue-executable fill, built above
            fill_plan=_fill_plan,
            # F12 / CL-361 (a+), RATIFIED (ledger 3070381a): a registry-priced
            # cell's station pays the registry per order at its running
            # equity; any other source's scalar is charged as a rate.
            order_charge=_ccs.order_charge(
                sym, as_of=run_on, round_trip=cost,
                share_price_usd=(series[-1][1] if series else None))
            if cost_source == _ccs.REGISTRY else None)
        # F10 (CL-06, and the health estate's ask item 1, *"the charged cost
        # per judged cell, bps and basis, as the judge used them"*): the cost
        # the doors were judged at, its source, and whether the ORDER EDGE can
        # price this instrument — `cost_source == "registry"` IS that, because
        # the registry was asked through T2's own oracle (`cell_cost`).
        from adaptive_apex.research import cell_cost as _ccm
        row["cost"] = _ccm.cost_record(cost=cost, source=cost_source,
                                       basis=cost_basis,
                                       # F213 / CL-779 (PROVISIONAL R-CL779-1):
                                       # the priced span beside the available
                                       # span, over the bars the judge consumed
                                       span=_ccm.priced_span(
                                           instrument=sym,
                                           dates=[d for d, _v in series],
                                           as_of=run_on))
        # F05 / CL-43: HOW this strategy was born, as a key the judged row
        # shares with its frozen record and its KC4 row, so a fold by route
        # (`creation_route.fold_judged`) reads a field and never prose.
        row["route"] = strategy.route
        # F198 / CL-786 (I30 (2), HC-PERSIST-ASK, addendum 545 §2 item 2): the
        # trade count in BOTH units, flips and round trips, as the cell sized
        # and as the pilot counted, so K08's `count` relation (flips ~ 2 x
        # trips on a 0/1 rule) has a field to read. Recorded, never gating.
        row["trade_unit"] = {
            "development": dev_unit.record(),
            "pilot_window": {"bars": pilot.window_bars,
                             "flips": pilot.window_flips,
                             "round_trips_opened": pilot.window_opened,
                             "round_trips_completed": pilot.completed_trades,
                             "count_basis": pilot.count_basis},
            "gates": False}
        # F12 / CL-783 (I30 (3), HC-PERSIST-ASK): the weight form the judged
        # strategy was FROZEN with, read off the strategy and never a literal,
        # on the failure and the pass row alike, so K02's constant-field rule
        # can see it (the trial row carries the same, trial_registry V3).
        row["w_form"] = strategy.w_form
        # F176 / CL-697: the day this judgement was MADE (the pass's own
        # `run_on`, threaded from `main`), which keys its ISO week's BHY
        # batch. A row's `run_on` is the cell's DATA date in continuous mode
        # (`cell_run_on`), which measured 427 of 6,601 rows into an earlier
        # week than one already written (lag up to 1,696 days).
        row["judged_on"] = run_on
        if _rj is not None:
            row["rejudge_of"] = _rj     # the late batch_id this answers
        mark(cell, f"judged: {row['judgement']}"
                   + (" FINAL PASS" if final else ""),
             tier=tier, family=family, trial_id=probe, judged=row)
        if not final:
            STATE.mkdir(parents=True, exist_ok=True)
            with open_append(FAILURES, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(row, ensure_ascii=False)
                         + "\n")
        if final:
            STATE.mkdir(parents=True, exist_ok=True)
            # F176 / CL-697 (RULED f5c169cc): a pass waits for its week's BHY
            # batch control. ~~`with PASSES.open("a", ...)`~~ — struck: the
            # closer in `main` promotes it to PASSES or refuses it to
            # FAILURES once the week has closed (`batch_control.close_due`).
            # the cost route F10 / CL-06's registration need reads, carried on
            # the pending row so the need is written at PROMOTION
            row["batch_cost_source"] = cost_source
            row["batch_cost_basis"] = cost_basis
            with open_append(PENDING, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(row, ensure_ascii=False)
                         + "\n")
            # ~~F10 / CL-06: the registration need written here, at
            # judgement~~ — moved, same call, to the batch closer in `main`
            # (F176 / CL-697): a pass the week's BHY refuses must leave no
            # registration need behind. The need still precedes T2.
            # NEVER STOP THE LOOP (operator, 2026-08-30): the
            # pass is on the file for the monitor; continue.
            log(f"\n*** FINAL PASS: {strategy.strategy_id} "
                f"({family} on {sym}) — PENDING its week's BHY batch "
                f"control, continuing ***")
    _cg.refresh_gaps(run_on)      # F03: one item per missing input, refreshed
    return n_next, cells_run


def _cached_hourly_rows(spec: dict, run_on: str) -> list:
    """F18 / CL-97 (R-CL97-1): the instrument's 1h rows ONLY where its 1h
    cache file already exists; [] otherwise. A missing file is never fetched
    here: `get_bars` on a cache miss would call the vendor, and the print
    repair must not spend a request to read a second opinion."""
    from adaptive_apex.data_vendors.market_data import cache_path
    sym = (spec.get("symbol") or "").strip()
    if not sym or not cache_path(sym, "1h").exists():
        return []
    return list(get_bars(spec, interval="1h", fetched_on=run_on))


class CellPrice(NamedTuple):
    """What creation charges ONE cell, and why (`price_cell`). A NamedTuple, as
    `InstrumentCell` is, so the lift adds nothing to the module's imports."""
    cost: float                  # round trip, a fraction, at the creation notional
    source: str                  # registry | a block's source | class_interim[_loader_failed]
    basis: str
    band: Optional[dict]         # the block's band, beside a block or interim only
    measured_on: str             # the band's measurement date, else ""


def price_cell(sym: str, spec: dict, *, cls: str, run_on: str,
               series: list) -> CellPrice:
    """The charge creation puts on one cell, AS OF `run_on` (F230 / CL-1003).

    The F10 chain (ledger addendum 685, R-F10-1..3 ratified), LIFTED from
    `prepare_instrument` so that ONE function prices a cell for creation and for
    any reader of an old verdict: the registry first (T2's own oracle), then a
    venue-measured block, then the declared interim keyed on what the instrument
    IS, then the F93 / CL-330 conversion for a non-registry charge. `series` is
    the cell's own (date, close) bars; only its last close is read (the share
    price a per-share schedule needs).

    Every input is asked AS OF `run_on`: the registry resolves by `known_by`,
    `cost_coverage.measured_index` reads no measurement taken after it, and
    `cost_blocks_for` is keyed on the day. One input is not dated: the
    targeting table's membership, read as it stands (named in
    `research/R-CL1003-forward-charge.md`, Pre-mortem (ii)). The body below is
    `prepare_instrument`'s own block, moved here VERBATIM with its ruled history;
    `prepare_instrument` now calls this.
    """
    # F10 `LOOP-COST-INPUT` (fault rows CL-17 and CL-06, ledger addendum of
    # 2026-10-12; `adaptive_apex/research/cell_cost.py` carries the rules and
    # `research/R-F10-loop-cost-input.md` the evidence). MOVED here from above
    # the series fetch, unchanged in what it reads, because a per-share
    # schedule (the four registered US equities) is not a number without the
    # share price, and the series' last close is the price this cell has.
    # Nothing between the old site and this one read `cost`.
    #
    # THREE SOURCES, SENIOR FIRST, priced at the ONE notional every published
    # block already uses (`cost_coverage.BLOCK_NOTIONAL_USD`):
    #   1. the REGISTRY, asked through T2's own oracle (`resolve_cost_dial`), so
    #      `cost_source == "registry"` IS "the order edge can price this" —
    #      before F10 the registry was never asked about an instrument the
    #      fabric did not target, and all nine it can price were charged the
    #      class interim (ATEYY 11.02 bps against 66.5; CHFSGD 11.02 against
    #      81.4);
    #   2. a venue-measured fabric block (strictly junior, as `G09` rules);
    #   3. the declared interim, keyed on WHAT THE INSTRUMENT IS and not on the
    #      universe bucket: 125 fx pairs sit in `equities_singles` and four
    #      crypto pairs in `research_only`, and both were charged the EQUITY
    #      figure.
    from adaptive_apex.research import cell_cost as _ccm
    _px = series[-1][1] if series and series[-1][1] else None
    _reg = _ccm.registry_cost(sym, as_of=run_on, share_price_usd=_px)
    # `G09 CP-FABRIC-COST` (2026-10-02): the fabric publishes a
    # per-instrument cost block and creation reads it. The flat
    # per-class constant was never laziness — it was *"the only thing
    # that can price a 120-row universe against a 10-row registry"*
    # (`prospecting/cost_coverage.py`). Coverage is now 105 of 120, so
    # the constant becomes the declared FALLBACK rather than the answer.
    #
    # Measured over those 105: the all-in round trip runs 160.24 to
    # 13,373.70 bps and **every one is DEARER than the 160 bps
    # constant**, because `CLASS_COST["crypto"]` is `2 x 80` — fee only,
    # with no spread term at all.
    # `G34 CP-SYMBOL-NS` (2026-10-03): the block is resolved across
    # TWO namespaces. This loop hunts the DATA-VENDOR spelling
    # (`ACA-USD.CC`) and every published block keys on the VENUE's own
    # symbol (`ACA-USD`), so a direct `.get(sym)` found 38 of the 148
    # published blocks and missed 110. **No suffix is stripped**: the
    # translation is READ from this entry's own operator-ruled
    # `trade_via`, and the venue it names is CHECKED against the
    # block's. See `cost_coverage.resolve_block_for_symbol`.
    from adaptive_apex.prospecting.cost_coverage import (
        resolve_block_for_symbol)
    _blocks = cost_blocks_for(run_on)
    _route = resolve_block_for_symbol(
        _blocks, symbol=sym,
        trade_via=spec.get("trade_via"))
    _blk = _route.block
    # **THE LOADER'S OWN FAILURE, READ RATHER THAN INFERRED
    # (addendum 549).** `cost_blocks_error` was written so a caller
    # could not read the sentinel as an instrument, and until this
    # date NOTHING CALLED IT. So when the loader died the fallback
    # basis said *"no cost block published for <sym>"* — true of the
    # map in hand and false about the world, since 148 blocks were
    # published and the loader had crashed before reading them. **A
    # per-class fallback that cannot say WHY is indistinguishable
    # from the feature being absent**, which is the exact sentence
    # the `except` in `cost_blocks_for` carries about the last time
    # this happened. Named here so the next loader failure is one
    # grep away instead of one build away.
    _loader_error = cost_blocks_error(run_on)
    if _reg.priced:
        cost = _reg.round_trip
        cost_source = _ccm.REGISTRY
        cost_basis = _reg.basis
    elif (_blk is not None and _blk.get("round_trip") is not None
          and _blk.get("source") != _ccm.REGISTRY):
        # A REGISTRY block is never read here: the registry was asked
        # directly above and refused, and a published registry block's
        # ~~`round_trip` is ONE leg (`cost_block` prices `side="BUY"` only),~~
        # ~~half the round trip — measured 2026-10-12 on CHFZAR, BTC and AMD.~~
        #
        # *Struck 2026-10-13 by the `CL-207` fold.* The halving is FIXED:
        # `cost_coverage.coverage_for` resolves both legs and a PRICED block's
        # round trip now equals T2's own dial exactly (40 of 40 cells, every
        # registered schedule at every grid size). **The guard stays and this
        # branch is unchanged**, on the reason that was always the other half
        # of it: a block is resolved at `cost_coverage.BLOCK_NOTIONAL_USD`
        # (USD 1,000) and creation prices at `cell_cost.CREATION_NOTIONAL_USD`
        # (USD 5,000, `R-F10-1`), and only a venue-measured fx block has a
        # declared carry to the second (`cell_cost.block_round_trip`). Reading
        # a registry block here would charge a cell at the wrong notional —
        # for AMD.US that is 7.78 bps against 2.18, 3.6x — so the registry is
        # asked directly, at the creation notional, or not at all.
        # The block is published at USD 1,000; an fx block is carried to the
        # creation notional (`cell_cost.block_round_trip` says how).
        cost, _carry = _ccm.block_round_trip(
            _blk, _ccm.cost_kind(sym, trade_via=spec.get("trade_via")),
            as_of=run_on)
        cost_source = _blk["source"]
        cost_basis = (_blk["basis"] + ("; " + _carry if _carry else "")
                      + "; " + _reg.absence_note)
    else:
        _kind = _ccm.cost_kind(sym, trade_via=spec.get("trade_via"))
        # CL-224: the trade route and the cell's own last close reach the
        # interim, and `derive_us=True` asks for the per-instrument derivation
        # of an unregistered US equity (published commission + one tick, or an
        # identified Roll-15m's 99% upper bound) in place of the constant.
        # F82 / CL-282: `derive_non_us=True` does the same for an unregistered
        # NON-US equity (the exchange's published tiered commission, its
        # levies and conditional taxes, and an identified Roll-15m's bound).
        cost = _ccm.kind_interim(
            _kind, symbol=sym, as_of=run_on, crypto_rt=CLASS_COST["crypto"],
            equity_rt=DEFAULT_COST,
            peers=_ccm.peer_round_trips(_blocks, _kind, as_of=run_on),
            trade_via=spec.get("trade_via"), share_price_usd=_px,
            derive_us=True, derive_non_us=True).round_trip
        _kind_basis = _ccm.kind_interim(
            _kind, symbol=sym, as_of=run_on, crypto_rt=CLASS_COST["crypto"],
            equity_rt=DEFAULT_COST,
            peers=_ccm.peer_round_trips(_blocks, _kind, as_of=run_on),
            trade_via=spec.get("trade_via"), share_price_usd=_px,
            derive_us=True, derive_non_us=True).basis
        cost_source = "class_interim"
        if _loader_error:
            # A DISTINCT source, because "no block for this symbol"
            # and "no blocks for anything" are different facts and
            # only one of them is about this instrument. Kept as a
            # REFINEMENT of the declared fallback rather than a
            # ternary, so `test_the_FALLBACK_is_declared_and_names_
            # itself_as_not_a_measurement`'s pin on the literal
            # assignment still holds — the check is right and does
            # not move for this build (R3).
            cost_source = "class_interim_loader_failed"
            _why = (f"THE COST BLOCK LOADER FAILED and no block could "
                    f"be read for ANY instrument: {_loader_error}")
        elif _blk is not None:
            _why = (_blk.get("reason")
                    or f"no cost block published for {sym}")
        else:
            # `G34`: the ROUTE's own reason, which names what was
            # tried — the symbol, the declared trade route, or the
            # venue contradiction that was refused. The old sentence
            # said only "no cost block published for <sym>" and could
            # not tell a missing block from a refused one.
            _why = _route.reason
        cost_basis = (
            f"declared per-class interim {cost*1e4:.0f}bps for class "
            f"{_kind!r} (universe bucket {cls!r}) — "
            "NOT a measurement of this instrument. "
            f"{_kind_basis}. " + _why + "; " + _reg.absence_note)
    if cost_source != _ccm.REGISTRY:
        # F93 / CL-330 (ruling 838, 2026-10-26): the currency conversion a
        # non-GBP buy pays, charged ONCE here for a block or an interim - the
        # same function the registry calls at lookup, so a registry-priced
        # cell (above) already carries it and never reaches this line.
        _conv, _conv_note = _ccm.conversion_for_cell(
            sym, kind=_ccm.cost_kind(sym, trade_via=spec.get("trade_via")),
            as_of=run_on, trade_via=spec.get("trade_via"))
        cost = cost + _conv
        cost_basis = cost_basis + "; " + _conv_note
    _cost_band = None
    if _blk is not None and cost_source != _ccm.REGISTRY:
        from adaptive_apex.prospecting.cost_coverage import (
            band_from_block)
        _cost_band = band_from_block(_blk)
    # F10 / CL-802 (pin 3): the MEASUREMENT a park is judged on, and the one
    # a relook compares against. Set only beside a band, so a class interim
    # or a registry figure can never trigger a relook.
    _cost_measured_on = (str(_blk.get("measured_on") or "")
                         if _cost_band is not None else "")
    return CellPrice(cost=cost, source=cost_source, basis=cost_basis,
                     band=_cost_band, measured_on=_cost_measured_on)


def prepare_instrument(spec: dict, *, cls: str, args, run_on: str,
                       hunt_ivs: dict) -> "Optional[InstrumentCell]":
    """ONE instrument at ONE interval, prepared and gated — or `None`.

    LIFTED OUT OF `main()` 2026-10-07 (step B of `L13 CR-SWEEP-STAGES`, fault
    `CL-19`) and proved a no-op by `scripts/mc_loop_stage_noop.py` rather
    than asserted to be one.

    **`None` IS A GATE, NOT AN ERROR, and every one of the six has already
    recorded itself through `mark()` before returning.** That is the whole
    reason this returns an Optional instead of raising: the six exits were
    `mark(); continue` inside the sweep, and the caller's `if cell_ctx is
    None: continue` preserves each of them one-for-one. The gate's I4 counts
    `mark()` calls and exits across the file for exactly this reason — the
    literature's dominant refactoring failure is a guard lost at a new call
    boundary (Di Penta et al. 2020: 71% of true positives are a bug in the
    refactored code, mostly logic, exception handling and initialisation).

    The six, in order: vendor-blocked intraday, any other fetch failure, the
    interval-aware bar floor (`X18` / `R7`), a stale series, an identity
    mismatch against the venue snapshot, and no regime labels. Pass all six
    and a prepared `InstrumentCell` comes back.

    SIX, AND IT WAS SEVEN UNTIL THE SCRIPT COUNTED. `research/R-CL19-loop-
    main-stages.md` said seven in its B2 and the apply script REFUSED rather
    than convert six — the seventh was the success path, counted as an exit
    by the hand that wrote the note. Corrected in the note with a dated line.
    This is why the apply script asserts the count instead of trusting it.

    WHAT IT DOES NOT DO: it does not advance the queue (`idx` stays the
    sweep's), it does not touch the budget, and it reads no clock. The one
    clock read in its body is `datetime.date.today()` under `--continuous`,
    which the code's own comment declares ORCHESTRATION — when to ask the
    vendor — and never a decision input; every trial below is dated by the
    DATA's own last bar.
    """
    from adaptive_apex.prospecting import cutover_comparison as _cutover_cc  # F336 / CL-1416 G3
    sym = spec["symbol"]
    hunt_iv = spec.get("_iv", "1d")
    _record().set_context(data_as_of=None)   # F09: no carry-over between
    # instruments — a refusal below is written with no data time, never
    # with the previous instrument's.
    # CP-VENDOR-4: the key carries the VENDOR.
    #
    # It was `sym` at 1d and `sym@interval` otherwise, and the
    # missing dimension was never the interval — addendum 409
    # corrected that. It is the vendor: a Binance -> Kraken
    # fallback cannot read a vendorless key, because it cannot
    # tell "try the other one" from "already tried both", and a
    # success on the second vendor cannot clear the first's mark.
    #
    # The bare `sym` form at 1d looked symbol-shaped only because
    # there has only ever been one daily vendor.
    #
    # **Backward compatible by construction**: every reader of
    # this key takes `split("@")[0]` for the symbol
    # (`research/cost_sensitivity.py`,
    # `scripts/mc_tiered_cost_pass_rate.py`,
    # `scripts/measure_creation_funnel_by_gate.py`), so a third
    # part changes nothing for them. Checked before changing it.
    try:
        from adaptive_apex.data_vendors.routing import (
            refusal_key, vendor_for_symbol)
        iv_key = refusal_key(sym, hunt_iv,
                             vendor_for_symbol(sym, hunt_iv))
    except Exception:
        # An unrouted combination must not stop the cell. The key
        # names the gap rather than silently dropping the vendor
        # dimension, so the row is still distinguishable.
        iv_key = f"{sym}@{hunt_iv}@UNROUTED"
    screening_note = str(spec.get("screening", "")) + \
        ("; trade route: " + str(spec.get("trade_via", ""))
         if spec.get("trade_via") else "") + \
        ("; RESEARCH-ONLY: " + str(spec.get("nearest_halal", ""))
         if cls == "research_only" else "")
    # F14 / CL-66: the fetch path's MEMORY. Until 2026-10-19 every failure
    # below was asked again on the next sweep whatever the vendor had said —
    # 3,015 (cell, error) pairs ten times or more, the worst 209 times, and
    # each EODHD 404 a charged call. `fetch_memory` decides WHEN the vendor
    # is asked again (park a refusal, pause a throttled or spent vendor,
    # back off a fault, a breaker per vendor, a retry budget); it never
    # decides whether data already HELD is used — a deferred key with a
    # cache is served from it, unrefreshed. Clock use is ORCHESTRATION.
    from adaptive_apex.data_vendors import fetch_memory as _fm
    _mem = _fm.shared(str(REPO))
    _fm_now = _fm.orchestration_now()
    try:
        _fm_vendor = vendor_for_symbol(sym, hunt_iv)
    except Exception:                                   # noqa: BLE001
        _fm_vendor = "unrouted"
    _fm_dec = _mem.decide(iv_key, vendor=_fm_vendor, now=_fm_now)
    if not _fm_dec.ask:
        if not _fm.cache_answers(spec, hunt_iv):
            return None            # remembered in the memory's store; no row
    try:
        # In continuous mode the cache refreshes when its last
        # bar is older than the wall-clock day — clock use is
        # ORCHESTRATION (when to ask the vendor), never a
        # decision input: every trial below is dated by the
        # DATA's own last bar, deterministically.
        refresh = False
        if args.continuous and _fm_dec.ask:
            import datetime as _dt
            cached = get_bars(spec, interval=hunt_iv,
                              fetched_on=run_on)
            today = _dt.date.today().isoformat()
            refresh = cached and cached[-1][0][:10] < today
        series = get_bars(spec, interval=hunt_iv,
                          fetched_on=run_on, refresh=refresh)
        if _fm_dec.ask:
            _mem.record_success(iv_key, vendor=_fm_vendor, now=_fm_now)
    except IntradayUnavailable as exc:
        _rr = _refusal_row(exc, sym, hunt_iv)
        mark(iv_key, f"vendor-blocked: {str(exc)[:90]}", refusal=_rr)
        _mem.record_failure(iv_key, vendor=_fm_vendor, now=_fm_now,
                            refusal=_rr, exc_type=type(exc).__name__,
                            detail=str(exc)[:160])
        return None
    except Exception as exc:
        # The MESSAGE, not just the class name. Until 2026-09-24 this
        # recorded `type(exc).__name__` alone, so 18,047 intraday
        # refusals read "no data: HTTPError" and carried no
        # diagnosable reason — one line below a handler that keeps
        # the status (ledger addendum 383). An HTTPError's str()
        # carries its code, and the code is what distinguishes a
        # PERMANENT absence (404: no data at this interval) from a
        # TRANSIENT one (429: we asked too fast). That distinction
        # must exist before anything records an availability verdict,
        # or a rate limit becomes a permanent blacklist.
        _rr = _refusal_row(exc, sym, hunt_iv)
        mark(iv_key, f"no data: {type(exc).__name__}: {str(exc)[:90]}",
             refusal=_rr)
        _mem.record_failure(iv_key, vendor=_fm_vendor, now=_fm_now,
                            refusal=_rr, exc_type=type(exc).__name__,
                            detail=str(exc)[:160])
        return None
    # F29 (CL-120): WHICH BYTES this series came from — the cache file's
    # published identity (`content_digest`, its vintage date) read from the
    # sidecar beside the file `get_bars` just read or wrote, BEFORE the
    # trusted-prefix cut and the truncation below change what the judge
    # consumes. The judged row carries it as `data.source`; the consumed
    # series' own digest is computed in `judge_survivor`. A sidecar without
    # the digest (written before F29) is recorded as such, never as empty.
    # The identity is ASKED of the data layer (`source_identity`: the file this
    # process actually served from), never re-derived as a path beside the
    # live cache — a drive whose `get_bars` is faked must read nothing live
    # (prod-49's I5 finding on `mc_loop_stage_noop`, logged and fixed).
    # F02 / CL-409: a 4h/8h series is every k-th hourly close; its hourly
    # rows let g4 split the candidate's block P&L exactly (amendment 6). The
    # same cache the resample just read; a failure only means g4 keeps the
    # blocks, named on the row.
    _HOURLY_ROWS.pop((sym, hunt_iv), None)
    if hunt_iv in ("4h", "8h"):
        try:
            _HOURLY_ROWS[(sym, hunt_iv)] = get_bars(spec, interval="1h",
                                                    fetched_on=run_on)
        except Exception as exc:                        # noqa: BLE001
            log(f"  [{sym}|{hunt_iv}] hourly rows for g4 not read: "
                f"{type(exc).__name__}: {str(exc)[:120]}")
    try:
        from adaptive_apex.data_vendors.market_data import (
            source_identity as _source_identity)
        _SOURCE_READINGS[(sym, hunt_iv)] = _source_identity(
            spec.get("symbol") or sym, hunt_iv)
        # F199 / CL-972: the served file itself, for the replay's first-print leg,
        # ASKED of the data layer (None where it served none), never re-derived here
        _SOURCE_PATHS.pop((sym, hunt_iv), None)
        from adaptive_apex.data_vendors.market_data import served_path as _served_path
        _sp = _served_path(spec.get("symbol") or sym, hunt_iv)
        if _sp:
            _SOURCE_PATHS[(sym, hunt_iv)] = _sp
    except Exception as exc:                            # noqa: BLE001
        _SOURCE_READINGS[(sym, hunt_iv)] = {
            "file": None, "digest": None,
            "why": f"source identity not read: {type(exc).__name__}: "
                   f"{str(exc)[:120]}"}
    # `F43 CR-TRUSTED-PREFIX` (fault `CL-142`, addendum of 2026-10-08).
    # R-TB-4: *"Bars beyond it are declared incomplete and must not be
    # consumed: excluded from replay windows and from fitting, with the
    # exclusion visible rather than silent... A consumer that ignores the
    # marker is the defect."* THIS IS THAT CONSUMER. Ratified 2026-08-14 and
    # reaching no loop until now: 870 of 5,105 loadable cells were fitted one
    # bar past their own declared prefix, and the newest bar is the one a live
    # decision keys on. Research: `research/R-CL142-trusted-prefix-at-the-sweep.md`.
    #
    # **IT SITS ABOVE `TRUNCATE` AND THAT IS NOT INCIDENTAL:** `trusted_bars`
    # counts FROM THE START, so the front-trim below invalidates it. Moving
    # these lines after it would drop the wrong bars silently.
    #
    # Where the series' own record cannot answer (146 cache files today, 134
    # of them the legacy `_ohlcv` shape) NOTHING is excluded and the state is
    # recorded by name — an exclusion needs a declaration, and refusing here
    # would stop the sweep on a sidecar that predates the schema.
    _tr = tsx.trusted_reading(series, spec.get("symbol") or sym, hunt_iv)
    _TRUSTED_READINGS[iv_key] = _tr.as_dict()
    series = _tr.kept
    # F03 / CL-1483 (session A8, 2026-12-22; BUILT PROVISIONALLY under ledger
    # note 0766b79b): a daily bar dated on a day the venue never trades (FX
    # weekend closes, CL-966) is DROPPED here as the forward path drops it
    # (`forward_series.off_session`, CL-1113), so creation and paper judge one
    # series. ~~The WEEKDAY leg only: the calendar's holiday table is wrong for
    # past years (CL-1517).~~ F14 / CL-1517 (session A5, 2026-12-22): the
    # calendar now answers a past year with the rule in force that year, so the
    # HOLIDAY leg is applied too (research/R-CL1517-dated-holidays.md: on the
    # live caches the dated calendar's remaining non-FX drops are 406 bars, 351
    # of them a repeated close). Below the trusted-prefix cut on purpose: that cut
    # counts from the start and dropping interior dates after it cannot move
    # what it declared trusted. Research: research/R-F03-11-bare-key-and-fx-session.md.
    _OFF_SESSION_READINGS.pop((sym, hunt_iv), None)
    if hunt_iv == "1d":
        from adaptive_apex.testing.forward_series import off_session as _off_session
        series, _os_dropped = _off_session(series, spec.get("symbol") or sym, hunt_iv,
                                           holidays=True)
        _OFF_SESSION_READINGS[(sym, hunt_iv)] = {
            "rule": "off_session", "holidays": True, "dropped": len(_os_dropped),
            "last": list(_os_dropped[-3:])}
        if _os_dropped:
            log(f"  [{sym}|{hunt_iv}] off-session: {len(_os_dropped)} bar(s) dated on a "
                f"day the venue never trades dropped (CL-1483)")
    # F03 / CL-941, CL-948 (session A2, 2026-11-20; BUILT PROVISIONALLY under
    # ledger note 0766b79b, Hussain reviews after): a junk LEADING BLOCK of a
    # daily series (CHRW's one print 15.8x the next session, MRVL's three bars on
    # a 4x split basis) is neutralised IN PLACE before anything reads it: each
    # flagged bar takes the first good bar's value, the dates stay, so the
    # count-based holdout boundary does not move. Research and gates:
    # research/R-CL941-junk-first-bar.md, research/R-CL948-leading-block.md.
    # Above TRUNCATE on purpose: the rule reads the vendor's own first bars.
    _FIRST_BLOCK_READINGS.pop((sym, hunt_iv), None)
    if hunt_iv == "1d":
        from adaptive_apex.series import first_block as _fblk
        series, _fb_reading = _fblk.neutralise(series)
        _FIRST_BLOCK_READINGS[(sym, hunt_iv)] = _fb_reading
        if _fb_reading.get("state") == _fblk.NEUTRALISED:
            log(f"  [{sym}|{hunt_iv}] first block: {_fb_reading['block_bars']} leading "
                f"bar(s) neutralised, jump x{_fb_reading['jump_factor']:.2f} at "
                f"{_fb_reading['jump_between'][1]} (CL-941, CL-948)")
    # F18 / CL-97, R-CL97-1 (session A2, 2026-12-02; BUILT PROVISIONALLY under
    # ledger note 0766b79b, Hussain reviews after): a daily print the outlier
    # policy's neighbour rule flags, that the next bar undoes, AND that the
    # instrument's own CACHED 1h record refutes, is set to the previous close in
    # place (dates kept); every other flag is only recorded. No 1h file is no
    # refutation, and none is fetched for this. Research and gate:
    # research/R-CL97-1-bad-print-alter.md, scripts/mc_cl97_1_corroborated_repair.py.
    _PRINT_REPAIR_READINGS.pop((sym, hunt_iv), None)
    if hunt_iv == "1d":
        try:
            from adaptive_apex.research.outlier_policy import load_policy as _olp
            from adaptive_apex.series import print_repair as _prep
            _h1 = _prep.day_returns(_cached_hourly_rows(spec, run_on))
            series, _pr_reading = _prep.repair(series, _olp("."), _h1)
            _PRINT_REPAIR_READINGS[(sym, hunt_iv)] = _pr_reading
            if _pr_reading.get("state") == _prep.REPAIRED:
                log(f"  [{sym}|{hunt_iv}] print repair: "
                    f"{len(_pr_reading['repaired'])} refuted print(s) set to the "
                    f"previous close (R-CL97-1)")
        except Exception as exc:                        # noqa: BLE001
            _PRINT_REPAIR_READINGS[(sym, hunt_iv)] = {
                "rule": "print_repair", "state": "NOT_JUDGED",
                "why": f"{type(exc).__name__}: {str(exc)[:160]}"}
            log(f"  [{sym}|{hunt_iv}] print repair not run: "
                f"{type(exc).__name__}: {str(exc)[:120]}")
    if sym in TRUNCATE:
        series = [(d, p) for d, p in series
                  if d >= TRUNCATE[sym]]
    # `X18 / R7` (2026-10-02, addendum 493): the floor is now
    # INTERVAL-AWARE and carries the SAME DURATION the daily floor
    # always meant — 252 + 252 trading days. The bare 504 admitted
    # 5.25 days of 15-minute history, which is why 98.1% of intraday
    # cells died on DATA after passing this gate.
    floor = hunt_floor_bars(hunt_iv)
    # F14 / CL-16: X18 / R7's ruled duration is 504 TRADING days. The table
    # above expresses it at 24 trading hours a day, which is true of a
    # continuous venue and of nothing else: a US equity's 15m series holds
    # ~26-31 bars a trading day, so SPY's six years (39,399 bars) failed a
    # "two-year" floor of 48,384. On a session venue the floor in bars is
    # 504 of THIS series' own trading days — its median bars per date,
    # never above the table's 24-hour figure, so no continuous series moves.
    if hunt_iv not in ("1d", "daily") and series:
        floor = session_floor_bars(series, hunt_iv)
    if len(series) < floor:
        mark(iv_key, f"gate: {len(series)} bars < {floor} "
                     f"({hunt_iv} floor, same duration as 504 daily)")
        # F03 (CL-54): the shortfall is RECORDED with its route, so the
        # remedy branch is walked rather than quoted.
        _cg.park_history(run_on=run_on, iv_key=iv_key, symbol=sym,
                         interval=hunt_iv, have=len(series), need=floor)
        return None
    # Series-quality gate (addendum 226): the sentinel's stale /
    # identity checks, applied where the HUNT reads the same
    # cache — 91 of 353 cached series were dead-token history
    # and 15 fresh ones tracked the wrong asset (JUP/ARB class);
    # trials on those series measure nothing about the listed
    # instrument. Reference snapshot is edge-fetched; absent, the
    # identity half is a named gap and only staleness gates.
    from adaptive_apex.prospecting.sentinel import (
        IDENTITY_MAX_RATIO, STALE_MAX_AGE_DAYS, _age_days)
    _age = _age_days(series[-1][0], run_on)
    _ref = _reference_prices().get(f"{sym.split('.')[0]}")
    from adaptive_apex.data_vendors.kraken_reference import age_note as _age_note
    _ref_note = _age_note(_REF_CACHE.get("fetched_on"), run_on) if _ref else ""
    # F03 `DATA-GATE-GATES-NOTHING` (CL-39, CL-40; addendum 665 sub-ruling
    # 1): station 1 DECIDES, through the checks whose authority carries the
    # ruling's three pieces of evidence (`config/data_gate_checks.yaml`). The
    # stale and identity refusals above were this loop's own literals; they
    # are now two of those checks, same lines, same progress-row prefixes. A
    # seamed series goes through CL-40's repair first, and is judged on its
    # repaired closes or refused for a refetch. A FAIL-screened instrument
    # spends no creation budget (sub-ruling 2). Every shadow check's verdict
    # lands on the gate record as `would_refuse`, never acted on.
    from adaptive_apex.data_vendors.freshness import INTERVAL_SECONDS
    _f03 = _cg.gate_instrument(
        run_on=run_on, iv_key=iv_key, symbol=sym, spec=spec,
        research_only=(cls == "research_only"), interval=hunt_iv,
        series=series, window_bars=floor,
        interval_seconds=INTERVAL_SECONDS.get(hunt_iv, 86400),
        reference_price=_ref, age_days=_age,
        data_file=_tr.data_file, launch_date=TRUNCATE.get(sym), reference_note=_ref_note)
    if _f03.error:
        # The gate could not build its context: the pre-F03 inline
        # refusals run exactly as before, so the loop is never less strict.
        if _age is not None and _age > STALE_MAX_AGE_DAYS:
            mark(iv_key, f"gate: stale series — last bar "
                         f"{series[-1][0]} is {_age}d old "
                         f"(dead/wrong-entity vendor data)")
            return None
        if _ref and series[-1][1] and series[-1][1] > 0:
            import math as _math
            _ratio = abs(_math.log(series[-1][1] / _ref))
            if _ratio > _math.log(IDENTITY_MAX_RATIO):
                mark(iv_key, f"gate: identity mismatch — cached "
                             f"{series[-1][1]:.6g} vs venue "
                             f"{_ref:.6g} "
                             f"({_math.exp(_ratio):.0f}x apart, {_ref_note}): "
                             "probable ticker collision")
                return None
    elif _f03.refusal:
        _GATE_RECORDS[iv_key] = {"ready": False, **_f03.record()}
        _gh = _cutover_cc.gate_history(STATE, run_on, iv_key, False)   # F336 / CL-1416 G3
        if _gh:
            log(f"data-gate history row NOT recorded for {iv_key}: {_gh}")
        mark(iv_key, _f03.refusal)
        _cg.refresh_gaps(run_on)
        return None
    series = _f03.series
    labels = filtered_labels(
        [{"ts": d, "close": p} for d, p in series])
    if not labels:
        mark(iv_key, "gate: no labels")
        return None
    # C10 (item 14 S2): the ruled data gate's verdict RECORDED
    # beside the loop's own gates above — it changes no verdict
    # here (its tradeable=None is a hard fail by design, and the
    # loop has already ruled on these series). The record feeds
    # the fabric's hand_off rows and the feasibility feedback.
    _GATE_RECORDS[iv_key] = cf.data_gate_record(
        instrument=iv_key,
        dated_closes=dict(series), bar_size=hunt_iv,
        provenance=(f"vendor cache via get_bars(interval={hunt_iv}, "
                    f"fetched_on={run_on}); adjusted closes"
                    + (f"; truncated at {TRUNCATE[sym]}"
                       if sym in TRUNCATE else "")),
        tradeable=({"PASS": True, "FAIL": False}.get(
            _f03.screening.status) if _f03.screening is not None
            else (False if cls == "research_only" else True)),
        regime_labels=labels,
        family_trips_per_bar=GATE_TRIPS_PER_BAR,  # F254 / CL-937
        minimum_trades_per_cell=MIN_TRADES,
        minimum_trades_provenance=MIN_TRADES_BASIS)
    _GATE_RECORDS[iv_key]["tradeable_basis"] = (
        "the instrument's SCREENED status (F03, CL-39 sub-ruling 2: "
        "PASS -> True, FAIL -> False, unscreened -> None, which is not "
        "eligibility); creation is refused for FAIL only"
        if _f03.screening is not None else
        "membership under a tradeable class of the operator's "
        "hand-ruled universe file (research_only -> False); the F03 gate "
        "context failed: " + str(_f03.error))
    _GATE_RECORDS[iv_key].update(_f03.record())
    # F254 / CL-937: ~~"the most demanding family turnover prior, so
    # can_test is the conservative reading across families"~~, said of
    # every bar size; at 1h it is not (R-CL895-1 E1)
    _GATE_RECORDS[iv_key]["turnover_basis"] = _turnover_basis(hunt_iv)
    # F258 / CL-949 (R-CL949-1, PROVISIONAL): the per-cell reading PER
    # FAMILY. `evaluate` above was handed the cross-family minimum
    # (GATE_TRIPS_PER_BAR) for its instrument checks; its one-figure cells
    # read every daily cell cannot-test (R-CL949 F2), so `untestable_cells`
    # is replaced here by the cells NO marked family can test (None where no
    # family is marked at this bar size) and the detail goes on its own keys.
    if _GATE_RECORDS[iv_key].get("ready") is not None:
        from adaptive_apex.research.creation_feedback import marked as _marked
        from adaptive_apex.research.data_gate import family_cell_reading
        try:
            _fam = family_cell_reading(
                {ts: _marked(lab) for ts, lab in labels.items()},
                bar_size=hunt_iv, family_turnover=TURNOVER,
                measured_on=TURNOVER_MEASURED_ON,
                withheld=TURNOVER_UNIT_IN_DISPUTE,
                minimum_trades_per_cell=MIN_TRADES)
            _GATE_RECORDS[iv_key].update(
                untestable_cells=_fam["untestable_cells"],
                untestable_cells_meaning=(
                    "cells no family marked at this bar size can test "
                    "(F258 / CL-949; before it, cells under the cross-family "
                    "minimum); None: no family is marked at this bar size"),
                family_cells=_fam["cells"], family_priors=_fam["families"])
        except Exception as _exc:   # recorded, never a stopped loop
            _GATE_RECORDS[iv_key]["family_cells_error"] = (
                f"{type(_exc).__name__}: {_exc}"[:200])
    # F43 (CL-142): R-TB-4 requires the exclusion be *"visible rather than
    # silent"*, so it goes on its OWN key of the record the loop already
    # writes, and from there onto the fabric's hand-off rows. It says NOT
    # APPLIED with its state where the record could not answer, so a reader
    # can tell "nothing excluded" from "nothing asked".
    #
    # **IT IS NOT APPENDED TO `provenance=` ABOVE, AND THAT WAS FOUND BY
    # RUNNING IT.** This first did exactly that, on the belief the gate
    # record carried its own provenance string. `creation_feedback.
    # data_gate_record` CONSUMES that argument into `evaluate()` and returns
    # a dict without it, so the note reached a reader nowhere — R-TB-4's
    # visibility requirement silently unmet by the one edit that claimed to
    # meet it. An own key also cannot perturb the data gate's verdict.
    _GATE_RECORDS[iv_key]["trusted_prefix"] = _tr.note()
    _gh = _cutover_cc.gate_history(STATE, run_on, iv_key,          # F336 / CL-1416 G3
                                   _GATE_RECORDS[iv_key].get("ready"))
    if _gh:
        log(f"data-gate history row NOT recorded for {iv_key}: {_gh}")
    try:      # written per instrument: the fabric's hand_off rows
        STATE.mkdir(parents=True, exist_ok=True)   # read it mid-sweep
        from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
        _dr.write_text(STATE / "bg_data_gate.json", json.dumps({"run_on": run_on, "records": _GATE_RECORDS},
                       indent=1, sort_keys=True), encoding="utf-8")
    except Exception:
        pass

    # F10 `LOOP-COST-INPUT` (ledger addendum 685): the cell's charge. MOVED,
    # verbatim with its ruled history, into `price_cell` (F230 / CL-1003), so
    # creation and any reader of an old verdict price a cell through ONE
    # function; it is asked here exactly as the inline block was, after the
    # series fetch (a per-share schedule needs the cell's last close).
    _price = price_cell(sym, spec, cls=cls, run_on=run_on, series=series)
    cost, cost_source, cost_basis = _price.cost, _price.source, _price.basis
    _cost_band, _cost_measured_on = _price.band, _price.measured_on

    data_date = series[-1][0]
    cell_run_on = data_date if args.continuous else run_on
    # F09 / CL-69: every progress row this instrument's cells write carries
    # the DATA's own time beside the stamp this run minted.
    _record().set_context(data_as_of=data_date)
    return InstrumentCell(
        sym=sym, hunt_iv=hunt_iv, series=series, labels=labels,
        data_date=data_date, cell_run_on=cell_run_on, cost=cost,
        cost_source=cost_source, cost_basis=cost_basis,
        cost_band=_cost_band, screening_note=screening_note, f03=_f03,
        cost_measured_on=_cost_measured_on)


if __name__ == "__main__":
    # F107 / CL-1238: one process per loop per store, held by the OS for this process's life;
    # a second process of this loop exits 75 and writes nothing (adaptive_apex/runtime/loop_lock.py)
    from adaptive_apex.runtime.loop_lock import hold_for
    hold_for("creation", __file__)
    import time
    # RUNTIME REACH (R-9, overturned by Hussain 2026-10-06). Records which
    # functions this standing entry point actually EXECUTES, which is the
    # question `R-5` asks and static tracing cannot answer for a call made
    # through a dict, a getattr, a lazy import or a C-level callback.
    # Measured at -1.4% against baseline; FAIL-OPEN, so a watcher fault
    # cannot stop this loop. See adaptive_apex/health/runtime_reach.py.
    from adaptive_apex.health.runtime_reach import arm, cycle_done
    ap_probe = "--continuous" in sys.argv
    _run_id = f"creation-{int(time.time())}"
    arm("creation", _run_id)
    if not ap_probe:
        main()
        cycle_done()
    else:
        while True:   # runs until the operator stops the task
            main()
            cycle_done()
            time.sleep(3600)

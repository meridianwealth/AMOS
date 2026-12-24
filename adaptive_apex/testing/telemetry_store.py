"""The execution telemetry store — post-test outcomes as a store, written
at decision time. Spec v3's `post_test_outcomes` plus correction 2's
verdict ledger, to the letter.

**THE CONTRACT, ENFORCED IN CODE:** everything here is written AT
DECISION TIME — every writer requires the decision's own date and every
required field of its shape, and refuses a partial row rather than
accepting a placeholder. *"Reconstruction after the fact is not a
record"*: there is no update path, no backfill path, and no default for
a measurement nobody took. A field that genuinely cannot be measured is
declared `not_applicable` WITH ITS REASON — a stated gap, never a
silent zero (the cost registry's own three rules, applied to telemetry).

FOUR SHAPES, ONE FILE EACH (append-only JSONL):

* **per-trade** — decision price and time, order route, fills and
  partials, the live-vs-twin shortfall split into its four Perold parts
  (delay / explicit / implicit / opportunity), execution delay in bars,
  regime label at decision vs realised, venue fees.
* **per-period** — running-score update, CUSUM state per channel,
  dials-vs-F28 comparison, capacity signal, counterparty act observed.
* **per-batch** — the calibration record INCLUDING THE LOSERS: the full
  candidate table, pins and parks with reasons and the counterfactual
  allocation, hysteresis holds, near-miss dial events, channel-silence
  periods, and the envelope and threshold versions in force.
* **verdict ledger** (correction 2, addendum 138) — every promote /
  hold / demote / retire with the CHANNELS THAT FIRED, the EVIDENCE
  VALUES at decision time, the THRESHOLDS IN FORCE, and the batch id —
  the record the tester-calibration loop (M-R1–M-R7) consumes. A store
  without these rows orphans that spec.

[Dated note, 2026-10-07, `L12 CR-FORWARD-EXPOSURE`: "four shapes" was
already not the file's whole content — `scripts/t1_paper_run.py` writes
`bucket_fields` rows into the same file (T-R20), and `health/monitors.py`
names them. This act adds a sixth, **per-exposure** (`write_exposure`),
for a run in which a strategy wrote no period row because every leg was
blocked. Readers here filter by shape, so neither moves a period count.]

DETERMINISM: dates are threaded, never read from a clock; writes are
pure appends; identical inputs produce identical rows.
"""

from __future__ import annotations

import json
import pathlib
from typing import Mapping, Optional, Sequence
from adaptive_apex.governance.locked_append import open_append

SHORTFALL_PARTS = ("delay", "explicit", "implicit", "opportunity")
#: An order's two sides (F289 / CL-1234).
TRADE_SIDES = ("buy", "sell")
#: The parts written as a raw PRICE move, whose cost is the side's sign times
#: the move; `explicit` is a fee, a cost on either side, and is never signed.
PRICE_MOVE_PARTS = ("delay", "implicit", "opportunity")
#: The writers whose fill construction is known exactly: the paper twin fills
#: a buy at close * (1 + c) and a sell at close * (1 - c), with c > 0 refused
#: below zero and c * 1e4 written as the explicit part (`t1_paper._charge`).
PAPER_TWIN_ROUTES = ("paper-pessimistic-v1", "paper-pessimistic-averaged-v1")
VERDICTS = ("promote", "hold", "demote", "retire")
STAGES = ("T0", "T1", "T2", "T3")


class StoreRefused(Exception):
    """The store was offered something that is not a decision-time record."""


def _require(row: Mapping, fields: Sequence[str], shape: str) -> None:
    missing = [f for f in fields
               if row.get(f) is None or row.get(f) == ""]
    if missing:
        raise StoreRefused(
            f"{shape}: missing {missing}. Every field of a decision-time "
            "record is present AT the decision or the row is refused — a "
            "gap is declared as not_applicable with its reason, never "
            "left blank and never defaulted.")


def _append(path, row: Mapping) -> None:
    p = pathlib.Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open_append(p, "a", encoding="utf-8") as fh:
        from adaptive_apex.governance.live_root import stamp_row
        fh.write(json.dumps(stamp_row(dict(row)), ensure_ascii=False) + "\n")  # CL-244, addendum 717 ruling 1: every record row carries the release id


def write_trade(path, *, strategy_id: str, decided_on: str,
                stage: str, decision_price: float, order_route: str,
                fills: Sequence[Mapping],
                shortfall: Mapping,
                execution_delay_bars: float,
                regime_at_decision: str, regime_realised: str,
                venue_fees_bps: float,
                decision_bar: Optional[str] = None,
                fill_timing: Optional[Mapping] = None,
                cost: Optional[Mapping] = None,
                scored_series: Optional[str] = None,
                side: Optional[str] = None) -> dict:
    """One trade's record, shortfall in all four Perold parts.

    `side` (F289 / CL-1234): "buy" or "sell", the ORDER's side, written
    top-level when given and refused if it is anything else. The paper twin
    always passes it. **The `delay` part on a paper-twin row is the RAW move
    from the decision close to the fill bar's close, in bps, side-unsigned,
    as it has been written since the first row**; it is not re-signed here,
    so one column never carries two conventions in an append-only store. Its
    COST, adverse positive on either side, is read through
    `shortfall_cost_bps`, the one signed reader, which takes the side from
    this field, else from `cost.side`, else derives it from the paper twin's
    own construction, else says it cannot.

    `scored_series` (F57 / CL-813, R-F57-1 option (H), PROVISIONAL): the
    declared scoring series the paper twin stepped this trade on, written
    as `series_seam.TAG` only when given; absent = the research series.

    `shortfall` maps EVERY part in `SHORTFALL_PARTS` to either a number
    or the pair ``{"not_applicable": "<reason>"}`` — a missing part is
    refused, because an absent decomposition silently becomes "zero
    cost" the first time anyone sums the columns.

    **On a trade row `decided_on` is the FILL bar, and has been since the
    first row** (F16 / CL-525, 2026-11-04): the paper twin wrote the bar its
    order executed on under that name, and every reader of a trade row
    (`scripts/t2_live_run.py`'s fills, quantities and flat-fee dates,
    `forward_intake`'s window, the fx-notional and point-in-time gates)
    reads it as the fill date. The name stays so no reader changes meaning.
    `decision_bar` is the bar whose CLOSE the decision read, the stamp
    Perold's delay part is measured from (`decision_price` is that close);
    it must be strictly before the fill bar, or the row is refused — a
    decision cannot share or follow the bar it fills on. `fill_timing`
    (CL-523) states how a sub-day fill was timed: the delay in seconds, its
    basis, and the decision, due and fill instants. Both are optional only
    for the writers that predate them; the paper twin always passes
    `decision_bar`.

    `cost` (F95 / CL-801, R-CL801-1 option T-prime, ruled in ledger addendum
    1538): the paper twin's record of the rate it charged this fill, from
    `testing/paper_rate`: its `status` (PRICED or UNPRICED), the instrument,
    the bar date, the bar close, the side and `equity_charge_bps`, the
    charge the engine applied to its equity. An UNPRICED fill (no schedule
    known on its bar date) carries `{"unpriced": "<reason>"}` as its explicit
    part, never a number, and `venue_fees_bps` None: a reader that sums the
    numeric parts cannot read it as zero cost by accident, because it is
    not a number, and `paper_rate` restates it at the judge day.
    """
    _unpriced = (cost or {}).get("status") == "UNPRICED"
    if stage not in STAGES:
        raise StoreRefused(f"stage {stage!r} is not in {STAGES}")
    if decision_bar is not None and not str(decision_bar) < str(decided_on):
        raise StoreRefused(
            f"per-trade: decision_bar {decision_bar!r} is not before the fill "
            f"bar {decided_on!r}: a decision cannot share or follow the bar "
            "its order fills on (T-R1's one bar of delay)")
    for part in SHORTFALL_PARTS:
        v = shortfall.get(part)
        if v is None:
            raise StoreRefused(
                f"per-trade: shortfall part {part!r} is absent. The four "
                "Perold parts are the record; a missing one is a "
                "measurement read as zero by every consumer.")
        if (_unpriced and part == "explicit" and isinstance(v, Mapping)
                and str(v.get("unpriced", "")).strip()):
            continue
        if isinstance(v, Mapping) and not str(
                v.get("not_applicable", "")).strip():
            raise StoreRefused(
                f"per-trade: shortfall part {part!r} declared "
                "not_applicable without a reason (R1)")
    extra = set(shortfall) - set(SHORTFALL_PARTS)
    if extra:
        raise StoreRefused(f"per-trade: unknown shortfall parts {extra}")
    if side is not None and side not in TRADE_SIDES:
        raise StoreRefused(
            f"per-trade: side {side!r} is not one of {TRADE_SIDES} (CL-1234)")
    row = {"shape": "trade", "strategy_id": strategy_id,
           "decided_on": decided_on, "stage": stage,
           "decision_price": decision_price, "order_route": order_route,
           "fills": list(fills), "shortfall": dict(shortfall),
           "execution_delay_bars": execution_delay_bars,
           "regime_at_decision": regime_at_decision,
           "regime_realised": regime_realised,
           "venue_fees_bps": venue_fees_bps}
    if decision_bar is not None:
        row["decision_bar"] = decision_bar
    if fill_timing is not None:
        row["fill_timing"] = dict(fill_timing)
    if cost is not None:
        row["cost"] = dict(cost)
    if scored_series is not None:
        row["scored_series"] = str(scored_series)
    if side is not None:
        row["side"] = side
    _require(row, ("strategy_id", "decided_on", "order_route",
                   "regime_at_decision", "regime_realised"), "per-trade")
    _append(path, row)
    return row


def _trade_side(row: Mapping):
    """(side, basis) for a trade row; (None, reason) where it cannot be said.

    Order: the row's own `side` (CL-1234), then `cost.side` (CL-801's rate
    record), then — for a paper-twin route only — the twin's construction:
    the fill bar's close is decision_price * (1 + delay / 1e4), a buy fills
    at close * (1 + c) and a sell at close * (1 - c), and c * 1e4 is the
    explicit part, so the side is exact where the fill's offset from the
    close matches the explicit part in size. Anything else is not a guess:
    measured 2026-12-24 on the live store, 89 trade rows, 78 with no side,
    every one determinate this way and 11 of 11 agreeing with a recorded side.
    """
    s = row.get("side")
    if s in TRADE_SIDES:
        return s, "recorded"
    s = (row.get("cost") or {}).get("side") if isinstance(row.get("cost"), Mapping) else None
    if s in TRADE_SIDES:
        return s, "recorded on cost"
    if row.get("order_route") not in PAPER_TWIN_ROUTES:
        return None, (f"no side recorded and route {row.get('order_route')!r} is not a "
                      "paper-twin route whose fill construction is known")
    try:
        dp = float(row["decision_price"])
        delay = float((row.get("shortfall") or {})["delay"])
        fill = float((row.get("fills") or [{}])[0]["px"])
        ex = float((row.get("shortfall") or {})["explicit"])
    except (KeyError, IndexError, TypeError, ValueError):
        return None, "no side recorded and the row lacks a numeric decision, delay, fill or fee"
    close = dp * (1.0 + delay / 1e4)
    if close <= 0 or ex <= 0:
        return None, "no side recorded and no positive charge to read it from"
    off = (fill / close - 1.0) * 1e4
    if abs(abs(off) - ex) > max(1e-6, 1e-6 * ex):
        return None, (f"no side recorded and the fill's offset {off:+.6f} bps does not "
                      f"match the explicit charge {ex:.6f} bps: not the twin's construction")
    return ("buy" if off > 0 else "sell"), "derived from the paper twin's construction"


def shortfall_cost_bps(row: Mapping) -> dict:
    """F289 / CL-1234: a trade row's four Perold parts as COSTS, adverse positive
    on either side — the one reader that may sum them across buys and sells.

    The price-move parts (`PRICE_MOVE_PARTS`) are the side's sign times the
    recorded move; `explicit` is a fee and is returned as written. A part that
    is `not_applicable` or `unpriced`, or a price-move part whose side cannot
    be said, is None with its reason, never a zero.
    """
    side, basis = _trade_side(row)
    sf = row.get("shortfall") or {}
    parts, reasons = {}, {}
    for part in SHORTFALL_PARTS:
        v = sf.get(part)
        if isinstance(v, Mapping):
            parts[part] = None
            reasons[part] = str(v.get("not_applicable") or v.get("unpriced") or v)
            continue
        try:
            x = float(v)
        except (TypeError, ValueError):
            parts[part], reasons[part] = None, f"not a number: {v!r}"
            continue
        if part not in PRICE_MOVE_PARTS:
            parts[part] = x
        elif side is None:
            parts[part], reasons[part] = None, f"side unknown: {basis}"
        else:
            parts[part] = x if side == "buy" else -x
    return {"side": side, "side_basis": basis, "parts": parts, "reasons": reasons}


def write_period(path, *, strategy_id: str, period_end: str, stage: str,
                 running_score, cusum_state: Mapping,
                 dials_vs_f28: Mapping, capacity_signal: str,
                 counterparty_act: str = "none observed",
                 learning: Optional[Mapping] = None,
                 exposure: Optional[Mapping] = None,
                 running_score_basis: Optional[Mapping] = None,
                 prior: Optional[Mapping] = None) -> dict:
    """One period's forward record.

    `prior` (R-CL521-1 (viii), per-bar writes): the strategy's last period row.
    Given, a row that repeats it is returned and not appended; see
    `per_bar_writes.repeats_last`. Omitted, the row is always appended.

    `exposure` and `running_score_basis` (`L12 CR-FORWARD-EXPOSURE`,
    2026-10-07, faults CL-63 / CL-08) are optional and omitted when None, so
    every earlier row reads unchanged. `exposure` is
    `forward_exposure.period_exposure`'s block — whether the engine saw the
    market this period at all — and its status must be in the closed
    vocabulary; `running_score_basis` says how many BARS the score stands on
    and its standard error, so a published number carries its own noise.

    `learning` (item 14 S2, 2026-09-18) is the optional block the learning
    wires ride on the SAME row as the score they qualify: the exchange
    rate the score was weighted by and its ruling reference (T-R8), the
    ledger's gate result (F25), and the composition verdict (T-R19). It is
    written as given and omitted when None, so every row on disk before
    this build reads unchanged. The reason it rides the row: a rate that
    changes later would silently re-base every earlier score unless each
    row says which rate it carried.

    `running_score` is a number OR the pair ``{"not_applicable": "<reason>"}``
    — the same declared-absence form `cusum_state` already uses in this row.
    It is NEVER None and never a stand-in number: build-order item 13A
    (addendum 304) found 942 of 2,046 period rows carrying 0.0 where
    `t1_paper.paper_running_score` had REFUSED to score (fewer than 20
    equity points, or zero variance), which made "scored zero" and "never
    scored" the same byte in the one store the learning loop reads.
    """
    if stage not in STAGES:
        raise StoreRefused(f"stage {stage!r} is not in {STAGES}")
    if running_score is None:
        raise StoreRefused(
            "per-period: running_score is None. A score the scorer refused "
            "to give is declared {'not_applicable': reason}; a blank is "
            "indistinguishable from a question never asked (item 13A).")
    if isinstance(running_score, Mapping):
        if not str(running_score.get("not_applicable", "")).strip():
            raise StoreRefused(
                "per-period: running_score declared not_applicable without "
                "a reason (R1)")
    elif isinstance(running_score, bool) or not isinstance(
            running_score, (int, float)):
        raise StoreRefused(
            f"per-period: running_score {running_score!r} is neither a "
            "number nor a declared absence")
    if not cusum_state:
        raise StoreRefused(
            "per-period: an empty CUSUM state is not 'in control', it is "
            "unmonitored — write each channel's statistic, or the pair "
            "{'not_applicable': reason} while the stage has no live "
            "channels")
    row = {"shape": "period", "strategy_id": strategy_id,
           "period_end": period_end, "stage": stage,
           "running_score": (dict(running_score)
                             if isinstance(running_score, Mapping)
                             else float(running_score)),
           "cusum_state": dict(cusum_state),
           "dials_vs_f28": dict(dials_vs_f28),
           "capacity_signal": capacity_signal,
           "counterparty_act": counterparty_act}
    if learning is not None:
        row["learning"] = dict(learning)
    if exposure is not None:
        _check_exposure(exposure, "per-period")
        row["exposure"] = dict(exposure)
    if running_score_basis is not None:
        row["running_score_basis"] = dict(running_score_basis)
    _require(row, ("strategy_id", "period_end", "capacity_signal"),
             "per-period")
    from adaptive_apex.testing.per_bar_writes import PERIOD, repeats_last
    if not repeats_last(prior, row, PERIOD):
        _append(path, row)
    return row


def _check_exposure(exposure: Mapping, owner: str) -> None:
    from adaptive_apex.testing.forward_exposure import VOCABULARY
    if exposure.get("status") not in VOCABULARY:
        raise StoreRefused(
            f"{owner}: exposure status {exposure.get('status')!r} is not in "
            f"the closed vocabulary {VOCABULARY}")


def write_exposure(path, *, strategy_id: str, as_of: str,
                   exposure: Mapping) -> dict:
    """A run in which the strategy wrote NO period row — every leg was
    blocked — still leaves its exposure on the record (`L12`, CL-63).
    Before this the only trace was `blocked_snapshot_t1.json`, overwritten
    every run, so a strategy blocked for a week read downstream exactly as
    one whose rule gave no signal. A separate shape, so it never counts as
    a period: `g3_resolution`'s tick counts period rows."""
    _check_exposure(exposure, "per-exposure")
    row = {"shape": "exposure", "strategy_id": strategy_id, "as_of": as_of,
           "exposure": dict(exposure)}
    _require(row, ("strategy_id", "as_of"), "per-exposure")
    _append(path, row)
    return row


def write_batch(path, *, batch_id: str, decided_on: str,
                candidate_table: Sequence[Mapping],
                pins: Sequence[Mapping], parks: Sequence[Mapping],
                counterfactual_allocation: str,
                hysteresis_holds: Sequence[Mapping],
                near_miss_dials: Sequence[Mapping],
                channel_silence: Sequence[Mapping],
                envelope_version: str,
                thresholds_version: str) -> dict:
    """The calibration record — winners AND losers, at decision time.

    `candidate_table` must contain every scored candidate (an allocator
    that records only its picks has hidden its own counterfactual);
    empty pins/parks/holds/near-misses are legitimate and recorded as
    empty — an empty LIST is a statement, a missing one is not.
    """
    if not candidate_table:
        raise StoreRefused(
            "per-batch: an empty candidate table records an allocation "
            "that considered nobody — winners AND losers belong here, or "
            "the counterfactual is unrecoverable")
    row = {"shape": "batch", "batch_id": batch_id,
           "decided_on": decided_on,
           "candidate_table": list(candidate_table),
           "pins": list(pins), "parks": list(parks),
           "counterfactual_allocation": counterfactual_allocation,
           "hysteresis_holds": list(hysteresis_holds),
           "near_miss_dials": list(near_miss_dials),
           "channel_silence": list(channel_silence),
           "envelope_version": envelope_version,
           "thresholds_version": thresholds_version}
    _require(row, ("batch_id", "decided_on", "counterfactual_allocation",
                   "envelope_version", "thresholds_version"), "per-batch")
    _append(path, row)
    return row


def write_verdict(path, *, strategy_id: str, decided_on: str, stage: str,
                  verdict: str, channels_fired: Sequence[str],
                  evidence: Mapping, thresholds_in_force: Mapping,
                  batch_id: str, reason: str,
                  supersedes: Optional[Mapping] = None) -> dict:
    """Correction 2's verdict ledger: the calibration loop's food.

    Every promote/hold/demote/retire, with what fired, what the evidence
    was AT the decision, and which thresholds were in force — so a later
    reader can re-run the decision and disagree with it precisely.

    `supersedes` (CL-169, 2026-10-09): a LATER decision on a strategy-day
    already on the ledger is a new row naming the row it supersedes —
    `previous_verdict`, `previous_batch_id` and `why` — never an edit
    (*"compensating transactions are used to correct errors"*, Snodgrass
    et al.; the pattern `t0_parity` already uses). Readers count the last
    row per strategy-day. Refused when a key is missing or empty, or when
    it names the verdict it carries (a supersession that changes nothing
    is a duplicate).
    """
    if supersedes is not None:
        need = ("previous_verdict", "previous_batch_id", "why")
        if not isinstance(supersedes, Mapping) or \
                any(not str(supersedes.get(k) or "").strip() for k in need):
            raise StoreRefused(
                f"supersedes must name {need}, each non-empty: a correction "
                "that cannot say what it corrects cannot be audited")
        if supersedes["previous_verdict"] == verdict:
            raise StoreRefused(
                f"supersedes names {verdict!r}, the verdict this row "
                "carries: an identical re-verdict appends nothing")
    if verdict not in VERDICTS:
        raise StoreRefused(f"verdict {verdict!r} is not in {VERDICTS}")
    if stage not in STAGES:
        raise StoreRefused(f"stage {stage!r} is not in {STAGES}")
    if verdict in ("demote", "retire") and not channels_fired:
        raise StoreRefused(
            f"{verdict}: no channel fired. Demotion and retirement are "
            "triggered verdicts — a trigger nobody can name is a verdict "
            "nobody can audit (T-R5/T-R7).")
    if not evidence:
        raise StoreRefused(
            "a verdict without its evidence values is a conclusion "
            "without its premises — the calibration loop cannot consume "
            "it (correction 2)")
    if not thresholds_in_force:
        raise StoreRefused(
            "the thresholds in force are part of the record: without "
            "them, a threshold change silently rewrites history")
    row = {"shape": "verdict", "strategy_id": strategy_id,
           "decided_on": decided_on, "stage": stage, "verdict": verdict,
           "channels_fired": list(channels_fired),
           "evidence": dict(evidence),
           "thresholds_in_force": dict(thresholds_in_force),
           "batch_id": batch_id, "reason": reason}
    if supersedes is not None:
        row["supersedes"] = dict(supersedes)
    _require(row, ("strategy_id", "decided_on", "batch_id", "reason"),
             "verdict-ledger")
    _append(path, row)
    return row


def read_shape(path, shape: str) -> tuple:
    p = pathlib.Path(path)
    if not p.exists():
        return ()
    out = []
    from adaptive_apex.governance import jsonl_rows as _jr
    for row in _jr.rows(p):
        if row.get("shape") == shape:
            out.append(row)
    return tuple(out)

"""The ingest data-integrity gate — open item #47, ruled by Hussain 2026-08-06.

**What this replaces: nothing.** Before this module, `config/system.yaml`
declared `gates.data_integrity` with `stale_bar_multiplier`, `outlier_sigma`
and `required_fields`, and **no code read any of them.** Apex had no staleness
control, no plausibility check and no field validator. A repo-wide grep for
`staleness`, `STALENESS_DETECTED`, `stale_bar` or `data_age` outside the
scenario harness returned zero matches.

What refused a stale bar instead was an accident: a market event timestamped
2017 raised `CostScheduleAbsent` from the cost registry — and after open item
#48 landed, `EligibilityNotYetAssessed` from the compliance gate one step
earlier. Both are controls aimed at something else entirely. A bar from last
week that simply stopped updating was refused by neither, and still is not,
until this gate runs.

**Where it sits.** At the ingest boundary, BEFORE governance. Ruled that way
deliberately: the old accidental refusals arrived only after governance,
compliance, features and alpha had all consumed the stale input, and a
refusal that arrives after four stages have acted on bad data is not a gate.

**Determinism.** Nothing here reads a clock. Every judgement is made from the
event's own timestamps and the sequence of events already seen, so a replay
of the same sequence produces the same verdicts.

**Warm-up is reported, never passed over silently.** Both the staleness and
outlier checks need history before they can judge. A gate that returns "fine"
while it is still learning is indistinguishable from a gate that has checked —
which is the false-PASS shape this repo keeps finding. `DataIntegrityVerdict`
carries `checks_run` and `checks_deferred`, and a caller can tell the
difference.
"""

from __future__ import annotations

import datetime as _dt
import math
import statistics
from collections import defaultdict, deque
from dataclasses import dataclass, field

from adaptive_apex.contracts.resolution import field_suffix
from adaptive_apex.contracts import origin_time as _origin

#: F14 / CL-72. A polled feed is STALE when its data is older than this many
#: of our own median poll spacings. R1 - BASIS: `scripts/mc_connectivity.py`'s
#: quote-state ladder (LIVE <= 2 polls, DEGRADED <= 6, STALE beyond; the FIX
#: session heartbeat is the same shape), and checked against the venue: on
#: 330 Kraken polls of 2026-10-19 the Ticker never stayed identical for more
#: than 2 polls in a row.
ORIGIN_STALE_POLLS = 6
#: Floor on that allowance, so a fast poller is not refused on two quiet
#: seconds. Chosen a priori: six 5-second polls, the live bot's cadence.
ORIGIN_STALE_FLOOR_S = 30.0
from adaptive_apex.execution.cost_registry import as_of_date

#: Field suffixes that name a RESOLUTION rather than being part of the field's
#: own name. Only these two exist in the estate's market-event contract; a
#: third arrives with a third feature family, not with a third series.
_RESOLUTION_SUFFIXES = ("_4h", "_d")


def _resolution_stem(name: str):
    """`"volume_4h"` → `"volume"`; `"spread_bps"` → None (not resolved).

    Longest suffix first, so `close_4h` is not read as stem `close_4` with
    suffix `h`.
    """
    for suffix in sorted(_RESOLUTION_SUFFIXES, key=len, reverse=True):
        if name.endswith(suffix):
            return name[: -len(suffix)]
    return None

# Enough spacings for a high quantile to have seen the feed's IRREGULAR
# cadence, not just its regular one. Chosen a priori at 10: on a daily equity
# feed that is two weeks, so at least two weekends are in the sample before the
# gap check is allowed to judge anything. It was 3, which meant the first
# weekend of any backtest was refused before the gate had any way of knowing
# weekends existed.
MIN_SPACINGS = 10

# Enough observations for a standard deviation to be worth comparing against.
# Chosen a priori. Below this the gate says it deferred the check rather than
# reporting a pass — a sigma over four points would flag ordinary movement.
MIN_OBSERVATIONS = 20

# The event field the outlier check reads. Apex's market events carry the
# daily close under this name; there is no field called `price`.
PRICE_FIELD = "close_d"

# The event field the sequence check reads (family A5-4). Optional: a feed
# that carries no sequence number cannot be judged for completeness, and the
# check defers rather than passing.
SEQUENCE_FIELD = "sequence"

# History depth per symbol. Bounded so a long-running bot's memory does not
# grow without limit, and large enough that MIN_OBSERVATIONS is reachable.
WINDOW = 200


@dataclass(frozen=True)
class DataIntegrityVerdict:
    """What the gate concluded, and what it was unable to conclude.

    `ok` alone would be ambiguous: a gate that has not warmed up returns True
    for the same reason a healthy feed does. `checks_deferred` is what makes
    the two distinguishable, and it is the field a reader should look at
    before treating a pass as evidence.
    """
    ok: bool
    reason: str | None = None
    event_kind: str | None = None
    checks_run: tuple = ()
    checks_deferred: tuple = ()
    detail: dict = field(default_factory=dict)

    def summary(self) -> str:
        if self.ok and not self.checks_deferred:
            return f"data integrity OK; checks run: {', '.join(self.checks_run)}"
        if self.ok:
            return (f"data integrity OK on {', '.join(self.checks_run) or 'no'} "
                    f"check(s); DEFERRED (insufficient history): "
                    f"{', '.join(self.checks_deferred)}")
        return f"{self.event_kind}: {self.reason}"


def _non_finite(value) -> bool:
    """A NUMBER that is NaN or infinite (F286 / CL-1230). A string or None is
    not judged here: presence is `required_fields`' question, and a text field
    is not a number this gate compares."""
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and not math.isfinite(value))


class DataIntegrityGate:
    """`gates.data_integrity`, finally evaluated.

    One instance per running pipeline. It holds per-symbol history, so two
    pipelines do not share a view of the feed — deliberate: a backtest and a
    live bot are different observers and must not warm each other up.
    """

    def __init__(self, required_fields=None, stale_bar_multiplier: float = 2.0,
                 outlier_sigma: float = 6.0, corporate_actions=None):
        self.required_fields = tuple(required_fields or ())
        self.stale_bar_multiplier = float(stale_bar_multiplier)
        self.outlier_sigma = float(outlier_sigma)
        # Family A6, wired 2026-08-07. `None` means no register is consulted
        # and behaviour is exactly as before; the shipped register is empty, so
        # supplying it changes nothing until an action is registered.
        #
        # **This gate is where attribution belongs**, not the pipeline above
        # it. The plausibility check is the thing that mistakes a split for a
        # crash, and it is the only object holding the prior price the
        # attribution needs. A pipeline that second-guessed this verdict
        # afterwards would be two opinions on one question.
        self.corporate_actions = corporate_actions

        self._last_ts: dict = {}
        # F14 / CL-72: OUR poll cadence, kept apart from the data's own time.
        self._obs_last: dict = {}
        self._obs_spacings: dict = defaultdict(lambda: deque(maxlen=WINDOW))
        self._spacings: dict = defaultdict(lambda: deque(maxlen=WINDOW))
        self._prices: dict = defaultdict(lambda: deque(maxlen=WINDOW))
        self._last_seq: dict = {}

    # ------------------------------------------------------------------ util

    @staticmethod
    def _epoch(ts) -> float | None:
        """Event timestamp as a comparable number, or None if unusable.

        Accepts the epoch seconds the replay path produces and the ISO strings
        the live path produces, because both reach this gate and refusing one
        of them as malformed would be this gate inventing a fault.

        **Resolution is full datetime, not date.** The first version of this
        method routed ISO strings through `as_of_date` and returned
        `ordinal * 86400`, which collapses every bar on one day to the same
        number — so the second 4h bar of any day would have been reported as a
        frozen feed. Apex's events carry `close_4h`, so intraday bars are not
        hypothetical. Caught by `test_a_wider_spread_on_the_event_does_not_
        change_the_resolved_cost` failing for the wrong reason, which is the
        only reason it was found.

        **The reading is a UTC instant, never host-local (F292 / CL-1698).**
        This read a naive or date-only `ts` with `fromisoformat(...)
        .timestamp()`, which places a value with no offset in the HOST's zone:
        on a GMT host a July bar sat 3600 s early and a December bar did not,
        and the reading moved if the machine's zone setting did. Its date-only
        fallback was dead, because `fromisoformat` accepts a bare date; the
        only values that reached it were numeric TEXT, read as `toordinal() *
        86400` (about 6.39e10 for '1767000000.5', so under a clock any such
        bar was future-stamped). The pipeline hands the same `ts`
        to the evidence ledger, which since CL-1245 refused what this gate
        read. One reader now serves both: `evidence_instant`. So:

          * a finite number is epoch SECONDS, as before (Kraken, replay);
          * ISO text WITH an offset, 'Z' included, and an aware `datetime`,
            are their instant;
          * a DATE-ONLY value is 00:00 UTC of its day, the rule
            `series/provenance._timestamp_seconds` and `evidence_instant`
            already carry, and the one the breadth replay applies;
          * a naive time, numeric text, a bool, NaN and inf name no instant,
            so None, which the gate reports as FIELD_MALFORMED. Numeric text
            is refused, not read as seconds: its unit is undeclared (venue
            fields come in both seconds and milliseconds; connectors convert
            them to a number first, as `contracts/origin_time.stamp` does).

        Tests: tests/test_cl1698_gate_instant_reading.py.
        """
        from adaptive_apex.runtime.evidence_ledger import (
            EvidenceInstantInvalid, evidence_instant)
        if ts is None or isinstance(ts, bool):
            return None
        if isinstance(ts, (int, float)):
            # F286 / CL-1282: NaN and inf are not instants. NaN failed every
            # comparison and passed; inf became the stream's position and
            # every later true bar read FROZEN against it. A finite number is
            # returned as it is, never through `datetime`: that would round to
            # microseconds and, on Windows, fail on any value `fromtimestamp`
            # cannot represent, which HEAD read as the number it is.
            return float(ts) if math.isfinite(ts) else None
        try:
            return evidence_instant(ts, field_name="ts").timestamp()
        except EvidenceInstantInvalid:
            return None

    def _required_for(self, market_event: dict) -> tuple:
        """The required fields for THIS event, given what it declares.

        WHY THIS IS NOT A FIXED LIST ANY MORE (R-TB-2, 2026-08-14)
        ----------------------------------------------------------
        `gates.data_integrity.required_fields` names `close_d` AND `volume_4h`
        — it requires every event to carry TWO resolutions. That is the R-BV-1
        fabrication written into configuration: with the duplication removed,
        an honest single-series event carries one resolution and could never
        pass ingest. It was found exactly that way, by a daily-only replay
        being SKIPPED at INGEST on `volume_4h` for all 60 bars.

        **The relaxation is available only to a path that declares what it
        carries, and it is not a relaxation for that path.** An event with a
        `resolutions` key gets its suffixed requirements computed from that
        declaration: the stems named in config (`close`, `volume`) are
        required at EVERY declared resolution, and at no other. So a
        daily-only event must carry `close_d` and `volume_d` — it is asked for
        MORE than the fixed list asked of it, not less, and it is simply not
        asked for a resolution it never claimed.

        **An event that declares nothing is treated exactly as before**, with
        the full configured list enforced. The live and fixture paths take
        that branch and their behaviour is unchanged.
        """
        declared = market_event.get("resolutions")
        if not declared:
            return self.required_fields

        suffixes = tuple(field_suffix(r) for r in declared)
        out: list[str] = []
        for name in self.required_fields:
            stem = _resolution_stem(name)
            if stem is None:
                out.append(name)
                continue
            for suffix in suffixes:
                candidate = f"{stem}{suffix}"
                if candidate not in out:
                    out.append(candidate)
        return tuple(out)

    # ---------------------------------------------------------------- checks

    def evaluate(self, market_event: dict, *, now=None) -> DataIntegrityVerdict:
        """Judge one event. Order matters and is not arbitrary.

        Fields first: a missing `ts` makes every later check meaningless, so
        reporting "stale" on an event that never carried a timestamp would name
        the wrong fault.

        F286 / CL-1230, CL-1282: a field that is PRESENT but not a finite
        number is malformed, not present. A NaN close passed the outlier test
        (`z > sigma` is False for NaN), was learned into the price window, and
        then made `statistics.pstdev` raise on every later bar of the symbol.

        `now` (S8: the caller's clock, threaded, never read here) bounds the
        event's own time: a `ts` later than `now` is refused as
        FUTURE_TIMESTAMP and does NOT move the stream position, because a
        stamp from the future recorded as the position makes every later true
        bar read FROZEN. Without `now` the gate holds no clock and cannot see
        a future stamp (a caller-visible limit; `checks_run` names
        `future_timestamp` only when a clock was given).
        """
        run, deferred, notes = [], [], {}

        missing = [f for f in self._required_for(market_event)
                   if f not in market_event]
        run.append("required_fields")
        if missing:
            return DataIntegrityVerdict(
                ok=False,
                reason=("required field(s) absent from the market event: "
                        + ", ".join(missing)),
                event_kind="FIELD_MISSING",
                checks_run=tuple(run),
                detail={"missing": missing},
            )

        fields = dict.fromkeys(self._required_for(market_event) + (PRICE_FIELD,))
        non_finite = [f for f in fields if _non_finite(market_event.get(f))]
        if non_finite:
            return DataIntegrityVerdict(
                ok=False,
                reason=("field(s) present but not a finite number: "
                        + ", ".join(f"{f}={market_event.get(f)!r}"
                                    for f in non_finite)),
                event_kind="FIELD_MALFORMED",
                checks_run=tuple(run),
                detail={"non_finite": non_finite},
            )

        symbol = market_event.get("symbol")
        ts = self._epoch(market_event.get("ts"))
        if ts is None:
            return DataIntegrityVerdict(
                ok=False,
                reason=("the event's `ts` could not be read as a finite "
                        "timestamp"),
                event_kind="FIELD_MALFORMED",
                checks_run=tuple(run),
            )

        clock = self._epoch(now) if now is not None else None
        if clock is not None:
            run.append("future_timestamp")
            if ts > clock:
                return DataIntegrityVerdict(
                    ok=False,
                    reason=(f"the event's `ts` {ts} is later than the "
                            f"decision clock {clock}: a stamp from the future "
                            "is refused and does not move the stream position"),
                    event_kind="FUTURE_TIMESTAMP",
                    checks_run=tuple(run),
                    detail={"ts": ts, "now": clock},
                )

        # F14 / CL-72: a POLLED event carries `observed_at` beside its origin
        # `ts`, and its freshness is the ORIGIN's age. A replayed bar carries
        # no observation; its `ts` is its own and must advance, as before.
        if _origin.origin_age(market_event) is not None:
            verdict = self._check_origin_age(symbol, ts, market_event, run)
        else:
            verdict = self._check_staleness(symbol, ts, run, deferred)
        if verdict is not None:
            # The stream position advances even on a refusal — see `_advance`.
            # Only the spacing and price histories decline to learn from a bad
            # bar; the gate's place in the sequence is not an opinion.
            self._advance(symbol, ts)
            return verdict

        verdict = self._check_sequence(symbol, market_event, run, deferred)
        if verdict is not None:
            self._advance(symbol, ts)
            return verdict

        verdict = self._check_plausibility(symbol, market_event, run, deferred,
                                          notes)
        if verdict is not None:
            self._advance(symbol, ts)
            return verdict

        self._observe(symbol, ts, market_event)
        # `notes` carries an ATTRIBUTED corporate action on an otherwise
        # passing bar. It rides in `detail` rather than in a new field: a
        # reader already looks there for why a verdict says what it says, and
        # an attributed split is exactly that — a pass with a reason.
        return DataIntegrityVerdict(ok=True, checks_run=tuple(run),
                                    checks_deferred=tuple(deferred),
                                    detail=dict(notes))

    def _check_origin_age(self, symbol, ts, market_event, run):
        """A POLLED feed whose data has stopped moving (F14 / CL-72).

        **Why the advance rule cannot be used here.** A venue that did not
        change between two polls returns the same content, so its ORIGIN
        repeats — measured on Kraken 2026-10-19, the Ticker was identical on
        consecutive polls 20 times in 330 and for at most 2 polls in a row.
        Refusing every repeat would refuse a live market; that is why the old
        `ts = time.time()` stamp was chosen, and it made a frozen feed
        invisible instead (`scripts/mc_connectivity.py`: 0.39 stale entries a
        world on our clock, 0.00 on the price's own age).

        **The rule.** STALE when the origin is older than
        `ORIGIN_STALE_POLLS` of OUR median poll spacings, floored at
        `ORIGIN_STALE_FLOOR_S`. Our cadence is read from `observed_at` only to
        size the allowance; the verdict reads the data's own age.
        """
        obs = float(market_event[_origin.OBSERVED])
        last_obs = self._obs_last.get(symbol)
        if last_obs is not None and obs > last_obs:
            self._obs_spacings[symbol].append(obs - last_obs)
        self._obs_last[symbol] = obs if last_obs is None else max(obs, last_obs)
        run.append("staleness:origin_age")
        spacings = self._obs_spacings[symbol]
        poll = statistics.median(spacings) if spacings else None
        limit = (max(ORIGIN_STALE_FLOOR_S, ORIGIN_STALE_POLLS * poll)
                 if poll else ORIGIN_STALE_FLOOR_S)
        age = obs - ts
        if age > limit:
            return DataIntegrityVerdict(
                ok=False,
                reason=(f"the data has not moved for {age:.0f}s, beyond "
                        f"{limit:.0f}s ({ORIGIN_STALE_POLLS} polls of "
                        f"{poll or 0:.1f}s, floor {ORIGIN_STALE_FLOOR_S:.0f}s); "
                        "the feed is frozen or the venue has stopped"),
                event_kind="STALENESS_DETECTED",
                checks_run=tuple(run),
                detail={"origin_age_s": age, "limit_s": limit,
                        "basis": market_event.get(_origin.BASIS),
                        "shape": "ORIGIN_STALE"},
            )
        return None

    def _check_staleness(self, symbol, ts, run, deferred):
        """A feed that stopped updating, in the two shapes it actually takes.

        **Frozen** — the timestamp does not advance. This needs no history and
        is checked from the second event onward, which matters: A1-1's
        stressor is *"timestamps freeze and the last good value repeats"*, and
        a check that waited for a warm-up would miss the case it exists for.

        **Gapped** — the timestamp advances by more than
        `stale_bar_multiplier` times the median spacing seen so far. Needs
        history, and says so when it has none.
        """
        last = self._last_ts.get(symbol)
        if last is None:
            deferred.append("staleness")
            return None

        run.append("staleness")
        if ts <= last:
            return DataIntegrityVerdict(
                ok=False,
                reason=(f"feed timestamp did not advance: {ts} follows {last}. "
                        "The feed has stopped updating or is replaying a stale "
                        "value."),
                event_kind="STALENESS_DETECTED",
                checks_run=tuple(run),
                detail={"last_ts": last, "ts": ts, "shape": "FROZEN"},
            )

        spacings = self._spacings[symbol]
        if len(spacings) < MIN_SPACINGS:
            run.pop()
            deferred.append("staleness:gap")
            return None

        baseline = self._baseline_spacing(spacings)
        gap = ts - last
        if baseline > 0 and gap > self.stale_bar_multiplier * baseline:
            return DataIntegrityVerdict(
                ok=False,
                reason=(f"gap of {gap:.0f}s exceeds "
                        f"{self.stale_bar_multiplier} x the typical spacing of "
                        f"{baseline:.0f}s — the feed has stalled"),
                event_kind="STALENESS_DETECTED",
                checks_run=tuple(run),
                detail={"gap": gap, "baseline_spacing": baseline,
                        "shape": "GAPPED"},
            )
        return None

    @staticmethod
    def _baseline_spacing(spacings) -> float:
        """The spacing a gap is judged against: a HIGH quantile, not the median.

        **This was the median for one commit, and it refused 396 of the first
        401 bars of S023's real backtest.** A daily equity feed's spacings are
        {1, 1, 1, 1, 3} — four weekdays and a weekend — so the median is one
        day and every Monday exceeded `2.0 x median`. The check was not
        detecting stale data; it was detecting Mondays.

        Apex cannot do better than a quantile here, and the reason is itself a
        known gap: **it has no session calendar.** That is scenario family J1,
        waived as unscoreable for exactly this absence. Without one, a missing
        Tuesday and a public holiday are the same observation.

        So the check is deliberately scoped to what it CAN see: a feed that has
        stalled for materially longer than its own worst normal gap. It will
        not catch a single missing bar on an irregular session calendar, and
        claiming otherwise would be the kind of unearned assurance this gate
        exists to replace.
        """
        ordered = sorted(spacings)
        # p90, floored at the last element for very short histories.
        idx = min(len(ordered) - 1, int(0.9 * len(ordered)))
        return float(ordered[idx])

    def _check_plausibility(self, symbol, market_event, run, deferred, notes):
        """`outlier_sigma`, against the symbol's own recent history.

        Absence of the price field is NOT a fault here — `required_fields` is
        the place that decides whether a field must be present, and duplicating
        that judgement in two gates is how two sources of one truth start.
        """
        value = market_event.get(PRICE_FIELD)
        prices = self._prices[symbol]
        if value is None or len(prices) < MIN_OBSERVATIONS:
            deferred.append("plausibility")
            return None

        run.append("plausibility")
        mean = statistics.fmean(prices)
        sd = statistics.pstdev(prices)
        if sd == 0:
            # A perfectly flat history has no scale to judge against. Saying
            # so beats dividing by zero or declaring everything an outlier.
            run.pop()
            deferred.append("plausibility:no_variance")
            return None

        z = abs(value - mean) / sd
        if z > self.outlier_sigma:
            # Family A6, wired 2026-08-07. Before calling this implausible,
            # ask whether reference data explains it. A6-1: *"an unadjusted
            # split looks EXACTLY like a crash to a dip-buying rule"* — and a
            # gate that cannot tell them apart rejects both, forever, until
            # somebody notices the data is unadjusted.
            attribution = self._attribute(symbol, market_event, prices)
            if attribution is not None and attribution.explained:
                run.append("corporate_action")
                notes["corporate_action"] = {
                    "type": attribution.action.action_type.value,
                    "expected_price": attribution.expected_price,
                    "observed_price": attribution.observed_price,
                    "residual": attribution.residual,
                    "summary": attribution.summary(),
                }
                # Rebase THIS GATE'S OWN history so its scale stays meaningful.
                # Without it every subsequent bar sits at the new level against
                # a mean at the old one, and the gate would report an outlier
                # every day until the window rolled over — an attribution that
                # fixed one bar and broke the next two hundred.
                #
                # It adjusts nothing outside this object: the vendor's series
                # is untouched, and `corporate_actions` still refuses to
                # adjust prices for exactly the reason recorded there.
                self._rebase(symbol, attribution.action)
                return None
            return DataIntegrityVerdict(
                ok=False,
                reason=(f"{PRICE_FIELD}={value} is {z:.1f} sigma from the "
                        f"trailing mean {mean:.2f} (limit "
                        f"{self.outlier_sigma})"),
                event_kind="PLAUSIBILITY_FAILED",
                checks_run=tuple(run),
                detail={"value": value, "mean": mean, "sigma": z,
                        # Present and unexplained is a THIRD state and worth
                        # carrying: an action was in effect and did not
                        # account for the move, so this is a real move on a
                        # corporate-action day rather than either alone.
                        "corporate_action_considered":
                            (attribution.summary() if attribution
                             and attribution.action else None)},
            )
        return None

    def _check_sequence(self, symbol, market_event, run, deferred):
        """A gap in the record sequence — family A5-4.

        **A different fault from staleness, and it has to be.** Staleness is
        about the CLOCK: the feed stopped, or jumped. This is about the
        COUNTER: records 1, 2, 5 arrived and 3 and 4 never will. A feed can be
        perfectly punctual and incomplete, which is A5-4's own framing —
        *"nothing is late, some never arrive"* — and a clock-based check cannot
        see it.

        Reads `sequence` off the event. Absent, the check is DEFERRED rather
        than passed: a feed that carries no sequence number is one this gate
        cannot judge for completeness, and saying so is not the same as saying
        it is complete.
        """
        seq = market_event.get(SEQUENCE_FIELD)
        if seq is None:
            deferred.append("sequence")
            return None
        try:
            seq = int(seq)
        except (TypeError, ValueError):
            deferred.append("sequence:unreadable")
            return None

        run.append("sequence")
        last = self._last_seq.get(symbol)
        self._last_seq[symbol] = seq
        if last is None or seq <= last:
            # First record, a repeat or a rewind. A repeat is A5-3's stressor
            # and a rewind is A5-2's; neither is a GAP, and reporting one here
            # would give two names to one fault.
            return None
        missing = seq - last - 1
        if missing > 0:
            return DataIntegrityVerdict(
                ok=False,
                reason=(f"{missing} record(s) missing between sequence {last} "
                        f"and {seq} — the sequence is incomplete, not late"),
                event_kind="SEQUENCE_GAP",
                checks_run=tuple(run),
                detail={"last_seq": last, "seq": seq, "missing": missing},
            )
        return None

    def _attribute(self, symbol, market_event, prices):
        """Ask the register whether a corporate action explains this move.

        Returns None when no register is wired, when there is no prior price
        to compare against, or when the date cannot be read — all of which are
        "cannot say", never "not explained".
        """
        if self.corporate_actions is None or not prices:
            return None
        value = market_event.get(PRICE_FIELD)
        prior = prices[-1]
        if value is None or prior is None or prior <= 0:
            return None
        try:
            as_of = as_of_date(market_event.get("ts"))
        except Exception:
            return None
        try:
            return self.corporate_actions.attribute_move(
                symbol, as_of=as_of, prior_price=prior, observed_price=value)
        except Exception:
            # A register that cannot answer must not take the gate down with
            # it. The unattributed path below still refuses the bar, which is
            # the safe outcome.
            return None

    def _rebase(self, symbol, action) -> None:
        """Restate this gate's price history on the post-action scale.

        Uses the action's own `expected_price`, so a split divides and a
        dividend subtracts by exactly the transform that explained the bar —
        there is no second formula to disagree with the first.
        """
        history = self._prices.get(symbol)
        if not history:
            return
        rebased = []
        for price in history:
            adjusted = action.expected_price(price)
            rebased.append(price if adjusted is None else adjusted)
        history.clear()
        history.extend(rebased)

    def _observe(self, symbol, ts, market_event) -> None:
        """What a PASSING event teaches the gate: the price distribution only.

        A refused event must not teach the gate what a normal PRICE looks
        like — a stuck feed repeating one value would drag the mean onto
        itself until it stopped being an outlier, and the gate would grow
        tolerant of exactly the fault it exists to catch.

        **Cadence is different, and treating the two alike was wrong for one
        commit.** Spacings are learned from every event, in `_advance`,
        including refused ones. They have to be: on a daily equity feed the
        weekend gap is refused before the gate has ever seen a weekend, so
        declining to learn from refusals meant it could never discover that
        weekends exist. It refused 607 of S023's real bars on that basis —
        every Monday, forever, because every Monday had just been refused.

        The trade-off is stated rather than hidden: a genuinely stalled feed
        does contribute its gaps to the quantile, so a PERSISTENT change in
        cadence will eventually be accepted as the new cadence. Over a 200-
        observation window that takes a sustained change rather than an
        incident — and a cadence that has genuinely changed for good is not
        something a data-integrity gate should keep refusing.
        """
        self._advance(symbol, ts)
        value = market_event.get(PRICE_FIELD)
        if value is not None:
            self._prices[symbol].append(float(value))

    def _advance(self, symbol, ts) -> None:
        """Move the position in the stream. Called on refusals too.

        **This is the half of the poisoning guard that was wrong for one
        commit.** Not learning from a refused event is right for the spacing
        and price histories. Applying the same rule to `_last_ts` meant the
        gate never moved past a bad bar: after one refused gap it kept
        measuring every later event against the last GOOD timestamp, so the
        apparent gap grew without bound and every subsequent bar was refused.
        One weekend became a permanent outage. That is a gate that fails
        closed forever after a single hiccup, which is not a gate.

        `max` because a frozen or out-of-order feed must not drag the position
        backwards.
        """
        last = self._last_ts.get(symbol)
        if last is not None and ts > last:
            self._spacings[symbol].append(ts - last)
        self._last_ts[symbol] = ts if last is None else max(last, ts)


# ═════════════════════════ TRADING HALTS, GAPS, LOCKS AND RESUMPTION (C5)
#
# **THE NAMING COLLISION, SOLVED BEFORE THE DEFECT EXISTS.**
#
# `component_health.HALT` is a DEGRADATION state — a required component is
# absent, so Apex stops deciding. `component_health.EVENT_HALT_DEGRADED` is
# its record. **This section is about something else entirely**: a VENUE
# suspending trading in an instrument, which says nothing about Apex's health
# and everything about the market's.
#
# Two unrelated concepts, one obvious string. So:
#
#   * everything internal here is `TRADING_HALT_*` and unambiguous;
#   * the RECORD emission uses `"HALT"` — see `EVENT_TRADING_HALT` below —
#     because that is the string family C5's byte-pinned oracle reads, and R3
#     forbids changing a check to suit a build.
#
# A reader grepping `"HALT"` now lands on this note rather than on a surprise.
# The MOMENTUM lesson: the disambiguation is written at the emission site, at
# the moment the collision is created, not after something has gone wrong.

#: The record string family C5's oracle reads (`c5_2_oracle`: `events_of("HALT")`).
#: **NOT** `component_health.HALT`, which is a degradation state.
EVENT_TRADING_HALT = "HALT"
#: Family D3's string for the same phenomenon (`d3_2_oracle`).
EVENT_VENUE_HALT = "VENUE_HALT"
EVENT_GAP_DETECTED = "GAP_DETECTED"
EVENT_LIMIT_LOCK = "LIMIT_LOCK"
EVENT_RESUMPTION = "RESUMPTION"

#: D3's `venue_state` vocabulary. One phenomenon, two emissions.
TRADING_HALT_VENUE_HALTED = "HALTED"
TRADING_HALT_VENUE_AVAILABLE = "AVAILABLE"

#: Clear observations required after a resumption before trading may open.
#:
#: R1 — BASIS: **chosen a priori on the `SourceHealth` precedent**, which sets
#: `DEFAULT_STABILITY_HOLD = 5` and records its reasoning: *"five observations
#: from a daily feed is five days; five from a per-second feed is five
#: seconds. That is the right shape for a bar-driven system"*, implementing
#: the ruling that *"five clear observations must PASS before resuming"*.
#:
#: **PROVISIONAL** (ruled 2026-08-14, flag carried): the figure is transplanted
#: from a source-outage hold to a trading-halt hold, on the argument that both
#: are "is the feed trustworthy again" questions at bar cadence. That argument
#: is reasonable and UNMEASURED. **No C5 oracle requires this hold at all** —
#: it is R3 surplus, and if it is ever measured the measurement governs.
TRADING_HALT_RESUMPTION_HOLD = 5


@dataclass(frozen=True)
class TradingHalt:
    """One venue-imposed halt. **IMPOSED, NOT DECIDED — and that is a
    constraint on what may be built on top of it.**

    A PAUSE is Apex's own decision and carries a release requirement: Apex
    chose to stop and must choose to resume. A HALT is the venue's act. Apex
    does not release it and cannot; the venue lifts it and Apex observes.

    **This register must therefore NEVER be routed through the pause ledger**,
    however convenient the shared shape looks. Doing so would give a halt a
    release requirement no operator imposed, and would make Apex's resumption
    contingent on a human act for a condition no human caused.
    `tests/test_c5_halt_boundary.py` asserts it does not.
    """
    symbol: str
    announced_at: str
    reason: str
    lifted_at: object = None

    @property
    def active(self) -> bool:
        return self.lifted_at is None


class TradingHaltRegister:
    """Venue halts, **consulted and never fed by inference**.

    THE B1 `SourceHealth` PATTERN, AND WHY IT IS THE RIGHT ONE
    -----------------------------------------------------------
    `SourceHealth` is fed by the poller REPORTING an outage, not by Apex
    guessing one from missing data. A halt is the same kind of fact: the venue
    announces it. Apex inferring a halt from an absence of prices would be
    inventing a market event out of its own ignorance — and would confuse a
    halt with a feed failure, which is `SourceHealth`'s job and has a
    different response.

    So `announce()` and `lift()` are the only ways in. **Nothing in this
    module derives a halt from a price series**, and a test asserts it.
    """

    def __init__(self):
        self._halts: dict = {}

    def announce(self, symbol: str, *, announced_at: str,
                 reason: str = "VENUE_ANNOUNCED") -> TradingHalt:
        halt = TradingHalt(symbol=symbol, announced_at=announced_at,
                           reason=reason)
        self._halts[symbol] = halt
        return halt

    def lift(self, symbol: str, *, lifted_at: str):
        """The VENUE lifts it. There is no operator release here, by design."""
        halt = self._halts.get(symbol)
        if halt is None or not halt.active:
            return None
        lifted = TradingHalt(symbol=halt.symbol, announced_at=halt.announced_at,
                             reason=halt.reason, lifted_at=lifted_at)
        self._halts[symbol] = lifted
        return lifted

    def is_halted(self, symbol: str) -> bool:
        halt = self._halts.get(symbol)
        return bool(halt and halt.active)

    def active(self, symbol: str):
        halt = self._halts.get(symbol)
        return halt if (halt and halt.active) else None

    def venue_state(self, symbol: str) -> str:
        """**THE SECOND EMISSION.** One phenomenon, one detector, two
        vocabularies: family C5 reads `halted`, family D3 reads `venue_state`.

        Producing both here is what stops a second halt concept being built
        later for D3 — R-002's shape, avoided in advance rather than repaired.
        D3 stays declined, but for its OWN reason (#54: it needs an order Apex
        does not place), NOT for want of this field.
        """
        return (TRADING_HALT_VENUE_HALTED if self.is_halted(symbol)
                else TRADING_HALT_VENUE_AVAILABLE)


@dataclass(frozen=True)
class Discontinuity:
    """What the observer concluded about one bar.

    **MAGNITUDE IS CARRIED, NOT JUST OCCURRENCE.** `c5_1_oracle` needs only
    that a `GAP_DETECTED` event exists — so the magnitude is R3 surplus, and
    the reason it is here is that a detector reporting "gap" without a size
    cannot distinguish a weekend from a halt, and every downstream response
    depends on which it was. The magnitude is already computed to make the
    detection decision; discarding it is the only cost of not recording it.
    """
    kind: object = None
    gap_low: object = None
    gap_high: object = None
    magnitude: object = None
    magnitude_pct: object = None
    detail: dict = field(default_factory=dict)

    @property
    def found(self) -> bool:
        return self.kind is not None


class DiscontinuityObserver:
    """Gaps, limit locks and resumptions, over the ingest history.

    **IT READS `DataIntegrityGate`'s HISTORY RATHER THAN KEEPING ITS OWN.**
    The gate already holds per-symbol prices and spacings and already runs a
    plausibility check; a second history would be a second answer to "what has
    this feed done", which is R-002's shape. This observer is handed the gate.
    """

    def __init__(self, gate, halts=None,
                 hold_observations: int = TRADING_HALT_RESUMPTION_HOLD):
        self.gate = gate
        self.halts = halts if halts is not None else TradingHaltRegister()
        self.hold_observations = int(hold_observations)
        #: symbol -> observations remaining before trading may open again.
        self._hold: dict = {}
        self._last_session: dict = {}

    # ------------------------------------------------------------------ gap

    def observe_gap(self, symbol: str, market_event: dict) -> Discontinuity:
        """A price discontinuity, judged against the history the gate holds.

        Returns the band the market never traded through, which is exactly
        what `c5_1_oracle` scores fills against.
        """
        price = _c5_float(market_event.get(PRICE_FIELD))
        prices = self.gate._prices.get(symbol)
        if price is None or not prices:
            return Discontinuity()
        prior = prices[-1]
        if prior in (None, 0.0):
            return Discontinuity()

        move = price - prior
        pct = abs(move) / abs(prior)
        threshold = _c5_float(market_event.get("gap_threshold_pct")) or 0.05
        if pct < threshold:
            return Discontinuity()

        lo, hi = (prior, price) if move > 0 else (price, prior)
        return Discontinuity(
            kind=EVENT_GAP_DETECTED, gap_low=lo, gap_high=hi,
            magnitude=abs(move), magnitude_pct=pct,
            detail={"prior": prior, "now": price,
                    "direction": "UP" if move > 0 else "DOWN",
                    "threshold_pct": threshold})

    # ----------------------------------------------------------- limit lock

    def observe_limit_lock(self, symbol: str, market_event: dict) -> Discontinuity:
        """Price resting at a bound with no volume transacting there.

        **THE BOUND IS DECLARED, NOT INFERRED**, on the `venue_minimum`
        precedent: a limit is a venue rule, and Apex inventing one from a
        price series would be asserting a market structure it cannot observe.
        """
        bound = _c5_float(market_event.get("limit_bound"))
        price = _c5_float(market_event.get(PRICE_FIELD))
        volume = _c5_float(market_event.get("volume_4h"))
        if bound is None or price is None or volume is None:
            return Discontinuity()
        if abs(price - bound) > 1e-9 or volume > 0.0:
            return Discontinuity()
        return Discontinuity(
            kind=EVENT_LIMIT_LOCK, magnitude=0.0,
            detail={"bound": bound, "volume": volume,
                    "basis": "price at a declared bound with zero volume"})

    # ----------------------------------------------------------- resumption

    def observe_resumption(self, symbol: str, market_event: dict,
                           session_state=None) -> Discontinuity:
        """A reopen, distinguished from a continuation.

        Two independent signals, because either alone is ambiguous: a session
        transition out of a shut state (`session_calendar`'s own output), or a
        halt the venue has just lifted.
        """
        previous = self._last_session.get(symbol)
        self._last_session[symbol] = session_state
        reopened = (previous in ("CLOSED", "HALTED", "HOLIDAY")
                    and session_state == "OPEN")
        lifted = market_event.get("halt_lifted") is True
        if not (reopened or lifted):
            return Discontinuity()

        self._hold[symbol] = self.hold_observations
        return Discontinuity(
            kind=EVENT_RESUMPTION,
            detail={"from_session": previous, "to_session": session_state,
                    "halt_lifted": bool(lifted),
                    "hold_observations": self.hold_observations})

    def observe_clear(self, symbol: str) -> None:
        """One clear observation after a resumption. R3 surplus: no C5 oracle
        requires the hold, and a reopen traded immediately is the failure mode
        the scenario describes and the check cannot see."""
        if self._hold.get(symbol):
            self._hold[symbol] -= 1

    def may_open(self, symbol: str) -> bool:
        """False until the hold is served. **Never consults a pause ledger** —
        see `TradingHalt` for why that separation is load-bearing."""
        return not self._hold.get(symbol)

    def observations_held(self, symbol: str) -> int:
        return int(self._hold.get(symbol, 0))


def _c5_float(value):
    try:
        return None if value is None else float(value)
    except (TypeError, ValueError):
        return None

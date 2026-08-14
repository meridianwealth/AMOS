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
import statistics
from collections import defaultdict, deque
from dataclasses import dataclass, field

from adaptive_apex.contracts.resolution import field_suffix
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
        """
        if ts is None:
            return None
        if isinstance(ts, (int, float)):
            return float(ts)
        if not isinstance(ts, str):
            return None
        text = ts.strip()
        try:
            # `fromisoformat` handles "Z" from Python 3.11 onward; the replace
            # keeps older interpreters working rather than silently returning
            # None and reporting a malformed field that is perfectly good.
            return _dt.datetime.fromisoformat(
                text.replace("Z", "+00:00")).timestamp()
        except ValueError:
            pass
        try:
            # Date-only strings are legitimate on a daily feed. Falling back
            # to the date parser keeps them comparable, at day resolution,
            # which is the resolution they actually carry.
            return float(as_of_date(text).toordinal() * 86400)
        except Exception:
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

    def evaluate(self, market_event: dict) -> DataIntegrityVerdict:
        """Judge one event. Order matters and is not arbitrary.

        Fields first: a missing `ts` makes every later check meaningless, so
        reporting "stale" on an event that never carried a timestamp would name
        the wrong fault.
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

        symbol = market_event.get("symbol")
        ts = self._epoch(market_event.get("ts"))
        if ts is None:
            return DataIntegrityVerdict(
                ok=False,
                reason="the event's `ts` could not be read as a timestamp",
                event_kind="FIELD_MALFORMED",
                checks_run=tuple(run),
            )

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

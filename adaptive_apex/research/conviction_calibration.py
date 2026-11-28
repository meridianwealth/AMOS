"""Was the conviction score predictive? The register that makes it answerable.

**THE RULING (Hussain, 2026-08-24).** Every strategy in the library is tested,
in DESCENDING conviction order, and the whole exercise is recorded so that
conviction can be checked against outcome. Conviction stops being a filter
that is trusted and becomes a hypothesis that is measured.

**WHY A REGISTER AND NOT A SPREADSHEET COLUMN.** The claim "conviction
predicted success" can only be tested against an order and a statistic fixed
BEFORE the outcomes are known. Written afterwards, any ranking can be made to
look predictive by choosing where to cut it. This file fixes the order, the
outcome vocabulary and the statistic in advance, and records what was already
known at the moment it was written.

TWO THINGS THAT WOULD SILENTLY RUIN THE ANSWER
===============================================
**1. SEVEN OUTCOMES WERE ALREADY KNOWN.** S076, S096, MAF04, S023 (kills),
S207 (KC1 pass), S054 (not scoreable) and MAF05 (retracted) were tested before
this register existed. They are recorded with `known_at_registration=True` and
are EXCLUDED from the primary statistic. Including them would fit the
calibration partly on data already seen — and they are not a random seven:
they are the ones that happened to have a ruled instrument, which is the
second problem.

**2. TESTABILITY IS NOT INDEPENDENT OF CONVICTION.** A strategy only gets an
outcome if the stack holds its data and someone ruled its instruments. If
either correlates with conviction — and instrument rulings plausibly went to
strategies people believed in — then scoring only the tested subset measures
the survivors, not the ranking. This is the same shape as the survivorship
defect in the breadth series, one level up.

So NOT_TESTED is a first-class outcome carrying its REASON, every strategy
stays in the register whatever happens to it, and
`selection_bias_check` reports conviction's distribution among tested versus
untested. **A calibration reported without that check is not a result.**

WHICH CONVICTION, AND WHY BOTH ARE KEPT
========================================
The workbook shows a family-normalised figure: S053 reads 1.00 on a RAW score
of 0.505 with a split 3-2 panel, meaning "best of its family", not "we are
confident". Ordering by it mixes families; ordering by raw ignores the
normalisation the panel intended.

**Both are recorded and both are scored.** The ruling names "the conviction
score", so the displayed figure sets the TEST ORDER; the raw figure rides
along so the question "which one, if either, predicted anything" is
answerable rather than pre-judged.

DETERMINISM
===========
No clock: `registered_on` is threaded by the caller. Ordering ties break on
strategy_id, so two builds of the same library give one order.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class Outcome(str, Enum):
    """What testing a strategy produced. **Closed, and NOT_TESTED is real.**"""

    #: Cleared the kill criteria that could be evaluated.
    PASS = "PASS"
    #: Failed a kill criterion. The strategy was measured and lost.
    KILL = "KILL"
    #: Ran, but the evidence cannot carry a verdict — S054's three crisis
    #: episodes against a floor of five. **Not a kill**: nothing was shown to
    #: fail, so scoring it as failure would punish a strategy for the
    #: window's shortness.
    NOT_SCOREABLE = "NOT_SCOREABLE"
    #: No outcome yet, with a reason. Carried in the register precisely so it
    #: cannot drop out of the denominator.
    NOT_TESTED = "NOT_TESTED"
    #: Tested invalidly and withdrawn — MAF05, which ran S096's rule.
    RETRACTED = "RETRACTED"


#: Outcomes that carry information about whether the strategy works.
SCOREABLE = (Outcome.PASS, Outcome.KILL)


class CalibrationMisuse(Exception):
    """The register was used in a way that cannot answer the question."""


@dataclass
class Entry:
    """One strategy's slot. Written before its outcome is known."""

    strategy_id: str
    #: The workbook's displayed, family-normalised figure. Sets test order.
    conviction: Optional[float]
    #: The panel's un-normalised score, kept so the normalisation itself can
    #: be tested rather than assumed correct.
    conviction_raw: Optional[float]
    #: Position in the ruled test order, 1 = tested first. Fixed at build.
    test_rank: Optional[int] = None
    outcome: Outcome = Outcome.NOT_TESTED
    #: Required whenever the outcome is NOT_TESTED — an untested strategy
    #: with no reason is indistinguishable from one nobody got to.
    reason: str = ""
    #: True where the outcome was known BEFORE this register existed. Such a
    #: row cannot test a prediction it did not make.
    known_at_registration: bool = False
    note: str = ""

    def __post_init__(self) -> None:
        if self.outcome is Outcome.NOT_TESTED and not self.reason.strip():
            raise CalibrationMisuse(
                f"{self.strategy_id}: NOT_TESTED with no reason. 'Nobody has "
                "got to it' and 'the vendor does not sell it' are different "
                "facts, and only one of them is a blocker.")

    @property
    def counts_toward_calibration(self) -> bool:
        """**The primary statistic's inclusion rule, in one place.**

        A row counts only if it has a real outcome AND that outcome was not
        already known when the order was fixed.
        """
        return self.outcome in SCOREABLE and not self.known_at_registration


def parse_conviction(raw) -> tuple:
    """(displayed, raw) from the workbook's `0.88  [raw 0.492 · fam n=9]`.

    Returns (None, None) rather than guessing — a strategy with no panel
    score has no place in a ranking BY panel score, and defaulting it to zero
    would silently sort it last as though the panel had judged it worst.
    """
    text = str(raw or "")
    shown = re.match(r"\s*([0-9]*\.?[0-9]+)", text)
    inner = re.search(r"raw\s+([0-9]*\.?[0-9]+)", text)
    return (float(shown.group(1)) if shown else None,
            float(inner.group(1)) if inner else None)


class CalibrationRegister:
    """Every strategy in the library, ordered, with a slot for its outcome."""

    def __init__(self, entries, registered_on: str, ruling: str):
        if not registered_on:
            raise CalibrationMisuse(
                "registered_on is required: a calibration whose registration "
                "date is unknown cannot show it preceded the outcomes.")
        self.registered_on = registered_on
        self.ruling = ruling
        self._entries = list(entries)
        self._assign_ranks()

    def _assign_ranks(self) -> None:
        """Descending conviction; ties break on id so the order is one order.

        Unscored strategies are ranked LAST and marked, never interleaved:
        the ruling orders by conviction, and a strategy without one has not
        been placed by the panel at all.
        """
        scored = [e for e in self._entries if e.conviction is not None]
        unscored = [e for e in self._entries if e.conviction is None]
        scored.sort(key=lambda e: (-e.conviction, e.strategy_id))
        unscored.sort(key=lambda e: e.strategy_id)
        for i, e in enumerate(scored + unscored, start=1):
            e.test_rank = i

    def __len__(self) -> int:
        return len(self._entries)

    @property
    def entries(self) -> list:
        return sorted(self._entries, key=lambda e: e.test_rank)

    def next_to_test(self, limit: int = 10) -> list:
        """The ruled order: highest conviction first, skipping what is done."""
        return [e for e in self.entries
                if e.outcome is Outcome.NOT_TESTED][:limit]

    def record(self, strategy_id: str, outcome: Outcome, *, note: str = "",
               reason: str = "") -> None:
        for e in self._entries:
            if e.strategy_id == strategy_id:
                if outcome is Outcome.NOT_TESTED and not reason.strip():
                    raise CalibrationMisuse(
                        f"{strategy_id}: NOT_TESTED needs a reason")
                e.outcome, e.note, e.reason = outcome, note, reason
                return
        raise CalibrationMisuse(
            f"{strategy_id} is not in the register. Every strategy in the "
            "library is ranked, per the ruling; an id that is absent is a "
            "library/register mismatch, not a new strategy.")

    # ── the statistic, fixed here rather than chosen later ──────────────────

    def spearman(self, use_raw: bool = False):
        """Rank correlation between conviction and outcome. **PRE-REGISTERED.**

        Outcome is scored PASS=1, KILL=0. Negative correlation means the
        panel's ranking was worse than useless; near zero means it carried no
        information about what survives.

        Returns None when fewer than `MIN_FOR_STATISTIC` rows qualify —
        rather than a number computed on three points, which would be a
        figure with the authority of a statistic and the content of an
        anecdote.
        """
        rows = [e for e in self._entries if e.counts_toward_calibration]
        rows = [e for e in rows
                if (e.conviction_raw if use_raw else e.conviction) is not None]
        if len(rows) < MIN_FOR_STATISTIC:
            return None

        def ranked(values):
            order = sorted(range(len(values)), key=lambda i: values[i])
            out = [0.0] * len(values)
            i = 0
            while i < len(order):          # average ranks within ties
                j = i
                while j + 1 < len(order) and \
                        values[order[j + 1]] == values[order[i]]:
                    j += 1
                avg = (i + j) / 2.0 + 1.0
                for k in range(i, j + 1):
                    out[order[k]] = avg
                i = j + 1
            return out

        xs = ranked([(e.conviction_raw if use_raw else e.conviction)
                     for e in rows])
        ys = ranked([1.0 if e.outcome is Outcome.PASS else 0.0 for e in rows])
        return _rho(xs, ys)

    def achievable_maximum(self, use_raw: bool = False):
        """**The ceiling this coefficient could reach, given the outcomes.**

        Reported because Spearman against a BINARY outcome cannot reach 1.0
        and reading it as though it could understates a good ranking. The
        outcome column is all ties — one block of PASS, one of KILL — so even
        a ranking that separates them perfectly tops out near 0.87 for a
        balanced split, and lower as the split gets lopsided.

        This computes the maximum for the ACTUAL pass/kill counts by scoring
        the best possible ordering, so a coefficient can be read as a
        fraction of what was attainable rather than of an unreachable 1.0.
        """
        rows = [e for e in self._entries if e.counts_toward_calibration]
        rows = [e for e in rows
                if (e.conviction_raw if use_raw else e.conviction) is not None]
        if len(rows) < MIN_FOR_STATISTIC:
            return None
        n_pass = sum(1 for e in rows if e.outcome is Outcome.PASS)
        n = len(rows)
        if n_pass in (0, n):
            return None            # no variance in the outcome to predict

        def ranked_ties(kill_count):
            lo = (1 + kill_count) / 2.0
            hi = (kill_count + 1 + n) / 2.0
            return [lo] * kill_count + [hi] * (n - kill_count)

        best_x = list(range(1, n + 1))
        best_y = ranked_ties(n - n_pass)   # every KILL below every PASS
        return _rho(best_x, best_y)

    def selection_bias_check(self) -> dict:
        """**Report this beside any calibration or the calibration is void.**

        If conviction differs systematically between the tested and the
        untested, the statistic describes whichever strategies happened to be
        reachable, not the ranking.
        """
        def mean(v):
            v = [x for x in v if x is not None]
            return sum(v) / len(v) if v else None

        tested = [e for e in self._entries if e.outcome in SCOREABLE]
        untested = [e for e in self._entries
                    if e.outcome is Outcome.NOT_TESTED]
        return {
            "tested_n": len(tested),
            "untested_n": len(untested),
            "tested_mean_conviction": mean([e.conviction for e in tested]),
            "untested_mean_conviction": mean([e.conviction for e in untested]),
            "known_at_registration_n": sum(
                1 for e in self._entries if e.known_at_registration),
            "reasons": _tally(e.reason for e in untested if e.reason),
        }

    def summary(self) -> dict:
        return {
            "registered_on": self.registered_on,
            "ruling": self.ruling,
            "strategies": len(self._entries),
            "by_outcome": _tally(e.outcome.value for e in self._entries),
            "counting_toward_calibration": sum(
                1 for e in self._entries if e.counts_toward_calibration),
            "spearman_displayed": self.spearman(),
            "spearman_raw": self.spearman(use_raw=True),
            "achievable_maximum": self.achievable_maximum(),
            "selection_bias": self.selection_bias_check(),
        }


#: Below this the rank correlation is not reported at all.
#:
#: R1 — BASIS: chosen a priori, and stated because it decides whether a number
#: appears. A Spearman coefficient on fewer than twenty pass/kill outcomes
#: swings wildly on a single reclassification, and this register exists
#: precisely to stop a ranking being declared predictive on a handful of
#: results. Twenty is not a power calculation — it is the point below which
#: the coefficient would mislead more than it informs.
MIN_FOR_STATISTIC = 20


def _rho(xs, ys):
    """Pearson on ranks — Spearman. None where either column is constant."""
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    num = sum((a - mx) * (b - my) for a, b in zip(xs, ys))
    dx = sum((a - mx) ** 2 for a in xs) ** 0.5
    dy = sum((b - my) ** 2 for b in ys) ** 0.5
    return None if dx == 0 or dy == 0 else num / (dx * dy)


def _tally(values) -> dict:
    out = {}
    for v in values:
        out[v] = out.get(v, 0) + 1
    return dict(sorted(out.items(), key=lambda kv: (-kv[1], kv[0])))

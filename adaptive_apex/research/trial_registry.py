"""Every try the estate makes, registered BEFORE its answer is known.

**THE GAP, NAMED BEFORE THE BUILD (R3).** The creation loop's first standing
rule is *"every try is counted in the KC4 trial pool"*, and the pool did not
exist. What existed was `kill_criteria.MULTIPLE_COMPARISONS_LEDGER` — a
hardcoded tuple of FOUR historical comparisons, yielding a trial count of 5 —
against an estate that has since produced 136 recorded measurements, two dozen
ratified rulings, and parameter sweeps of up to 18 variants per family.

**What the system does in its absence:** deflates against 5. Every deflation
computed on that number is generous by an order of magnitude, and generous in
the direction that lets a result through.

WHY REGISTRATION HAS TO COME FIRST, AND NOT MERELY BE COMPLETE
===============================================================
The clinical-trials literature settled this and then measured its own
enforcement. The ICMJE has required registration BEFORE enrolment as a
precondition of publication since 2005, on the ground that recording the
primary outcome and the duration before the trial starts is what prevents
post-hoc data dredging and selective reporting. **Grade A.**

**And it is not sufficient on its own.** An observational study across five
psychiatry journals that MANDATE prospective registration still found **28.3%
of trials showing evidence of selective outcome reporting** and 26.7% changing
their participant counts by 20% or more. The conclusion carried in that
literature is the design input here: *pre-registration helps but requires
enforcement to be effective.* **Grade A.**

So this module is not a log. **A registry that only records is the thing that
was measured and found to leak.** Three refusals carry the enforcement:

* **A registration may not arrive carrying its own result.** `register()`
  writes `result_summary=None` and there is no parameter to override it. A
  trial whose answer is already known is not a trial being registered, it is a
  result being announced, and the distinction is the whole mechanism.
* **A resolution may not name an unregistered trial.** There is no path that
  creates a row and fills it in one act.
* **A trial may not be resolved twice.** The first answer stands; a second is
  a new trial with its own id.

WHAT IS COUNTED, AND WHY SIX KINDS
===================================
The ratified type list, from the scorecard's own `Trial registry (KC4)` sheet:
episode, sweep variant, pilot adjustment, estimator config, phase re-ruling,
held-out batch.

**Four of those six are not strategy tests at all**, and that is the point.
R-CL-17 rules that re-rulings are logged as trials; R-CL-19 that each estimator
config is counted; R-CL-18 that a held-out batch is one roll. A system that
counted only backtests would let itself tune its own thresholds for free, and
the deflation would be measuring the wrong search.

THE RECORD IS APPEND-ONLY, AND RESOLUTION IS A SECOND ROW
==========================================================
On `post_test_record`'s pattern, and for its reason: the record moves to where
the numbers are produced rather than to a sheet somebody has to open. A
resolution never mutates the registration — it appends, and the reader folds
the log forward. So the file is a complete history of what was asked and when,
and an edit cannot quietly become a retraction.

`MEASURED_FIELDS` is a closed set and every field appears in every row,
carrying `None` where nothing was recorded. A row that simply omitted
`cluster_id` would be indistinguishable from one where the question was never
asked.

DETERMINISM
===========
No clock. `date` is threaded in by the caller on the standing rule — a record
that stamped itself would differ between two replays of the same run. Trial
ids are supplied, not generated, for the same reason.

THE TWO SLOTS NO WRITER FILLED, AND WHAT EACH NOW MEANS (F06, 2026-10-09)
=========================================================================
**THE GAP, NAMED BEFORE THE BUILD (R3).** `regime_label` and `cluster_id`
were declared here, carried on every row, and written by nothing — blank on
all 168,075 rows of `kc4_pool.jsonl` (faults CL-55, CL-78). The spec puts both
joins HERE: *"every episode written as one trial; regime label joined to
episode here; cluster id assigned"* (`amos_creation_loop_v21.yaml`,
`trial_registry`). In their absence the registry could not say which regimes'
data a trial looked at, nor which independent bet it was part of, so the
clustered count the deflation rests on (R-CL-23) had no per-trial record to be
checked against, and the opportunity replay could never establish a pass at
its regime stage.

**`regime_label` is the FILTERED COMPOSITION of the window the trial's
statistic is computed on** — the bar count of each causal state, never one
state — and it names the labeller that made it (`FILTERED-2 640 bars: ...`),
because two threshold depths are two labellers (F60, CL-171). R1 — BASIS:
**derived from data** — on 34 judged cells' own cached series and the hub's
own `filtered_labels` (then FILTERED-1), EVERY development window held all
three states on 30 bars or more, regimes ran a median ~20 bars, and the state
in force on the window's last bar was a median 72% of it (minimum 13%). A
single as-of label would book each trial as a look at one regime when it
looked at three, and undercount the looks at the minority regimes several-fold
— which is the uncounted-trials error the registry exists to prevent
(`scripts/mc_f06_trial_slots.py` measures the false-discovery consequence;
`research/R-F06-trial-registry-slots.md` carries the sources). Counts, not
shares: a count is exact, needs no rounding rule, and lets a reader apply a
minimum slice size (`regime_performance.MIN_SLICE_ROWS`) directly.
**FILTERED is enforced, not described:** `join_regime_label` refuses any label
not marked `(state, "FILTERED")`, and `register` refuses a `regime_label` that
does not parse in the canonical form, so a hindsight label cannot enter the
slot by any route.

**`cluster_id` is the MEASURED cluster, scoped and self-describing** —
`"<method>:<scope>:<k>/<K>"`, e.g. `"ONC:BG-S-BG-0123:2/3"`. It is written at
RESOLUTION, never at registration, because a cluster is a property of the
trial's returns and a registration precedes them. The spec's *"F21.cluster_id
(provisional)"* at registration was read as an a-priori family bucket (its own
*"one family ≈ one cluster"*, 2nd-test fix 6) and REJECTED on the estate's own
measurements: within one family-cell the judge's ONC finds 2 clusters on 4,013
of 5,463 judged rows and 3-8 on 1,450 (`data/loop_state/bg_*.jsonl`), and
across families 16 behave as ~4.4 bets (CL-18) — the approximation is wrong in
both directions, and writing it into a field named for a measurement would
make a refuted prior read as evidence. The scope (`BG-<sid>`, the judged
cell's held-out batch) is IN the id because the partition is over one cell's
sweep grid: a reader cannot mistake it for a pool-wide cluster (CL-07's scope
question, not settled here). `<K>` lets any single row state the cluster
count it belongs to; the distinct ids of one scope reproduce that cell's
`effective_trials` before its floor and retries. `<method>` is `ONC`,
`hierarchical`, or `NOMINAL` where clustering fell back to the nominal count
(R-CL-18 requires the choice logged — CL-200).
"""

from __future__ import annotations

import json
import re
from collections import Counter
from dataclasses import dataclass, replace
from enum import Enum
from pathlib import Path
from typing import Iterable, Mapping, Optional
from adaptive_apex.governance.locked_append import open_append


class TrialRegistryMisuse(Exception):
    """The registry was asked to record something that would misrepresent it."""


class TrialType(str, Enum):
    """The six countable acts, from the scorecard's own ratified enum.

    A seventh would be a governance act, not a new member here: the deflation
    hurdle is computed from this list, so widening it silently changes every
    score the estate has ever produced.
    """

    EPISODE = "episode"
    SWEEP_VARIANT = "sweep variant"
    PILOT_ADJUSTMENT = "pilot adjustment"
    ESTIMATOR_CONFIG = "estimator config"
    PHASE_RE_RULING = "phase re-ruling"
    HELD_OUT_BATCH = "held-out batch"


class TrialEvent(str, Enum):
    """Which row this is. The log holds all three; the sheet holds the fold."""

    REGISTERED = "REGISTERED"
    RESOLVED = "RESOLVED"
    #: **Registered AFTER its result was known.** The estate produced 136
    #: measurements before this registry existed, and they consumed looks at
    #: the data whether or not anything recorded them. Excluding them would
    #: understate the pool; folding them in as `REGISTERED` would claim an
    #: ordering that did not happen.
    #:
    #: The clinical literature carries exactly this category and the same
    #: posture: trials predating the 2005 ICMJE requirement are accepted as
    #: RETROSPECTIVELY registered and must be declared as such, never
    #: presented as prospective. A retrospective row counts toward the pool
    #: and can never be mistaken for evidence that a question was asked before
    #: its answer was seen.
    REGISTERED_RETROSPECTIVELY = "REGISTERED_RETROSPECTIVELY"
    #: F06 / CL-1479, 2026-12-21: **a dated correction that fills a slot a
    #: writer defect left blank.** The record is append-only (S6), so a blank
    #: written by a defect cannot be rewritten; this row restates the folded
    #: trial with the one slot filled, and `read` folds it forward like any
    #: later row. It never replaces a value (`correct_slot` refuses), never
    #: touches the registration's ordering or result, and carries its own
    #: provenance (`CORRECTION_FIELDS`). The name does NOT begin with
    #: "REGISTERED", so every raw reader that counts registrations by that
    #: prefix (`health.monitors`, `health.learning_health`,
    #: `health.stage_probers`) does not count a correction as a trial.
    CORRECTED = "CORRECTED"


#: The scorecard's eleven columns, plus the event kind the append-only log
#: needs to be replayable into them. Closed: a field absent from a row is a
#: question never asked, and that must be distinguishable from an answer of
#: None.
RECORD_FIELDS = (
    "event", "trial_id", "date", "trial_type", "strategy_id", "family",
    "instrument_bar_size", "regime_label", "cluster_id",
    "held_out_batch_id", "result_summary", "basis", "retrospective",
)

#: F05 (CL-43), 2026-10-17: the record's SECOND version — version 1's closed
#: set plus `route`, how a spawned strategy was born (`creation_route`,
#: `route-v1`). Every row written on this code carries every field of this
#: tuple. A row carrying only version 1's fields is a row written BEFORE this
#: version: `read` accepts it (its thirteen fields are all present, so no
#: question is silently unasked) and its `route` reads None; a reader that
#: must tell "predates the field" from "not a spawn" reads the raw row's KEYS
#: (`creation_route.fold_pool` does), never this None. A row missing one of
#: version 1's fields is still refused.
RECORD_FIELDS_V2 = RECORD_FIELDS + ("route",)

#: F12 / CL-783 (I30 (3), HC-PERSIST-ASK; closure build order §18: *"`w_form`
#: as the value the ensemble produced, never the default | the trial row and
#: the pass row"*), 2026-11-17: the record's THIRD version — version 2 plus
#: `w_form`, the weight form the spawned strategy was frozen with
#: (`spawn.W_FORMS`), so K02's constant-field rule can see it. Read exactly as
#: `route` is: a row written before this version carries no key and reads
#: None; a reader that must tell "predates the field" from "not a spawn"
#: reads the raw row's KEYS.
RECORD_FIELDS_V3 = RECORD_FIELDS_V2 + ("w_form",)

#: F335 / CL-1415, 2026-12-11: the record's FOURTH version — version 3 plus
#: `registered_on`, the day the act of registering happened (the writing
#: run's own day). `date` is the day the trial is ABOUT, and in the creation
#: loop's continuous mode that is the cell's latest BAR date (`cell_run_on`,
#: "cells re-key by each instrument's latest bar date"), which on a stale
#: series is years before the spawn: 54 fabric hand-offs were dated 2022-2025
#: from it. A reader asking WHEN a strategy was born reads `registered_on`;
#: a row written before this version carries no key and reads None, and a
#: None means "not recorded", never "same as `date`" (`registered_day`).
RECORD_FIELDS_V4 = RECORD_FIELDS_V3 + ("registered_on",)

#: F06 / CL-1479: the slots a `CORRECTED` row may fill. Closed: a slot is
#: added here only with a derivation that reads it from a record written at
#: the time (`research.nested_label_correction` for `regime_label`), never
#: from a re-run today.
CORRECTABLE_SLOTS = ("regime_label",)

#: F06 / CL-1479: the provenance a `CORRECTED` row carries beside the folded
#: trial's fields: the day the correction was written, the slot it fills, why
#: (R1, at least `MIN_BASIS_LENGTH`), and the record it was read from.
CORRECTION_FIELDS = ("corrected_on", "correction_slot", "correction_basis",
                     "correction_source")

#: Shortest `basis` this module will accept.
#:
#: R1 — BASIS: **chosen a priori.** The ICMJE's own failure mode is not only a
#: missing field but a field "containing uninformative information", and a
#: registry that accepts "test" or "n/a" as provenance has the fields without
#: the guarantee. Twenty characters is roughly the shortest string that can
#: name a source or a reason rather than gesture at one. It is a floor on
#: EFFORT, not a check on truthfulness — nothing mechanical reaches that.
MIN_BASIS_LENGTH = 20

#: The one mark a regime label may carry. Every causal labeller in the estate
#: returns `(state, "FILTERED")` (`runtime.regime_estimator.filtered_labels`)
#: and the data gate, the pilot and the edge map refuse anything else by name.
FILTERED = "FILTERED"

#: A state is one token — no space, comma or colon, which the label form uses
#: as separators. Case is the labeller's: the estate's own labeller writes
#: upper case, the planted stage controls write ``bull`` and ``bear``.
#: *(First written upper-case only, an a-priori restriction nothing rested
#: on; it refused `stage_plants`' twin and `test_stage_contracts_i45_47`'s
#: pilot in the final suite, 2026-10-09, and was widened in the code — the
#: tests were not touched.)*
_STATE = r"[A-Za-z][A-Za-z0-9_]*"
#: A label's first word is the LABELLER that made it — `FILTERED-1`,
#: `FILTERED-2`, ... — never the bare mark. `runtime.regime_estimator`'s own
#: rule (F60, CL-171): *"a record that stores labels ... must say which one"*;
#: two threshold depths are two labellers and the same window composes
#: differently under each.
_LABELLER = rf"{FILTERED}-\d+"
#: CL-758 (RATIFIED, ledger note 09c2797a): the POOLED form for a trial whose statistic reads several
#: instruments over common dates carries ` x <M> members` after the bar count, and its state counts are
#: MEMBER-BARS, summing to bars x members. Group 3 is None for a single-instrument label.
_LABEL_RE = re.compile(
    rf"^({_LABELLER}) (\d+) bars(?: x (\d+) members)?: ({_STATE} \d+(?:, {_STATE} \d+)*)$")
_CLUSTER_METHODS = ("ONC", "hierarchical", "NOMINAL")
_CLUSTER_RE = re.compile(
    r"^(ONC|hierarchical|NOMINAL):([^:\s]+):(\d+)/(\d+)$")


def current_labeller() -> str:
    """The version of the estate's default causal labeller.

    `regime_estimator.LABELLER_VERSION` where it is declared; where it is not,
    the one labeller that module has ever run without a declared version — the
    unbounded threshold, which F60 names `FILTERED-1`."""
    from adaptive_apex.runtime import regime_estimator as _re
    return str(getattr(_re, "LABELLER_VERSION", f"{FILTERED}-1"))


def join_regime_label(labels: Mapping, dates: Iterable[str], *,
                      labeller: Optional[str] = None) -> str:
    """The spec's join: the FILTERED composition of a trial's window.

    `labels` is `{date: (state, "FILTERED")}` — the causal labeller's own
    output — and `dates` the bars the trial's statistic is computed on.
    `labeller` names the labeller that produced `labels`; omitted, it is the
    estate's default (`current_labeller`), which is what every live writer
    uses. Returns the canonical label, e.g. ``"FILTERED-2 640 bars:
    LOW_VOLATILITY_RANGE 461, VOLATILE_ADVANCE 96, VOLATILE_DRAWDOWN 83"``,
    states in name order so two runs write identical bytes.

    **Refuses rather than describes.** A label not marked FILTERED is a
    hindsight label, and a trial booked to regimes nobody could have declared
    at the time claims a detectability the live loop will not have. A window
    bar with no label at all would make the composition misdescribe the
    window, so it is refused too: the writers pass windows of labelled bars by
    construction, and a caller that does not is the defect. An empty window
    has no composition.
    """
    counts: Counter = Counter()
    for d in dates:
        if d not in labels:
            raise TrialRegistryMisuse(
                f"window bar {d} carries no regime label; a composition that "
                "skipped it would misdescribe the window the trial looked at")
        value = labels[d]
        if not (isinstance(value, tuple) and len(value) == 2
                and value[1] == FILTERED):
            raise TrialRegistryMisuse(
                f"label at {d} is {value!r}, not marked {FILTERED}. A trial "
                "booked to hindsight regimes claims a detectability the live "
                "loop will not have — the refusal the data gate and the pilot "
                "already make.")
        state = str(value[0])
        if not re.fullmatch(_STATE, state):
            raise TrialRegistryMisuse(
                f"regime state {state!r} is not one identifier token; the "
                "label form must stay parseable")
        counts[state] += 1
    if not counts:
        raise TrialRegistryMisuse(
            "an empty window has no regime composition; there is nothing to "
            "join")
    labeller = labeller or current_labeller()
    if not re.fullmatch(_LABELLER, labeller):
        raise TrialRegistryMisuse(
            f"labeller {labeller!r} is not a FILTERED-<n> version; a label "
            "must name the causal labeller that made it")
    n = sum(counts.values())
    body = ", ".join(f"{s} {counts[s]}" for s in sorted(counts))
    return f"{labeller} {n} bars: {body}"


def join_pooled_regime_label(labels_by_member: Mapping, dates: Iterable[str], *,
                              labeller: Optional[str] = None) -> str:
    """CL-758 (RATIFIED by Hussain, ledger note 09c2797a): the POOLED composition of a window that a
    multi-name trial reads, an equal-weight basket or a bucket's look over its members' COMMON dates.

    `labels_by_member` is `{member: {date: (state, "FILTERED")}}`, each member's own causal labels, and
    `dates` the common window. Every member is joined with `join_regime_label` (so every refusal there
    holds here: a hindsight mark, a bar with no label, an empty window), and the per-state counts are
    summed into MEMBER-BARS. The label reads ``"FILTERED-2 674 bars x 71 members: LOW_VOLATILITY_RANGE
    33970, ..."``, states in name order, counts summing to bars x members.

    WHY MEMBER-BARS (R-SUM), NOT THEIR MEAN (R-MEAN, rejected). The label lets the registry count the
    trials that looked at each regime (`regimes_examined`). Same-date observations of correlated members
    are not independent, so a slice's effective size lies between member-bars / M and member-bars (Kish's
    design effect, 1 <= D_eff <= M for within-date correlation in [0, 1]). Counting by member-bars never
    UNDERcounts a look, the harmful direction (Bailey and Lopez de Prado: N is the number of independent
    trials); the mean undercounts whenever members are not perfectly correlated. Measured in a
    pre-registered run (bf422976, results 77ca6b13): R-SUM undercounted on 0 of 18 cases at a 0-3%
    overcount; R-MEAN undercounted on every case. LIMITS, stated with the ruling: the no-undercount bound
    assumes members are not anti-correlated on a date; and no production reader applies the rule today.
    """
    members = sorted(labels_by_member)
    if len(members) < 2:
        raise TrialRegistryMisuse(
            f"a pooled label needs at least 2 members, got {len(members)}; one member is "
            "`join_regime_label`'s single-instrument form")
    dates = list(dates)
    total: Counter = Counter()
    used = set()
    for mem in members:
        single = join_regime_label(labels_by_member[mem], dates, labeller=labeller)
        used.add(single.split(" ", 1)[0])
        total.update(parse_regime_label(single))
    if len(used) != 1:
        raise TrialRegistryMisuse(
            f"members were labelled by different labellers {sorted(used)}; a pooled label names one")
    lab = used.pop()
    n = len(dates)
    body = ", ".join(f"{s} {total[s]}" for s in sorted(total))
    return f"{lab} {n} bars x {len(members)} members: {body}"


def parse_regime_label(label: str) -> dict:
    """``{state: bars}`` from a canonical label; refuses any other form."""
    m = _LABEL_RE.match(label or "")
    if not m:
        raise TrialRegistryMisuse(
            f"regime_label {label!r} is not the canonical FILTERED-<n> "
            "composition (`join_regime_label`). A free-text label is a regime "
            "nothing can count, a bare state cannot say it was causal, and a "
            "label without its labeller cannot say which threshold made it.")
    members = int(m.group(3)) if m.group(3) is not None else 1
    if m.group(3) is not None and members < 2:
        raise TrialRegistryMisuse(
            f"regime_label {label!r}: a pooled label names at least 2 members; one member is the "
            "single-instrument form, so one window has one canonical label")
    out = {}
    for part in m.group(4).split(", "):
        state, bars = part.rsplit(" ", 1)
        if state in out:
            raise TrialRegistryMisuse(f"regime_label repeats {state}")
        out[state] = int(bars)
    if sum(out.values()) != int(m.group(2)) * members or min(out.values()) < 1:
        raise TrialRegistryMisuse(
            f"regime_label {label!r}: the state counts do not sum to its bar "
            "count" + (" x members" if members > 1 else ""))
    if list(out) != sorted(out):
        raise TrialRegistryMisuse(
            f"regime_label {label!r}: states out of name order — two writers "
            "of one window must write identical bytes")
    return out


def regime_label_members(label: str) -> int:
    """How many instruments a canonical label's window pooled: 1 for the single-instrument form, M for the
    pooled form (CL-758). A reader converting member-bars to days divides by this."""
    parse_regime_label(label)
    return int(_LABEL_RE.match(label).group(3) or 1)


def labeller_of(label: str) -> str:
    """Which labeller made a canonical label (`FILTERED-2`, ...)."""
    parse_regime_label(label)
    return label.split(" ", 1)[0]


def regimes_examined(label: Optional[str], *, minimum_bars: int) -> tuple:
    """The regimes a trial looked at with at least `minimum_bars` bars.

    The question CL-55 says the registry could not answer — *"how many looks
    did we take in THIS regime"* — is a count of trials for which this
    returns the regime. `minimum_bars` is the caller's, with its basis: a
    slice below it is thin (`regime_performance.MIN_SLICE_ROWS`), and whether
    a thin slice counts as a look is the reader's declaration, never a
    default here. A blank label returns ``()`` — no measurement, not "none".

    *Dated note, 2026-11-17 (CL-758, RATIFIED, ledger note 09c2797a):* on a POOLED label the counts are
    member-bars, and a regime is examined when its MEMBER-BARS reach `minimum_bars` (R-SUM). That is the
    same comparison as below, unchanged. R-MEAN (member-bars / members) was rejected because it
    undercounts looks. A reader that wants days divides by `regime_label_members` itself.
    """
    if label is None:
        return ()
    return tuple(s for s, n in parse_regime_label(label).items()
                 if n >= minimum_bars)


def cluster_method(clustered) -> str:
    """The method a `trial_clustering.ClusteredTrials` partition ACTUALLY used.

    `NOMINAL` where the clusterer reported the nominal count with a reason
    instead of partitioning (fewer than four trials, or no measurable pair) —
    the result still says ``method="ONC"`` there, which is the request, not
    what ran. R-CL-18 requires the choice logged (CL-200), and logging the
    request would log the wrong estimator.
    """
    return "NOMINAL" if getattr(clustered, "reason", "") else clustered.method


def assign_cluster_ids(clustered, *, scope: str) -> dict:
    """``{member: cluster_id}`` for one partition, scoped and numbered.

    Clusters are numbered 1..K in the partition's own order, which
    `trial_clustering` makes deterministic (sorted tuples of sorted members),
    so the same partition always yields the same ids.
    """
    if not scope or re.search(r"[:\s]", scope):
        raise TrialRegistryMisuse(
            f"cluster scope {scope!r} must be non-empty with no colon or "
            "space; the scope is what stops a cell-local cluster reading as a "
            "pool-wide one")
    method = cluster_method(clustered)
    blocs = tuple(clustered.clusters)
    total = len(blocs)
    out = {}
    for k, bloc in enumerate(blocs, start=1):
        for member in bloc:
            if member in out:
                raise TrialRegistryMisuse(
                    f"{member} sits in two clusters; a partition places each "
                    "trial once")
            out[member] = f"{method}:{scope}:{k}/{total}"
    return out


def parse_cluster_id(cluster_id: str) -> tuple:
    """``(method, scope, k, K)`` from a canonical id; refuses any other form."""
    m = _CLUSTER_RE.match(cluster_id or "")
    if not m or not 1 <= int(m.group(3)) <= int(m.group(4)):
        raise TrialRegistryMisuse(
            f"cluster_id {cluster_id!r} is not `<method>:<scope>:<k>/<K>` with "
            f"method in {_CLUSTER_METHODS}. An unscoped or unnumbered cluster "
            "cannot be checked against the count it claims to belong to.")
    return m.group(1), m.group(2), int(m.group(3)), int(m.group(4))


@dataclass(frozen=True)
class Trial:
    """One registered try, and its answer once it has one."""

    trial_id: str
    date: str
    trial_type: TrialType
    basis: str
    strategy_id: Optional[str] = None
    family: Optional[str] = None
    instrument_bar_size: Optional[str] = None
    regime_label: Optional[str] = None
    cluster_id: Optional[str] = None
    held_out_batch_id: Optional[str] = None
    #: None until resolved. **There is no constructor path that sets this at
    #: prospective registration** — see `register`.
    result_summary: Optional[str] = None
    #: True where the trial was registered AFTER its result was known. Counted
    #: in the pool; never evidence that a question preceded its answer.
    retrospective: bool = False
    #: F05 (CL-43): for a spawn's EPISODE trial, the route the strategy was
    #: born by (`creation_route.ROUTES`); None for a trial that is not a spawn
    #: (a screen, a held-out batch) and for a row read from version 1.
    route: Optional[str] = None
    #: F12 / CL-783: for a spawn's EPISODE trial, the weight form it was
    #: frozen with (`spawn.W_FORMS`); None otherwise and for rows before V3.
    w_form: Optional[str] = None
    #: F335 / CL-1415: the day the registration was WRITTEN (the run's day),
    #: beside `date`, the day the trial is about; None where the writer did
    #: not state it and for rows before V4.
    registered_on: Optional[str] = None

    @property
    def is_resolved(self) -> bool:
        return self.result_summary is not None

    def as_row(self, event: TrialEvent) -> dict:
        return {
            "event": event.value,
            "trial_id": self.trial_id,
            "date": self.date,
            "trial_type": self.trial_type.value,
            "strategy_id": self.strategy_id,
            "family": self.family,
            "instrument_bar_size": self.instrument_bar_size,
            "regime_label": self.regime_label,
            "cluster_id": self.cluster_id,
            "held_out_batch_id": self.held_out_batch_id,
            "result_summary": self.result_summary,
            "basis": self.basis,
            "retrospective": self.retrospective,
            "route": self.route,
            "w_form": self.w_form,
            "registered_on": self.registered_on,
        }


def _validate(trial: Trial) -> None:
    if not trial.trial_id or not trial.trial_id.strip():
        raise TrialRegistryMisuse(
            "a trial without an id cannot be resolved, cited or counted twice "
            "by accident — the id is what makes the pool a pool")
    if not trial.date or not trial.date.strip():
        raise TrialRegistryMisuse(
            f"{trial.trial_id}: a trial without a date cannot be placed before "
            "or after the batch it should have preceded, and that ordering is "
            "the entire guarantee pre-registration buys")
    if not isinstance(trial.trial_type, TrialType):
        raise TrialRegistryMisuse(
            f"{trial.trial_id}: trial_type must be a TrialType, not "
            f"{trial.trial_type!r}. The deflation hurdle is computed from that "
            "closed list, so a free-text kind would be a trial nothing counts.")
    if len((trial.basis or "").strip()) < MIN_BASIS_LENGTH:
        raise TrialRegistryMisuse(
            f"{trial.trial_id}: basis is shorter than {MIN_BASIS_LENGTH} "
            "characters. R1 requires the grounds in the same breath as the "
            "act, and a registry that accepts 'test' as provenance has the "
            "field without the guarantee.")
    if trial.regime_label is not None:
        parse_regime_label(trial.regime_label)
    if trial.cluster_id is not None:
        parse_cluster_id(trial.cluster_id)


def register(path, trial: Trial) -> Trial:
    """Record a trial BEFORE its answer exists. Returns the row as written.

    **Refuses a trial that already carries a result.** That is not squeamish:
    a registration arriving with its answer is indistinguishable from a result
    being announced after the fact, which is the reporting bias the whole
    apparatus exists to price.
    """
    if trial.result_summary is not None:
        raise TrialRegistryMisuse(
            f"{trial.trial_id}: registered with a result already attached. A "
            "trial is registered BEFORE its answer is known — that ordering is "
            "what the deflation is counting. Register it, run it, then call "
            "`resolve`.")
    if trial.cluster_id is not None:
        raise TrialRegistryMisuse(
            f"{trial.trial_id}: registered with a cluster_id. A cluster is a "
            "property of the trial's RETURNS, which a registration precedes; "
            "an id written now could only be an a-priori bucket in a field "
            "read as a measurement. Pass it to `resolve` once it is measured.")
    _validate(trial)
    existing = {t.trial_id for t in read(path)}
    if trial.trial_id in existing:
        raise TrialRegistryMisuse(
            f"{trial.trial_id}: already registered. Re-registering an id would "
            "let one act be counted twice or overwrite another's provenance.")
    _append(path, trial.as_row(TrialEvent.REGISTERED))
    return trial


def register_retrospectively(path, trial: Trial) -> Trial:
    """Record a trial whose result was ALREADY KNOWN when it was registered.

    **The only path that accepts a result at registration, and it brands the
    row.** For evidence the estate produced before this registry existed: those
    runs consumed looks at the data whether or not anything recorded them, so
    excluding them understates the pool, while folding them in as prospective
    would claim an ordering that did not happen.

    The clinical literature takes the same posture for trials predating the
    2005 ICMJE requirement — retrospective registration is accepted and must be
    DECLARED, never presented as prospective.

    **Requires a result.** A retrospectively registered trial with no answer is
    just an unregistered trial with a late row, and there is no reason to
    accept one.
    """
    if not (trial.result_summary or "").strip():
        raise TrialRegistryMisuse(
            f"{trial.trial_id}: retrospective registration with no result. "
            "This path exists for evidence that already exists; a trial with "
            "no answer should be registered prospectively and then resolved.")
    _validate(trial)
    if trial.trial_id in {t.trial_id for t in read(path)}:
        raise TrialRegistryMisuse(
            f"{trial.trial_id}: already registered.")
    branded = replace(trial, retrospective=True)
    _append(path, branded.as_row(TrialEvent.REGISTERED_RETROSPECTIVELY))
    return branded


def resolve(path, trial_id: str, *, result_summary: str, date: str,
            cluster_id: Optional[str] = None) -> Trial:
    """Append the answer to a trial that was registered earlier.

    Appends rather than mutates: the registration row stays, so the file
    remains a record of what was asked and when, not only of what was found.

    `cluster_id` is the MEASURED cluster (`assign_cluster_ids`), which arrives
    with the answer because it is computed from the trial's returns. None
    leaves the slot as registered — blank, never a guess.
    """
    if cluster_id is not None:
        parse_cluster_id(cluster_id)
    if not (result_summary or "").strip():
        raise TrialRegistryMisuse(
            f"{trial_id}: an empty result is not a resolution. A trial that "
            "produced nothing is resolved with what it produced — 'no "
            "measurable edge' is an answer; a blank is a missing row.")
    folded = {t.trial_id: t for t in read(path)}
    if trial_id not in folded:
        raise TrialRegistryMisuse(
            f"{trial_id}: resolved but never registered. There is no path that "
            "creates a trial and fills in its answer in one act, because that "
            "path is how an unregistered result enters the pool.")
    if folded[trial_id].is_resolved:
        raise TrialRegistryMisuse(
            f"{trial_id}: already resolved as {folded[trial_id].result_summary!r}. "
            "The first answer stands; a second run of the same question is a "
            "NEW trial with its own id, and it costs one.")
    resolved = replace(folded[trial_id], result_summary=result_summary, date=date)
    if cluster_id is not None:
        resolved = replace(resolved, cluster_id=cluster_id)
    _append(path, resolved.as_row(TrialEvent.RESOLVED))
    return resolved


def correct_slot(path, trial_id: str, *, slot: str, value: str,
                 corrected_on: str, basis: str, source: str) -> Trial:
    """Append a dated correction filling ONE blank slot of a registered trial.

    F06 / CL-1479. For a slot a writer defect left None (the 89 `-NESTED`
    trials CL-1469 found, written before its build). The row is the folded
    trial restated with `slot` set, event `CORRECTED`, and the correction's
    own provenance; `read` folds it forward, so every folding reader sees the
    value and the earlier rows stay exactly as written.

    **Refuses rather than overwrites.** A slot that already holds a value is
    not corrected: replacing a recorded value is a retraction, and this
    registry has no path for one. Also refused: a slot outside
    `CORRECTABLE_SLOTS`, an unregistered trial, a value that does not parse in
    the slot's canonical form, a basis under `MIN_BASIS_LENGTH`, and a
    correction with no day or no source. No clock: `corrected_on` is threaded
    in (S8).
    """
    if slot not in CORRECTABLE_SLOTS:
        raise TrialRegistryMisuse(
            f"{trial_id}: {slot!r} is not a correctable slot "
            f"{CORRECTABLE_SLOTS}; a slot is made correctable only with a "
            "derivation read from the record written at the time")
    if slot == "regime_label":
        parse_regime_label(value)
    if len((basis or "").strip()) < MIN_BASIS_LENGTH:
        raise TrialRegistryMisuse(
            f"{trial_id}: correction basis is shorter than {MIN_BASIS_LENGTH} "
            "characters; R1 requires the grounds in the same breath as the act")
    if not (corrected_on or "").strip() or not (source or "").strip():
        raise TrialRegistryMisuse(
            f"{trial_id}: a correction needs the day it was written and the "
            "record it was read from; without them it cannot be checked")
    folded = {t.trial_id: t for t in read(path)}
    if trial_id not in folded:
        raise TrialRegistryMisuse(
            f"{trial_id}: corrected but never registered. A correction fills "
            "a slot of a trial on the record; it cannot create one.")
    current = getattr(folded[trial_id], slot)
    if current is not None:
        raise TrialRegistryMisuse(
            f"{trial_id}: {slot} already reads {current!r}. A correction fills "
            "a blank; replacing a recorded value is a retraction, and this "
            "registry has no path for one.")
    corrected = replace(folded[trial_id], **{slot: value})
    _append(path, corrected.as_row(TrialEvent.CORRECTED),
            extra={"corrected_on": corrected_on, "correction_slot": slot,
                   "correction_basis": basis, "correction_source": source})
    return corrected


def read(path) -> tuple:
    """Every trial, folded forward. Missing file reads as an empty pool."""
    p = Path(path)
    if not p.exists():
        return ()
    folded: dict = {}
    from adaptive_apex.governance import jsonl_rows as _jr
    for row in _jr.rows(p):
        missing = set(RECORD_FIELDS) - set(row)
        if missing:
            raise TrialRegistryMisuse(
                f"row for {row.get('trial_id')!r} is missing {sorted(missing)}. "
                "Every field appears in every row carrying None; an omitted "
                "field is a question never asked and must not read as an "
                "answer of None.")
        folded[row["trial_id"]] = Trial(
            trial_id=row["trial_id"], date=row["date"],
            trial_type=TrialType(row["trial_type"]), basis=row["basis"],
            strategy_id=row["strategy_id"], family=row["family"],
            instrument_bar_size=row["instrument_bar_size"],
            regime_label=row["regime_label"], cluster_id=row["cluster_id"],
            held_out_batch_id=row["held_out_batch_id"],
            result_summary=row["result_summary"],
            retrospective=bool(row["retrospective"]),
            # version 1 rows carry no `route` key (see RECORD_FIELDS_V2)
            route=row.get("route"),
            # rows before version 3 carry no `w_form` key (RECORD_FIELDS_V3)
            w_form=row.get("w_form"),
            # rows before version 4 carry no `registered_on` (RECORD_FIELDS_V4)
            registered_on=row.get("registered_on"))
    return tuple(folded.values())


def registered_day(row: Mapping) -> Optional[str]:
    """The day a raw pool row was REGISTERED, or None where it says nothing.

    F335 / CL-1415: the one reader of "when was this registered". It never
    falls back to `date`: in continuous mode `date` is a bar date, and a
    fallback would hand that bar date back as a birth day, which is the
    defect itself. A caller that wants a bound says so where it uses one."""
    v = row.get("registered_on")
    return str(v)[:10] if v else None


def count(path, *, trial_type: Optional[TrialType] = None) -> int:
    """How many trials the pool holds — the `k` deflation is owed.

    **Counts REGISTERED trials, not resolved ones.** A trial that was run and
    produced nothing publishable still consumed a look at the data, and
    excluding it is precisely the selective reporting the registry exists to
    prevent.
    """
    trials = read(path)
    if trial_type is None:
        return len(trials)
    return sum(1 for t in trials if t.trial_type is trial_type)


def prospective_fraction(path) -> Optional[float]:
    """What share of the pool was registered before its answer was known.

    **The number that says how much the registry is actually buying.** A pool
    that is entirely retrospective has the fields without the guarantee, and
    the deflation it feeds is honest about COUNT while saying nothing about
    selection. None for an empty pool — zero would claim a measured absence.
    """
    trials = read(path)
    if not trials:
        return None
    return sum(1 for t in trials if not t.retrospective) / len(trials)


def unresolved(path) -> tuple:
    """Trials registered and never answered.

    Kept answerable rather than swept up: a growing unresolved list is
    evidence of abandoned searches, and abandoned searches are exactly the
    ones a selective reporter would rather not count.
    """
    return tuple(t for t in read(path) if not t.is_resolved)


def _append(path, row: dict, *, extra: Optional[Mapping] = None) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    out = {**{k: row[k] for k in RECORD_FIELDS_V2}, "w_form": row.get("w_form")}
    # F06 / CL-1498: version 4's `registered_on` is WRITTEN where the row
    # carries a value. Until 2026-12-21 this writer built the row from
    # version 2's fields and `w_form` only, so the key CL-1415 added never
    # reached the file. A row without a value keeps no key, as every row
    # before version 4 does, and `read` reads both as None.
    if row.get("registered_on") is not None:
        out["registered_on"] = row["registered_on"]
    if extra:
        unknown = set(extra) - set(CORRECTION_FIELDS)
        if unknown:
            raise TrialRegistryMisuse(
                f"extra row keys {sorted(unknown)} are not correction fields")
        out.update({k: extra.get(k) for k in CORRECTION_FIELDS})
    with open_append(p, "a", encoding="utf-8") as fh:
        # version 3's `w_form` is read with `.get`: every row this module
        # builds carries it (`Trial.as_row`); a version-2 row handed in by a
        # gate's planted append (scripts/mc_cl88_pool_witness.py) writes None,
        # which is the field's "not a spawn" value. Version 2's keys stay strict.
        fh.write(json.dumps(out, ensure_ascii=False) + "\n")

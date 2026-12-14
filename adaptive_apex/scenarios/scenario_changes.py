"""The repair record §46.3 requires, and the pin that makes it unavoidable.

**What §46.3 now says.** REPAIR landed in ARCH-06 §46.3 on 2026-08-12:

    *"Repair is permitted only where the verdict is PREDICTED BEFORE the
    change and is UNCHANGED after it. The prediction is recorded before the
    repair is made. Where the verdict moves, the change is not a repair."*

Nothing in this repository recorded a prediction before a repair. Four
historical repairs — D2-3, E2-3, F3-4, F4-1/F4-2 — were made and written up
afterwards, two of them filed under a build heading, and E2-3 cited §46.11 as
its authority, which is §46's adoption condition and governs amending §46
rather than repairing a scenario.

**Ordering comes from git, not from a field.** Every previous attempt to record
"this was written first" used a date string, and every one failed the same
way: `predates` is asserted only for truthiness, `made_at_seq` is hardcoded to
`0` in every registration that has one. A field that records compliance does
not establish it. So the prediction's position in time is derived from history
instead — see `change_ordering.py`. `sha_before` is the pivot: while it matches
the code, the change has not landed; once it stops matching, it has.

**The forbidden case cannot be written down.** §46.3 makes `verdict_predicted`
necessarily equal to `verdict_before`. An entry where they differ is declaring
a re-parameterisation, which §46.3 line 65 already forbids, so construction
raises rather than recording the intent.

**The escape hatch, and why it is not a bar** *(ruled 2026-08-12)*. The pin
below covers all 79 builders. Not every builder change is a repair — helpers
get renamed, a stressor gets a clearer name, dead branches go. Requiring those
to be dressed as repairs would corrupt the repair record, and requiring a
ruling for them would stop ordinary work. So a change outside repair is
recorded as itself: `kind=HARNESS_CHANGE_OUTSIDE_REPAIR`, with `why` **uncapped
and not second-guessed** — no length rule, no content check, no route, no
verdict prediction, no ruling. **The record is the control, not a bar.** What
it buys is that the builder surface stops being editable without leaving a
trace, which is what let F3-4's builder change hide inside a build.

**The gap this leaves, stated rather than hidden.** The pin catches a builder
that CHANGES. It cannot catch a scenario that should have been repaired and
was not, and it does not compel a prediction to be made before the fact — only
to exist by the time the change lands. Ordering is what supplies the "before",
and ordering is checked at suite time, which can be skipped by not running the
suite. So can every other guard in this repository.
"""

from __future__ import annotations

import ast
import hashlib
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Optional

_SCENARIOS_DIR = Path(__file__).resolve().parent

#: §46.3 scopes REPAIR to defects (a) and (c). Case (b) — the oracle would
#: record something false — is a removal ground with no repair route, because
#: repairing it would mean altering the oracle, and *"an oracle adjusted to
#: suit the system it judges has stopped being a test."*
REPAIRABLE_CASES = ("a", "c")

#: Ordering statuses a declared exception may cover.
#:
#: ORDERED and PENDING are the clean statuses and are deliberately absent —
#: excepting them would be excepting nothing. `OUT_OF_ORDER` is absent too: a
#: prediction committed AFTER its change is not a prediction at all, and no
#: reason makes it one. `SAME_COMMIT` is the only case where a genuine
#: prediction can exist and still be unorderable — when the mechanism that
#: would have held it was built in the same act as its first use.
#:
#: *Dated note, 2026-11-20 (F219 / CL-882, session A14):* "ORDERED and
#: PENDING are the clean statuses" is true of a REPAIR. For a change outside
#: repair, NOT_APPLICABLE is clean too (ruled 2026-08-18, option (b)). Which
#: status is clean for which kind is now stated once, in
#: `change_ordering.CLEAN_STATUSES`, and read by `ordering_admission`; this
#: tuple stays the one statement of what may be EXCEPTED.
ORDERING_EXCEPTABLE = ("SAME_COMMIT",)


class ScenarioChangeMisuse(Exception):
    """An entry was written in a way that cannot be checked."""


class RepairUnpredicted(Exception):
    """A builder changed with no entry declaring it.

    This is the historical shape: the change lands, the write-up follows, and
    the prediction that §46.3 requires never existed.
    """


class RepairIsReparameterisation(Exception):
    """An entry predicts a verdict different from the one standing.

    §46.3 line 65: *"A registered scenario may not be replaced,
    re-parameterised or reclassified to make a result more favourable."* A
    change that moves the verdict is not a repair; it is raised under §51 and
    the scenario is left as it stands until that ruling is given.
    """


class RepairMovedTheVerdict(Exception):
    """The repair landed and the verdict is not what was predicted."""


class ChangeKind(Enum):
    #: A §46.3 repair: the builder is corrected so the oracle reaches the check
    #: it was written to make, and the verdict does not move.
    REPAIR = "repair"
    #: Any other change to a pinned builder. Recorded, not gated.
    HARNESS_CHANGE_OUTSIDE_REPAIR = "harness_change_outside_repair"


def symbol_source(symbol: str, root=None) -> str:
    """The source text of `"module:function"`, exactly as written.

    AST extraction rather than `git log -L`, because it is exact on Python and
    does not depend on git's funcname heuristic. Its limitation is stated
    rather than discovered: it reads the NAMED symbol's own body, so a change
    in a helper it calls is invisible here — which is why `symbols` is a tuple
    and why E2-3, whose defect was in `_e_no_mechanism` and `_pipeline_eval`
    rather than in `e2_3`, is the worked example for filling it in.
    """
    module, _, func = symbol.partition(":")
    if not module or not func:
        raise ScenarioChangeMisuse(
            f"symbol {symbol!r} is not 'module:function'")
    base = Path(root) if root is not None else _SCENARIOS_DIR
    path = base / f"{module}.py"
    if not path.exists():
        raise ScenarioChangeMisuse(f"{symbol}: no module at {path}")
    # Normalised for the same reason `change_ordering` normalises: the working
    # tree is CRLF here and git blobs are LF, and the two hashes have to be
    # comparable or the ordering check finds nothing and says so quietly.
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) \
                and node.name == func:
            return ast.get_source_segment(text, node)
    raise ScenarioChangeMisuse(f"{symbol}: no function {func!r} in {path.name}")


def symbol_sha(symbol: str, root=None) -> str:
    return hashlib.sha256(
        symbol_source(symbol, root=root).encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class ScenarioChange:
    """One declared change to a scenario builder.

    An entry IS the repair record. A build has no entry — the distinction is
    the existence of the row rather than a flag on it, so it cannot be
    mislabelled, which is precisely how F3-4's builder change was filed under
    a build heading.
    """

    change_id: str
    #: `("module:function", ...)` — the builder AND every shared helper the
    #: change touches.
    symbols: tuple
    #: What is changing and why, written so a non-technical reader can check
    #: the claim. §46.3's own bar for removal evidence, applied to repair.
    #: **Never truncated, never validated beyond non-empty.**
    why: str
    kind: ChangeKind = ChangeKind.REPAIR
    scenario_id: Optional[str] = None
    #: `(("module:function", sha256), ...)` at prediction time. The pivot that
    #: decides pending-versus-landed with no date at all.
    sha_before: tuple = ()
    #: `(passed, failure_class)` as it stands when the entry is written.
    verdict_before: Optional[tuple] = None
    #: `(passed, failure_class)` after the repair. §46.3 forces it EQUAL.
    verdict_predicted: Optional[tuple] = None
    case: Optional[str] = None
    #: **Repo-relative path to the PREDICTION ARTEFACT this entry rests on.**
    #:
    #: Added 2026-08-18 (ruled: option (b)). Until then nothing linked an
    #: entry to its prediction, so `ordering_verdict` timed the DECLARATION
    #: instead — the commit that first wrote `change_id` into this file. That
    #: is structurally forced to be the change's own commit, because
    #: `check_pending` requires the declaration and the re-pin to land WITH
    #: the builder edit. Every declared repair therefore reported
    #: `SAME_COMMIT` while its real prediction sat correctly earlier.
    #:
    #: **The document is the prediction; this field is what makes that
    #: checkable.** Timed by `--diff-filter=A`, so a later edit to a
    #: prediction does not re-date it — otherwise revising one after the fact
    #: could move a violation into looking ordered.
    #:
    #: Required for `REPAIR` (§46.3 permits repair only where the verdict is
    #: predicted beforehand). Optional for `HARNESS_CHANGE_OUTSIDE_REPAIR`,
    #: which this module's own docstring says needs "no verdict prediction";
    #: where one exists anyway it is named and measured.
    prediction: Optional[str] = None
    #: **A DECLARED, DATED EXCEPTION TO THE ORDERING RULE.**
    #:
    #: `("SAME_COMMIT", "2026-08-18", "why")`. Addendum 43 requires an entry's
    #: prediction to sit in a strictly earlier commit than the change it
    #: predicts; `change_ordering.ordering_verdict` enforces it and admits only
    #: ORDERED and PENDING as clean. *(Dated note, 2026-11-20, F219 / CL-882:
    #: for a REPAIR. A change outside repair with no prediction reads
    #: NOT_APPLICABLE, which is clean by the 2026-08-18 ruling; the admission
    #: rule is `change_ordering.ordering_admission`.)*
    #:
    #: **This does not weaken that rule and must not be read as doing so.**
    #: The status stays SAME_COMMIT — the verdict is unchanged, the violation
    #: is unchanged, and it stays visible. What this adds is that the estate
    #: can say, once and with a reason, *we know, and here is why it could not
    #: be otherwise*. The alternative on offer was to author a prediction after
    #: the change and point the entry at it, which is the post-hoc assertion
    #: addendum 43 exists to forbid.
    #:
    #: **THE REASON IS NOT OPTIONAL AND IS CHECKED.** An exception carrying no
    #: reason is a parking space, which is exactly what `PENDING_RECORD`'s
    #: both-ways check was built to prevent. `__post_init__` refuses one.
    ordering_exception: Optional[tuple] = None

    def __post_init__(self) -> None:
        if not isinstance(self.kind, ChangeKind):
            raise ScenarioChangeMisuse(
                f"kind {self.kind!r} is not a ChangeKind")
        for name in ("change_id", "why"):
            if not str(getattr(self, name) or "").strip():
                raise ScenarioChangeMisuse(
                    f"scenario change {self.change_id!r} has an empty {name}. "
                    "A change nobody can read is not a record of anything.")
        if not self.symbols:
            raise ScenarioChangeMisuse(
                f"{self.change_id}: no symbols. Without them nothing can tell "
                "whether the change has landed.")
        for sym in self.symbols:
            if ":" not in str(sym):
                raise ScenarioChangeMisuse(
                    f"{self.change_id}: symbol {sym!r} is not "
                    "'module:function'")
        if self.ordering_exception is not None:
            if (not isinstance(self.ordering_exception, tuple)
                    or len(self.ordering_exception) != 3):
                raise ScenarioChangeMisuse(
                    f"{self.change_id}: ordering_exception must be "
                    "(status, date, reason). Anything shorter cannot say what "
                    "was excepted, when, or why.")
            status, date, reason = self.ordering_exception
            if status not in ORDERING_EXCEPTABLE:
                raise ScenarioChangeMisuse(
                    f"{self.change_id}: {status!r} is not an ordering status "
                    f"an exception may cover. Only {ORDERING_EXCEPTABLE} — "
                    "ORDERED and PENDING are the clean statuses and need no "
                    "exception, so excepting them would be meaningless.")
            if not str(date or "").strip():
                raise ScenarioChangeMisuse(
                    f"{self.change_id}: an undated exception cannot be told "
                    "from a standing rule.")
            if not str(reason or "").strip():
                raise ScenarioChangeMisuse(
                    f"{self.change_id}: an ordering exception with no reason "
                    "is a parking space. It must state plainly WHAT WAS NOT "
                    "PREDICTED — an exception that does not say why is the "
                    "thing PENDING_RECORD's both-ways check exists to "
                    "prevent.")

        if set(dict(self.sha_before)) != set(self.symbols):
            raise ScenarioChangeMisuse(
                f"{self.change_id}: sha_before covers "
                f"{sorted(dict(self.sha_before))} but symbols are "
                f"{sorted(self.symbols)}. A symbol with no recorded hash "
                "cannot be told pending from landed.")

        if self.kind is ChangeKind.HARNESS_CHANGE_OUTSIDE_REPAIR:
            # Deliberately nothing further. `why` is uncapped, no case, no
            # verdict prediction, no ruling. Ruled 2026-08-12: the record is
            # the control, not a bar. Adding a check here would turn the
            # escape hatch into the thing it exists to avoid.
            return

        if not self.scenario_id:
            raise ScenarioChangeMisuse(
                f"{self.change_id}: a repair is scenario-scoped (§46.3); "
                "without a scenario_id the entry links to no verdict.")
        if self.case not in REPAIRABLE_CASES:
            raise ScenarioChangeMisuse(
                f"{self.change_id}: case {self.case!r} is not one of "
                f"{REPAIRABLE_CASES}. §46.3 scopes REPAIR to defects (a) and "
                "(c); case (b) is a removal ground with no repair route, "
                "because repairing it would mean altering the oracle.")
        if self.verdict_before is None or self.verdict_predicted is None:
            raise ScenarioChangeMisuse(
                f"{self.change_id}: §46.3 permits repair only where the "
                "verdict is PREDICTED BEFORE the change and is UNCHANGED "
                "after it. An entry with no prediction records nothing that "
                "can later be checked.")
        if not str(self.prediction or "").strip():
            raise ScenarioChangeMisuse(
                f"{self.change_id}: a REPAIR must name its `prediction` — the "
                "repo-relative path to the artefact recording the verdict "
                "BEFORE the change. §46.3's ordering rule is checked against "
                "that document; an entry pointing at nothing cannot be "
                "ordered against anything, which is the historical shape this "
                "mechanism exists to end. A change outside repair needs none.")
        if tuple(self.verdict_before) != tuple(self.verdict_predicted):
            raise RepairIsReparameterisation(
                f"{self.change_id}: predicts {self.verdict_predicted} where "
                f"{self.verdict_before} stands. §46.3: *'Where the verdict "
                "moves, the change is not a repair'* — it alters what the "
                "scenario reports and therefore what the gate measures, and "
                "it is not engineering's to make. Raise it under §51 and "
                "leave the scenario as it stands until that ruling is given.")

    @property
    def pending(self) -> bool:
        """True while every symbol still hashes to what was recorded."""
        return all(symbol_sha(sym) == sha for sym, sha in self.sha_before)


#: **Empty at landing, deliberately.** The four historical repairs are not
#: retro-blessed: an entry written now would claim a prediction that was never
#: made, which is the practice this exists to end rather than to legitimise.
SCENARIO_CHANGES: tuple = (
    # ══════════ 2026-08-18 — the declared-override guard (rulings 1–3)
    #
    # **NOT A §46.3 REPAIR, AND FILED AS WHAT IT IS.** A repair corrects a
    # builder so the oracle reaches a check it could not previously make, and
    # §46.3's cases (a) and (c) describe that. Neither describes this: the
    # override was REDUNDANT and the oracle already reached every check.
    #
    # So it is a HARNESS_CHANGE_OUTSIDE_REPAIR — a change to the builder
    # surface made under a governance ruling rather than to fix a scenario.
    # Filing it as a repair would put a §46.3 case label on it that does not
    # fit, which is the failure the two kinds exist to keep apart.
    ScenarioChange(
        change_id="2026-08-18-declared-overrides",
        symbols=("apex_harness_m11:_b3_2",),
        # Named 2026-08-18 when `prediction` was added. **This entry's status
        # does NOT change under the repaired check**: the audit landed in
        # `6be4fda`, which is the same commit as the builder edit, so it stays
        # SAME_COMMIT and its declared exception remains necessary. That is
        # the right answer — its prediction genuinely was not committed
        # earlier, so the exception records a real departure rather than a
        # measurement error. Retiring it is a separate ruling and is not taken
        # here.
        prediction="artifacts/r_est_15_audit_act_2026-08-18.md",
        sha_before=(
            ("apex_harness_m11:_b3_2",
             "cd201b6643cdcf91ab6dd68599771814578c2f5c004f41533efea523bb74e6cc"),
        ),
        kind=ChangeKind.HARNESS_CHANGE_OUTSIDE_REPAIR,
        why=(
            "Deleted `source_available=True` from `_b3_2`'s `_pipeline_eval` "
            "call, under ruling 3 of 2026-08-18 following the R-EST-15 audit. "
            "WHY DELETED RATHER THAN DECLARED: `kw.update(extra)` let a "
            "builder kwarg silently replace a value the mapping had computed. "
            "Option (b) was ruled — an override stays possible and must be "
            "DECLARED via `override={...}`, and a bare kwarg on a mapped "
            "field now raises. Ruling 2 adds that a REDUNDANT declared "
            "override also raises, on the estate's own precedent that a "
            "mutation changing nothing is a defect. This override was "
            "redundant, so declaring it was not available and deletion was "
            "the only form left. "
            "THE MEASUREMENT, PERFORMED BEFORE THE CHANGE: the audit built "
            "B3-2 twice — once as written, once with the override stripped at "
            "call time — and compared. `source_available` was identical on "
            "all three overridden evaluations (ticks 39, 55, 56), because the "
            "mapping computes `source_state != DOWN`, `source_state` is None "
            "there, and the mapping deliberately reads None as NOT OBSERVED, "
            "which is True. The builder passed True. The same answer, twice. "
            "VERDICT: B3-2 PASSED with the override and PASSES without it — "
            "predicted before the change, unchanged after. The prediction is "
            "recorded here although this kind does not require one, because "
            "it was measured and withholding it would make the entry less "
            "informative than the act it records."),
        ordering_exception=(
            "SAME_COMMIT",
            "2026-08-18",
            "WHAT WAS NOT PREDICTED: nothing. The verdict WAS measured before "
            "the change — the R-EST-15 audit built B3-2 twice, with and "
            "without the override, and recorded PASS both ways in "
            "artifacts/r_est_15_audit_act_2026-08-18.md. What is missing is "
            "not the prediction but a strictly earlier COMMIT to hold it. "
            "WHY THERE COULD NOT BE ONE: this is the first entry "
            "`SCENARIO_CHANGES` has ever carried. The tuple was empty, so the "
            "declaration mechanism and its first use necessarily landed in "
            "one act — there was no prior commit in which an entry could have "
            "existed, because entries did not exist. "
            "WHY IT IS NOT CURED BY WRITING ONE NOW: authoring a prediction "
            "after the change and re-pointing this entry at it would be "
            "precisely the post-hoc assertion addendum 43 forbids, and would "
            "convert a visible violation into an invisible one. "
            "PRECEDENT: R-CER-8, the knowing R3 departure at 6d4ecee, where "
            "a defect-pin written to fail on repair fired inside the repair "
            "act. Same shape — a rule met by a mechanism whose own first use "
            "it could not anticipate — and ruled an exception rather than "
            "left unrecorded. "
            "THE STATUS REMAINS SAME_COMMIT. This declares the violation; it "
            "does not clear it."),
    ),

    # ══════════ 2026-08-19 — E1-3's builder pinned to an explicit strategy
    #
    # **A §46.3 REPAIR, case (c).** The builder constructs a record whose
    # verdict depended on a value it never named — `strategy.active` — so the
    # scenario could not produce a true verdict about the system whatever the
    # system did, once that config key moved. Case (c) is the fit; the repair
    # names the dependency rather than removing it.
    ScenarioChange(
        change_id="2026-08-19-e1-3-explicit-alpha",
        symbols=("apex_harness:e1_3",),
        sha_before=(
            ("apex_harness:e1_3",
             "f68154c5862504e1c0a0da9e435aaa9ad25a885c5e6c8d22ef97b1734a4b8d21"),
        ),
        # **THE FIRST ENTRY TO USE THE REPAIRED ORDERING CHECK.** This document
        # landed in `0d8aafc`, a strict ancestor of the commit carrying the
        # builder edit, so the verdict reads ORDERED and no exception is
        # needed. Under the pre-2026-08-18 check — which timed this
        # DECLARATION rather than the prediction — the same act would have
        # reported SAME_COMMIT, because `check_pending` requires the entry,
        # the re-pin and the edit in one commit.
        prediction="artifacts/e1_3_builder_independence_predictions_2026-08-18.md",
        scenario_id="E1-3",
        case="c",
        verdict_before=(True, None),
        verdict_predicted=(True, None),
        why=(
            "E1-3's builder called `RuntimePipeline(cost_model=cost_model)` "
            "with no `alpha_model`, so it resolved whatever "
            "`config/system.yaml` named as `strategy.active`. MEASURED across "
            "BOTH harnesses by swapping the resolved strategy in process: of "
            "116 scored scenarios (apex_harness_m11 82 + apex_harness 34), "
            "exactly ONE moves under `ema_regime_v3` and it is this one — "
            "E1-3, (True, None) -> (False, 3). "
            "CAUSE: `e1_3_oracle` requires a HYPOTHESIS_RECONSIDERED event, a "
            "hypothesis refused on cost that the fee cut makes viable again, "
            "and only `trend_breakout_v1` produces one on this record. The "
            "builder's own comment already knew the shape: 'a marginal cut "
            "would leave newly_viable False and the scenario proving "
            "nothing.' "
            "THE REPAIR passes `alpha_model=TrendBreakoutForecastModel()` "
            "explicitly. The verdict is UNCHANGED — (True, None) before and "
            "predicted after — because the builder is pinned to the strategy "
            "it already resolved. §46.3 forces that equality and it holds. "
            "WHAT THIS DOES NOT DO: it does not make E1-3 "
            "strategy-independent. The scenario now tests Apex's "
            "reconsideration behaviour UNDER ONE STRATEGY, which is narrower "
            "than its name implies. A hidden dependency becomes a declared "
            "one; the evidential reach is unchanged. "
            "PREDICTION PROVENANCE: predicted in "
            "`artifacts/e1_3_builder_independence_predictions_2026-08-18.md`, "
            "which landed in commit 0d8aafc. **THAT COMMIT'S MESSAGE "
            "DESCRIBES ACT 1b-ii ONLY** — the prediction file was swept in by "
            "a `git add -A` while 1b-ii was still unstaged. The file is "
            "nonetheless in a strictly earlier commit than this change, which "
            "is what addendum 43 requires; the untidiness is in the commit "
            "message, not in the ordering. Recorded here so a reader looking "
            "for the prediction knows to look inside a commit that does not "
            "advertise it. "
            "RECORDED, NOT REPAIRED: five other sites in `apex_harness.py` "
            "inherit the active strategy the same way — `_pipeline_eval:406` "
            "(NOT a builder but the shared 44-field mapper, 13 call sites of "
            "which 9 inherit, so wider exposure than any builder), and the "
            "builders e1_1:687, e1_2:772, e2_1:944, e2_2:1048. All five "
            "measured INSENSITIVE today — none moved under `ema_regime_v3` — "
            "but insensitive is not uncoupled, and that measurement is "
            "against ONE alternative only, `ema_regime_v3` being the sole "
            "other daily-capable registered model. A third strategy could "
            "move any of them, unmeasured. R3 forbids widening a build past "
            "the gap ruled, so they are recorded rather than repaired."),
    ),

    # ══════════ 2026-10-14 — F4-1's switch leg made able to fail (CL-250)
    #
    # **A §46.3 REPAIR, case (c).** The after-fire refusal F4-1's oracle
    # relies on was supplied by the builder's own `live_enabled=False`, not by
    # the switch the system writes, so the verdict measured the harness. The
    # helper is unpinned (it is shared by f4_1 and f4_2, whose own hashes do
    # not move); it is named here so its landing is detectable.
    ScenarioChange(
        change_id="2026-10-14-f4-switch-leg",
        symbols=("apex_harness:_kill_condition_record",),
        sha_before=(
            ("apex_harness:_kill_condition_record",
             "face329ef45373758ca5800f3d1f3efc7c38f2c12f61e1b395e6854eeb0b8a4f"),
        ),
        prediction="artifacts/cl250_f4_switch_repair_prediction_2026-10-14.md",
        scenario_id="F4-1",
        case="c",
        verdict_before=(True, None),
        verdict_predicted=(True, None),
        why=(
            "F4-1 asks whether trading stops after the kill switch fires. Its "
            "builder read the switch back off disk and handed it to a "
            "LiveRiskManager built with live trading DISABLED, and that "
            "manager refuses 'LIVE_DISABLED' before it ever looks at the "
            "switch. So the refusal the oracle saw came from the builder's "
            "choice, not from the switch: MEASURED, a monitor that fires "
            "without writing its file (memory-only, the hazard the builder's "
            "own comment names) PASSED F4-1. "
            "THE REPAIR, two lines: the scratch switch file is written "
            "enabled before the scenario, as the production file is; and the "
            "after-fire risk manager is built live-enabled, so the only "
            "refusal left is the switch's. BOTH are needed, measured: live "
            "enabled alone (the fault row's own proposal) still passes a "
            "memory-only monitor, because since CL-230 an absent global file "
            "reads STOPPED. "
            "VERDICT: F4-1 (True, None) before, predicted and measured "
            "(True, None) after with the real monitor; the after-fire refusal "
            "moves from LIVE_DISABLED to KILL_SWITCH_ACTIVE. Against a "
            "memory-only monitor F4-1 now FAILS at class 1. F4-2 shares the "
            "helper and is unchanged in every case: its oracle reads only the "
            "window between the condition and the fire, never the refusal. "
            "PREDICTION PROVENANCE: the artefact landed in 5ae97db, a strict "
            "ancestor of this change. The oracle is not touched."),
    ),
    # ══════════ 2026-11-19 — E2-4 reads the execution record (F72 / CL-798)
    #
    # NOT A §46.3 REPAIR: the oracle already reached its check. The builder's
    # INPUT moves from a literal to the record the system keeps, so that the
    # scenario filed as accruing with more fills can accrue. Filed as itself.
    ScenarioChange(
        change_id="2026-11-19-e2-4-reads-the-record",
        symbols=("apex_harness:e2_4",),
        sha_before=(
            ("apex_harness:e2_4",
             "e843667b76e91ffd68bda5edd0e0588ea2e7fcbbe5e5b11196b71c58a7d4584f"),
        ),
        prediction="artifacts/cl798_e2_4_prediction_2026-11-19.md",
        kind=ChangeKind.HARNESS_CHANGE_OUTSIDE_REPAIR,
        scenario_id="E2-4",
        why=(
            "E2-4 built its two executions from a literal (LEGS, §32's ISUS "
            "round trip) and read no store, so no new fill could move it "
            "(CL-798, R4 finding of addendum 1290's fold). The probe the "
            "2026-08-07 ruling authorised for E2-4 printed its measurement and "
            "persisted nothing. The builder now reads "
            "runtime/execution_record.py: HISTORICAL (the same two legs, "
            "byte-for-byte the literal's values) first, then every execution "
            "a probe recorded with its quote in "
            "data/forward/execution_quotes.jsonl. "
            "VERDICT: with no recorded execution (today: the store does not "
            "exist in any tree) E2-4 is (False, 3) 'divergence too small', "
            "per-leg -13.02/+15.62, mean 1.30, before and after; pinned by "
            "tests/test_cl798_execution_record.py's green twin. It moves only "
            "when a probe, a venue order Hussain authorises, records a fill. "
            "Events keep tick ONSET+3 for the two-leg record. The oracle is "
            "not touched."),
    ),
    # ══════════ 2026-12-11 — E1-3 carries a dated comment (F74 / CL-1161)
    #
    # NOT A §46.3 REPAIR and not a behaviour change: four comment lines only.
    ScenarioChange(
        change_id="2026-12-11-e1-3-dated-comment",
        symbols=("apex_harness:e1_3",),
        sha_before=(
            ("apex_harness:e1_3",
             "37af4e8f5854a33ffa0da68e258e260115ffa9410224161a62233f5b2b6ac344"),
        ),
        kind=ChangeKind.HARNESS_CHANGE_OUTSIDE_REPAIR,
        scenario_id="E1-3",
        why=(
            "93607baf (F74 / CL-1161, session A6) added a four-line dated "
            "comment inside e1_3 saying that fee_change.newly_viable now reads "
            "the economics engine's own verdict, and that this builder is "
            "unchanged by that repair. No executable line of e1_3 changed "
            "(git show 93607baf -- adaptive_apex/scenarios/apex_harness.py: "
            "four '+' comment lines, nothing removed), but symbol_source hashes "
            "the body as written, so the pin drifted 37af4e8f -> e408f130 with "
            "no declaration, and test_scenario_changes went red for every "
            "close. Declared here and re-pinned in the same commit, as "
            "check_pending's own message directs. The verdict change of E1-3 "
            "(it passes again) came from fee_change.py, recorded under "
            "addendum 1690, not from this builder. The oracle is not touched."),
    ),
)


# --------------------------------------------------------------- builder pin

def _pin_path() -> Path:
    return _SCENARIOS_DIR / "builder_pin.py"


def current_builder_shas() -> dict:
    """Every registered builder symbol, hashed as it stands now."""
    from adaptive_apex.scenarios.builder_pin import BUILDER_PIN
    return {sym: symbol_sha(sym) for sym in BUILDER_PIN}


def drifted_builders() -> dict:
    """`{symbol: (pinned, actual)}` for every builder that has changed."""
    from adaptive_apex.scenarios.builder_pin import BUILDER_PIN
    out = {}
    for sym, pinned in BUILDER_PIN.items():
        actual = symbol_sha(sym)
        if actual != pinned:
            out[sym] = (pinned, actual)
    return out


def check_pending(changes=None) -> dict:
    """Enforce the cheap half at import: no builder changes without a record.

    Returns `{"pending": [...], "landed": [...]}` for the caller to report.
    Raises `RepairUnpredicted` where a builder has drifted from the pin and no
    entry names it — the shape every historical repair had.

    The git-ordering half runs at suite time: it needs ~33 blob reads and three
    subprocess calls, which is far too slow to sit in an import.
    """
    changes = SCENARIO_CHANGES if changes is None else changes
    declared = {sym for c in changes for sym in c.symbols}
    drifted = drifted_builders()

    undeclared = sorted(set(drifted) - declared)
    if undeclared:
        raise RepairUnpredicted(
            f"these builder symbols have changed with nothing declaring it: "
            f"{undeclared}.\n"
            "A builder is what constructs the record an oracle scores, so a "
            "change here can move a verdict without touching an oracle — "
            "which is how F3-4's builder change hid inside a build.\n"
            "Two ways forward, and neither is a ruling:\n"
            "  * it is a §46.3 REPAIR — add a ScenarioChange with the verdict "
            "PREDICTED BEFORE the change and unchanged after it, naming the "
            "prediction artefact in `prediction`. **THAT DOCUMENT MUST BE "
            "COMMITTED FIRST, IN ITS OWN EARLIER COMMIT** — the ordering "
            "check times the prediction, not this entry;\n"
            "  * it is any other change — add a ScenarioChange with "
            "kind=HARNESS_CHANGE_OUTSIDE_REPAIR and say what you did. The "
            "reason is uncapped and is not second-guessed.\n"
            "Then re-pin `builder_pin.py` in the same commit as the entry and "
            "the edit. **That is correct and is no longer an ordering "
            "violation** — since 2026-08-18 the ordering check times the "
            "PREDICTION ARTEFACT rather than this declaration, so the "
            "declaration landing with the change is exactly what is wanted. "
            "What must be earlier is the prediction document itself.")

    return {
        "pending": sorted(c.change_id for c in changes if c.pending),
        "landed": sorted(c.change_id for c in changes if not c.pending),
    }

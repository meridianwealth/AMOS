"""What a backtest measured, written where the backtest runs.

**THE GAP, NAMED BEFORE THE BUILD (R3).** The strategy library reserves a
`Post-test outcomes` sheet with exactly the right columns — `run_id`,
`data_snapshot_hash`, `code_hash`, IS/OOS split, `n_trials (Bonferroni)`,
deflated t-stat and PBO. **It has zero rows**, while `data/backtests/s023/`
holds a complete run.

**The cause is not a format, it is a WRITER.** Filling that sheet means a
human opening Excel and typing in a hash. Nobody does, so evidence produced by
code never reaches the library, the judge calibration loop has no ground truth
to score against, and the `n_trials` column that would settle KC4's `k` sits
empty while R-KILL-2 waits on the same question.

So the record moves to where the numbers are PRODUCED: an append-only JSONL
beside the artefacts it describes. The workbook stays the panel's authoring
surface; outcomes become the repo's.

WHAT THIS DOES THAT NO CHECK REQUIRES
======================================
**AN UNMEASURED FIELD IS RECORDED AS ABSENT, NOT OMITTED.** `MEASURED_FIELDS`
is a closed set and every one appears in every row, carrying `None` where
nothing was measured. A row that simply left out `oos_split` would be
indistinguishable from one where the question was never asked — and that is
precisely how S023 came to be described as "fully backtested" when it has no
holdout at all.

**AND IT COMPUTES `is_in_sample_only` RATHER THAN ACCEPTING IT.** A caller
cannot assert that a run was validated; the record derives it from whether the
three validation fields are present. "Backtested" stops being one word.

DETERMINISM
===========
No clock. `recorded_on` is threaded in by the caller, on the standing rule —
a record that stamped itself would differ between two replays of the same run.
"""

from __future__ import annotations

import json
import pathlib
from dataclasses import asdict, dataclass, field
from typing import Optional

#: One line per run, appended. Named to match the workbook sheet it feeds.
FILENAME = "post_test.jsonl"

#: The three fields that distinguish VALIDATION from DESCRIPTION.
#:
#: R1 — BASIS: **primary source cited**, the workbook's own `Post-test
#: outcomes` columns 4, 5 and 12 (`IS/OOS split`, `n_trials (Bonferroni)`,
#: `OOS / deflated t-stat + PBO`). Not chosen here — read off the schema the
#: library already reserved.
VALIDATION_FIELDS = ("oos_split", "n_trials", "deflated_t_and_pbo")

#: **APEX-ADDED, NOT WORKBOOK COLUMNS. Ratified by Hussain 2026-08-25.**
#:
#: Every other name in `MEASURED_FIELDS` is read off the library workbook's
#: `Post-test outcomes` sheet. These two are not — the workbook has twelve
#: columns and reserves nothing for KC3 or KC5.
#:
#: THE DEFECT THAT PRODUCED THEM. Both criteria were computed by
#: `measurement_runner.run()` on every run whose inputs allowed it, and both
#: were dropped for want of a destination: instances 5 and 6 of a defect found
#: six times on 2026-08-25, where a measurement is taken and then lost between
#: the runner and the record. They were routed through `stated_gaps` as an
#: interim so the figure survived, and the schema question was surfaced rather
#: than answered, because adding a column to a schema that mirrors a published
#: sheet is a governance act and not a measurement's to take.
#:
#: **THE CONSEQUENCE THAT MUST TRAVEL WITH THEM.** The code schema and the
#: workbook sheet now differ by two columns. A reader who assumes
#: `MEASURED_FIELDS` still mirrors the sheet will be wrong about exactly these
#: two, so the divergence is named here rather than left to be discovered.
#: The sheet is the owner's to update; nothing in this repo can do it.
APEX_ADDED_FIELDS = ("episode_robustness", "cross_asset_majority",
                     "spa_decomposition")

#: Every measured field, closed. A field absent from a row is a schema break,
#: not a missing measurement — missing measurements are `None`.
MEASURED_FIELDS = (
    "return_over_maxdd",
    "net_vs_benchmark",
    "oos_split",
    "n_trials",
    "deflated_t_and_pbo",
    "realized_skew",
    "correlation_to_book",
    "regime_conditional",
    "net_vs_gross_cost_gap",
    "subperiod_edge_decay",
    "factor_residual_alpha",
    "counterparty_observed",
    # KC3 — the run re-scored with its single largest drawdown-avoidance
    # episode forced long. Asks whether the result rests on ONE well-timed
    # absence from the market.
    "episode_robustness",
    # KC5 — whether a majority of a cross-asset universe cleared KC1, weighted
    # so correlated assets do not each vote as an independent witness.
    "cross_asset_majority",
    # **KC4, DECOMPOSED. Added 2026-08-26.**
    #
    # The record carried only a p-value, and a p-value cannot say WHICH
    # configuration beat the candidate, by how much, or how far short of the
    # bar the sweep fell. Across 244 strategies 47 cleared KC1 and 0 cleared
    # KC4, and "everything failed" and "the bar is unreachable" are different
    # findings that the record could not distinguish.
    #
    # The decomposition surfaced one fact immediately that nothing had
    # recorded: **on 13 of 19 measured strategies the candidate was not even
    # the best model in its own sweep.** Hansen's statistic is a maximum over
    # the whole model set, so the null is "no model in this sweep beats the
    # benchmark", NOT "the candidate beats it". Sound as a kill gate; not a
    # validation of the candidate.
    "spa_decomposition",
)


class PostTestRecordMisuse(Exception):
    """A run was recorded in a way that cannot be checked later."""


@dataclass(frozen=True)
class PostTestRecord:
    """One backtest run, as the library's schema wants it."""

    strategy_id: str
    run_id: str
    recorded_on: str
    window_start: Optional[str] = None
    window_end: Optional[str] = None
    cost_model_version: Optional[str] = None
    benchmark_version: Optional[str] = None
    data_snapshot_hash: Optional[str] = None
    code_hash: Optional[str] = None
    #: Free-text, and REQUIRED. A run whose limitations are not stated reads
    #: as complete — the failure this whole module exists to prevent.
    stated_gaps: str = ""
    measured: dict = field(default_factory=dict)

    def __post_init__(self) -> None:
        for name in ("strategy_id", "run_id", "recorded_on"):
            if not str(getattr(self, name) or "").strip():
                raise PostTestRecordMisuse(
                    f"a post-test record needs a {name}. Without one the row "
                    "cannot be joined to the library or replayed.")
        unknown = set(self.measured) - set(MEASURED_FIELDS)
        if unknown:
            raise PostTestRecordMisuse(
                f"unknown measured field(s) {sorted(unknown)}. The set is "
                "closed so that a typo becomes an error rather than a "
                "silently-dropped measurement.")
        if not str(self.stated_gaps or "").strip():
            raise PostTestRecordMisuse(
                "a post-test record must state its gaps. An empty string is "
                "refused rather than defaulted: a run with no stated "
                "limitations reads as a validated one, and S023 spent three "
                "weeks being described that way.")

    @property
    def is_in_sample_only(self) -> bool:
        """**DERIVED, never asserted.** True when none of the three
        validation fields carries a value — the run described its own sample
        and was not tested outside it."""
        return not any(self.measured.get(f) for f in VALIDATION_FIELDS)

    @property
    def missing_validation(self) -> tuple:
        return tuple(f for f in VALIDATION_FIELDS if not self.measured.get(f))

    def to_json(self) -> str:
        payload = asdict(self)
        # Every closed field present on every row, `None` where unmeasured.
        payload["measured"] = {f: self.measured.get(f)
                               for f in MEASURED_FIELDS}
        payload["is_in_sample_only"] = self.is_in_sample_only
        return json.dumps(payload, sort_keys=True)


def path_for(strategy_id: str,
             root: Optional[pathlib.Path] = None) -> pathlib.Path:
    """Beside the artefacts, not in a central register.

    A central file would be one more thing to remember to update; a file in
    the run's own directory is created by the act that produces the numbers.
    """
    base = root or (pathlib.Path(__file__).resolve().parent.parent.parent
                    / "data" / "backtests")
    return base / strategy_id.lower() / FILENAME


def append(record: PostTestRecord,
           root: Optional[pathlib.Path] = None) -> pathlib.Path:
    """Append one run. **Never rewrites** — the file is a log, not a table.

    Re-running a strategy adds a row; it does not replace the earlier one.
    Two runs that disagree are evidence about reproducibility, and a writer
    that overwrote would destroy exactly that.
    """
    target = path_for(record.strategy_id, root)
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "a", encoding="utf-8") as handle:
        handle.write(record.to_json() + "\n")
    return target


def read(strategy_id: str, root: Optional[pathlib.Path] = None) -> list:
    """Every recorded run for one strategy, in the order they were written."""
    target = path_for(strategy_id, root)
    if not target.exists():
        return []
    out = []
    with open(target, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def recorded_ids(root: Optional[pathlib.Path] = None) -> set:
    """Strategies with at least one recorded outcome, from the FILES.

    Derived from what exists on disk rather than from a register, so a run
    that lands without anyone updating an index is still visible — which is
    the failure mode that left the workbook's sheet empty.
    """
    base = root or (pathlib.Path(__file__).resolve().parent.parent.parent
                    / "data" / "backtests")
    if not base.is_dir():
        return set()
    return {p.name.upper() for p in base.iterdir()
            if p.is_dir() and (p / FILENAME).exists()}

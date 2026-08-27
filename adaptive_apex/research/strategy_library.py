"""The 244-strategy scorecard, read rather than copied.

**THE GAP, NAMED BEFORE THE BUILD (R3).** `alpha/registry.py` holds THREE
strategies. `ARCHIVE_Strategy_Scorecard_v1.7_LLM_panel.xlsx` (archived
2026-08-27, was `Adaptive_Apex_Strategy_Scorecard_Final_3.xlsx`) holds **244
screened candidates, 56 slotted, 19 ranked for testing by EVoI**, with a
five-judge blind panel behind every one. Nothing in `adaptive_apex/` could
see it.

**What Apex did in its absence:** treated a three-entry registry as the
strategy universe. On 2026-08-21 that cost real work — S023 was placed at the
centre of the KC4 chain and the §9 disposition while the library's own ranking
puts it **P17 of 20**, behind S076 at P1.

A registry is a WIRING list; the scorecard is the LIBRARY. They answer
different questions and only one of them was reachable.

WHY THIS READS AND NEVER COPIES
=================================
**The workbook is the source of truth and stays that way.** Transcribing 244
rows into Python would create a second copy to drift — R-002's shape, and the
defect this programme exists to remove. So there is no embedded data here at
all: every function opens the workbook and answers from it.

The cost is honest and stated: **this module cannot answer anything when the
workbook is absent or open-locked by Excel.** `available()` says which, and
callers are expected to skip rather than fall back to a stale inline copy.

WHAT THIS DOES THAT NO CHECK REQUIRES
======================================
**IT MAKES THE TWO SYSTEMS COMPARABLE.** `sync_gaps()` reports strategies with
a backtest ON DISK and no row in `Post-test outcomes`, and the reverse. That
comparison is the entire reason the module exists: the scorecard believes
nothing has been tested while `data/backtests/s023/` holds a complete run, and
neither side can see the other.

**AND IT REPORTS WHAT A BACKTEST DID NOT DO.** `Post-test outcomes` reserves
columns for `IS/OOS split`, `n_trials (Bonferroni)` and
`OOS / deflated t-stat + PBO`. A run that filled none of them is IN-SAMPLE
DESCRIPTION, and `BacktestEvidence.is_in_sample_only` says so rather than
letting "backtested" stand as a single undifferentiated word. S023 is exactly
that case.

DETERMINISM
===========
No clock and no randomness. Rows are returned in workbook order.
"""

from __future__ import annotations

import pathlib
from dataclasses import dataclass, field
from typing import Optional

#: The workbook, at the repo root where it lives. Named rather than searched:
#: a module that hunted for a spreadsheet could silently bind to a copy in a
#: downloads folder and answer from the wrong version of the library.
#:
#: **REPOINTED AT THE v1.7 ARCHIVE, 2026-08-27.** This module reads the
#: 244-row panel-scored library. That library was archived intact on 2026-08-27
#: — all 244 rows at 39 columns, the full 1,220-row judgment log, and the seven
#: panel columns that have no counterpart under the creation loop — and the
#: live workbook became the loop's F-series template, which holds none of it.
#:
#: **EVERY CONSUMER OF THIS MODULE IS v1.7-ERA AND WAS CHECKED BEFORE THE
#: REPOINT.** Ten scripts import it, all of them library-era runners. The
#: current runner, `scripts/run_specifications.py`, does not: it reads
#: `data/specifications/section_e_library_2026-08-25.json`. So this points at
#: the data its readers actually mean, and no live path changes.
#:
#: The 244 remain load-bearing rather than merely historical:
#: `known_knowns_inventory` (R-EST-3s) routes them back into the loop as new
#: spawns citing their `v1.7` id, which every archived row still carries.
WORKBOOK = (pathlib.Path(__file__).resolve().parent.parent.parent
            / "ARCHIVE_Strategy_Scorecard_v1.7_LLM_panel.xlsx")

SHEET_SCORECARD = "v1.7 scorecard — all 244 rows"
SHEET_JUDGMENTS = "LLM judgments (per model)"
#: **RESTORED INTO THE ARCHIVE 2026-08-27, having been left out of it.** This
#: sheet was headers-only — 20 columns, no rows — so the first archiving pass
#: treated it as empty and dropped it. **A schema is provenance**: all 20
#: headers carry cell comments, and `n_trials (Bonferroni)` is the column KC4's
#: `k` is read from. Three tests failed on its absence and were right to.
#: Copied back from the committed original with every comment intact.
#:
#: Its forward role is superseded by the loop's `Judge record (F23-F28)` and
#: `Forward record` sheets; it is kept because the v1.7 evidence is read
#: against it.
SHEET_POST_TEST = "Post-test outcomes"

#: Column indices in `Strategy scorecard`, by the workbook's own header order.
#: Named constants rather than magic numbers, so a column insertion fails
#: loudly in `verify_schema()` instead of silently shifting every read.
COL_ID = 0
COL_SPEC = 1
COL_ASSET = 2
COL_CLOCK = 3
COL_STATUS = 6
COL_CONVICTION = 17
COL_VERDICT = 19
COL_DISPERSION = 20
COL_EVOI = 21
COL_ARCHETYPE = 23
#: **Feasibility 1 and 2 — ADDED 2026-08-21, AFTER THEIR ABSENCE COST A TEST.**
#: `Strategy` exposed `asset_class` as the bare string "Multi" and nothing
#: else about instruments, so S076 was tested against 15 Islamic ETFs that
#: happened to be on disk. Its Feasibility 1 cell had said, since 2026-07-31
#: and under Hussain's ruling, *"basket = S096's basket (SPY/EFA/IEF/GSG/VNQ),
#: ADOPTED - breakout signal computed independently per ETF."*
#:
#: The measurement that followed was not a weak result for S076; it was not a
#: result for S076 at all. **A partial view of the sheet read as the whole
#: sheet** — the same error as reading `alpha/registry.py` as the strategy
#: universe, one level down, and this module's own docstring is about that
#: error. Surfaced here so the next reader cannot repeat it.
COL_INSTRUMENTS = 29
COL_VENUES = 30
COL_FEASIBILITY = 37
COL_FEASIBILITY_WHY = 38

J_ID = 0
J_MODEL = 1
J_ABSTAIN = 6
J_VERDICT = 16
J_CONFIDENCE = 17
J_WHY = 20
J_THREAT = 21
J_FLIP = 22

P_ID = 0


#: Words the record itself uses to open a cell that RULES a basket. Both are
#: dispositions of the same governance act; `REVISED` marks one that
#: supersedes an earlier ruling, which makes it stronger evidence, not weaker.
#:
#: **A CLOSED TUPLE, not a pattern.** The guard's whole job is that the
#: universe comes from the record rather than the tester, and a loose match
#: ("contains a name that looks like a ticker") would return it to the tester
#: by the back door. `PARTIALLY` is excluded on purpose.
RULED_DISPOSITIONS = ("RESOLVED", "REVISED")


class StrategyLibraryUnavailable(Exception):
    """The workbook could not be read. NEVER a reason to fall back to a copy."""


@dataclass(frozen=True)
class Judgment:
    """One judge's blind assessment of one strategy."""

    strategy_id: str
    model_id: str
    verdict: Optional[str]
    confidence: Optional[float]
    abstained: bool
    why: Optional[str] = None
    threat: Optional[str] = None
    flip: Optional[str] = None


@dataclass(frozen=True)
class Strategy:
    """One row of the library."""

    strategy_id: str
    spec: str
    asset_class: str
    clock: str
    status: str
    verdict: Optional[str]
    conviction: Optional[str]
    dispersion: Optional[str]
    evoi_rank: Optional[str]
    archetype: Optional[str]
    feasibility_level: Optional[int]
    feasibility_reasoning: Optional[str] = None
    #: The EXACT instruments this strategy is ruled to trade, verbatim from
    #: the sheet. Never a summary: the cell carries the ruling, its date, its
    #: author and its basis, and a paraphrase would drop all four.
    instruments: Optional[str] = None
    #: The venue(s), likewise verbatim. Carries the connector's status —
    #: several read "scaffolded/planned, do not assume working".
    venues: Optional[str] = None

    @property
    def instruments_ruled(self) -> bool:
        """Whether the instrument cell records a ruling that names the basket.

        A strategy whose basket is unresolved cannot be tested against one:
        any universe chosen for it would be the tester's, not the record's.

        **THE PREDICATE READS THE RECORD'S VOCABULARY, NOT ONE WORD OF IT.**
        It matched only `RESOLVED` until 2026-08-24, and under-reported by
        exactly one strategy: S023's cell opens *"REVISED (Hussain,
        2026-07-31, S023/S054 traded-instrument revision — supersedes Section
        E): traded instrument = ISUS ... conid 59731455, ISIN IE00B296QM64,
        NOT SPUS. Basis: SPUS is structurally ineligible from this UK IBKR
        account — a live order attempt confirmed it."*

        That is a dated ruling by the governance authority naming ONE
        instrument with its conid, its ISIN and its grounds — more specific
        than most cells that say RESOLVED. The estate had already acted on
        it: the 2026-08-10 S023 run recorded `ISUS_IBKR@v1` as its cost
        model. **The disposition existed and the reader did not know the
        word** (R2 — do not re-ask a settled question).

        Widening this does not let a tester choose anything. The universe
        still comes wholly from the cell; what changed is which dispositions
        the reader recognises. `PARTIALLY` is deliberately NOT among them —
        a partly-resolved basket is an unresolved one for this purpose.
        """
        return str(self.instruments or "").strip().upper().startswith(
            RULED_DISPOSITIONS)

    @property
    def slotted(self) -> bool:
        return str(self.verdict or "").strip().lower().startswith("slot")

    @property
    def queued_for_test(self) -> bool:
        """Slotted AND carrying a feasibility level — the actual test queue.

        Both are required: a slot verdict with no feasibility assessment has
        not been costed, and a feasibility level on a rejected strategy is
        not a candidate. 56 are slotted; 19 are queued.
        """
        return self.slotted and self.feasibility_level is not None

    @property
    def evoi_order(self) -> int:
        """`P7` -> 7, for sorting. Unranked sorts last rather than first."""
        raw = str(self.evoi_rank or "")
        digits = ""
        for ch in raw.lstrip():
            if ch.isdigit():
                digits += ch
            elif digits:
                break
        return int(digits) if digits else 10_000


@dataclass(frozen=True)
class BacktestEvidence:
    """What a recorded backtest DID, and what it did not do."""

    strategy_id: str
    in_post_test_sheet: bool
    has_repo_artifacts: bool
    is_oos_split: Optional[str] = None
    n_trials: Optional[str] = None
    deflated_t_and_pbo: Optional[str] = None
    notes: tuple = field(default_factory=tuple)

    @property
    def is_in_sample_only(self) -> bool:
        """**"Backtested" is not one thing.** A run with no IS/OOS split, no
        trial count and no deflated statistic is in-sample DESCRIPTION, and
        saying so is the difference between evidence and a number."""
        return not any((self.is_oos_split, self.n_trials,
                        self.deflated_t_and_pbo))


def available() -> bool:
    """Whether the workbook can be read right now.

    False when it is missing OR locked by an open Excel session. Callers skip;
    they do not substitute a copy.
    """
    try:
        _load()
        return True
    except Exception:
        return False


def _load():
    try:
        import openpyxl
    except ImportError as exc:  # pragma: no cover - environment dependent
        raise StrategyLibraryUnavailable(
            "openpyxl is not installed, so the strategy library cannot be "
            "read. It is NOT transcribed into this module deliberately — a "
            "second copy would drift from the workbook.") from exc
    if not WORKBOOK.exists():
        raise StrategyLibraryUnavailable(
            f"{WORKBOOK.name} is not at the repo root. The library is the "
            "source of truth for what strategies exist; without it this "
            "module answers nothing rather than guessing.")
    return openpyxl.load_workbook(WORKBOOK, read_only=True, data_only=True)


def _rows(sheet_name: str, skip_header: bool = True):
    wb = _load()
    if sheet_name not in wb.sheetnames:
        raise StrategyLibraryUnavailable(
            f"sheet {sheet_name!r} is absent; the workbook's shape has "
            f"changed and this module's column map is no longer valid")
    ws = wb[sheet_name]
    out = list(ws.iter_rows(min_row=2 if skip_header else 1, values_only=True))
    return [r for r in out if r and r[0]]


def _clean_id(raw) -> str:
    """`'S076 · v1.7'` -> `'S076'`. The join key, without its version stamp.

    The version is part of the workbook's key and NOT part of the join: the
    judgments sheet and the scorecard both carry it, and a caller matching a
    repo artefact directory (`data/backtests/s023/`) has neither.
    """
    return str(raw or "").split("·")[0].strip()


def strategies() -> list:
    """Every row of the library, in workbook order."""
    out = []
    for r in _rows(SHEET_SCORECARD):
        level = r[COL_FEASIBILITY]
        out.append(Strategy(
            strategy_id=_clean_id(r[COL_ID]),
            spec=str(r[COL_SPEC] or ""),
            asset_class=str(r[COL_ASSET] or ""),
            clock=str(r[COL_CLOCK] or ""),
            status=str(r[COL_STATUS] or ""),
            verdict=r[COL_VERDICT],
            conviction=r[COL_CONVICTION],
            dispersion=r[COL_DISPERSION],
            evoi_rank=r[COL_EVOI],
            archetype=r[COL_ARCHETYPE],
            feasibility_level=int(level) if level is not None else None,
            feasibility_reasoning=r[COL_FEASIBILITY_WHY],
            instruments=r[COL_INSTRUMENTS],
            venues=r[COL_VENUES],
        ))
    return out


def test_queue() -> list:
    """The candidates, in the library's OWN priority order.

    **Sorted by EVoI, not by conviction.** The workbook's rank is
    `f(conviction, backtest-resolvable dispersion, test cost)` — a strategy
    everyone agrees about teaches little by being tested, however good it
    looks. Re-sorting on conviction here would silently substitute a
    different question for the one the panel answered.
    """
    return sorted((s for s in strategies() if s.queued_for_test),
                  key=lambda s: (s.evoi_order, s.strategy_id))


def judgments(strategy_id: Optional[str] = None) -> list:
    """Every blind judgment, or those for one strategy."""
    want = _clean_id(strategy_id) if strategy_id else None
    out = []
    for r in _rows(SHEET_JUDGMENTS):
        sid = _clean_id(r[J_ID])
        if want and sid != want:
            continue
        out.append(Judgment(
            strategy_id=sid, model_id=str(r[J_MODEL] or ""),
            verdict=r[J_VERDICT], confidence=r[J_CONFIDENCE],
            abstained=bool(r[J_ABSTAIN]),
            why=r[J_WHY], threat=r[J_THREAT], flip=r[J_FLIP]))
    return out


def post_test_ids() -> set:
    """Strategies with a recorded post-test outcome. Empty today."""
    return {_clean_id(r[P_ID]) for r in _rows(SHEET_POST_TEST)}


def repo_backtest_ids(root: Optional[pathlib.Path] = None) -> set:
    """Strategies with backtest artefacts ON DISK.

    Derived from `data/backtests/<id>/` rather than from a list, so a run that
    lands without anyone updating a register is still visible. That is the
    whole point: the gap this module reports is caused by exactly such a
    register going unupdated.
    """
    base = (root or WORKBOOK.parent) / "data" / "backtests"
    if not base.is_dir():
        return set()
    return {p.name.upper() for p in base.iterdir() if p.is_dir()}


def sync_gaps(root: Optional[pathlib.Path] = None) -> dict:
    """Where the repo and the workbook disagree about what has been tested.

    Returns three sets, and they mean three different things:

      * `unrecorded` — artefacts on disk with NO post-test record anywhere.
        Evidence that reached neither the repo nor the library.
      * `awaiting_import` — a repo record the WORKBOOK has not imported.
        The normal steady state now: the repo is authoritative for outcomes
        and the workbook imports them, so this is a queue, not a defect.
      * `claimed_not_tested` — a workbook row with no artefacts. A claim with
        nothing behind it, and the only one of the three that is alarming.

    **THE DIRECTION OF AUTHORITY CHANGED 2026-08-21.** Outcomes are now
    written by the backtest into `data/backtests/<id>/post_test.jsonl` — see
    `research/post_test_record.py` for why a spreadsheet cell could never be
    the writer. `tested_not_recorded` used to be the whole story; it is now
    split, because "the workbook has not caught up" and "nobody recorded it"
    are different states and were being reported as one.
    """
    from adaptive_apex.research.post_test_record import recorded_ids

    on_disk = repo_backtest_ids(root)
    in_repo = recorded_ids(root / "data" / "backtests" if root else None)
    in_workbook = {s.upper() for s in post_test_ids()}
    return {
        "unrecorded": sorted(on_disk - in_repo - in_workbook),
        "awaiting_import": sorted(in_repo - in_workbook),
        "claimed_not_tested": sorted(in_workbook - on_disk),
    }


def backtest_evidence(strategy_id: str,
                      root: Optional[pathlib.Path] = None) -> BacktestEvidence:
    """What is recorded about one strategy's testing, and what is missing."""
    sid = _clean_id(strategy_id)
    from adaptive_apex.research.post_test_record import read as read_repo

    row = next((r for r in _rows(SHEET_POST_TEST)
                if _clean_id(r[P_ID]).upper() == sid.upper()), None)
    # **THE REPO IS CONSULTED FIRST**, because it is now the writer. The
    # workbook is a downstream import and may lag by design.
    repo_rows = read_repo(sid, root / "data" / "backtests" if root else None)
    latest = repo_rows[-1] if repo_rows else None

    notes = []
    if row is None and latest is not None:
        notes.append("recorded in the repo; the workbook has not imported it")
    elif row is None:
        notes.append("no post-test record in the repo OR the workbook")
    if latest and latest.get("stated_gaps"):
        notes.append(f"stated gaps: {latest['stated_gaps'][:120]}")

    def _field(name, sheet_idx):
        if latest is not None:
            return latest.get("measured", {}).get(name)
        return row[sheet_idx] if row else None

    return BacktestEvidence(
        strategy_id=sid,
        in_post_test_sheet=row is not None,
        has_repo_artifacts=sid.upper() in repo_backtest_ids(root),
        is_oos_split=_field("oos_split", 4),
        n_trials=_field("n_trials", 5),
        deflated_t_and_pbo=_field("deflated_t_and_pbo", 12),
        notes=tuple(notes),
    )


def verify_schema() -> None:
    """Fail loudly if the workbook's columns have moved.

    Every read above is positional. A column inserted into the scorecard would
    otherwise shift `verdict` into `dispersion` and be reported as data rather
    than as a break — the failure mode a named-constant map exists to make
    impossible to miss.
    """
    wb = _load()
    expected = {
        SHEET_SCORECARD: {
            COL_ID: "Strategy ID & version",
            COL_VERDICT: "Aggregated verdict",
            COL_EVOI: "Backtest priority",
            COL_FEASIBILITY: "Feasibility level",
        },
        SHEET_JUDGMENTS: {
            J_ID: "Strategy ID (FK)",
            J_MODEL: "model_id",
            J_VERDICT: "Verdict",
        },
        SHEET_POST_TEST: {
            P_ID: "Strategy ID (FK)",
            5: "n_trials",
            12: "OOS / deflated t-stat",
        },
    }
    for sheet, cols in expected.items():
        header = next(wb[sheet].iter_rows(min_row=1, max_row=1,
                                          values_only=True))
        for idx, fragment in cols.items():
            actual = str(header[idx] or "")
            if fragment.lower() not in actual.lower():
                raise StrategyLibraryUnavailable(
                    f"{sheet} column {idx} is {actual!r}, expected something "
                    f"containing {fragment!r}. The workbook's shape changed "
                    "and every positional read in this module is now wrong.")

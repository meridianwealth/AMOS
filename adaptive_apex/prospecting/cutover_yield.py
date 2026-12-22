"""Criterion (b) of the cutover comparison: edge-screen yield per look, read
per screen version and standardised to the incumbent's version mix
(F336 / CL-1416, R-CL1416-1 Q2, recommendation Q-4, built PROVISIONAL).

**THE GAP, NAMED BEFORE THE BUILD (R3).** The 2026-09-01 pre-registration
(`data/prospecting/cutover_preregistration.md`, ruled under Q3, addendum 163)
words (b) as *"Edge-screen episodes on each source's candidates that found edge
concentration meeting the screen's own recorded threshold, divided by episodes
run. Measured from the trial registry + edge-screen records."* Nothing in the
code read it. The only operationalisation was gate d4d10c95's, which read (b)
as the timing judge's `final_pass` (an undeclared departure, withdrawn in
`research/R-CL1416-2-cutover-power.md`). Without this module the boundary
comparison (G3 of `research/R-CL1416-ob-reader.md`) has no (b) input. Whoever
writes it would re-derive one, and the screen's mid-phase change (CL-22 /
R-CL22-1: the calibrated screen joins the sign rule in December) hands the
table its (b) leg under a pooled read: gate 41e118d1 measured an EQUAL table
passing the pooled (b) leg about 0.90 of the time, against 0.49-0.52
standardised.

**THE READ.** Each RESOLVED `SCREEN-` trial in the KC4 pool is one episode.
The newest RESOLVED row of a trial id wins (the pool is append-only, as in
`long_leg.patch_long_leg`). Its verdict comes from the version's own words,
which `screen_verdict` classifies:

  * calibrated (`screen_core.ScreenOutcome.result_summary`): the line begins
    ``p=`` and carries ``edge present at level`` / ``edge absent at level``;
  * sign rule (the coin-era line in `loop_background`): it begins
    ``edge present`` / ``edge absent``.

Each source's rate per version is present over run. The standardised rate is
the sum of those rates weighted by the INCUMBENT's version counts (direct
standardisation; the weights are the phase's own counts, no new number). The
incumbent's standardised rate therefore equals its pooled rate. The table
passes (b) when its standardised rate is at least the incumbent's: ties pass,
in the pre-registration's own words, *"at least the incumbent's"*.

**WHAT IT REFUSES (verdict None, with the reason; never a pass or a fail):**
  * an episode whose line neither version's words classify. A new screen
    version has its own threshold, and dropping its episodes silently would
    change both sources' mix (R4 clause (b));
  * a version the incumbent ran in the window and the table did not.
    Direct standardisation has no table rate for that stratum, and an
    absent rate is never read as 0 (R4 clause (c));
  * an episode that names no instrument: neither source can be credited,
    and dropping it from both is the same silence (break test #4);
  * a window with no classified incumbent episode.

**ATTRIBUTION.** `on_table(instrument)` says whether the table proposed an
episode's instrument, and `on_incumbent` whether the incumbent did (default:
every episode, since every screen episode is the daemon's hunt). An episode
both proposed counts for both (*"overlap dilutes neither"*). The boundary
comparison passes per-tick membership when it has it. Until then the stated
proxy is today's table (R1, as in gates d4d10c95 and 41e118d1).

PROVISIONAL: R-CL1416-1 Q2 is put to Hussain and not ruled. The stratified
read is a KC4-counted clarification of "divided by episodes run", not a change
to the rule, its criteria or its tie policy. The pooled rates are carried in
every read, so either answer is readable from the same record.

DETERMINISM: a pure function of the rows and predicates supplied. No clock and
no randomness; the window is a parameter.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, Iterable, Mapping, Optional, Tuple

PRESENT = "present"
ABSENT = "absent"
SIGN = "sign"
CALIBRATED = "calibrated"
#: The screen versions whose words this reader knows, in a fixed order.
VERSIONS: Tuple[str, ...] = (SIGN, CALIBRATED)


def screen_verdict(summary: str) -> Tuple[Optional[str], Optional[str]]:
    """(verdict, version) from one RESOLVED screen trial's result line.

    verdict is PRESENT, ABSENT or None (unclassified). version is SIGN,
    CALIBRATED, or None when no known version wrote the line."""
    s = summary or ""
    if s.startswith("p="):
        if " edge present at level" in s:
            return PRESENT, CALIBRATED
        if " edge absent at level" in s:
            return ABSENT, CALIBRATED
        return None, CALIBRATED
    if s.startswith("edge present"):
        return PRESENT, SIGN
    if s.startswith("edge absent"):
        return ABSENT, SIGN
    return None, None


@dataclass(frozen=True)
class Cell:
    """One source's episodes under one screen version."""
    n: int
    present: int

    @property
    def rate(self) -> Optional[float]:
        return self.present / self.n if self.n else None


@dataclass(frozen=True)
class YieldRead:
    window: Tuple[str, str]
    incumbent: Mapping[str, Cell]
    table: Mapping[str, Cell]
    #: the incumbent's version mix, the standardisation's weights
    weights: Mapping[str, float]
    unclassified: int
    inc_pooled: Optional[float]
    tab_pooled: Optional[float]
    inc_std: Optional[float]
    tab_std: Optional[float]
    #: True / False under the standardised read; None = refused (see `why`)
    b_passes: Optional[bool]
    #: the pooled read's answer, carried and never the verdict (Q-0)
    b_passes_pooled: Optional[bool]
    why: str
    notes: Tuple[str, ...] = field(default_factory=tuple)


def _instrument(row: Mapping) -> Optional[str]:
    ibs = row.get("instrument_bar_size")
    return str(ibs).split()[0] if ibs else None


def _pooled(cells: Mapping[str, Cell]) -> Optional[float]:
    n = sum(c.n for c in cells.values())
    return sum(c.present for c in cells.values()) / n if n else None


def read_yield(pool_rows: Iterable[Mapping], *, start: str, end: str,
               on_table: Callable[[str], bool],
               on_incumbent: Optional[Callable[[str], bool]] = None,
               table_by_day: Optional[Callable[[str, str], bool]] = None
               ) -> YieldRead:
    """Criterion (b) over the window [start, end] (ISO dates, inclusive,
    compared on the row's `date`), per version, pooled and standardised.

    `table_by_day(instrument, day)`, when given, replaces `on_table`: the
    table in force on the episode's day, the pre-registration's "rows at each
    tick" (F336 / CL-1416 G3, `cutover_comparison`), in place of L2's proxy."""
    last: Dict[str, Mapping] = {}
    for r in pool_rows:
        if r.get("event") != "RESOLVED":
            continue
        tid = str(r.get("trial_id") or "")
        if tid.startswith("SCREEN-"):
            last[tid] = r
    inc = {v: [0, 0] for v in VERSIONS}
    tab = {v: [0, 0] for v in VERSIONS}
    unclassified = 0
    unattributed = 0
    for tid in sorted(last):
        r = last[tid]
        d = str(r.get("date") or "")[:10]
        if not (start <= d <= end):
            continue
        inst = _instrument(r)
        verdict, version = screen_verdict(str(r.get("result_summary") or ""))
        if verdict is None or version not in inc:
            unclassified += 1
            continue
        if inst is None:
            unattributed += 1
            continue
        hit = 1 if verdict == PRESENT else 0
        if on_incumbent is None or on_incumbent(inst):
            inc[version][0] += 1
            inc[version][1] += hit
        if (table_by_day(inst, d) if table_by_day is not None else on_table(inst)):
            tab[version][0] += 1
            tab[version][1] += hit
    inc_c = {v: Cell(*inc[v]) for v in VERSIONS}
    tab_c = {v: Cell(*tab[v]) for v in VERSIONS}
    n_inc = sum(c.n for c in inc_c.values())
    weights = {v: (inc_c[v].n / n_inc if n_inc else 0.0) for v in VERSIONS}
    inc_pooled, tab_pooled = _pooled(inc_c), _pooled(tab_c)
    b_pooled = (None if inc_pooled is None or tab_pooled is None
                else tab_pooled >= inc_pooled)
    notes = tuple(f"{v}: incumbent {inc_c[v].present}/{inc_c[v].n}, "
                  f"table {tab_c[v].present}/{tab_c[v].n}" for v in VERSIONS)

    def refused(why: str) -> YieldRead:
        return YieldRead((start, end), inc_c, tab_c, weights, unclassified,
                         inc_pooled, tab_pooled, None, None, None, b_pooled,
                         "REFUSED: " + why, notes)

    if unclassified:
        return refused(f"{unclassified} screen episode(s) in the window carry "
                       "a line no known screen version wrote; their threshold "
                       "is unreadable and dropping them would move both mixes")
    if unattributed:
        return refused(f"{unattributed} screen episode(s) in the window name no "
                       "instrument, so no source can be credited with them")
    if not n_inc:
        return refused("no classified incumbent episode in the window")
    missing = [v for v in VERSIONS if inc_c[v].n and not tab_c[v].n]
    if missing:
        return refused(f"the table ran no episode under {', '.join(missing)}, "
                       "which the incumbent ran; a standardised rate needs "
                       "every stratum, and an absent rate is never 0")
    inc_std = sum(weights[v] * inc_c[v].rate for v in VERSIONS if inc_c[v].n)
    tab_std = sum(weights[v] * tab_c[v].rate for v in VERSIONS if inc_c[v].n)
    passes = tab_std >= inc_std
    return YieldRead(
        (start, end), inc_c, tab_c, weights, 0, inc_pooled, tab_pooled,
        inc_std, tab_std, passes, b_pooled,
        (f"(b) {'PASSES' if passes else 'FAILS'}: table {tab_std:.4f} "
         f"{'>=' if passes else '<'} incumbent {inc_std:.4f}, each standardised "
         "to the incumbent's screen-version mix (Q-4, PROVISIONAL R-CL1416-1 Q2)"),
        notes)

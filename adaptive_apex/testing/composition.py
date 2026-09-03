"""T-R19 — the singles twin and the boundary composition test, paper vs
paper (gap-check A).

**THE GAP, NAMED BEFORE THE BUILD (R3).** A multi admitted by R-CL-28
proved itself on the held-out ONCE; nothing keeps testing the composition
forward. T-R19 rules a second paper twin — S(B), the 1/N basket of the
single versions on the same signals, for life — and a boundary
Ledoit-Wolf comparison. What the system does in its absence: a multi
whose selection skill decays quietly becomes a 1/N in costume and nobody
demotes it.

GAP-CHECK A, STRUCTURAL: the comparison is M's PAPER twin against the
singles PAPER twin — like-for-like. The parameter names say `paper`;
live-M-vs-paper-M is T-R2's shortfall measurement and has NO path into
this function. Between boundaries the twin only records: calling with
`at_boundary=False` returns a record, never a verdict; demotion requires
boundary AND maturation, and is a RESEARCH-LANE composition change the
caller executes.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Sequence

from adaptive_apex.research.sharpe_difference import ledoit_wolf_test


class CompositionMisuse(Exception):
    pass


@dataclass(frozen=True)
class CompositionVerdict:
    strategy_id: str
    decided: bool
    demote_to_singles: bool
    p_value: Optional[float]
    basis: str


def composition_test(*, strategy_id: str,
                     m_paper_returns: Sequence[float],
                     singles_paper_returns: Sequence[float],
                     matured: bool, at_boundary: bool,
                     seed: int, alpha: float = 0.05) -> CompositionVerdict:
    """One-sided: are the SINGLES significantly better than M? Demote
    only then (T-R19's wording), only matured, only at a boundary."""
    if not at_boundary or not matured:
        return CompositionVerdict(
            strategy_id=strategy_id, decided=False,
            demote_to_singles=False, p_value=None,
            basis=("recording only: "
                   + ("not at a phase boundary" if not at_boundary else
                      "not matured per M-R1")
                   + " — between boundaries the twin only records (T-R19)"))
    r = ledoit_wolf_test(singles_paper_returns, m_paper_returns,
                         alpha=alpha, seed=seed)
    return CompositionVerdict(
        strategy_id=strategy_id, decided=True,
        demote_to_singles=r.better, p_value=r.p_value,
        basis=(f"paper-vs-paper (gap-check A): singles LW diff "
               f"{r.diff:+.4f}, p={r.p_value:.4f} at alpha={alpha} -> "
               + ("DEMOTE to singles (research-lane composition change)"
                  if r.better else "M stands")
               + "; live-vs-paper never feeds this decision"))

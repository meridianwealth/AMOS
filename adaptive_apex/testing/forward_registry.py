"""The tester registry, read once, with the ruled void list applied — CL-395.

**THE GAP, NAMED BEFORE THE BUILD (R3).** Hussain's ruling (ledger addendum
665 section 1, *"void them"*) makes the MXNZAR.FOREX ids in
`config/void_evidence.yaml` *"VOID as not evidence and out of the forward
book"*. `forward_holds.voided` is the list's one reader, and until this module
nothing made a reader of `data/tester/registry.jsonl` ask it: every consumer
opened the file and iterated it whole. Measured 2026-10-26 (HEAD 4ea05819):
6 of 38 source files naming the registry mention the void list, and T2
evaluated, budgeted and POOLED both live void ids every cycle — S-BG-7900's
paper fills sat in `stretch_reversion|ibkr` beside S-BG-7669 and S-BG-7685,
so void evidence entered the n two non-void strategies are judged on.

**WHAT IT DOES.** `read(root)` returns the registry split into `live` rows
and `void` rows, each void row carrying the ruling that voided it, so a
consumer leaves a void id out BY NAME and can say so (silence is not an
explanation). The void list is parsed by `forward_holds.voided` only; this
module adds no second parser. A void list that cannot be read RAISES (the
existing contract: an entry without its ruling is refused) — an acting
reader never proceeds on a list it could not read.

Every acting consumer reads the registry through here or calls `voided`
itself; `adaptive_apex/governance/registry_reader_census.py` holds that.

GRADED BASIS (`research/R-CL395-void-reach.md`): complete mediation —
*"Every access to every object must be checked for authority"* (Saltzer &
Schroeder 1975, A); per-consumer pull checks measured failing (Liu et al.
2015, A-: browsers *"often do not bother to check"*; retraction studies, A:
94-96% of post-retraction citations ignore the notice).

DETERMINISM: pure over files; no clock, no randomness.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Dict, List, Mapping, Optional, Set

from adaptive_apex.testing.forward_holds import VOID_CONFIG, voided
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672

REGISTRY = os.path.join("data", "tester", "registry.jsonl")


@dataclass(frozen=True)
class RegistryView:
    """The registry as an acting consumer may use it."""
    live: List[dict]
    void: List[dict]
    void_ids: Set[str] = field(default_factory=set)

    def void_record(self) -> Dict[str, str]:
        """{strategy_id: why} for every void row the registry holds — the
        form a consumer writes beside its output."""
        return {str(r.get("strategy_id")): void_reason(str(r.get("strategy_id")))
                for r in self.void}


def void_reason(sid: str) -> str:
    return (f"{sid}: VOID by ruling ({VOID_CONFIG.replace(os.sep, '/')}; "
            "ledger addendum 665 section 1)")


def split(rows, void_ids: Set[str]) -> RegistryView:
    """Split already-read registry rows; for a caller that holds them."""
    live, void = [], []
    for r in rows:
        (void if str(r.get("strategy_id") or "") in void_ids else live).append(r)
    return RegistryView(live=live, void=void, void_ids=set(void_ids))


def _rows(path: str) -> List[dict]:
    if not os.path.exists(path):
        return []
    out = []
    with open(path, encoding="utf-8") as fh:
        for line in _jsonl_rows.lines(fh):
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if isinstance(row, dict):
                out.append(row)
    return out


def read(root=".", *, path: Optional[str] = None,
         void_ids: Optional[Set[str]] = None) -> RegistryView:
    """The registry under `root` (or at `path`), void rows split off.

    `void_ids` lets a caller that already read the list pass it; otherwise
    `forward_holds.voided(root)` is asked."""
    root = str(root)
    rows = _rows(path or os.path.join(root, REGISTRY))
    return split(rows, voided(root) if void_ids is None else set(void_ids))


def live_rows(root=".", **kw) -> List[dict]:
    return read(root, **kw).live


def is_void(row: Mapping, view: RegistryView) -> bool:
    return str(row.get("strategy_id") or "") in view.void_ids

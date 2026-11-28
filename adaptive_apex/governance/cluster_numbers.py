"""CLUSTER NUMBERS — the one reader of a cluster key's number (F27 / CL-939).

A cluster key is `F<n>-<NAME>`; its number is an issued id, like a fault id, so it is issued once and never
reused (CL-657, found 2026-10-07 when a second F33 got past an exact-key test). Two writers issue keys: the fault
door (`fault_intake`, which checks the number inside its lock) and the board (`assignments`: a hand, a row move, a
move correction, a withdrawal). The board may not import the door (HC-39d, `tests/test_fault_intake.py`
`test_nothing_unattended_can_call_the_door`), so the readers both use live here, and the door re-exports them.

Pure: no clock, no store, no import of either writer.
"""
from __future__ import annotations

import ast
import re
from typing import Iterable, List, Optional

CLUSTER_KEY = re.compile(r"^F(\d+)-[A-Z0-9][A-Z0-9-]*$")


def cluster_number(key: str) -> Optional[int]:
    m = CLUSTER_KEY.match(key or "")
    return int(m.group(1)) if m else None


def next_cluster_number(keys, taken: Iterable[int] = ()) -> int:
    """The next free cluster number: one above every number in `keys` (this
    tree's clusters) and in `taken` (every number issued anywhere, CL-657)."""
    nums = [n for n in (cluster_number(k) for k in keys) if n is not None]
    nums += [int(n) for n in taken]
    return (max(nums) if nums else 0) + 1


def cluster_keys(src: str) -> List[str]:
    """The `key=` of every `Cluster(...)` in a `tools/fold_clusters.py` source's CLUSTERS tuple, by ast.
    Raises ValueError when CLUSTERS is absent or not a tuple literal (the caller says what it then reads)."""
    for n in ast.parse(src).body:
        targets = n.targets if isinstance(n, ast.Assign) else ([n.target] if isinstance(n, ast.AnnAssign) else [])
        if any(isinstance(t, ast.Name) and t.id == "CLUSTERS" for t in targets):
            if not isinstance(n.value, ast.Tuple):
                raise ValueError("CLUSTERS is not a tuple literal")
            out = []
            for call in n.value.elts:
                kw = {k.arg: k.value for k in getattr(call, "keywords", ())}
                if "key" in kw:
                    out.append(ast.literal_eval(kw["key"]))
            return out
    raise ValueError("CLUSTERS not found")

"""F3 / Q2 (charter build order addendum 21, 2026-09-20; B-031): how many
of the registry's parts the health estate MEASURES - itself a measurement,
which the register said was unmeasured.

Three ladders per part (a module under adaptive_apex/, the component
census ``L.components.registry``), each read from its own record:

* ``tested``     - a test imports it (the census's own grade: ``fine``);
* ``named``      - it is an ``implementation_ref`` of a row of the
                   capability matrix (``data/health/capability_matrix.json``,
                   the H46 inventory the CAPABILITY checker grades);
* ``receipted``  - a module-keyed CAPABILITY receipt (``CAP.G<n>.<path>``)
                   on the harness ledger's NEWEST run day names it.

A part named by no matrix row is measured by no capability the checker
grades - that is the count the register asked for. Nothing here grades a
part; the words are counts and the parts they count, with their sources.
No clock: the day is the ledger's newest ``run_on``.

Research: charter ``research/R-Q2-part-coverage.md``.
"""
from __future__ import annotations

import os
import re
from collections import Counter
from typing import Dict, List, Optional

from adaptive_apex.reporting.crew_projection import _read_json, _read_rows

CAPABILITY_MATRIX = "data/health/capability_matrix.json"
HARNESS_LEDGER = "data/health/harness_ledger.jsonl"
#: How many unnamed parts the key lists by name (a priori: a glance; the
#: registry itself carries every part).
SAMPLE = 12
_CAP_MODULE = re.compile(r"^CAP\.G\d+\.(adaptive_apex/.+\.py)$")


def named_by_matrix(matrix: Optional[dict]) -> Optional[set]:
    """Every implementation ref of every matrix row, as repo paths; None
    when the matrix is absent (never an empty set read as 'none named')."""
    if matrix is None:
        return None
    refs = set()
    for row in matrix.get("rows") or []:
        for r in row.get("implementation_refs") or []:
            refs.add(str(r).replace("\\", "/"))
    return refs


def receipted_modules(ledger: Optional[list]) -> Optional[dict]:
    """{path: [outcome, ...]} for module-keyed CAPABILITY receipts on the
    ledger's newest run day; None when the ledger is absent."""
    if ledger is None:
        return None
    days = [str(r.get("run_on") or "") for r in ledger]
    day = max(days) if days else ""
    out: Dict[str, list] = {}
    for r in ledger:
        if str(r.get("run_on") or "") != day or r.get("checker") != "CAPABILITY":
            continue
        m = _CAP_MODULE.match(str(r.get("question_id") or ""))
        if m:
            out.setdefault(m.group(1), []).append(str(r.get("outcome")))
    return {"day": day, "modules": out}


def coverage(registry: Optional[list], matrix: Optional[dict],
             ledger: Optional[list]) -> dict:
    """The three ladders over the census rows ([name, desc, crew, health, n])."""
    if registry is None:
        return {"total": None, "note": "absent - the component census is not emitted "
                                       "(adaptive_apex/ unreadable); no coverage is invented"}
    named = named_by_matrix(matrix)
    rec = receipted_modules(ledger)
    per: Dict[str, List[int]] = {}
    unnamed: List[str] = []
    tested = n_named = n_rec = 0
    for row in registry:
        name, crew, health = str(row[0]), str(row[2]), str(row[3])
        path = "adaptive_apex/" + name
        p = per.setdefault(crew, [0, 0, 0, 0])
        p[0] += 1
        if health == "fine":
            tested += 1
            p[1] += 1
        if named is not None and path in named:
            n_named += 1
            p[2] += 1
        elif named is not None:
            unnamed.append(name)
        if rec is not None and path in rec["modules"]:
            n_rec += 1
            p[3] += 1
    out = {
        "total": len(registry),
        "tested": tested,
        "named": n_named if named is not None else None,
        "receipted": n_rec if rec is not None else None,
        "unnamed": len(unnamed) if named is not None else None,
        "unnamed_sample": unnamed[:SAMPLE],
        "per_crew": {k: v for k, v in sorted(per.items())},
        "matrix_rows": len((matrix or {}).get("rows") or []) if matrix is not None else None,
        "day": rec["day"] if rec else None,
        "src": {"tested": "L.components (the census: a test imports the module)",
                "named": CAPABILITY_MATRIX, "receipted": HARNESS_LEDGER},
        "note": ("per part: tested (a test imports it), named (an implementation ref of a "
                 "capability-matrix row the CAPABILITY checker grades), receipted (a "
                 "module-keyed CAPABILITY receipt on the ledger's newest day); a part named "
                 "by no row is measured by no graded capability; counts and names only, no grade"),
    }
    if named is None:
        out["note"] += "; capability matrix absent - named and unnamed not reporting"
    if rec is None:
        out["note"] += "; harness ledger absent - receipted not reporting"
    return out


def project(root: str, registry: Optional[list]) -> dict:
    return coverage(registry, _read_json(os.path.join(root, CAPABILITY_MATRIX)),
                    _read_rows(os.path.join(root, HARNESS_LEDGER)))

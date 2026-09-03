"""P-R37 family-coverage matrix and the untried-family quota.

**THE GAP, NAMED BEFORE THE BUILD (R3).** The attention index cannot see
a coverage defect: a family never tried in a bucket has no yield history,
so no index term ever sends attention there — the bandit's arms that were
never pulled (the ruling's own basis: every arm sampled once before its
index means anything, UCB initialisation, grade A). The harmony sim
measured the stake: 91% vs 39% family coverage with the quota.

WHAT IT BUILDS
===============
* The (family x bucket) matrix from the daemon's cell outcomes joined to
  the P-R33 bucket cut: tried / passed / never tried. Reads the SAME
  screen-station vocabulary the presence recut ruled (attempt = screen/
  judged/pilot row; cost and data refusals excluded).
* The quota queue: at least one spawn per untried family per phase,
  ranked by presence odds where measured, documented-effect priors where
  not — sized INSIDE the UU/KU share and the evidence-density floor
  (both enforced by their own governors; this module proposes, the
  governor disposes). The floor shrinks as coverage fills: quota size =
  ceil(untried_share x phase_quota_cap), a priori cap below.

DETERMINISM: pure folds of supplied rows.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Mapping, Sequence, Tuple

#: Per-phase cap on quota spawns — a priori, grade E; the UU/KU tier
#: share and the evidence-density floor still bind above this.
PHASE_QUOTA_CAP = 8

_HIT_PREFIXES = ("judged:", "pilot:")
_ATTEMPT_PREFIXES = ("screen:",) + _HIT_PREFIXES


class CoverageMisuse(Exception):
    pass


def coverage_matrix(bg_progress_path, *, bucket_of: Mapping[str, str]
                    ) -> Mapping[Tuple[str, str], Mapping[str, int]]:
    """(family, bucket) -> {tried, passed}. Instruments without a bucket
    assignment fold under the pseudo-bucket 'unbucketed' — visible,
    never dropped."""
    p = Path(bg_progress_path)
    if not p.exists():
        raise CoverageMisuse(f"{p}: no cell ledger — a matrix from "
                             "nothing claims coverage of nothing")
    out: dict = {}
    for line in p.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        cell = row.get("cell", "")
        outcome = row.get("outcome", "")
        parts = cell.split("|")
        if len(parts) < 2 or not outcome.startswith(_ATTEMPT_PREFIXES):
            continue
        inst, family = parts[0], parts[1]
        bucket = bucket_of.get(inst, "unbucketed")
        key = (family, bucket)
        c = out.setdefault(key, {"tried": 0, "passed": 0})
        c["tried"] += 1
        if "PASSED" in outcome:
            c["passed"] += 1
    return out


def quota_queue(matrix: Mapping, *, families: Sequence[str],
                buckets: Sequence[str],
                presence_odds: Mapping[Tuple[str, str], float]
                ) -> Tuple[Mapping, ...]:
    """P-R37: the untried (family x bucket) cells, at least one per
    untried FAMILY this phase, ranked by presence odds where measured
    and documented priors where not; sized by the shrinking cap."""
    untried = [(f, b) for f in families for b in buckets
               if (f, b) not in matrix]
    untried_families = sorted({f for f, _ in untried})
    if not untried:
        return ()
    share = len(untried_families) / max(1, len(families))
    size = max(len(untried_families),
               min(PHASE_QUOTA_CAP,
                   int(share * PHASE_QUOTA_CAP + 0.999)))
    ranked = sorted(
        untried,
        key=lambda fb: -(presence_odds.get(fb, 0.5)))
    queue, seen_families = [], set()
    for f, b in ranked:  # one per untried family first (the quota's word)
        if f not in seen_families:
            queue.append({"family": f, "bucket": b,
                          "odds": presence_odds.get((f, b), 0.5),
                          "odds_basis": ("presence odds" if (f, b) in
                                         presence_odds else
                                         "documented-effect prior 0.5")})
            seen_families.add(f)
    for f, b in ranked:  # then fill to size by odds
        if len(queue) >= size:
            break
        if not any(q["family"] == f and q["bucket"] == b for q in queue):
            queue.append({"family": f, "bucket": b,
                          "odds": presence_odds.get((f, b), 0.5),
                          "odds_basis": "fill by odds under the cap"})
    return tuple(queue[:max(size, len(seen_families))])

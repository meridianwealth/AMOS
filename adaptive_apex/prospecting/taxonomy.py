"""Return-based clusters beside semantic labels (P-R20), and the effective
patch count (P-R15) — acts 8.7, reusing the creation loop's estimator.

**THE GAP, NAMED BEFORE THE BUILD (R3).** The universe graph carries
semantic segments only, with the dual taxonomy declared a seam (stage 1);
and the allocator's exploration arithmetic treats every patch as
independent when many move together. P-R20 rules a dual VERSIONED
taxonomy; P-R15 rules the effective patch count "by correlation
clustering (reuse the creation loop's estimator) — no fourth copy."
What the system does in their absence: semantic drift goes unrecorded and
thousands of correlated patches would look like thousands of independent
chances — the winner's curse P-R15 exists to control.

NO FOURTH COPY: clustering is `research.tail_correlation.tail_clusters`
— R-CL-17's own downside-correlation blocs. Its docstring requires the
linkage STATED, never defaulted; the fabric's is below, a priori, and
R-CL-25 (unmeasured-cannot-pass on thin/single-shock tails) is respected
by the estimator's own shrinkage machinery, not re-implemented here.

Versioning: a taxonomy snapshot carries its version, date and the linkage
it was cut at; a semantic label change is a NEW snapshot version (P-R20's
"drift is a recorded version change"), never an edit.

DETERMINISM: pure functions of supplied series; dates supplied.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Optional, Tuple

from adaptive_apex.research.tail_correlation import tail_clusters

STORE_VERSION = 1

#: Tail linkage for patch blocs — a priori 0.85, grade E: the estimator's
#: own measurement shows tail correlation runs roughly double the
#: full-sample figure on this universe, so the 0.70 full-sample linkage
#: maps to ~0.85 in the tail. Stated because `tail_clusters` refuses a
#: default; re-ruled from measurement at a boundary.
FABRIC_TAIL_LINKAGE = 0.85


class TaxonomyMisuse(Exception):
    pass


@dataclass(frozen=True)
class TaxonomySnapshot:
    version: str
    taken_on: str
    linkage: float
    #: patch_id -> cluster label ("bloc-0", "bloc-1", ...)
    cluster_of: Mapping[str, str]
    basis: str

    def __post_init__(self):
        if not (self.version or "").strip() or not (self.taken_on or "").strip():
            raise TaxonomyMisuse("version and taken_on are required — an "
                                 "unversioned taxonomy cannot record drift")


def cut_return_taxonomy(patch_returns: Mapping[str, Mapping[str, float]], *,
                        version: str, taken_on: str,
                        linkage: float = FABRIC_TAIL_LINKAGE
                        ) -> TaxonomySnapshot:
    """Cluster patches by lower-tail correlation of their (equal-weight)
    member return series. `patch_returns`: patch_id -> {date: return}."""
    if not patch_returns:
        raise TaxonomyMisuse("no patch returns — an empty universe has no "
                             "taxonomy, and zero blocs is not a cut")
    series = {p: dict(rets) for p, rets in patch_returns.items()}
    blocs = tail_clusters(series, linkage=linkage)
    cluster_of = {}
    for i, bloc in enumerate(sorted(blocs, key=lambda b: sorted(b)[0])):
        for patch in bloc:
            cluster_of[patch] = f"bloc-{i}"
    return TaxonomySnapshot(
        version=version, taken_on=taken_on, linkage=linkage,
        cluster_of=dict(sorted(cluster_of.items())),
        basis=(f"tail_clusters (R-CL-17's estimator, no fourth copy) at "
               f"linkage {linkage} (a priori, grade E, stated because the "
               f"estimator refuses a default); {len(blocs)} bloc(s) over "
               f"{len(cluster_of)} patch(es)"))


def strongest_link(patch_returns: Mapping[str, Mapping[str, float]]) -> Tuple[float, int, int]:
    """(largest |tail correlation| over measured patch pairs, pairs measured,
    pairs in all). F327 / CL-1409: recorded beside every cut, because a
    linkage above the strongest link cuts every patch into its own bloc, and
    the snapshot alone cannot tell that from a universe of independent
    patches (measured 2026-12-11: 48 patches, max 0.787 < 0.85)."""
    from adaptive_apex.research.tail_correlation import tail_correlations
    keys = sorted(patch_returns)
    pairs = tail_correlations({p: dict(patch_returns[p]) for p in keys})
    vals = [abs(x.correlation) for x in pairs if x.correlation is not None]
    return (max(vals) if vals else 0.0, len(vals), len(keys) * (len(keys) - 1) // 2)


def _mates(cluster_of: Mapping[str, str]) -> dict:
    by_bloc: dict = {}
    for p, b in cluster_of.items():
        by_bloc.setdefault(b, set()).add(p)
    return {p: frozenset(by_bloc[b] - {p}) for p, b in cluster_of.items()}


def drift(old: Mapping[str, str], new: Mapping[str, str]) -> dict:
    """What changed between two cuts, by co-membership, never by bloc label
    (labels are positional and renumber when any bloc changes). A patch has
    MOVED when its set of bloc-mates changed. Onnela et al. (2003) find tree
    change between windows is partly noise; this records the change, it does
    not call it signal."""
    mo, mn = _mates(old), _mates(new)
    return {"added": sorted(set(new) - set(old)),
            "removed": sorted(set(old) - set(new)),
            "moved": sorted(p for p in set(old) & set(new) if mo[p] != mn[p])}


def record_version(snapshot: TaxonomySnapshot, history_path, *,
                   strongest: Tuple[float, int, int]) -> Optional[dict]:
    """P-R20's "drift is a recorded version change", F327 / CL-1409 part 1.

    Appends one row to the append-only history (JSONL, locked append, CL-100)
    when this cut differs from the newest row's: a patch added, removed or
    moved. An unchanged cut appends nothing and returns None, so the history
    is the record of versions, not a daily log. The first cut is version 1
    with every patch "added". Returns the row written."""
    from adaptive_apex.governance.locked_append import append_line
    rows = history(history_path)
    last = rows[-1] if rows else None
    old = dict(last["cluster_of"]) if last else {}
    d = drift(old, snapshot.cluster_of)
    if last is not None and not (d["added"] or d["removed"] or d["moved"]):
        return None
    top, measured, total = strongest
    row = {"store_version": STORE_VERSION,
           "version": (last["version"] + 1) if last else 1,
           "cut": snapshot.version, "taken_on": snapshot.taken_on,
           "linkage": snapshot.linkage, "basis": snapshot.basis,
           "patch_count": len(snapshot.cluster_of),
           "bloc_count": effective_patch_count(snapshot),
           "strongest_link": round(top, 6), "pairs_measured": measured,
           "pairs": total,
           "linkage_above_every_link": snapshot.linkage > top,
           "drift": d, "cluster_of": dict(snapshot.cluster_of)}
    Path(history_path).parent.mkdir(parents=True, exist_ok=True)
    append_line(history_path, json.dumps(row, sort_keys=True))
    return row


def history(history_path) -> list:
    """Every recorded version, oldest first; [] when none is recorded."""
    p = Path(history_path)
    if not p.exists():
        return []
    from adaptive_apex.governance import jsonl_rows
    # the guarded reader (CL-544): crash residue (a NUL run, a torn final
    # line) is skipped and named on stderr; a whole line that is not JSON
    # still raises, so a damaged history is never read as a shorter one
    return jsonl_rows.rows(p)


def effective_patch_count(snapshot: TaxonomySnapshot) -> int:
    """P-R15: the winner's-curse denominator is blocs, not patches."""
    return len(set(snapshot.cluster_of.values()))


def save(snapshot: TaxonomySnapshot, path) -> int:
    payload = {
        "store_version": STORE_VERSION, "version": snapshot.version,
        "taken_on": snapshot.taken_on, "linkage": snapshot.linkage,
        "basis": snapshot.basis,
        "patch_count": len(snapshot.cluster_of),
        "cluster_of": dict(snapshot.cluster_of),
    }
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    # F327 / CL-1409: kill-safe (F98), now the module is on the fabric tick's path
    from adaptive_apex.runtime.durable_replace import write_text
    write_text(p, json.dumps(payload, indent=2, sort_keys=True),
               encoding="utf-8")
    return len(snapshot.cluster_of)


def load(path) -> TaxonomySnapshot:
    p = Path(path)
    if not p.exists():
        raise TaxonomyMisuse(f"{p}: no taxonomy snapshot at this path")
    payload = json.loads(p.read_text(encoding="utf-8"))
    if payload.get("store_version") != STORE_VERSION:
        raise TaxonomyMisuse(f"{p}: store_version "
                             f"{payload.get('store_version')!r} unsupported")
    if payload.get("patch_count") != len(payload.get("cluster_of", {})):
        raise TaxonomyMisuse(f"{p}: patch census disagrees with rows")
    return TaxonomySnapshot(
        version=payload["version"], taken_on=payload["taken_on"],
        linkage=payload["linkage"], cluster_of=payload["cluster_of"],
        basis=payload.get("basis", ""))

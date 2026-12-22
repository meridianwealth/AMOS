"""CACHE PAIRS LEFT BELOW THE SCHEMA, AND THEIR RETIREMENT — F353 / CL-1477 (session A11, 2026-12-22).

Research note `research/R-CL1477-legacy-sidecars.md`.

THE GAP, NAMED BEFORE THE BUILD (R3). A cache pair is upgraded to the provenance schema
(`series/provenance.py` `_REQUIRED`) only when something FETCHES its series again: the four write
sites in `market_data.py` emit the whole schema, and nothing else rewrites a sidecar. A pair no
loop visits again therefore keeps its pre-schema sidecar for ever. What the system does today in
the mechanism's absence: 14 live pairs (last written 2026-08-30..2026-09-25) read UNDECLARED
indefinitely, L04's clause "`scripts/measure_barclose.py` reads 0 cache sidecars UNDECLARED" can
never be met by waiting, and any reader that asks for one of those series without `refresh`
(`get_daily`, `get_bars`: a cached pair is a HIT whatever its sidecar says) is served a series
months old, which `trusted_series.trusted_reading` can only report as RECORD_MALFORMED with
nothing excluded. RFC 9111 section 4 is the rule the estate's own cache had not applied here: a
stored entry whose freshness cannot be established is not reused until it is validated; here the
only validation is a refetch, which a MISS produces (the disposable-cache ruling, addendum 132).

WHAT THIS DOES.
* `census(cache)` names every pair in one cache folder whose sidecar the loader refuses
  (`provenance_from_text` raises: a field of `_REQUIRED` absent, or another `schema_version`),
  with the reason in the loader's own words. A sidecar mid-publish (a pending file beside it) is
  not named: a fetch is curing it already.
* `retire(cache, dest, taken_on=..., apply=...)` archives each named pair LOSSLESSLY through the
  estate's one archiver (`governance/store_archive.py`: one standard zstd frame per file and a
  manifest naming the pairs, published whole into a NEW folder, never over one) and proves every
  frame restores. It removes nothing: the archive is committed first.
* `remove_retired(cache, dest)` reads the archive back, proves it again, and removes from the
  cache only the pairs whose bytes still equal the archive's, each under the pair's own lock
  (`locked_append.pair_lock`, the lock every cache reader and writer takes). The next reader then
  MISSES and refetches, and the refetch writes the whole schema.

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE. The check is one count reaching 0; deleting 14 files
would turn it. This keeps the retired bytes restorable (a gate that read one of these files can
still be reproduced), refuses to remove anything that moved after it was archived, never touches
a pair the loader accepts, and serves the NEXT schema version the same way: a bump to
`SCHEMA_VERSION` leaves its own residue among the pairs nothing refetches, and this census names
it on the day of the bump.

WHAT IT NEVER DOES. It never writes or back-fills a sidecar: a declaration written now about a
fetch made months ago is a claim nobody made at the fetch (`provenance_from_text`'s own rule:
"a defaulted provenance field is a claim nobody made"). It never removes a `.rwlock` (another
process may hold it; `pair_lock` recreates one on demand) and never a vintage ledger
(`data/cache/vintages/` is evidence, `governance/live_stores.py`). Without `apply=True` it removes
nothing.

LIMITS, STATED. A pair re-published between the census and its removal is re-read under the lock
and skipped if the loader now accepts it, and refused if its bytes differ from the archive; a pair
changed and changed back inside one read is not seen (size and mtime_ns, `store_archive`'s limit).
The retirement destination must lie outside the cache folder, so no cache glob reads an archive.
Only a series cache ROOT is served (a folder named `cache`): the subfolder stores keep their own
sidecar schemas and are refused (break test F353#1).
"""
from __future__ import annotations

import hashlib
import os
import pathlib
from dataclasses import dataclass, field
from typing import List, Optional

from adaptive_apex.governance import store_archive as sa
from adaptive_apex.governance.locked_append import pair_lock
from adaptive_apex.runtime.durable_replace import pending_path
from adaptive_apex.series import provenance as pv

SIDECAR = ".provenance.json"


@dataclass(frozen=True)
class LegacyPair:
    """One pair the loader refuses: its file names and the loader's reason."""
    stem: str
    sidecar: str
    csv: Optional[str]          # None where the sidecar travels with no CSV
    reason: str


@dataclass
class Retirement:
    """What a retirement did, pair by pair, and where the bytes went."""
    dest: Optional[str]
    applied: bool
    retired: List[str] = field(default_factory=list)
    skipped: List[dict] = field(default_factory=list)
    refused: List[dict] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {"dest": self.dest, "applied": self.applied, "retired": list(self.retired),
                "skipped": list(self.skipped), "refused": list(self.refused)}


def _loader_refusal(side: pathlib.Path) -> Optional[str]:
    """The loader's reason for refusing this sidecar, or None where it accepts it."""
    try:
        text = side.read_text(encoding="utf-8-sig")
    except OSError as exc:
        return f"unreadable: {exc}"
    try:
        pv.provenance_from_text(text, side)
    except pv.ProvenanceMalformed as exc:
        return str(exc)
    return None


class NotAProvenanceStore(sa.Refused):
    """A folder whose sidecars the provenance loader does not govern."""


def _require_store(cache: pathlib.Path) -> None:
    """REFUSE any folder but a series cache ROOT (`market_data.CACHE`, `data/cache`).

    Break test F353#1 (vary the world size) found it: the live cache's SUBFOLDER stores
    (`binance_ohlcv` companions, `splits`, `presample`, `fx_candles`, `minutes`) write their own
    sidecar schemas, which `provenance_from_text` never reads, so all 1,342 of their sidecars read
    "refused" and a census there would name a whole store as residue. The root is recognised by its
    own name, the one `market_data.CACHE` carries (`REPO / "data" / "cache"`); a folder of any other
    name is refused, so no subfolder store can be retired by this module."""
    if cache.name != "cache":
        raise NotAProvenanceStore(
            f"{cache} is not a series cache root (a folder named 'cache', as market_data.CACHE is): "
            "its sidecars are another store's schema, which the provenance loader does not govern")


def census(cache) -> List[LegacyPair]:
    """Every pair in the cache ROOT `cache` (not recursive) whose sidecar the loader refuses."""
    cache = pathlib.Path(cache)
    _require_store(cache)
    out: List[LegacyPair] = []
    for side in sorted(cache.glob("*" + SIDECAR)):
        if os.path.exists(pending_path(side)):
            continue                                   # a publish is curing it
        reason = _loader_refusal(side)
        if reason is None:
            continue
        stem = side.name[: -len(SIDECAR)]
        csv = cache / (stem + ".csv")
        out.append(LegacyPair(stem=stem, sidecar=side.name,
                              csv=csv.name if csv.exists() else None, reason=reason))
    return out


def _inside(child: pathlib.Path, parent: pathlib.Path) -> bool:
    try:
        child.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def retire(cache, dest, *, taken_on: str, apply: bool = False,
           pairs: Optional[List[LegacyPair]] = None) -> Retirement:
    """STEP 1 of 2: archive every legacy pair of `cache` into the NEW folder `dest` and prove it.

    Removes nothing: the archive is committed first (the CL-702 precedent, R-CL702-1 option (1),
    addendum 1539: a restore is proven from the committed bytes), and `remove_retired` reads it
    back. `taken_on` is the caller's date (S8). Without `apply` nothing is written and the result
    names what would be archived."""
    cache = pathlib.Path(cache)
    dest = pathlib.Path(dest)
    if _inside(dest, cache):
        raise sa.Refused(f"{dest} lies inside the cache {cache}: a cache glob would read the archive")
    pairs = census(cache) if pairs is None else list(pairs)
    if not apply or not pairs:
        return Retirement(dest=None, applied=False, retired=[p.stem for p in pairs])
    names = []
    for p in pairs:
        names.append(p.sidecar)
        if p.csv:
            names.append(p.csv)
    frames, manifest = sa.archive(
        str(cache), taken_on=taken_on, source_rel=str(cache), names=names,
        why=("F353 / CL-1477: cache pairs whose sidecar the provenance loader refuses "
             "(pre-schema), retired so the next reader refetches the whole schema; "
             "the disposable-cache ruling, addendum 132"))
    manifest["pairs"] = [{"stem": p.stem, "sidecar": p.sidecar, "csv": p.csv,
                          "reason": p.reason[:300]} for p in pairs]
    sa.publish(str(dest), frames, manifest)
    loaded_manifest, loaded_frames = sa.load(str(dest))
    bad = sa.verify(loaded_manifest, loaded_frames)
    if bad:
        raise sa.Refused("the published archive does not restore: " + "; ".join(bad))
    return Retirement(dest=str(dest), applied=True, retired=[p.stem for p in pairs])


def remove_retired(cache, dest) -> Retirement:
    """STEP 2 of 2: remove from `cache` each pair the archive at `dest` holds, proven first.

    Refuses the whole step when the archive does not restore. Per pair, under its own lock: a
    pair the loader now accepts (re-published since) is SKIPPED, a pair whose bytes differ from
    the archive is REFUSED and kept, and only a byte-identical pair is removed, the CSV first (a
    sidecar alone is a MISS for every reader)."""
    cache = pathlib.Path(cache)
    _require_store(cache)
    manifest, frames = sa.load(str(dest))
    bad = sa.verify(manifest, frames)
    result = Retirement(dest=str(dest), applied=True)
    if bad:
        result.refused.append({"stem": "*", "why": "archive does not restore: " + "; ".join(bad)})
        return result
    files = manifest["files"]
    for p in manifest.get("pairs", []):
        stem, side_name, csv_name = p["stem"], p["sidecar"], p.get("csv")
        side = cache / side_name
        csv = cache / csv_name if csv_name else None
        with pair_lock(cache / (stem + ".csv")):
            if not side.exists() and (csv is None or not csv.exists()):
                result.skipped.append({"stem": stem, "why": "already absent"})
                continue
            if os.path.exists(pending_path(side)) or (side.exists() and _loader_refusal(side) is None):
                result.skipped.append({"stem": stem, "why": "re-published since the census"})
                continue
            names = [side_name] + ([csv_name] if csv_name else [])
            moved = [n for n in names
                     if not (cache / n).exists() or _sha(cache / n) != files[n]["sha256_src"]]
            if moved:
                result.refused.append({"stem": stem, "why": f"bytes differ from the archive: {moved}"})
                continue
            if csv is not None:
                os.remove(csv)
            os.remove(side)
        result.retired.append(stem)
    return result


def _sha(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()

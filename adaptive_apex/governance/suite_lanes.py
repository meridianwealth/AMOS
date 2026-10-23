"""The suite's two LANES — hermetic and live-state — CL-378 (F106 `SEALED-SUITE`, 2026-10-23).

**THE GAP, NAMED BEFORE THE BUILD (R3).** Nothing in the estate said which
tests check CODE and which check the LIVE ESTATE. Measured 2026-10-22 on one
commit (`research/SPLIT-breaktest.md` §2): run on tracked fixtures only, 61
tests FAILED and 62 more SKIPPED that pass on a copy of live `data/`, and 3
passed only because the live content they assert on was absent. So a sealed
run read 123 live-state checks as code failures or hid them as skips, and the
only place they were run at all was the working tree, against whatever the
loops had just written. Gruber et al. (ICST 2021, A) name the shape: a
"brittle" test "needs s to set up a shared state ... When run in isolation, a
brittle fails" — here the state-setter is the live loops, not a test.

**WHAT THIS DOES.** A committed MANIFEST (`tests/live_state_tests.json`)
declares each live-state test with the store it reads and why. `lane_of`
assigns every collected test to exactly one lane; `partition` splits a
collection for a requested lane, so that:
  - `AMOS_SUITE_LANE` unset or `all`: every test runs, as before (no session's
    ordinary suite run changes);
  - `hermetic`: the declared live-state tests are DESELECTED BY NAME — never a
    silent skip — so a sealed run on tracked fixtures grades code only;
  - `live`: only the declared tests run, read-only (the store guard refuses
    their writes), against the live estate.
`census` refuses a manifest entry with no reason or no store, a duplicate,
and an entry naming no collected test (a renamed test leaves a stale entry,
which must fail rather than quietly stop applying).

**WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE.** It names the store each
live-state test reads, so the live lane is the estate's list of what live
content the suite depends on; it makes the two lanes a partition (each test
in one lane, the counts summing to the collection), checked; and it is the
monitoring lane the ML Test Score keeps separate from pre-release tests
(Breck et al., IEEE BigData 2017, A — "Monitor 2: Data invariants hold in
training and serving inputs"), which is the contrary source: checks on live
data are worth KEEPING, so they are moved to their own lane, never deleted
or rewritten onto fixtures.

**LIMITS, STATED.** The manifest is DECLARED: it is complete only as far as
the last two-root measurement (`scripts/mc_cl378_sealed_suite.py`) found it,
and a test that passes VACUOUSLY on both roots cannot be told apart by its
outcome. A wall-clock-dependent test can differ between two runs for a reason
that is not data; it is named, never declared live-state on that ground.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Dict, Iterable, List, Mapping, Sequence, Tuple

ENV_LANE = "AMOS_SUITE_LANE"
ALL, HERMETIC, LIVE = "all", "hermetic", "live"
LANES = (ALL, HERMETIC, LIVE)
MARKER = "live_state"
MANIFEST = Path("tests") / "live_state_tests.json"
#: Every entry's required keys: the store(s) read, and why it is live-state.
REQUIRED = ("reads", "reason")


class ManifestInvalid(ValueError):
    """The live-state manifest cannot be read as declared."""


def requested_lane(environ: Mapping[str, str] = None) -> str:
    v = (os.environ if environ is None else environ).get(ENV_LANE, "").strip().lower() or ALL
    if v not in LANES:
        raise ManifestInvalid(f"{ENV_LANE}={v!r} is not one of {LANES}")
    return v


def load(root) -> Dict[str, dict]:
    """{nodeid: entry} from the committed manifest under `root`; {} when absent.
    A file that is not a JSON object of objects RAISES: an unreadable manifest
    would silently move every live-state test into the hermetic lane."""
    p = Path(root) / MANIFEST
    if not p.is_file():
        return {}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ManifestInvalid(f"{p}: {e}") from e
    tests = data.get("tests") if isinstance(data, dict) else None
    if not isinstance(tests, dict) or not all(isinstance(v, dict) for v in tests.values()):
        raise ManifestInvalid(f"{p}: expected {{'tests': {{nodeid: {{reads, reason}}}}}}")
    return {k.replace("\\", "/"): v for k, v in tests.items()}


def _base(nodeid: str) -> str:
    """A parametrised id's function id: `f.py::t[x]` -> `f.py::t`. An entry may
    name the function, which then covers every parameter."""
    return nodeid.split("[", 1)[0]


def lane_of(nodeid: str, manifest: Mapping[str, dict]) -> str:
    n = nodeid.replace("\\", "/")
    return LIVE if (n in manifest or _base(n) in manifest) else HERMETIC


def partition(nodeids: Sequence[str], manifest: Mapping[str, dict], lane: str
              ) -> Tuple[List[str], List[str]]:
    """(kept, deselected) for `lane`, in collection order."""
    if lane == ALL:
        return list(nodeids), []
    keep, drop = [], []
    for n in nodeids:
        (keep if lane_of(n, manifest) == lane else drop).append(n)
    return keep, drop


def census(manifest: Mapping[str, dict], collected: Iterable[str]) -> List[str]:
    """Every reason the manifest is not sound against this collection; [] when it is."""
    coll = [c.replace("\\", "/") for c in collected]
    have = set(coll) | {_base(c) for c in coll}
    out = []
    for k, v in sorted(manifest.items()):
        for f in REQUIRED:
            val = v.get(f)
            if not (isinstance(val, str) and val.strip()) and not (
                    isinstance(val, list) and val and all(isinstance(x, str) and x.strip() for x in val)):
                out.append(f"{k}: no {f}")
        if k not in have:
            out.append(f"{k}: names no collected test (renamed or deleted? remove or re-point the entry)")
    lower = [k.lower() for k in manifest]
    dups = sorted({k for k in manifest if lower.count(k.lower()) > 1})
    out += [f"{k}: duplicate entry" for k in dups]
    return out


def summary(kept: Sequence[str], deselected: Sequence[str], lane: str) -> Dict[str, object]:
    return {"lane": lane, "kept": len(kept), "deselected": len(deselected),
            "deselected_names": list(deselected)}


def write_report(path, payload: dict) -> None:
    """The lane report a sealed run reads back (`sealed_suite.run`): written only
    where `AMOS_SUITE_LANE_REPORT` names a file, which the runner points into its
    own work folder. An ordinary run never calls this."""
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh)

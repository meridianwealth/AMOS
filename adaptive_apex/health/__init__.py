"""The health checker — AMOS Health Checker v9 (amos_health_checker_v9.yaml;
v8 superseded 2026-09-09, this docstring updated with the v9 build; v7
superseded 2026-09-08).

Eight independent checkers over the estate's loops, one append-only harness
ledger (ATTESTED), findings that are work orders. DIAGNOSE AND REPORT only:
nothing in this package edits a loop; the one thing it writes is its own
ledger and boards under ``data/health/``.

Built 2026-09-04 to build order rev 3 (dependency-derived). The spec is the
governing document; where this package and the spec disagree, the package
changes.

THE GAP, NAMED BEFORE THE BUILD (R3): before this package, nothing
systematically watched whether the three standing loops were alive, correct,
grounded in their own records, productive, in sync with their spec, or still
pointed at the goal. Failures were found by sessions reading ledgers by hand
— the 2026-09-01..03 session's two false absence claims (ledger addenda 184,
190) are what that looks like.

Zero-KC4: everything here runs on synthetic series, planted worlds, or
already-written records. No harness run consumes a trial or touches the
held-out.
"""

from __future__ import annotations

#: Data root for everything the harness writes. The ONLY place this package
#: writes, per the spec's posture line.
HEALTH_DATA_DIR = "data/health"

#: The eight checkers, canonical order and spelling (spec meta.checkers;
#: CAPABILITY added 2026-09-09 under H34, the v8 build's step 15).
#: ATTESTED is deliberately absent: it is the ledger, not a checker.
CHECKERS = (
    "CORRECT",
    "ALIVE",
    "GROUNDED",
    "PRODUCTIVE",
    "ARCHITECTURE",
    "DOUBLE_LOOP",
    "HARMONY",
    "CAPABILITY",
)

#: Score bands (ML Test Score rule: per component = MINIMUM across checkers).
#: Breck et al. 2017 ("The ML Test Score", IEEE Big Data — peer-reviewed,
#: practitioner-measured at Google: grade A/B). The words are what the Crew
#: page shows; nobody reads the number.
BAND_WORDS = {0: "not graded", 1: "watch", 2: "watch", 3: "fine", 4: "fine"}

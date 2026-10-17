"""F05 SPAWN-ROUTE-AND-EDGE-MAP: register row L71 and the six fault rows' cells.
Session prod-2f, 2026-10-17. Row-by-row and REFUSING: every line this script
does not own must be byte-identical before and after, and each target must be
found exactly once in its expected shape, or nothing is written.

    py -3.14 tools/fold_pending/F05_apply_fold.py [--target PATH] [--addendum N]

`--target` applies to a copy (the HEAD-plus-mine blob built from `git show`)
instead of the live register; the live register is the default.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

VAULT = Path(os.environ.get("AMOS_VAULT") or os.path.expanduser("~/Documents/AMOS-vault"))
REG = VAULT / "05-build" / "open-items.md"
ROW = "CR-SPAWN-ROUTE-AND-EDGE-MAP"


def l71(n: str) -> str:
    return (
        f"| L71 | DONE | {ROW} | Nine of ten designed creation routes could not reach `spawn()`, a strategy carried "
        "no route id, `edge_map` reached spawn as the constant flat, two spawned families had no ruled mechanism and "
        "the permission raised on them, and \"mechanism\" meant three things with the glossary defining none "
        f"(CL-42, CL-43, CL-47, CL-56, CL-143; CL-310 logged and ruled the same day) | engineering | BUILT 2026-10-17 (addendum {n}). "
        "`adaptive_apex/research/creation_route.py`: `route-v1`, a closed, versioned vocabulary where every route is "
        "OPEN, SHUT or UNRULED with the ruling that says so (addendum 533 R4 verbatim: sweep, uu-lead, hold-premium, "
        "bucket-verdict open; regime-conditioned and re-entry shut; pooled-fit, ensemble and risk-reward-variant "
        "unruled; cross-sectional open on R-CL-27's first condition read from the ruled table; harness for gates and "
        "plants), `admit` refusing SHUT, UNRULED, unlisted and blank BY NAME, `fold_pool` / `fold_judged` counting by key "
        "with a pre-version row UNRECORDED. `spawn.py`: `route` a REQUIRED keyword with no default (L07's lesson), frozen "
        "on the record, a FIELD of the KC4 row (`trial_registry.RECORD_FIELDS_V2`) and of the judged row; a respawn "
        "carries it and refuses to change it; `regime_weight_values` (F20) frozen as fitted in sample BEFORE the spawn "
        "and acted on by nothing; `ORIGINS` states the three senses of mechanism on the spec's two literals. "
        "`family_mechanism.py`: mech-v3 (addendum 759) and mech-v4 (addendum 779) — 22 of 22 spawned families resolve "
        "under the judge's key; `multi_spawn_permitted` REFUSES an unlisted family instead of raising (check repair, its "
        "own act d032adc). `scripts/loop_background.py` passes the route and the F20 values and writes `route` and the "
        "judge's `mechanism` reading on every judged row (0 of 5,486 carried either before). Thirteen scripts and one "
        "health plant name their route; vault glossary §21 carries the creation terms with their owners. Gate GREEN on "
        "3 seeds x 200 worlds (17,607 spawns, 3,896 refused attempts, 3,614 planted version-1 rows all UNRECORDED), "
        "5 of 5 plants RED each on its own invariant. Real leg: the 19,922 live spawn registrations read UNRECORDED; "
        "the first run's I6 found nine families unresolved under the judge's key, logged as CL-310 and ruled within "
        "the day. **LEFTOVERS:** hold-premium and bucket-verdict are OPEN at the door and no nominator walks through "
        "them - `LIMIT - by design: F15's rows CL-74 / CL-75 build the nominators; the fold reads 0 by those routes "
        "until then`; the tester's registry and F25 carry no route - `LIMIT - the pass row carries it; the intake is "
        "loop_tester's file`; the 19,922 live spawn registrations read UNRECORDED for ever - `LIMIT - the registry's "
        "own principle`; the route fold and the judged rows' mechanism are empty until the deploy gate restarts the "
        "loop onto committed code - `LIMIT - by design (F22)`; F17's literal keeps the spec's word for a citation - "
        "`LIMIT - a §51 act; documented in ORIGINS and the glossary`; a budget by route is not built - `LIMIT - CL-43's "
        "conditional ruling, owed only if budget is allocated by route` | nothing blocks it | 2 | creation | M14 | "
        "`tests/test_f05_spawn_route.py` (30) | `scripts/mc_f05_spawn_route.py` GREEN (seeds 5, 143, fresh 20261017; "
        f"5 of 5 plants RED; record under the gate's dated F05 folder) | addendum {n} |"
    )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", default=str(REG))
    ap.add_argument("--addendum", default="780")
    a = ap.parse_args()
    target = Path(a.target)
    n = a.addendum
    raw = target.read_bytes()
    nl = "\r\n" if b"\r\n" in raw else "\n"
    lines = raw.decode("utf-8").split(nl)
    before = list(lines)
    touched = set()
    fold = (f"~~OPEN~~ FOLDED 2026-10-17 as `{ROW}` (row L71, addendum {n})")

    def one(prefix: str) -> int:
        hits = [i for i, l in enumerate(lines) if l.startswith(prefix)]
        if len(hits) != 1:
            raise SystemExit(f"REFUSED: {prefix!r} found {len(hits)} times")
        return hits[0]

    # the six fault rows: Status cell OPEN -> FOLDED; the ruling cell's dated note
    notes = {
        "42": f"*Dated note 2026-10-17 (prod-2f):* FOLDED — the spawn door now READS this ruling (`creation_route.ROUTES`, route-v1): the three open routes are admitted, the two shut refused by name; row L71, addendum {n}.",
        "43": f"*Dated note 2026-10-17 (prod-2f):* the RECORD half is BUILT (route a field of the frozen record, the KC4 row and the judged row; folds by route read a key); the conditional \"YES later\" stays WATCHED — no budget by route exists; row L71, addendum {n}.",
        "47": f"*Dated note 2026-10-17 (prod-2f):* FOLDED — the three senses stated once in `spawn.ORIGINS`; glossary §21 carries effect, mechanism (causal), mechanism (structural), shape, family, convention, strategy, origin, route; the F17 literal is documented, not renamed (the spec's word); row L71, addendum {n}.",
        "56": f"*Dated note 2026-10-17 (prod-2f):* FOLDED — F20's VALUES are frozen on the birth record (`regime_weight_values`), fitted in sample before the spawn; the form stays flat and nothing acts on them; row L71, addendum {n}.",
        "143": f"*Dated note 2026-10-17 (prod-2f):* FOLDED — mech-v3 built as ruled (commit e23404c); the refuse-not-raise half built as its own act (d032adc); row L71, addendum {n}.",
        "310": f"*Dated note 2026-10-17 (prod-2f):* RULED (Hussain \"accepted\", addendum 779) and FOLDED — mech-v4 built the same day: 22 of 22 spawned families resolve under the judge's key; row L71, addendum {n}.",
    }
    for cid, note in notes.items():
        i = one(f"| **CL-{cid}** |")
        row = lines[i].rstrip()
        # ... | <ruling cell> | <disposition cell> | OPEN |
        parts = row.rsplit("|", 3)
        if len(parts) != 4 or parts[3] != "" or parts[2].strip() != "OPEN":
            raise SystemExit(f"REFUSED: CL-{cid} does not end with an OPEN status cell: {row[-60:]!r}")
        prefix, disp = parts[0], parts[1].strip()
        pre, ruling = prefix.rsplit("|", 1)
        # the disposition cell: a bare dash becomes the row; a cross-reference keeps its text after the row
        disp_new = "L71" if disp == "—" else f"L71 {disp}"
        lines[i] = f"{pre}|{ruling.rstrip()} {note} | {disp_new} | {fold} |"
        touched.add(i)

    # the new L row after the newest L row
    if any(l.startswith("| L71 |") for l in lines):
        raise SystemExit("REFUSED: L71 already exists")
    last = max(i for i, l in enumerate(lines) if l.startswith("| L70 |"))
    lines.insert(last + 1, l71(n))

    # proof: every untouched line byte-identical (the inserted row removed
    # first, so the indices line up with `before`)
    without_l71 = [l for l in lines if not l.startswith("| L71 |")]
    assert len(without_l71) == len(before)
    after_wo = [l for k, l in enumerate(without_l71) if k not in touched]
    before_wo = [l for k, l in enumerate(before) if k not in touched]
    if after_wo != before_wo:
        raise SystemExit("REFUSED: a line this script does not own would change")
    out = nl.join(lines).encode("utf-8")
    tmp = target.with_suffix(target.suffix + ".f05tmp")
    tmp.write_bytes(out)
    os.replace(tmp, target)
    print(f"applied: 6 fault rows' cells, L71 inserted after L70 at line {last + 2}; {len(before)} -> {len(lines)} lines; target {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

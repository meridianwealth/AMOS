r"""F07 fold (2026-11-02, session adaptive-apex-oneclick-prod-2f): mark CL-82 and CL-53 FIXED and CL-48 and CL-24
FOLDED on the vault fault log, and open register row L95 `CR-HUNT-ALLOCATOR-LEARNER` directly after L94.
CL-475 and CL-488 stay OPEN (one ruling, presented).

    py -3.14 tools/fold_pending/F07_apply_fold.py <addendum N> [--in FILE] [--stdout] [--write]

`--in` reads another version of the register (the vault HEAD's, for a HEAD-plus-mine blob); `--stdout` prints the
built text instead of writing the vault. Proves every other line byte-identical and refuses on any mismatch (the
L09 rule); builds the whole text before the open and replaces durably (F52).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import register_shape as RS            # noqa: E402
from adaptive_apex.governance import ruling_record as RR             # noqa: E402
from adaptive_apex.governance.vault_path import vault_root           # noqa: E402

STATUS_COL = 9
NEW_ID = "L95"
AFTER = "L94"
ITEM = ("The hunt allocator funded phantom arms, counted refusals as tries, never spent the tier split; "
        "family link inert")


def statuses(n: int) -> dict:
    return {
        "CL-82": (f"~~OPEN~~ FIXED 2026-11-02 (addendum {n}), folded onto {NEW_ID} `CR-HUNT-ALLOCATOR-LEARNER`: "
                  "the arm key is the token after the symbol, a vendor suffix ignored; a data refusal is the arm's "
                  "availability, never a look (15 phantom arms, 292,630 rows, measured) |"),
        "CL-53": (f"~~OPEN~~ FIXED 2026-11-02 (addendum {n}), folded onto {NEW_ID} `CR-HUNT-ALLOCATOR-LEARNER`: "
                  "R-CL-14's split is spent as per-arm tier caps through `hunt_allocation.tier_admit`; the UU "
                  "share is released while no UU lane runs (R-F07-1, provisional) |"),
        "CL-48": (f"~~OPEN~~ FOLDED 2026-11-02 (addendum {n}) onto {NEW_ID} `CR-HUNT-ALLOCATOR-LEARNER`: link 1 "
                  "BUILT as R-CL48-1 was ruled (764) in `tier_budget.decide` / `phase_plan`, reading REFUSED at the "
                  "UU floor until register row L22(b)'s lane runs; links 2 and 4 CONFIRMED (780); link 3's "
                  "universe class is F87's build (796) |"),
        "CL-24": (f"~~OPEN~~ FOLDED 2026-11-02 (addendum {n}) onto {NEW_ID} `CR-HUNT-ALLOCATOR-LEARNER`: the link "
                  "measured inert (79 rows, 76 UNMEASURED, 1d only); its family form runs in shadow behind a "
                  "registered prequential criterion (`spawn_priors.family_prior_reading`); the label's coverage is "
                  "not widened, unvalidated |"),
    }


def new_row(n: int) -> str:
    return (
        f"| {NEW_ID} | DONE | CR-HUNT-ALLOCATOR-LEARNER | " + ITEM + " | engineering | "
        f"BUILT 2026-11-02 (addendum {n}). CL-82, CL-53, CL-48 link 1, CL-24. "
        "`adaptive_apex/research/hunt_allocation.py`: the arm key's interval is the token after the symbol (a "
        "vendor suffix ignored, an unknown interval None and counted); a look is a budget-charged family cell and "
        "a refusal is availability (R-A, 'cost is cells scored'); `tier_caps` and `tier_admit` spend R-CL-14's "
        "split per arm, asked by `scripts/loop_background.py` `run_cell_pipeline`. "
        "`adaptive_apex/research/tier_budget.py`: R-CL48-1 as ruled in 764 (the gate's exact test and materiality "
        "ported and pinned equal, `decide`, `phase_plan`, the seeded switchback and its reading), recorded in "
        "`bg_tier_rerule.json`. `adaptive_apex/research/spawn_priors.py`: the pooled family prior and its "
        "prequential reading, in shadow until ADOPTED. Research `research/R-F07-hunt-allocator-learner.md`. "
        "LEFTOVERS: - CL-475 and CL-488 — `RULING CL-475` — the daily trial budget, one question "
        "- the UU lane — `ROW L22` — open item (b) "
        "- R-F07-1, R-F07-2, R-F07-3 — `LIMIT — provisional, sent to amos-assistant` "
        "| nothing blocks it | 2 | creation-loop | M14 | `tests/test_f07_hunt_allocator.py` (21) | "
        "`scripts/mc_f07_hunt_allocator.py` GREEN on seeds 20261016, 7 and 20261102, six plants each RED on its "
        "target (phantom arms 30; a refused arm leaves focus 98%; a held UU share collapses the budget 200 to 45; "
        "the exact test removed disagrees 5 times; a point-estimate switchback reads WORKS 33%; a hindsight prior "
        f"adopts 42.5% of null worlds) | addendum {n} |")


def apply(text: str, n: int) -> str:
    if len(ITEM) > 120:
        raise SystemExit(f"Item is {len(ITEM)} chars, over ITEM_MAX_CHARS")
    lines = text.split("\n")
    out = list(lines)
    if any(l.startswith(f"| {NEW_ID} ") for l in lines):
        raise SystemExit(f"an {NEW_ID} row exists already — refusing")
    changed = {}
    for row_id, cell in statuses(n).items():
        i, line = RR.find_row(text, row_id)
        c = RR.row_cells(line)
        if len(c) != 10:
            raise SystemExit(f"{row_id}: {len(c)} cells")
        if c[STATUS_COL].strip() != "OPEN |":
            raise SystemExit(f"{row_id}: Status cell is {c[STATUS_COL].strip()!r}, not 'OPEN |' — refusing")
        c[STATUS_COL] = cell
        out[i] = " | ".join(c)
        changed[i] = (row_id, line, out[i])
    j = [k for k, l in enumerate(out) if l.startswith(f"| {AFTER} ")]
    if len(j) != 1:
        raise SystemExit(f"{AFTER} found {len(j)} times — refusing")
    out.insert(j[0] + 1, new_row(n))
    built = "\n".join(out)
    # proof: every pre-existing line but the four Status cells is byte-identical, in order
    ins = j[0] + 1
    new_without = out[:ins] + out[ins + 1:]
    assert len(new_without) == len(lines)
    for k, (a, b) in enumerate(zip(lines, new_without)):
        if k in changed:
            ca, cb = RR.row_cells(a), RR.row_cells(b)
            assert ca[:STATUS_COL] == cb[:STATUS_COL], f"{changed[k][0]}: a cell other than Status changed"
        else:
            assert a == b, f"line {k + 1} changed"
    rep = RS.diagnose(built)
    if rep.verdict != RS.SOUND:
        raise SystemExit(f"after the edit the register would be {rep.verdict}: {rep.cause}")
    return built


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("addendum", type=int)
    ap.add_argument("--in", dest="src")
    ap.add_argument("--stdout", action="store_true")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    path = vault_root() / RR.OPEN_ITEMS_REL
    text = Path(a.src or path).read_bytes().decode("utf-8")
    built = apply(text, a.addendum)
    if a.stdout:
        sys.stdout.buffer.write(built.encode("utf-8"))
        return 0
    for row_id in statuses(a.addendum):
        print(row_id, "->", RR.row_cells(RR.find_row(built, row_id)[1])[STATUS_COL][:110])
    if not a.write:
        print("DRY RUN: nothing written")
        return 0
    from adaptive_apex.runtime import durable_replace as DR
    DR.write_bytes(str(path), built.encode("utf-8"))          # temp, flush, replace (F52)
    print("WRITTEN")
    return 0


if __name__ == "__main__":
    sys.exit(main())

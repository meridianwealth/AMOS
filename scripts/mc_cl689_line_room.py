r"""F140 / CL-689 gate: does the close queue's record keep the gates that BLOCKED a close?

Each world is one check-G line written by the REAL `handoff_check.read_fold_gates`: N gates RED at
base and head (named, not blocking), K gates the fold turned RED (blocking, attributed FOLD), and a
few green ones, every failing gate carrying its run note. The TRUTH is known from construction:

    kept  <=>  every one of the K blocking gates is named in the line the record stores

Three rules read the IDENTICAL line:

    built            `close_queue.fit_line`: whole up to LINE_ROOM, else head + marker + LINE_TAIL  -> GREEN
    --plant-900      the record before CL-689: `line[:900]` (F142-...-73, F160-...-85 lost this way) -> RED
    --plant-no-tail  the room raised and nothing else: `line[:LINE_ROOM]`; G writes blocks last       -> RED

The worlds reach past the longest line the live record measured (3,762 characters), up to 160 named
reds, so the no-tail plant has worlds to fail on. The built rule's limit is stated, not hidden: a
blocking clause longer than LINE_TAIL is cut in its middle; the record reports the most blocks the
tail held in every world.

Run twice and diff: the record carries no path, pid or clock.

*(Dated note, 2026-11-16, CL-689 part 2, session A9: G now writes its blocking clause FIRST. The
--plant-no-tail line above ("G writes blocks last -> RED") described G before that change; on G
lines the no-tail rule now keeps the blocks too, so that plant is expected to go GREEN for G. That
is the reorder's own evidence, not a change to this gate: the criterion (built, 0 errors) is
untouched, and `clause_len` is now read from G's detail so the reported limit does not depend on
the clause's position. The tail is still what keeps a cut T or other check's last words.)*

    py -3.14 scripts/mc_cl689_line_room.py [--seed N] [--worlds N] [--plant-900 | --plant-no-tail]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import random
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import close_queue as CQ          # noqa: E402
from adaptive_apex.governance import gate_report                # noqa: E402
from adaptive_apex.governance import handoff_check as HC        # noqa: E402
from adaptive_apex.governance import release_gates as RG        # noqa: E402

R24 = {
    "red": ["--plant-900: the record before CL-689 cuts at 900 -> RED (blocking gates lost on long G lines)",
            "--plant-no-tail: the room raised, the tail not kept -> RED (worlds past LINE_ROOM lose the blocks)"],
    "green": ["built: fit_line keeps every blocking gate name in every world whose blocking clause fits LINE_TAIL; exit 0"],
    "same_path": "every rule reads the identical line from the real read_fold_gates",
    "seeds": {"fixed": [7, 11], "fresh": "the run day's ordinal (2026-11-13 -> 739933)"},
}
#: chosen a priori: past the measured longest line (3,762) by a wide margin, so a cut is exercised
MAX_NAMED = 160
MAX_BLOCKS = 12

RULES = {
    "built": lambda ln: CQ.fit_line(ln),
    "900": lambda ln: ln[:900],
    "no-tail": lambda ln: ln[:CQ.LINE_ROOM],
}


def world(rng: random.Random, i: int) -> dict:
    n_named, n_blocks = rng.randint(0, MAX_NAMED), rng.randint(1, MAX_BLOCKS)
    named = [f"scripts/mc_w{i}_named_{j}_{'x' * rng.randint(4, 30)}.py" for j in range(n_named)]
    blocks = [f"scripts/mc_w{i}_block_{j}_{'y' * rng.randint(4, 30)}.py" for j in range(n_blocks)]
    green = [f"scripts/mc_w{i}_green_{j}.py" for j in range(rng.randint(5, 60))]

    def red():
        return {"verdict": rng.choice([RG.RED, RG.TIMEOUT]), "budget_s": rng.randint(60, 9000),
                "seconds": round(rng.uniform(1, 9000), 1), "rc": rng.choice([1, None])}
    head = {g: red() for g in named + blocks}
    head.update({g: {"verdict": RG.GREEN} for g in green})
    base = {g: red() for g in named}
    base.update({g: {"verdict": RG.GREEN} for g in green + blocks})
    att = {g: {"verdict": HC.FOLD, "pairs": [{"commit": f"{rng.getrandbits(160):040x}", "at_parent": RG.GREEN,
                                                 "at_commit": RG.RED}]} for g in blocks}
    ok, why, d = HC.read_fold_gates(named + blocks + green, head, base, {}, attribution=att)
    assert not ok
    line = "BAD G  " + why
    # read from G's own detail, not from where the clause sits (CL-689 part 2 moved it first)
    clause = "; the FOLD'S OWN regression: " + "; ".join(d["blocks"])
    return {"line": line, "blocks": blocks, "clause_len": len(clause)}


def run(seed: int, worlds: int) -> dict:
    rng = random.Random(seed)
    errs = {r: 0 for r in RULES}
    longest, cut, tail_held = 0, 0, 0
    for i in range(worlds):
        w = world(rng, i)
        longest = max(longest, len(w["line"]))
        cut += len(w["line"]) > CQ.LINE_ROOM
        for r, f in RULES.items():
            kept = f(w["line"])
            if not all(b in kept for b in w["blocks"]):
                errs[r] += 1
        if w["clause_len"] <= CQ.LINE_TAIL:
            tail_held = max(tail_held, len(w["blocks"]))
    return {"errors": errs, "longest_line": longest, "worlds_past_room": cut,
            "most_blocks_in_a_kept_tail": tail_held}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seed", type=int, default=R24["seeds"]["fixed"][0])
    ap.add_argument("--worlds", type=int, default=400)
    ap.add_argument("--out", default=str(REPO / "artifacts" / "mc_cl689_line_room.json"))
    ap.add_argument("--plant-900", action="store_true")
    ap.add_argument("--plant-no-tail", action="store_true")
    args = ap.parse_args(argv)
    res = run(args.seed, args.worlds)
    rec = {"R24": R24, "seed": args.seed, "worlds": args.worlds,
           "constants": {"LINE_ROOM": CQ.LINE_ROOM, "LINE_TAIL": CQ.LINE_TAIL,
                         "MAX_NAMED": MAX_NAMED, "MAX_BLOCKS": MAX_BLOCKS}, **res}
    body = json.dumps(rec, indent=1, sort_keys=True) + "\n"
    planted = [p for p in ("900", "no-tail") if getattr(args, "plant_" + p.replace("-", "_"))]
    if not planted:
        print("record", gate_report.write_record(body, args.out))
    print("sha1", hashlib.sha1(body.encode()).hexdigest()[:12])
    print(json.dumps(res, indent=1, sort_keys=True))
    if planted:
        # a plant asked for by name: the planted rule IS the rule; RED is a nonzero exit
        return 1 if any(res["errors"][p] for p in planted) else 0
    return 1 if res["errors"]["built"] else 0


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())

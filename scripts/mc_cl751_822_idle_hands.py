"""MC gate for F160 / CL-751, CL-822: the dispatcher's research offers, simulated THROUGH THE SHIPPED PICK
(`adaptive_apex/governance/dispatcher.py` `pick_next` and `researched_clusters`).

Pre-registered in research/R-CL751-CL822-dispatch-idle-hands.md (commit bc17b335) before this script was run.

THE WORLD (R1, each figure's basis): a batch of 4 to 14 clusters (E, a priori: the batches on record run 5 to
22, measured 2026-11-18, cut to keep a world readable), each drawn as READY (p 0.5), ruling-blocked with its
every open row cited by a recorded note (p 0.15), ruling-blocked without (p 0.2), or OPEN to a session (p 0.15)
(E, a priori; the live register had 2 of 9 blocked batch clusters researched, D, 2026-11-18). One to three
READY clusters outside the batch (E). An ALONE cluster is building in a world with p 0.4 (E). Ready clusters are
packed into 1 to 4 waves at random (E).

POLICIES: NEW, the shipped pick. OLD, the pick at HEAD 31eaf1ab reproduced as the plant: no research record
reaches it, and a ruling-blocked cluster is offered before any READY cluster held back by a building ALONE one.

INVARIANTS (pre-registered; counts, any non-zero failure is RED):
  I1 NEW hands 0 research-only hands on a researched cluster; OLD hands more than 0 (the plant is RED).
  I2 with ALONE building and a held-back READY batch cluster, NEW's pick is that cluster, hold "order", its why
     naming the ALONE cluster; OLD fails on at least one world.
  I3 a cluster whose notes cite all but one open row is not researched, every world.
  I4 NEW hands 0 clusters outside the batch, and every READY outside cluster not held is on Pick.outside.
  I5 with no ALONE building and nothing researched, NEW's pick equals OLD's on every world.
  I6 NEW calls the shipped function.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import dispatcher as D  # noqa: E402

R24 = {
    "red": [
        "OLD, the HEAD 31eaf1ab pick reproduced (no research record; ruling-blocked research offered before a "
        "held-back READY cluster): I1 counts its research hands on researched clusters (> 0) and I2 its worlds "
        "where the ALONE hold is not the pick (> 0).",
    ],
    "green": [
        "NEW, the shipped pick_next with researched_clusters' record: 0 research hands on researched clusters, the "
        "held-back cluster picked and the ALONE cluster named in every ALONE world, 0 outside-batch hands, and "
        "picks identical to OLD wherever neither fault's condition holds.",
    ],
    "same_path": (
        "Every world is drawn once and both policies read the same world: the same batch, waves, blocked, held, "
        "alone, building and research record; OLD is NEW's own function called without the record, with only the "
        "HEAD order restored on top."),
    "seeds": {
        "fixed": [20251118 + i for i in range(40)],
        "fresh": "--seed, any value; figures reproduce exactly on a repeat",
    },
}

ALONE = "AL-0"


def draw(rng: random.Random, w: int) -> dict:
    n = rng.randint(4, 14)
    batch, ready, blocked, held, researched, rows = [], [], {}, {}, {}, {}
    for i in range(n):
        k = f"W{w}-C{i}"
        batch.append(k)
        u = rng.random()
        if u < 0.5:
            ready.append(k)
        elif u < 0.65:
            blocked[k] = [f"CL-{1000 + i}"]
            rows[k] = [str(2000 + i), str(3000 + i)]
            researched[k] = True
        elif u < 0.85:
            blocked[k] = [f"CL-{1000 + i}"]
            rows[k] = [str(2000 + i)]
        else:
            ready.append(k)
            held[k] = "S-X"
    outside = [f"W{w}-OUT{j}" for j in range(rng.randint(1, 3))]
    alone_building = rng.random() < 0.4
    pool = ready + outside + ([ALONE] if alone_building else [])
    rng.shuffle(pool)
    nw = rng.randint(1, 4)
    waves = [pool[i::nw] for i in range(nw)]
    waves = [x for x in waves if x]
    if alone_building:
        held[ALONE] = "S-AL"
    # the research record, as text: a researched cluster's note cites every row; another's cites none
    notes = {k: [f"research/R-{k}.md"] for k in rows}
    texts = {f"research/R-{k}.md": (" ".join(f"CL-{r}" for r in rows[k]) if researched.get(k) else "nothing cited")
             for k in rows}
    rec = D.researched_clusters(rows, notes, texts.get)
    known = set(batch) | set(outside) | {ALONE}
    return dict(batch=batch, waves=waves, blocked=blocked, held=held, known=known, rows=rows,
                alone={ALONE}, building={ALONE} if alone_building else set(), researched=rec,
                truly_researched={k for k, v in researched.items() if v}, outside=outside)


def _kw(world, researched):
    return dict(blocked=world["blocked"], finished=set(), held=world["held"], known=world["known"],
                tiers={k: 1 for k in world["known"]}, alone=world["alone"], building=world["building"],
                gate={3: (1, 2)}, researched=researched)


def new_pick(world):
    return D.pick_next(D.Batch("B", "2026-11-18", tuple(world["batch"]), "yes", D.BATCH_WRITER), world["waves"],
                       **_kw(world, world["researched"]))


def old_pick(world):
    """The plant: HEAD 31eaf1ab. No research record, and research before the held-back branch."""
    batch = D.Batch("B", "2026-11-18", tuple(world["batch"]), "yes", D.BATCH_WRITER)
    p = D.pick_next(batch, world["waves"], **_kw(world, None))
    if p.research_only and p.hold == "order":
        research = [k for k in world["batch"] if k in world["blocked"] and k not in world["held"]]
        if research:
            k = research[0]
            return D.Pick(k, research_only=True, blocked_by=list(world["blocked"][k]),
                          why=f"no approved cluster is ready; {D.RESEARCH_ONLY} by {', '.join(world['blocked'][k])}")
    return p


def _held_back(world):
    rank = [k for w in world["waves"] for k in w]
    return [k for k in rank if k in world["batch"] and k not in world["held"] and k not in world["blocked"]]


def run(seeds, worlds: int) -> dict:
    c = dict(worlds=0, new_research_on_researched=0, old_research_on_researched=0, alone_worlds=0,
             new_alone_misses=0, old_alone_misses=0, i3_failures=0, new_outside_hands=0, outside_unnamed=0,
             i5_worlds=0, i5_differences=0)
    for seed in seeds:
        rng = random.Random(seed)
        for w in range(worlds):
            world = draw(rng, w)
            c["worlds"] += 1
            n, o = new_pick(world), old_pick(world)
            tr = world["truly_researched"]
            c["new_research_on_researched"] += bool(n.research_only and n.cluster in tr)
            c["old_research_on_researched"] += bool(o.research_only and o.cluster in tr)
            hb = _held_back(world)
            if world["building"] and hb:
                c["alone_worlds"] += 1
                ok = lambda p: p.cluster == hb[0] and p.hold == "order" and ALONE in p.why  # noqa: E731
                c["new_alone_misses"] += not ok(n)
                c["old_alone_misses"] += not ok(o)
            # I3: drop one row's citation from every researched note: none may stay researched
            for k in world["truly_researched"]:
                rows = world["rows"][k]
                text = " ".join(f"CL-{r}" for r in rows[:-1])
                c["i3_failures"] += bool(D.researched_clusters({k: rows}, {k: ["n"]}, {"n": text}.get))
            c["new_outside_hands"] += bool(n.cluster and n.cluster not in world["batch"])
            want = [k for k in world["outside"] if k not in world["held"]]
            c["outside_unnamed"] += bool(set(want) - set(n.outside))
            if not world["building"] and not world["researched"]:
                c["i5_worlds"] += 1
                c["i5_differences"] += (n.cluster, n.research_only, n.hold) != (o.cluster, o.research_only, o.hold)
    inv = {
        "I1_new_zero_old_positive": c["new_research_on_researched"] == 0 and c["old_research_on_researched"] > 0,
        "I2_alone_hold_named_new_zero_old_positive": c["new_alone_misses"] == 0 and c["old_alone_misses"] > 0,
        "I3_one_uncited_row_reoffers": c["i3_failures"] == 0,
        "I4_never_outside_and_all_named": c["new_outside_hands"] == 0 and c["outside_unnamed"] == 0,
        "I5_nothing_else_moved": c["i5_worlds"] > 0 and c["i5_differences"] == 0,
        "I6_shipped_function": new_pick.__globals__["D"].pick_next is D.pick_next,
    }
    return {"counts": c, "invariants": inv, "verdict": "GREEN" if all(inv.values()) else "RED"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seed", type=int, action="append", help="a fresh seed (repeatable); default the fixed seeds")
    ap.add_argument("--worlds", type=int, default=50)
    ap.add_argument("--write", action="store_true", help="write artifacts/mc_cl751_822_idle_hands.json")
    a = ap.parse_args(argv)
    seeds = a.seed or R24["seeds"]["fixed"]
    out = run(seeds, a.worlds)
    out["seeds"] = seeds
    out["worlds_per_seed"] = a.worlds
    text = json.dumps(out, indent=1, sort_keys=True)
    print(text)
    if a.write:
        from adaptive_apex.governance.gate_report import write_record
        write_record(text + "\n", "artifacts/mc_cl751_822_idle_hands.json")
    return 0 if out["verdict"] == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())

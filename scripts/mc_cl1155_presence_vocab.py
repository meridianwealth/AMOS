"""R-CL1155-1 step 4 gate: how the presence recut should count outcome kinds
the pre-registration does not name. A planted world with a KNOWN truth,
every option through the same recut.

    py -3.14 scripts/mc_cl1155_presence_vocab.py                # fixed seeds
    py -3.14 scripts/mc_cl1155_presence_vocab.py --seed 12345   # a fresh seed
    py -3.14 scripts/mc_cl1155_presence_vocab.py --plant-exante-as-hit
    py -3.14 scripts/mc_cl1155_presence_vocab.py --plant-no-exante
    py -3.14 scripts/mc_cl1155_presence_vocab.py --plant-frozen-heavy

THE WORLD. R records (family, instrument), a share of them truly present.
Each record gets L rows. A row is, in order of the creation loop's own
stations (`scripts/loop_background.py`): an EX-ANTE refusal no section names
(F198's no-round-trip, screen-refused-before-the-look: the screen never
looks) with probability q_ex; otherwise the screen LOOKS and answers with its
own error rates; a "yes" goes on to the pilot and judge, except that with
probability q_frozen the freeze board stops it ("frozen: judge skipped", a
kind the pre-registration does not name, written AFTER the screen said yes).

TRUTH. The pre-registration's own counts over the looks actually taken:
attempt = a look; hit = the screen said yes (a frozen row IS a yes).
Ex-ante rows are no look.

OPTIONS, per unnamed kind: A attempt+hit, B attempt+miss, C excluded. The
recut is the pre-registration's (`presence_seeding` at HEAD: miss "screen:
absent", hit "judged:"/"pilot:"), with the option table added; no module of
the build is imported (the gate tests the READING, not the build).

INVARIANTS (pre-registered in research/R-CL1155-presence-vocabulary.md):
  I1  C on ex-ante kinds equals truth on every record that carries no frozen
      row (attempts and hits exactly).
  I2  A manufactures presence: records absent in truth but present under A > 0.
  I3  B biases the hit rate down: mean (hits/attempts) under B < truth.
  I4  C's cost on the post-screen kind is bounded: hits lost under C over
      truth's hits <= q_frozen * 1.5 (the freeze rate, with sampling margin).
"""
from __future__ import annotations

import argparse
import json
import random
import sys

R24 = {
    "red": [
        "--plant-exante-as-hit: option C is given A's table for the ex-ante "
        "kinds. I1 RED - C no longer equals truth, which proves I1's zero "
        "comes from excluding the kinds and not from a world without them.",
        "--plant-no-exante: q_ex = 0. I2 RED - A manufactures no presence, "
        "which proves I2 fires because of the ex-ante rows and not because "
        "of the screen's own false-hit rate.",
        "--plant-frozen-heavy: the recut is given q_frozen = 0.30 while I4's "
        "bound stays at the base freeze rate 0.05. I4 RED - C loses more "
        "hits than the bound, which proves I4 measures the post-screen loss "
        "and is not vacuous.",
    ],
    "green": [
        "the base world: 400 records, 30% truly present, 6 rows each, "
        "q_ex 0.15, q_frozen 0.05, screen hit 0.80 and false hit 0.05; "
        "every option on the same pre-drawn rows; four invariants.",
    ],
    "same_path": (
        "Every option and every plant runs through the same recut() over the "
        "same pre-drawn rows; a plant changes one parameter of the world or "
        "one row of the option table."),
    "seeds": {
        "fixed": [20261210, 20261211],
        "fresh": "--seed, any value; figures reproduce exactly on a repeat",
    },
}

EX_ANTE = ("no completed round trip in the development span: no pilot "
           "window can count one (F198)",
           "screen refused before the look: DataRequirementUnmet: x")
FROZEN = "frozen: judge skipped (health freeze board)"
P = dict(records=400, share_present=0.30, rows=6, q_ex=0.15, q_frozen=0.05,
         screen_hit=0.80, false_hit=0.05, bound_q_frozen=0.05)


def world(rng, p):
    rows, truth = [], {}
    for i in range(p["records"]):
        key = (f"fam{i % 7}", f"INS{i}")
        present = rng.random() < p["share_present"]
        att = hits = 0
        for _ in range(p["rows"]):
            if rng.random() < p["q_ex"]:
                rows.append((key, rng.choice(EX_ANTE)))
                continue
            yes = rng.random() < (p["screen_hit"] if present else p["false_hit"])
            att += 1
            if not yes:
                rows.append((key, "screen: absent"))
                continue
            hits += 1
            if rng.random() < p["q_frozen"]:
                rows.append((key, FROZEN))
            else:
                rows.append((key, rng.choice(("judged: FAILED", "pilot: killed",
                                              "judged: PASSED"))))
        truth[key] = (att, hits)
    return rows, truth


def table(option, plant_exante_as_hit=False):
    ex = {"A": "hit", "B": "miss", "C": "excluded"}[option]
    if plant_exante_as_hit and option == "C":
        ex = "hit"
    return {"exante": ex, "frozen": {"A": "hit", "B": "miss", "C": "excluded"}[option]}


def recut(rows, tab):
    c = {}
    for key, o in rows:
        if o == "screen: absent":
            k = "miss"
        elif o.startswith(("judged:", "pilot:")):
            k = "hit"
        elif o == FROZEN:
            k = tab["frozen"]
        elif o in EX_ANTE:
            k = tab["exante"]
        else:
            raise ValueError(o)
        if k == "excluded":
            continue
        a, h = c.get(key, (0, 0))
        c[key] = (a + 1, h + (k == "hit"))
    return c


def run(seed, p, plant):
    rng = random.Random(seed)
    rows, truth = world(rng, p)
    res = {o: recut(rows, table(o, plant == "exante-as-hit")) for o in "ABC"}
    frozen_keys = {k for k, o in rows if o == FROZEN}
    t_nz = {k: v for k, v in truth.items() if v[0]}
    i1_bad = sum(1 for k in t_nz if k not in frozen_keys
                 and res["C"].get(k, (0, 0)) != truth[k])
    i2_made = sum(1 for k, (a, h) in res["A"].items()
                  if h > 0 and truth.get(k, (0, 0))[1] == 0)

    def rate(c):
        v = [h / a for a, h in c.values() if a]
        return sum(v) / len(v) if v else 0.0
    t_rate, b_rate = rate(t_nz), rate(res["B"])
    lost = sum(truth[k][1] - res["C"].get(k, (0, 0))[1] for k in truth)
    t_hits = sum(h for _, h in truth.values())
    loss = lost / t_hits if t_hits else 0.0
    return dict(seed=seed, I1_records_off=i1_bad, I2_made_present=i2_made,
                I3_rate_truth=round(t_rate, 4), I3_rate_B=round(b_rate, 4),
                I4_loss=round(loss, 4),
                I1=i1_bad == 0, I2=i2_made > 0, I3=b_rate < t_rate,
                I4=loss <= p["bound_q_frozen"] * 1.5)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--plant-exante-as-hit", action="store_true")
    g.add_argument("--plant-no-exante", action="store_true")
    g.add_argument("--plant-frozen-heavy", action="store_true")
    a = ap.parse_args(argv)
    p = dict(P)
    plant = None
    if a.plant_exante_as_hit:
        plant = "exante-as-hit"
    elif a.plant_no_exante:
        plant, p["q_ex"] = "no-exante", 0.0
    elif a.plant_frozen_heavy:
        plant, p["q_frozen"] = "frozen-heavy", 0.30
    seeds = a.seed or R24["seeds"]["fixed"]
    out = [run(s, p, plant) for s in seeds]
    verdict = {i: all(r[i] for r in out) for i in ("I1", "I2", "I3", "I4")}
    print(json.dumps(dict(plant=plant, params=p, runs=out,
                          verdict={k: "GREEN" if v else "RED"
                                   for k, v in verdict.items()}), indent=1))
    return 0 if all(verdict.values()) else 1


if __name__ == "__main__":
    sys.exit(main())

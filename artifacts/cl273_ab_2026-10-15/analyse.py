"""Apply preregistration.md's refutation rule to runs/*.json; write result.json."""
import collections
import glob
import json
import os

D = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(D, "runs")
NAMES = ("A", "B", "Bs", "H1", "H2", "HB")
SEEDS = range(20261871, 20261881)


def load(p):
    return json.load(open(p))


def primary(c):
    return (c.get("s7_wrong_adjust", 0) + c.get("s8_wrong_adjust", 0)
            + c.get("s7_missed", 0) + c.get("s8_missed", 0))


out = {}
for v in NAMES:
    per_seed = {}
    tot = collections.Counter()
    for s in SEEDS:
        c = load(os.path.join(R, f"planted_{v}_{s}.json"))
        per_seed[s] = primary(c)
        tot.update(c)
    dr = collections.Counter()
    for p in glob.glob(os.path.join(R, f"drift_{v}_*_3.json")):
        dr.update(load(p))
    real = {}
    for L in (0, 1, 2):
        real[L] = load(os.path.join(R, f"real_{v}_{L}.json"))
    out[v] = {"per_seed_primary": per_seed, "planted": dict(tot), "drift_k3": dict(dr),
              "real": real}

A = out["A"]
res = {}
for v in NAMES:
    o = out[v]
    pv, pa = sum(o["per_seed_primary"].values()), sum(A["per_seed_primary"].values())
    not_worse = sum(o["per_seed_primary"][s] <= A["per_seed_primary"][s] for s in SEEDS)
    c1 = pv < pa and not_worse >= 8
    changes = []
    full_moves = 0
    held_delta = {}
    corr = 0
    for L in (0, 1, 2):
        ra = {(r["symbol"], r["interval"], r["date"]): r for r in A["real"][L]["rows"]}
        rv = {(r["symbol"], r["interval"], r["date"]): r for r in o["real"][L]["rows"]}
        for k in ra:
            if ra[k]["final"] != rv[k]["final"] or ra[k]["final_bar"] != rv[k]["final_bar"]:
                full_moves += 1
            for x, y in zip(ra[k]["seq"], rv[k]["seq"]):
                if x != y:
                    changes.append([L, *k, x, y])
        corr += len(o["real"][L]["summary"]["corruptions"])

        def held(sm):
            return (sm["final_applied_record_days"].get("held", 0)
                    + sm["held_days_on_records_never_applied"])
        held_delta[L] = held(o["real"][L]["summary"]) - held(A["real"][L]["summary"])
    bad_changes = [c for c in changes if c[-1][1] != "PENDING"]
    c2 = full_moves == 0 and corr == 0 and not bad_changes
    c3 = all(d <= 12 for d in held_delta.values())
    da, dv = A["drift_k3"], o["drift_k3"]
    c4 = (dv.get("raw_jump", 0) <= da.get("raw_jump", 0)
          and dv.get("adj_wrong", 0) <= da.get("adj_wrong", 0))
    ha = A["planted"].get("s7_raw_held", 0) + A["planted"].get("s8_raw_held", 0)
    hv = o["planted"].get("s7_raw_held", 0) + o["planted"].get("s8_raw_held", 0)
    c5 = hv <= 1.25 * ha
    res[v] = {"primary": pv, "seeds_not_worse": not_worse, "c1": c1,
              "real_full_moves": full_moves, "real_corruptions": corr,
              "real_asof_changes": len(changes), "real_asof_changes_not_to_hold": len(bad_changes),
              "real_held_delta": held_delta, "c2": c2, "c3": c3,
              "drift_k3": {k: dv.get(k, 0) for k in ("raw_jump", "wrong_AA", "adj_wrong", "held", "adj_held", "seen")},
              "c4": c4, "planted_raw_held": hv, "c5": c5,
              "planted": {k: o["planted"].get(k, 0) for k in (
                  "s7_wrong_adjust", "s8_wrong_adjust", "s7_missed", "s7_missed_read_adjusted",
                  "s8_missed", "s8_missed_read_adjusted", "s7_raw_held", "s8_raw_held",
                  "s7_adj_held", "s8_adj_held")},
              "adoptable": v != "A" and c1 and c2 and c3 and c4 and c5,
              "real_changes_sample": changes[:12]}
adopt = [v for v in NAMES if res[v]["adoptable"]]
winner = (min(adopt, key=lambda v: (res[v]["primary"], res[v]["planted_raw_held"]))
          if adopt else "A")
both = ("HB" in adopt and res["HB"]["primary"] < min(res["B"]["primary"], res["H1"]["primary"]))
json.dump({"result": res, "adoptable": adopt, "winner": winner, "use_both": both},
          open(os.path.join(D, "result.json"), "w"), indent=1, default=str)
for v in NAMES:
    r = res[v]
    print(v, "primary", r["primary"], "notworse", r["seeds_not_worse"], "c1-5",
          r["c1"], r["c2"], r["c3"], r["c4"], r["c5"], "| wrongadj", r["planted"]["s7_wrong_adjust"] + r["planted"]["s8_wrong_adjust"],
          "missed", r["planted"]["s7_missed"] + r["planted"]["s8_missed"],
          "(readAA", r["planted"]["s7_missed_read_adjusted"] + r["planted"]["s8_missed_read_adjusted"], ")",
          "rawheld", r["planted_raw_held"], "| drift", r["drift_k3"], "| real moves", r["real_full_moves"],
          "asof", r["real_asof_changes"], "nothold", r["real_asof_changes_not_to_hold"], "helddelta", r["real_held_delta"])
print("adoptable", adopt, "winner", winner, "use_both", both)

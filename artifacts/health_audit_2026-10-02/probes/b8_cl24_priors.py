"""B8 behavioural replay for CL-24 — the REAL ordering functions, read-only.

Rebuilds the creation loop's class queues exactly as loop_background.main()
does (lines 881-956): hand universe merged with synced and discovered, cells =
instrument x hunt interval, `attention_order`, then `cf.prior_order`.
Then replays prior_order with the stamp record at baseline / removed /
perturbed inside the declared label set, and reports what differs.
No write anywhere."""
import copy, json, pathlib, random, sys
REPO = pathlib.Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
sys.path.insert(0, str(REPO))
sys.dont_write_bytecode = True
import yaml
from adaptive_apex.prospecting.creation_universe_sync import (
    attention_order, load_targeting_rows, merge_universes)
from adaptive_apex.research import creation_feedback as cf
from adaptive_apex.research import hunt_allocation as ha

universe = yaml.safe_load((REPO / "config" / "instrument_universe.yaml").read_text(encoding="utf-8"))
for name in ("instrument_universe_synced.yaml", "instrument_universe_discovered.yaml"):
    p = REPO / "config" / name
    if p.exists():
        extra = yaml.safe_load(p.read_text(encoding="utf-8"))
        if extra:
            universe = merge_universes(universe, extra)
hunt = yaml.safe_load((REPO / "config" / "hunt_config.yaml").read_text(encoding="utf-8"))
ivs = hunt.get("intervals", {})
classes = list(universe)
base_q = {c: [dict(spec, _iv=iv) for spec in universe[c] for iv in ivs.get(c, ["1d"])] for c in classes}
rows = load_targeting_rows(str(REPO / "data" / "prospecting" / "targeting_table.json"))
print("classes:", {c: len(base_q[c]) for c in classes}, "| hunt intervals:", ivs)
print("targeting rows:", len(rows))

# the label census the fault row cites
census, bars = {}, {}
for r in rows:
    tl = (r.get("stamps") or {}).get("timeframe_labels") or {}
    for bar, e in tl.items():
        census[(bar, e.get("label"))] = census.get((bar, e.get("label")), 0) + 1
    if not tl:
        census[("none", None)] = census.get(("none", None), 0) + 1
print("label census (bar, label):", census)


def run(trows):
    out, moved, labels = {}, 0, {}
    for c in classes:
        q, _n = attention_order(list(base_q[c]), trows)
        q2, m, l = cf.prior_order(q, trows)
        out[c] = (q, q2)
        moved += m
        for k, v in l.items():
            labels[k] = labels.get(k, 0) + v
    return out, moved, labels


def key(cell):
    return (cell["symbol"], cell["_iv"])


def diff(a, b):
    """cells whose POSITION differs between two orders of the same class queue"""
    n = 0
    for c in classes:
        ka, kb = [key(x) for x in a[c][1]], [key(x) for x in b[c][1]]
        n += sum(1 for x, y in zip(ka, kb) if x != y)
    return n


base, moved, labels = run(rows)
total = sum(len(base[c][1]) for c in classes)
noop = sum(1 for c in classes for x, y in zip(base[c][0], base[c][1]) if key(x) != key(y))
print(f"\nBASELINE: prior_order 'moved' counter = {moved}; labels = {labels}")
print(f"BASELINE: cells whose position prior_order changed vs its own input (attention order) = {noop} of {total}")

# removed: no stamps at all
removed = copy.deepcopy(rows)
for r in removed:
    r.pop("stamps", None)
o_removed, m_removed, _ = run(removed)
print(f"\nREMOVED (stamps deleted): moved={m_removed}; positions differing from baseline = {diff(base, o_removed)} of {total}")


def perturb(fn, tag):
    pr = copy.deepcopy(rows)
    for i, r in enumerate(pr):
        st = r.setdefault("stamps", {})
        tl = st.setdefault("timeframe_labels", {})
        fn(i, r, tl)
    o, m, l = run(pr)
    print(f"PERTURBED [{tag}]: moved={m}; positions differing from baseline = {diff(base, o)} of {total}")
    return o


# 1d-only perturbations (the only bar the fabric labels)
perturb(lambda i, r, tl: tl.__setitem__("1d", {"label": "SUITABLE"}), "every row 1d=SUITABLE")
perturb(lambda i, r, tl: tl.__setitem__("1d", {"label": "UNSUITABLE"}), "every row 1d=UNSUITABLE")
rng = random.Random(20261002)
labs = ["SUITABLE", "UNMEASURED", "UNSUITABLE"]
perturb(lambda i, r, tl: tl.__setitem__("1d", {"label": rng.choice(labs)}), "1d label drawn uniformly, seed 20261002")
flip = {"SUITABLE": "UNSUITABLE", "UNSUITABLE": "SUITABLE", "UNMEASURED": "UNMEASURED"}
perturb(lambda i, r, tl: tl.__setitem__("1d", {"label": flip[(tl.get("1d") or {}).get("label", "UNMEASURED")]}),
        "flip the measured labels only (the 'within what is actually measured' perturbation)")
# intraday perturbation: the bars the hunt runs and the fabric does not label
perturb(lambda i, r, tl: [tl.__setitem__(b, {"label": rng.choice(labs)}) for b in ("15m", "1h", "4h", "8h", "1d")],
        "all five hunted bars labelled uniformly at random")

# does ORDER reach a decision? Under R-A the per-arm cap defers cells past the cap.
plans = ha.read_plans(REPO / "data" / "loop_state" / "bg_hunt_allocation.jsonl")
last = [p for p in plans if p.get("kind") == "plan"][-1]
cap = {a: v["cells"] for a, v in last["arms"].items()}
n_eff = 16
print(f"\nlast plan {last['run_on']} tick {last['tick_ordinal']}: budget/sweep {last['budget_per_sweep']}; cap by arm {cap}")


def first_run_set(order):
    """instrument-interval cells that get ANY family cell inside the arm cap,
    assuming every cell is fresh (upper bound on the order's reach)."""
    used, ran = {}, set()
    idx = {c: 0 for c in classes}
    while any(idx[c] < len(order[c][1]) for c in classes):
        for c in classes:
            if idx[c] >= len(order[c][1]):
                continue
            cell = order[c][1][idx[c]]
            idx[c] += 1
            arm = ha.arm_of(cell["symbol"], cell["_iv"])
            for _ in range(n_eff):
                if used.get(arm, 0) < cap.get(arm, 10 ** 9):
                    used[arm] = used.get(arm, 0) + 1
                    ran.add(key(cell))
    return ran


b_set = first_run_set(base)
r_set = first_run_set(o_removed)
print(f"cells reaching the cap window: baseline {len(b_set)}, stamps removed {len(r_set)}, symmetric difference {len(b_set ^ r_set)}")
p_all = perturb(lambda i, r, tl: tl.__setitem__("1d", {"label": rng.choice(labs)}), "random 1d again, for the cap test")
p_set = first_run_set(p_all)
print(f"cells reaching the cap window: random-1d perturbation {len(p_set)}, symmetric difference vs baseline {len(b_set ^ p_set)}")

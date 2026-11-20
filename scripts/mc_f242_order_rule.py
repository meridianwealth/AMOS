"""F242 / CL-902, ask R-CL902-2 step 4 gate: which order rule orders a register better when the TRUTH is known.

    py -3.14 scripts/mc_f242_order_rule.py [--seed N | --fresh] [--plant d_reads_prose|no_token|a_is_d] [--write]

Seeded worlds of registers in which it is known which rows really block which and which ids in a cell are only
mentions. Each of T (today), A (a named live row holds) and D (the literal wins and a fixed token declares) reads the
same cells through the SHIPPED planner, `tools.register_order.plan`, with only `ready` and `blockers_of` swapped, and
is scored against the truth. Pre-registration: `research/R-F242-order-rule-ask.md`, "Step 4: pre-registration"
(8e66c64f). Reads no store and writes nothing but its own record under `--write`.

DETERMINISM: every draw is seeded by argument (`--fresh` draws the seed from the operating system once, prints it and
records it); no clock is read.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
import random
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from tools import register_order as RO  # noqa: E402

R24 = {
    "red": ["--plant d_reads_prose: D reads prose ids in not-blocked cells breaks K1",
            "--plant no_token: D ignores the token breaks K4",
            "--plant a_is_d: A given D's rules breaks K3 and K6"],
    "green": ["K1-K6 on the same seeded worlds, through the shipped planner"],
    "same_path": "each plant swaps exactly one option's reading of a cell; worlds, seeds, planner and scoring are shared",
    "seeds": {"fixed": [20261120, 902], "fresh": "drawn from the operating system at the run, printed and recorded"},
}
PLANTS = ("d_reads_prose", "no_token", "a_is_d")
OPTIONS = ("T", "A", "D")
TOKEN = "BLOCKED-BY:"
_TOKEN_RE = re.compile(re.escape(TOKEN) + r"([^.;]*)")

#: The live register's shape at vault f08e0ea (step 1, derived from data).
N_ROWS, N_NOT_BLOCKED = 46, 32
#: A not-blocked cell mentions a live row that does not block it: 5 of 32 on the stores (step 1, derived from data).
M = 5 / 32
#: A not-blocked cell has a real live blocker. The stores show 0 of 32; 3 of 32 is the rule-of-three upper bound
#: (chosen a priori as the case least kind to D). The sweep is K6's.
Q_STORES = 3 / 32
Q_SWEEP = (0.0, 3 / 32, 5 / 32, 8 / 32, 16 / 32)
#: The share of real blockers in not-blocked cells a writer marks with the token (chosen a priori; unmeasured).
U_VALUES = (0.0, 0.5, 0.9)
#: A blocked cell names a real live blocker (chosen a priori; the stores show 0 of 14, which exercises nothing).
P_BLOCKED_REAL = 0.5
N_REGISTERS = 2000
TIERS, WORKSTREAMS = (1, 2, 3), tuple(f"ws{i}" for i in range(6))

def _today_blockers(row, by_seq, seq_of_id):
    """T, FROZEN as `tools/register_order.py` `blockers_of` read before D was built (F242, 2026-11-20): every
    Seq or id anywhere in the cell. Carried here because the shipped tool now applies D, and a T read from
    it would silently be D (the gate's records at 4299e78c stand on this rule)."""
    out = set()
    cell = row.get("Blocked on", "")
    for tok in RO._SEQ_RE.findall(cell):
        if tok in by_seq and tok != row.seq:
            out.add(tok)
    for tok in RO._ID_RE.findall(cell):
        s = seq_of_id.get(tok)
        if s and s != row.seq:
            out.add(s)
    return out


def _today_ready(row, live_blockers):
    """T's `ready`, FROZEN as shipped before D: its own literal, or no live named row."""
    return row.startable or not live_blockers.get(row.seq)


_ORIG_BLOCKERS, _ORIG_READY = _today_blockers, _today_ready
#: what the shipped tool carries, restored after every scoring, whatever rule it applies
_SHIPPED = (RO.blockers_of, RO.ready)


def _token_ids(row, by_seq, seq_of_id):
    out = set()
    for m in _TOKEN_RE.finditer(row.get("Blocked on", "")):
        fake = RO.Row(row)
        fake["Blocked on"] = m.group(1)
        out |= _ORIG_BLOCKERS(fake, by_seq, seq_of_id)
    return out


def _d_blockers(row, by_seq, seq_of_id):
    """D: the token declares in any cell; a cell that does not open with a not-blocked literal is read as today."""
    out = _token_ids(row, by_seq, seq_of_id)
    if not row.startable:
        out |= _ORIG_BLOCKERS(row, by_seq, seq_of_id)
    return out


def _no_live(row, live_blockers):
    return not live_blockers.get(row.seq)


def rules(option, plant):
    """`(blockers_of, ready)` for an option, with at most one plant applied."""
    if option == "T":
        return _ORIG_BLOCKERS, _ORIG_READY
    if option == "A":
        return (_d_blockers if plant == "a_is_d" else _ORIG_BLOCKERS), _no_live
    if plant == "d_reads_prose":
        return _ORIG_BLOCKERS, _no_live
    if plant == "no_token":
        return (lambda row, by_seq, seq_of_id:
                set() if row.startable else _ORIG_BLOCKERS(row, by_seq, seq_of_id)), _no_live
    return _d_blockers, _no_live


@contextlib.contextmanager
def rule(option, plant):
    RO.blockers_of, RO.ready = rules(option, plant)
    try:
        yield
    finally:
        RO.blockers_of, RO.ready = _SHIPPED


def draw_register(rng, q):
    """One register and its truth. Every uniform is drawn for every row whether or not it is used, in a fixed order,
    so worlds that differ only in `u` share their draws. Returns one dict per row (its kind, its real blocker if any,
    its mention if any, its token draw); the cell text is written by `word`, which is where `u` enters."""
    seqs = [f"R{i:02d}" for i in range(1, N_ROWS + 1)]
    topo = list(seqs)
    rng.shuffle(topo)
    rank = {s: i for i, s in enumerate(topo)}
    kinds = ["free"] * N_NOT_BLOCKED + ["blocked"] * (N_ROWS - N_NOT_BLOCKED)
    rng.shuffle(kinds)
    spec = []
    for s, kind in zip(seqs, kinds):
        has_real, token_draw, has_mention = rng.random(), rng.random(), rng.random()
        real_pick, mention_pick = rng.random(), rng.random()
        tier, ws = rng.choice(TIERS), rng.choice(WORKSTREAMS)
        earlier = sorted(x for x in seqs if rank[x] < rank[s])
        p_real = q if kind == "free" else P_BLOCKED_REAL
        real = earlier[int(real_pick * len(earlier))] if earlier and has_real < p_real else None
        others = [x for x in seqs if x != s and x != real]
        mention = others[int(mention_pick * len(others))] if has_mention < M else None
        spec.append({"seq": s, "kind": kind, "real": real, "mention": mention, "token_draw": token_draw,
                     "tier": tier, "ws": ws})
    return spec


def word(spec, u):
    """The register's rows as a writer with token habit `u` words them, and the truth."""
    rows, truth, tokened = [], {}, set()
    for d in spec:
        truth[d["seq"]] = {d["real"]} if d["real"] else set()
        if d["kind"] == "free":
            cell = "nothing blocks it."
            if d["real"]:
                if d["token_draw"] < u:
                    cell += f" {TOKEN} {d['real']}."
                    tokened.add(d["seq"])
                else:
                    cell += f" The build waits on {d['real']}."
        else:
            cell = f"waits on {d['real']}." if d["real"] else "waits on a vendor reply."
        if d["mention"]:
            cell += f" Compare {d['mention']}."
        rows.append(RO.Row({"Seq": d["seq"], "id": "ID-" + d["seq"], "Item": "item", "Status": "OPEN",
                            "Blocked on": cell, "Owner": "engineering", "Tier": str(d["tier"]),
                            "Workstream": d["ws"]}))
    return rows, truth, tokened


def score(rows, truth, tokened, option, plant):
    with rule(option, plant):
        order, _unblocks, live_blockers = RO.plan(rows)
        held = {r.seq for r in order if not RO.ready(r, live_blockers)}
    pos = {r.seq: i for i, r in enumerate(order)}
    really_blocks = {b for bs in truth.values() for b in bs}
    by_seq = {r.seq: r for r in rows}
    false_holds = [s for s in held if not truth[s]]
    return {
        "missed": sum(1 for s, bs in truth.items() for b in bs if pos[s] < pos[b]),
        "false_holds": len(false_holds),
        "false_holds_free_untokened": sum(1 for s in false_holds if by_seq[s].startable and s not in tokened),
        "order_test_fails": int(any(pos[b] > pos[r.seq] for r in order for b in live_blockers[r.seq])),
        "head_mentions": sum(1 for r in order[:5] if r.seq not in really_blocks),
    }


def world(seed, q_index, u, plant):
    """Pooled sums over `N_REGISTERS` registers for each option. The draws depend on the seed and `q` only."""
    rng = random.Random(seed * 1000 + q_index)
    q = Q_SWEEP[q_index]
    total = {o: {"missed": 0, "false_holds": 0, "false_holds_free_untokened": 0, "order_test_fails": 0,
                 "head_mentions": 0} for o in OPTIONS}
    for _ in range(N_REGISTERS):
        rows, truth, tokened = word(draw_register(rng, q), u)
        for o in OPTIONS:
            got = score(rows, truth, tokened, o, plant)
            for k, v in got.items():
                total[o][k] += v
    for o in OPTIONS:
        t = total[o]
        t["harm"] = t["missed"] + t["false_holds"]
        t["harm_missed_x2"] = 2 * t["missed"] + t["false_holds"]
        t["harm_hold_x2"] = t["missed"] + 2 * t["false_holds"]
    return {"q": q, "u": u, "registers": N_REGISTERS, "per_option": total}


def run(seed, plant):
    stores = Q_SWEEP.index(Q_STORES)
    by_u = {u: world(seed, stores, u, plant) for u in U_VALUES}
    sweep = {i: (by_u[0.0] if i == stores else world(seed, i, 0.0, plant)) for i in range(len(Q_SWEEP))}
    worlds = list(by_u.values()) + [sweep[i] for i in range(len(Q_SWEEP)) if i != stores]
    s0 = by_u[0.0]["per_option"]
    harm = {i: {o: sweep[i]["per_option"][o]["harm"] for o in OPTIONS} for i in sweep}
    crossing = next((Q_SWEEP[i] for i in range(len(Q_SWEEP)) if harm[i]["A"] <= harm[i]["D"]), None)
    ok = {
        "K1": all(w["per_option"]["D"]["false_holds_free_untokened"] == 0 for w in worlds),
        "K2": s0["T"]["order_test_fails"] > 0 and s0["D"]["order_test_fails"] <= s0["A"]["order_test_fails"],
        "K3": s0["D"]["harm"] < s0["A"]["harm"],
        "K4": by_u[0.9]["per_option"]["D"]["missed"] < by_u[0.0]["per_option"]["D"]["missed"],
        "K5": (s0["D"]["head_mentions"] < s0["A"]["head_mentions"]
               and s0["D"]["head_mentions"] < s0["T"]["head_mentions"]),
        "K6": (harm[0]["D"] < harm[0]["A"] and harm[stores]["D"] < harm[stores]["A"]
               and harm[len(Q_SWEEP) - 1]["A"] < harm[len(Q_SWEEP) - 1]["D"]),
    }
    res = {"stores_world_by_u": {str(u): by_u[u] for u in U_VALUES},
           "q_sweep_at_u0": {str(Q_SWEEP[i]): sweep[i] for i in sweep},
           "crossing_first_q_where_A_at_or_below_D": crossing}
    return ok, res


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=R24["seeds"]["fixed"][0])
    ap.add_argument("--fresh", action="store_true")
    ap.add_argument("--plant", choices=PLANTS)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    seed = random.SystemRandom().randrange(1, 10 ** 6) if a.fresh else a.seed
    ok, res = run(seed, a.plant)
    verdict = "GREEN" if all(ok.values()) else "RED"
    body = json.dumps({"ok": ok, "result": res}, sort_keys=True)
    digest = hashlib.sha256(body.encode("utf-8")).hexdigest()[:16]
    s0 = res["stores_world_by_u"]["0.0"]["per_option"]
    for o in OPTIONS:
        print(f"  stores world, u=0, {o}: harm {s0[o]['harm']} (missed {s0[o]['missed']}, false holds "
              f"{s0[o]['false_holds']}), order test fails on {s0[o]['order_test_fails']} of {N_REGISTERS}, "
              f"head taken by mentions {s0[o]['head_mentions'] / N_REGISTERS:.3f} of 5")
    for q, w in res["q_sweep_at_u0"].items():
        print(f"  q={float(q):.4f} u=0: harm A {w['per_option']['A']['harm']}, D {w['per_option']['D']['harm']}, "
              f"T {w['per_option']['T']['harm']}")
    for u, w in res["stores_world_by_u"].items():
        print(f"  u={u}: D missed {w['per_option']['D']['missed']}, D harm {w['per_option']['D']['harm']}, "
              f"A harm {w['per_option']['A']['harm']}")
    print(f"  crossing (first q where A's harm is at or below D's): {res['crossing_first_q_where_A_at_or_below_D']}")
    print(f"  {ok}")
    print(f"VERDICT {verdict} ({sum(ok.values())} of {len(ok)}; plant={a.plant}; seed={seed}; "
          f"fresh={a.fresh}; digest {digest})")
    if a.write:
        from adaptive_apex.governance import gate_report
        name = f"gate_seed{seed}" + (f"_plant_{a.plant}" if a.plant else "") + ".json"
        kept = gate_report.write_record(
            json.dumps({"verdict": verdict, "ok": ok, "digest": digest, "seed": seed, "fresh": a.fresh,
                        "plant": a.plant, "result": res, "r24": R24}, indent=1, sort_keys=True) + "\n",
            os.path.join("artifacts", "f242_order_rule", name))
        print(f"  record: {kept}")
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())

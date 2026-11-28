"""MC gate for CL-381 (F110 LEARNED-GATE-CR007, 2026-11-12): the learned
ledger publishes exactly the CHANGES signed CR-007 describes, and nothing else.

    py -3.14 scripts/mc_cl381_learned_gate.py                    # the gate, fixed seeds
    py -3.14 scripts/mc_cl381_learned_gate.py --seed N           # plus a fresh seed
    py -3.14 scripts/mc_cl381_learned_gate.py --plant-head       # a plant; RED is success
    py -3.14 scripts/mc_cl381_learned_gate.py --record           # the dated record

THE GAP (R3). `l_emitter.learned_gate` checked that five keys were non-empty
where CR-007 requires five CONDITIONS, and `_learned` offered every lesson
receipt: on 2026-11-12 the ledger published 39 decay-monitor observations,
each saying "Not a retirement", and no change. Ruled by Hussain in ledger
addendum 886, option (a).

PRE-REGISTERED, before the first run (research/R-F110-learned-gate-cr007.md
section 7). Each world is a fabric ledger written by a stand-in allocator:
  * T ~ U{2..40} ticks over consecutive dates; each tick after the first adds
    a second tick on the same date with probability 0.2 (the live ledger
    holds five such dates, up to eleven ticks on one);
  * P ~ U{5..20} patches, focus size k ~ U{2..8} (k < P); each tick keeps the
    previous focus with probability 0.5, else swaps U{1..2} patches;
  * every tick writes P INDEX_VALUE rows, except with probability 0.05 none
    (a change with no index evidence is not citable);
  * a SHADOW_PROMOTION with probability 0.3 per tick, never applied (as the
    live ledger measured: 0 of 23 entered the next focus);
  * L ~ U{0..10} lesson receipts on the chain;
  * with probability 0.3 a FORGED change receipt (a real tick, a wrong old
    value) is appended to the chain directly;
  * with probability 0.2 the ledger is then rewritten without one focus row
    (a shrink), after a first emit has warmed the resolver's index;
  * with probability 0.2 a torn half line is left at the ledger's tail.
The REAL `scripts/receipt_events.run`, `receipts` chain and
`l_emitter._learned` run on a temporary root. Truth is computed from the
generator's own record, never from the code under test.

INVARIANTS, every world:
  I1 COMPLETE     every true change (set differs, n >= 1, both ticks' rows
                  present) is published exactly once
  I2 SOUND        every published row is a true change, its `what` naming
                  exactly the removed and added patches
  I3 NO_LESSON    no lesson is published
  I4 NO_FORGERY   no forged change receipt is published
  I5 IDEMPOTENT   a second producer run chains nothing
  I6 CONTRACT     every published row carries CR-007's seven fields only
  I7 CACHE_NEUTRAL the published list equals the list from a cold resolver
                  index (the cache never changes a decision)
DECISION RULE: adopt as built iff I1-I7 hold on every world of the fixed
seeds (and the fresh seed when given), and each plant turns its invariant RED.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import random
import shutil
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.reporting import l_emitter, receipts  # noqa: E402

OUT = REPO / "artifacts" / "mc_cl381_learned_gate"
FIXED_SEEDS = (20261112, 381, 7)
N_WORLDS = 40                    # pre-registered, per seed
LEDGER = "data/prospecting/fabric_ledger.jsonl"
CONTRACT = ("t", "crew", "who", "what", "ev", "eff", "rcp")
PLANTS = ("head", "by-date", "no-reproduce", "stale-cache")
TARGET = {"head": ("I3",), "by-date": ("I1", "I2"), "no-reproduce": ("I4",),
          "stale-cache": ("I2",)}

R24 = {
    "red": ["--plant-head: the pre-fix five-key gate offering lessons (I3)",
            "--plant-by-date: the producer groups ticks by DATE (I1 or I2)",
            "--plant-no-reproduce: the gate skips condition 5 (I4)",
            "--plant-stale-cache: the resolver index never resets on a shrink (I2)"],
    "green": ["I1-I7 as built: 3 fixed seeds x 40 worlds, every world"],
    "same_path": "the real receipt_events.run, receipts chain and l_emitter._learned "
                 "on a temporary root; each plant changes one function",
    "seeds": {"fixed": [20261112, 381, 7], "fresh": "--seed, the run day"},
}


def _producer():
    s = importlib.util.spec_from_file_location(
        "receipt_events_mc381", REPO / "scripts" / "receipt_events.py")
    mod = importlib.util.module_from_spec(s)
    s.loader.exec_module(mod)
    return mod


# ------------------------------------------------------------- the world

def _world(rng):
    n_patches = rng.randint(5, 20)
    patches = [f"cls/P{i:02d}" for i in range(n_patches)]
    k = rng.randint(2, min(8, n_patches - 1))
    focus = sorted(rng.sample(patches, k))
    ticks = []                                  # (tick id, day, set, n_index)
    n_ticks = rng.randint(2, 40)
    day_no = 1
    while len(ticks) < n_ticks:
        day = f"2026-10-{day_no:02d}" if day_no <= 31 else f"2026-11-{day_no - 31:02d}"
        same_day = [day] + ([day + "b"] if ticks and rng.random() < 0.2 else [])
        for tick in same_day:
            if len(ticks) >= n_ticks:
                break
            if ticks and rng.random() >= 0.5:
                out = set(focus)
                for _ in range(rng.randint(1, 2)):
                    rest = [p for p in patches if p not in out]
                    if not rest:
                        break
                    out.discard(rng.choice(sorted(out)))
                    out.add(rng.choice(rest))
                focus = sorted(out)
            n_index = 0 if rng.random() < 0.05 else n_patches
            ticks.append((tick, day, list(focus), n_index))
        day_no += 1
    rows = []
    for tick, day, fset, n_index in ticks:
        for p in patches[:n_index]:
            rows.append({"entry_id": f"{tick}-idx-{p}", "event": "INDEX_VALUE",
                         "occurred_at": day, "patch_id": p})
        for p in fset:
            rows.append({"entry_id": f"{tick}-focus-{p}", "event": "FOCUS_DECISION",
                         "occurred_at": day, "patch_id": p})
        if rng.random() < 0.3:
            out_p = [p for p in patches if p not in fset]
            if out_p:
                rows.append({"entry_id": f"{tick}-promote-{out_p[0]}",
                             "event": "SHADOW_PROMOTION", "occurred_at": day,
                             "patch_id": out_p[0], "displaced_patch_id": fset[-1]})
    return {"ticks": ticks, "rows": rows,
            "lessons": rng.randint(0, 10),
            "forge": rng.random() < 0.3,
            "shrink": rng.random() < 0.2,
            "torn": rng.random() < 0.2,
            }


def _truth(ticks, deleted):
    """(t, removed, added) per true change, from the generator's record."""
    out = []
    for (pt, _pd, pset, _pn), (tick, day, fset, n_index) in zip(ticks, ticks[1:]):
        if pset == fset or n_index < 1:
            continue
        if any(d.startswith(pt + "-focus-") or d.startswith(tick + "-focus-")
               for d in deleted):
            continue
        out.append((day, tuple(sorted(set(pset) - set(fset))),
                    tuple(sorted(set(fset) - set(pset)))))
    return sorted(out)


def _parse_what(what):
    body = what.split(": ", 1)[1] if ": " in what else what
    gone = tuple(sorted(w[1:] for w in body.split() if w.startswith("-")))
    came = tuple(sorted(w[1:] for w in body.split() if w.startswith("+")))
    return gone, came


def _write(root, rows, torn=None):
    p = Path(root) / LEDGER
    p.parent.mkdir(parents=True, exist_ok=True)
    text = "".join(json.dumps(r) + "\n" for r in rows)
    if torn:
        text += torn
    p.write_text(text, encoding="utf-8")


def run_world(rng, producer, plant):
    w = _world(rng)
    root = tempfile.mkdtemp(prefix="mc381_")
    try:
        chain = receipts.chain_path(root)
        _write(root, w["rows"])
        for i in range(w["lessons"]):
            receipts.append(chain, t="2026-10-01", kind="lesson",
                            event={"lesson_id": f"L{i}", "source": "decay_monitor",
                                   "strategy_id": f"S{i}", "cause": "none crossed",
                                   "response_route": "monitor"})
        r1 = producer.run(root)
        r2 = producer.run(root)
        forged_whats = set()
        changed = [(a, b) for a, b in zip(w["ticks"], w["ticks"][1:]) if a[2] != b[2]]
        if w["forge"] and changed:
            a, b = changed[0]
            fake_old = sorted(set(a[2]) ^ {"cls/FORGED"})
            what = f"focus set (tick {b[0]}): FORGED"
            forged_whats.add(what)
            receipts.append(chain, t=b[1], kind="change", event={
                "change_id": f"forged:{b[0]}", "crew": "prospecting",
                "component": "prospecting.focus_allocator", "param": "focus set",
                "old": fake_old, "new": b[2], "what": what,
                "window": f"{a[1]}..{b[1]}", "n": max(b[3], 1),
                "source": LEDGER, "effect": "looks",
                "reproduce": {"store": LEDGER, "field": "patch_id",
                              "event": "FOCUS_DECISION",
                              "old_ids": [f"{a[0]}-focus-{p}" for p in a[2]],
                              "new_ids": [f"{b[0]}-focus-{p}" for p in b[2]]}})
        deleted = set()
        l_emitter._learned(root)                        # warm the index
        if w["shrink"] and changed:
            a, b = changed[len(changed) // 2]
            victim = f"{b[0]}-focus-{b[2][0]}"
            deleted.add(victim)
            _write(root, [r for r in w["rows"] if r["entry_id"] != victim])
        if w["torn"]:
            rows_now = [r for r in w["rows"] if r["entry_id"] not in deleted]
            _write(root, rows_now, torn='{"entry_id": "zz-focus-cls/P00", "eve')
        out = l_emitter._learned(root) or []
        warm = [dict(x) for x in out]
        l_emitter._RESOLVE_INDEX.clear()
        cold = l_emitter._learned(root) or []

        truth = _truth(w["ticks"], deleted)
        got = sorted((o["t"],) + _parse_what(o["what"]) for o in out
                     if o.get("what", "").startswith("focus set"))
        inv = {
            "I1": all(got.count(t) == 1 for t in truth),
            "I2": all(g in truth for g in got) and len(got) == len(set(got))
                  and all(o.get("what", "").startswith("focus set (tick ")
                          for o in out if o.get("what") not in forged_whats),
            "I3": not any("decay_monitor" in json.dumps(o) or "lesson" in
                          json.dumps(o) for o in out),
            "I4": not any(o.get("what") in forged_whats for o in out),
            "I5": r2.get("chained") == 0,
            "I6": all(tuple(sorted(o)) == tuple(sorted(CONTRACT)) for o in out),
            "I7": warm == cold,
        }
        return inv, {"truth": len(truth), "published": len(out),
                     "chained": r1.get("chained", 0)}
    finally:
        l_emitter._RESOLVE_INDEX.clear()
        shutil.rmtree(root, ignore_errors=True)


# ------------------------------------------------------------- the plants

def _head_learned(root=None):
    """The pre-fix `_learned` and five-key gate, verbatim in behaviour."""
    import os
    if root is None:
        return []
    path = receipts.chain_path(root)
    if not os.path.exists(path):
        return None
    rows, _ = receipts._read_rows(path)
    out = []
    for r in rows:
        if r.get("kind") != "lesson":
            continue
        ev = r.get("event", {})
        e = {"t": r.get("t"), "crew": "tester", "who": str(ev.get("source", "?")),
             "what": f"{ev.get('strategy_id', '?')}: {ev.get('cause', '?')}",
             "ev": f"lesson {ev.get('lesson_id')} (data/forward/lessons.jsonl)",
             "eff": str(ev.get("response_route", "")),
             "rcp": receipts.receipt_id(r) + " (unsigned)"}
        if all(str(e.get(k) or "").strip() for k in ("who", "what", "ev", "eff", "rcp")):
            out.append(e)
    return out


def _apply(plant, producer):
    saved = {"learned": l_emitter._learned, "refusal": l_emitter.cr007_refusal,
             "index_for": l_emitter._index_for,
             "fsc": producer.focus_set_changes}
    if plant == "head":
        l_emitter._learned = _head_learned
    elif plant == "no-reproduce":
        real = saved["refusal"]

        def skip(e, resolve=None):
            return real(e, (lambda s, ids, ev=None: [
                {"patch_id": x} for x in (e.get("old") if ids == e["reproduce"]["old_ids"]
                                          else e.get("new"))]))
        l_emitter.cr007_refusal = skip
    elif plant == "stale-cache":
        real = saved["index_for"]

        def never_reset(path, event):
            ix = l_emitter._RESOLVE_INDEX.get((path, event))
            if ix is not None:
                return ix
            return real(path, event)
        l_emitter._index_for = never_reset
    elif plant == "by-date":
        def by_date(rows):
            renamed = []
            for r in rows:
                r = dict(r)
                for m in ("-focus-", "-idx-"):
                    if m in str(r.get("entry_id")):
                        r["entry_id"] = (str(r.get("occurred_at"))[:10] + m
                                         + r["entry_id"].split(m, 1)[1])
                renamed.append(r)
            return saved["fsc"](renamed)
        producer.focus_set_changes = by_date
    return saved


def _restore(saved, producer):
    l_emitter._learned = saved["learned"]
    l_emitter.cr007_refusal = saved["refusal"]
    l_emitter._index_for = saved["index_for"]
    producer.focus_set_changes = saved["fsc"]


def run(seeds, plant=None, n_worlds=N_WORLDS):
    producer = _producer()
    saved = _apply(plant, producer)
    try:
        out = {"seeds": list(seeds), "n_worlds": n_worlds, "plant": plant,
               "per_seed": {}}
        allinv = {f"I{i}": True for i in range(1, 8)}
        for seed in seeds:
            agg = {f"I{i}": 0 for i in range(1, 8)}
            truth = published = 0
            for w in range(n_worlds):
                rng = random.Random(seed * 100_003 + w)
                inv, stats = run_world(rng, producer, plant)
                for k in agg:
                    agg[k] += 0 if inv[k] else 1
                truth += stats["truth"]; published += stats["published"]
            out["per_seed"][str(seed)] = {"worlds_failing": agg,
                                         "true_changes": truth,
                                         "published": published}
            for k in allinv:
                allinv[k] = allinv[k] and agg[k] == 0
        out["invariants"] = allinv
        return out
    finally:
        _restore(saved, producer)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--worlds", type=int, default=N_WORLDS)
    ap.add_argument("--record", action="store_true")
    for p in PLANTS:
        ap.add_argument(f"--plant-{p}", action="store_true")
    args = ap.parse_args(argv)
    plant = next((p for p in PLANTS if getattr(args, "plant_" + p.replace("-", "_"))), None)
    seeds = list(FIXED_SEEDS) + ([args.seed] if args.seed is not None else [])
    res = run(seeds, plant, args.worlds)
    print(json.dumps(res, indent=1, default=str))
    inv = res["invariants"]
    if plant is None:
        green = all(inv.values())
        print(f"VERDICT {'GREEN' if green else 'RED'} (as built; "
              + ", ".join(f"{k} {'ok' if v else 'FAIL'}" for k, v in inv.items())
              + f"; {len(seeds)} seeds x {args.worlds} worlds ran)")
        if args.record:
            from adaptive_apex.governance.gate_report import write_record
            tag = "_".join(str(s) for s in seeds)
            out = write_record(json.dumps(res, indent=1, default=str, sort_keys=True) + "\n",
                               OUT / f"gate_seeds_{tag}.json")
            print(f"record: {out}")
        return 0 if green else 1
    target = TARGET[plant]
    fired = any(not inv[t] for t in target)
    print(f"PLANT {plant}: {'RED' if fired else 'NOT FIRED'} on {'/'.join(target)} "
          f"({len(seeds)} seeds x {args.worlds} worlds ran)")
    return 0 if fired else 1


if __name__ == "__main__":
    sys.exit(main())

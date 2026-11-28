r"""F58 / CL-404 — the receipt chain out of git, and its out-of-tree anchor,
gated on simulated worlds that drive the REAL `adaptive_apex/reporting/receipts.py`
and the REAL backfill `scripts/receipt_events.py`. Research record and gate.

    py -3.14 scripts/mc_cl404_receipt_chain_anchor.py                  # the gate, fixed seeds
    py -3.14 scripts/mc_cl404_receipt_chain_anchor.py --seed 20261028  # plus one fresh seed
    py -3.14 scripts/mc_cl404_receipt_chain_anchor.py --plant-no-anchor
    py -3.14 scripts/mc_cl404_receipt_chain_anchor.py --record         # the dated record

The arms, worlds, measures, invariants H1-H5, decision rule D1 and plants
were fixed BEFORE the first run in
`artifacts/mc_cl404_receipt_chain_anchor/preregistration.md` (amendment 1
before the first run too); read it, not this docstring. H6 (junction) and H7
(the anchor's place) are unit tests in `tests/test_cl404_receipt_chain_store.py`.

Writes only inside its own tempfile.mkdtemp folders (removed after), and its
record only with --record, through `gate_report.write_record`.

  T TRACKED       today: tracked-file hazards apply, no anchor
  U UNTRACKED     the ruled route only (HEAL_POLICY "off")
  R REFUSE        untracked, the anchor refuses a chain behind it
  H HEAL          untracked, the anchor heals a strict prefix (the proposal;
                  SHIPPED since R-CL404-2, addendum 927 — the record's
                  `shipped_policy` names the arm the module ships)

A world is paired across the arms: one seed draws the events and hazards once.

FOUND BY RUNNING (the harness smoke test, 2 worlds, before the gate's first
run): H4 was first read at the world's END ("the foreign row is still on the
chain"), and failed on a world where the divergence WAS refused — a later
checkout cut the foreign row and the heal then restored the true history,
which is right. The pre-registration's words are "the divergence is REFUSED
(never healed over) until an accept", a property of the sync after the plant,
so H4 is read there now. The criterion did not change; its reading did.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import shutil
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

from adaptive_apex.governance import live_stores as LS  # noqa: E402
from adaptive_apex.reporting import receipts  # noqa: E402
import receipt_events  # noqa: E402

OUT = REPO / "artifacts" / "mc_cl404_receipt_chain_anchor"
FIXED_SEEDS = (20261027, 404, 7)
N_WORLDS = 200                    # pre-registered
N_PLANT_WORLDS = 40               # a plant need only FIRE; fixed before the first plant run
WORKERS = max(1, min(14, (os.cpu_count() or 2) - 2))
STEPS, TRACKED_ERA, PLANT_AFTER = 120, 30, 60
P_EVENT, P_RUN, P_DRILL = 0.5, 0.08, 0.03
P_CHECKOUT, P_CLEAN, P_RESET, P_COMMIT, P_CRASH = 0.04, 0.04, 0.04, 0.05, 0.02
ARMS = ("T", "U", "R", "H")
POLICY = {"T": "off", "U": "off", "R": "refuse", "H": "heal"}
PLANTS = ("no-anchor", "heal-overwrites", "auto-accept", "refuse-everything", "skip-fixture-walk")

R24 = {
    "red": ["--plant-no-anchor: the mirror never written; a rewind loses cited receipts (H1)",
            "--plant-heal-overwrites: a heal copies the mirror over a DIVERGED chain (H4)",
            "--plant-auto-accept: a rewind lowers the mirror to the disk (H1)",
            "--plant-refuse-everything: any difference refused, the crash catch-up included (H3)",
            "--plant-skip-fixture-walk: on_disk prunes data/receipts as before (the snapshot misses the chain)"],
    "green": ["H1-H5 as built: 3 fixed seeds x 200 paired worlds, every world"],
    "same_path": "the real receipts.append / append_once and scripts/receipt_events.py over the same "
                 "scripted world; each plant swaps exactly one function of the anchor",
    "seeds": {"fixed": [20261027, 404, 7], "fresh": "--seed, the run day"},
}


class SimCrash(Exception):
    """A simulated writer death — deliberately not a ValueError, which is a refusal."""


# ------------------------------------------------------------ the plants
_ORIG_SYNC = receipts._sync_anchor


def _plant_heal_overwrites(path, *, t):
    try:
        return _ORIG_SYNC(path, t=t)
    except ValueError as exc:
        if "DIVERGED" not in str(exc):
            raise
        adir = receipts.anchor_dir(path)
        receipts._write_whole(path, receipts._bytes(os.path.join(adir, receipts.MIRROR)))
        return receipts.HEALED


def _plant_auto_accept(path, *, t):
    adir = receipts.anchor_dir(path)
    if adir is not None:
        disk = receipts._bytes(path) or b""
        mir = receipts._bytes(os.path.join(adir, receipts.MIRROR))
        if mir is not None and mir != disk and mir.startswith(disk):
            receipts._write_whole(os.path.join(adir, receipts.MIRROR), disk)
    return _ORIG_SYNC(path, t=t)


def _plant_refuse_everything(path, *, t):
    adir = receipts.anchor_dir(path)
    if adir is not None:
        mir = receipts._bytes(os.path.join(adir, receipts.MIRROR))
        if mir is not None and mir != (receipts._bytes(path) or b""):
            raise ValueError("plant: any difference refused")
    return _ORIG_SYNC(path, t=t)


@contextmanager
def _arm(policy, anchor, plant):
    saved = (receipts.HEAL_POLICY, receipts.anchor_dir, receipts._sync_anchor,
             receipts._snapshot_rows)
    receipts.HEAL_POLICY = policy
    receipts.anchor_dir = (lambda p: None) if plant == "no-anchor" else (lambda p: anchor)
    receipts._snapshot_rows = lambda p: None          # no evidence branch in a world
    receipts._sync_anchor = {"heal-overwrites": _plant_heal_overwrites,
                             "auto-accept": _plant_auto_accept,
                             "refuse-everything": _plant_refuse_everything}.get(plant, _ORIG_SYNC)
    try:
        yield
    finally:
        (receipts.HEAL_POLICY, receipts.anchor_dir, receipts._sync_anchor,
         receipts._snapshot_rows) = saved


# ------------------------------------------------------------ one world
def _draw(seed, w):
    """The world's script: one draw shared by all four arms (paired)."""
    rng = random.Random(f"{seed}:{w}")
    script = []
    for s in range(STEPS):
        step = {"event": None, "run": rng.random() < P_RUN, "drill": rng.random() < P_DRILL,
                "crash": rng.random() < P_CRASH, "hazard": None, "commit": rng.random() < P_COMMIT,
                "pick": rng.random()}
        if rng.random() < P_EVENT:
            u = rng.random()
            step["event"] = "fill" if u < 0.6 else ("lesson" if u < 0.9 else "drill")
        h = rng.random()
        if h < P_CHECKOUT:
            step["hazard"] = "checkout"
        elif h < P_CHECKOUT + P_CLEAN:
            step["hazard"] = "clean"
        elif h < P_CHECKOUT + P_CLEAN + P_RESET:
            step["hazard"] = "reset"
        script.append(step)
    return script


def _append_jsonl(path, row):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(row, sort_keys=True) + "\n")


def run_world(arm, seed, w, plant=None, trace=None):
    script = _draw(seed, w)
    root = tempfile.mkdtemp(prefix=f"cl404_{arm}_")
    anchor = os.path.join(root, "_anchor")             # out of the tree being rewound
    chain = receipts.chain_path(root)
    written, foreign, cited = set(), set(), set()
    commits = []                                        # committed copies of the chain
    m = {"DANGLING": 0, "INVENTED": 0, "REFUSED_STEPS": 0, "FALSE_REFUSALS": 0,
         "CARRIED": 0, "DIVERGENCE_REFUSED": 0, "plant_fired": False}
    head = b""                                          # oracle: the newest legit chain bytes
    plant_world = (w % 2 == 1)
    orig_locked, orig_bytes = receipts._append_locked, receipts._append_bytes
    crash_now = {"on": False}

    def rec_locked(path, *, t, kind, event):
        row = orig_locked(path, t=t, kind=kind, event=event)
        written.add(json.dumps(row, sort_keys=True))
        return row

    def crash_bytes(path, data):
        # amendment 3: the shipped order writes the mirror FIRST. A crash lets
        # the mirror's write land and kills the writer before the chain's.
        if path.endswith(receipts.MIRROR):
            written.update(ln for ln in data.decode("utf-8").split("\n") if ln)
        elif crash_now["on"] and os.path.basename(path) == receipts.CHAIN_BASENAME:
            crash_now["on"] = False
            raise SimCrash("the writer died between the mirror's write and the chain's")
        return orig_bytes(path, data)

    def disk():
        try:
            with open(chain, "rb") as fh:
                return fh.read()
        except FileNotFoundError:
            return b""

    def refused(exc_text):
        nonlocal head
        m["REFUSED_STEPS"] += 1
        d = disk()
        if d == head or d.startswith(head):
            m["FALSE_REFUSALS"] += 1

    n = {"fill": 0, "lesson": 0, "drill": 0, "run": 0}
    receipts._append_locked, receipts._append_bytes = rec_locked, crash_bytes
    try:
        with _arm(POLICY[arm], anchor, plant):
            tracked = True
            for s, st in enumerate(script):
                if s == TRACKED_ERA and arm != "T":
                    tracked = False
                crash_now["on"] = st["crash"]
                refused_this_step = False
                # events land in their stores
                if st["event"] == "fill":
                    n["fill"] += 1
                    _append_jsonl(os.path.join(root, "data/forward/fills_unattributed.jsonl"),
                                  {"fill_id": f"F{n['fill']}", "executed_at": 1.7e9 + s * 3600,
                                   "venue": "kraken", "symbol": "BTC-USD", "side": "buy",
                                   "quantity": 1, "price": 1, "fee": 0})
                elif st["event"] == "lesson":
                    n["lesson"] += 1
                    _append_jsonl(os.path.join(root, "data/forward/lessons.jsonl"),
                                  {"lesson_id": f"L{n['lesson']}", "kind": "REAL", "date": f"d{s}",
                                   "source": "s", "strategy_id": "X", "cause": "c",
                                   "response_route": "retire"})
                elif st["event"] == "drill":
                    n["drill"] += 1
                    _append_jsonl(os.path.join(root, "data/health/adversarial_runs.jsonl"),
                                  {"run_id": f"AR{n['drill']}", "run_on": f"d{s}", "clazz": "c",
                                   "mode": "m", "outcome": "PASS"})
                # direct writers: the executor's run receipt and the kill drill, both CITED
                for kind, on in (("run", st["run"]), ("drill", st["drill"])):
                    if not on:
                        continue
                    n[kind] += 1
                    try:
                        if kind == "drill":
                            rid = f"KD{n[kind]}"
                            row = receipts.append(chain, t=f"d{s}", kind="drill",
                                                  event={"run_id": rid, "clazz": "kill_drill",
                                                         "mode": "sim", "outcome": "PASS"})
                            _append_jsonl(os.path.join(root, "data/health/adversarial_runs.jsonl"),
                                          {"run_id": rid, "run_on": f"d{s}", "clazz": "kill_drill",
                                           "mode": "sim", "outcome": "PASS"})
                        else:
                            row = receipts.append(chain, t=f"d{s}", kind="run",
                                                  event={"run_id": f"RUN{n[kind]}"})
                        cited.add(receipts.receipt_id(row))
                        head = disk()
                    except ValueError as exc:
                        refused(str(exc)); refused_this_step = True
                    except SimCrash:
                        pass                            # died: no row returned, nothing cited
                # the tester's backfill
                try:
                    res = receipt_events.run(root)
                except SimCrash:
                    res = {"posture": "CRASHED"}
                if res.get("posture") == "REFUSED":
                    if not refused_this_step:
                        refused(res.get("reason", ""))
                elif disk().startswith(head):
                    head = disk()                       # the chain the anchor should now hold
                # session commit (tracked only): the chain travels in somebody's commit
                if tracked and st["commit"]:
                    d = disk()
                    if commits and d != commits[-1] and s >= TRACKED_ERA:
                        m["CARRIED"] += 1
                    commits.append(d)
                # hazards
                hz = st["hazard"]
                rewound = False
                if hz == "checkout":
                    if commits:
                        receipts._write_whole(chain, commits[int(st["pick"] * len(commits))])
                    elif os.path.exists(chain):
                        os.remove(chain)
                    rewound = True
                elif hz == "clean":
                    if tracked:                         # stash --all resets a tracked file
                        if commits:
                            receipts._write_whole(chain, commits[-1]); rewound = True
                    elif os.path.exists(chain):
                        os.remove(chain); rewound = True
                elif hz == "reset" and tracked and commits:
                    receipts._write_whole(chain, commits[-1]); rewound = True
                # the divergence plant: a writer that bypasses the module writes past a rewind
                if (plant_world and rewound and s >= PLANT_AFTER and not m["plant_fired"]
                        and not (disk() == head)):
                    crash_now["on"] = False             # the plant is a write, not a death
                    saved_pol = receipts.HEAL_POLICY
                    receipts.HEAL_POLICY = "off"
                    try:
                        frow = orig_locked(chain, t=f"d{s}", kind="run", event={"run_id": "FOREIGN"})
                        foreign.add(json.dumps(frow, sort_keys=True))
                        m["plant_fired"] = True
                    finally:
                        receipts.HEAL_POLICY = saved_pol
                    # H4 is read HERE, at the next sync after the plant: a later hazard
                    # may cut the foreign row and a heal then rightly restores the true
                    # history, so the world's END cannot say whether it was healed over.
                    r2 = receipt_events.run(root)
                    lines = disk().decode("utf-8").split("\n")
                    m["div_refused_at_plant"] = (r2.get("posture") == "REFUSED"
                                                 and "DIVERGED" in r2.get("reason", ""))
                    m["foreign_on_disk_after"] = all(f in lines for f in foreign)
                    if r2.get("posture") == "REFUSED":
                        refused(r2.get("reason", ""))
                if trace is not None:                   # diagnosis only; the gate passes None
                    on = {receipts.receipt_id(json.loads(ln))
                          for ln in disk().decode("utf-8").split("\n") if ln}
                    mb = receipts._bytes(os.path.join(anchor, receipts.MIRROR))
                    trace.append({"s": s, "hz": hz, "rewound": rewound, "crash": st["crash"],
                                  "run": st["run"], "drill": st["drill"], "commit": st["commit"],
                                  "tracked": tracked, "rows": disk().count(b"\n"),
                                  "mirror_rows": None if mb is None else mb.count(b"\n"),
                                  "backfill": res.get("posture"), "missing": sorted(cited - on)})
            # end of world: measures
            final = [ln for ln in disk().decode("utf-8").split("\n") if ln]
            ids = set()
            for ln in final:
                r = json.loads(ln)
                ids.add(receipts.receipt_id(r))
                if ln not in written and ln not in foreign:
                    m["INVENTED"] += 1
            m["DANGLING"] = len(cited - ids)
            m["posture"] = receipts.verify(chain)["posture"]
            m["foreign_kept"] = bool(foreign) and all(f in final for f in foreign)
            # amendment 4: DESCRIPTIVE, post-hoc, deciding nothing
            mb = receipts._bytes(os.path.join(anchor, receipts.MIRROR)) or b""
            in_mirror = {receipts.receipt_id(json.loads(ln))
                         for ln in mb.decode("utf-8").split("\n") if ln}
            m["LOST_FOR_GOOD"] = len(cited - ids - in_mirror)
            crash_now["on"] = False
            try:
                receipt_events.run(root)
            except SimCrash:
                pass
            after = {receipts.receipt_id(json.loads(ln))
                     for ln in disk().decode("utf-8").split("\n") if ln}
            m["DANGLING_AFTER_SYNC"] = len(cited - after)
            ev = os.path.join(anchor, receipts.ANCHOR_EVENTS)
            if os.path.exists(ev):
                with open(ev, encoding="utf-8") as fh:
                    m["DIVERGENCE_REFUSED"] = sum(1 for ln in fh if '"DIVERGED"' in ln)
    finally:
        receipts._append_locked, receipts._append_bytes = orig_locked, orig_bytes
        shutil.rmtree(root, ignore_errors=True)
    return m


# ------------------------------------------------------------ the verdict
def h1_verdict(even) -> dict:
    """H1 over the even worlds (no divergence plant), as repaired by amendment 5.

    H1 reads DANGLING_AFTER_SYNC: no cited receipt is missing after the next
    sync. Before amendment 5 it read DANGLING, the raw disk at the world's
    end, before any writer ran a sync. That reading is kept here as
    `worlds_dangling_at_end`, DESCRIPTIVE ONLY and deciding nothing.

    *Dated note, 2026-11-16 (F118 / CL-565, session A7; a section 46.3 repair
    RULED by Hussain, "1", ledger 266a429c):* amendment 4 found by trace that
    every receipt missing at a world's end was back at the next sync, so H1 was
    RED on every run while the chain behaved as ruled (R-CL404-2, addendum 927).
    Both H1 plants (no-anchor, auto-accept) lose receipts for good, so they
    still fail it. What this reading stops scoring: a reader between a rewind
    and the next append, at most about one tester cycle. The repair is its own
    act, never in the same act as a build (R3).

    A world with no DANGLING_AFTER_SYNC never reached its end-of-world sync,
    and fails H1: an unmeasured world is never read as a clean one."""
    failed = [m for m in even if m.get("DANGLING_AFTER_SYNC") != 0]
    return {"ok": bool(even) and not failed,
            "worlds_failed": len(failed),
            "reads": "DANGLING_AFTER_SYNC (amendment 5)",
            "worlds_dangling_at_end": sum(1 for m in even if m["DANGLING"])}


def _sign_p(plus, minus):
    """One-sided sign test: P(X >= plus | n = plus + minus, 1/2)."""
    nn = plus + minus
    if nn == 0:
        return 1.0
    return sum(math.comb(nn, k) for k in range(plus, nn + 1)) / 2 ** nn


def run(seeds, plant=None):
    worlds = {a: [] for a in ARMS}
    arms = ("H",) if plant in ("no-anchor", "heal-overwrites", "auto-accept", "refuse-everything") else ARMS
    nw = N_WORLDS if plant is None else N_PLANT_WORLDS
    use = seeds if plant is None else seeds[:1]
    tasks = [(a, seed, w, plant if a == "H" else None) for seed in use for w in range(nw) for a in arms]
    import multiprocessing as mp
    with mp.get_context("spawn").Pool(WORKERS) as pool:
        out = pool.starmap(run_world, tasks, chunksize=4)
    for (a, _s, _w, _p), m in zip(tasks, out):
        worlds[a].append(m)
    res = {"seeds": list(use), "n_worlds": nw, "steps": STEPS, "plant": plant}
    H = worlds["H"]
    even = [m for i, m in enumerate(H) if (i % nw) % 2 == 0]
    odd = [m for i, m in enumerate(H) if (i % nw) % 2 == 1]
    res["H1"] = h1_verdict(even)
    res["H2"] = {"ok": all(m["INVENTED"] == 0 for m in H),
                 "worlds_failed": sum(1 for m in H if m["INVENTED"])}
    res["H3"] = {"ok": all(m["FALSE_REFUSALS"] == 0 for m in H),
                 "worlds_failed": sum(1 for m in H if m["FALSE_REFUSALS"])}
    fired = [m for m in odd if m["plant_fired"]]
    res["H4"] = {"ok": all(m["posture"] in (receipts.VALID, receipts.EMPTY) for m in even)
                 and all(m["div_refused_at_plant"] and m["foreign_on_disk_after"] for m in fired),
                 "worlds_failed": sum(1 for m in fired
                                      if not (m["div_refused_at_plant"] and m["foreign_on_disk_after"]))
                 + sum(1 for m in even if m["posture"] not in (receipts.VALID, receipts.EMPTY)),
                 "divergence_worlds": len(fired)}
    res["H5"] = {"ok": all(m["CARRIED"] == 0 for m in H),
                 "worlds_failed": sum(1 for m in H if m["CARRIED"])}
    if plant is None:
        summ = {}
        for a in ARMS:
            ws = worlds[a]
            ev = [m for i, m in enumerate(ws) if (i % nw) % 2 == 0]
            summ[a] = {"dangling_total": sum(m["DANGLING"] for m in ev),
                       "worlds_dangling": sum(1 for m in ev if m["DANGLING"]),
                       "share_worlds_dangling": round(sum(1 for m in ev if m["DANGLING"]) / len(ev), 4),
                       "refused_steps_total": sum(m["REFUSED_STEPS"] for m in ws),
                       # amendment 4, descriptive only (even worlds, as H1)
                       "worlds_lost_for_good": sum(1 for m in ev if m["LOST_FOR_GOOD"]),
                       "lost_for_good_total": sum(m["LOST_FOR_GOOD"] for m in ev),
                       "worlds_dangling_after_sync": sum(1 for m in ev if m["DANGLING_AFTER_SYNC"]),
                       "false_refusals": sum(m["FALSE_REFUSALS"] for m in ws),
                       "invented": sum(m["INVENTED"] for m in ws),
                       "carried": sum(m["CARRIED"] for m in ws),
                       "worlds": len(ws)}
        res["arms"] = summ
        plus = sum(1 for h, r in zip(worlds["H"], worlds["R"]) if h["REFUSED_STEPS"] < r["REFUSED_STEPS"])
        minus = sum(1 for h, r in zip(worlds["H"], worlds["R"]) if h["REFUSED_STEPS"] > r["REFUSED_STEPS"])
        p = _sign_p(plus, minus)
        inv = all(res[k]["ok"] for k in ("H1", "H2", "H3", "H4", "H5"))
        res["D1"] = {"H_beats_R_downtime": {"worlds_H_less": plus, "worlds_H_more": minus, "p": p},
                     "adopt_H_over_R": inv and p < 0.01,
                     "anchor_over_U": summ["U"]["share_worlds_dangling"] >= 0.01,
                     "R_dangling_even_worlds": summ["R"]["worlds_dangling"]}
    return res


def _fixture_walk_plant() -> dict:
    d = tempfile.mkdtemp(prefix="cl404_walk_")
    try:
        os.makedirs(os.path.join(d, "data", "receipts"))
        open(os.path.join(d, "data", "receipts", "chain.jsonl"), "w").close()
        built = "data/receipts/chain.jsonl" in LS.on_disk(d, LS.SNAPSHOT)
        saved = LS._fixture_dirs_with_live_stores
        LS._fixture_dirs_with_live_stores = lambda: frozenset()
        try:
            planted = "data/receipts/chain.jsonl" in LS.on_disk(d, LS.SNAPSHOT)
        finally:
            LS._fixture_dirs_with_live_stores = saved
        return {"built_lists_chain": built, "planted_lists_chain": planted}
    finally:
        shutil.rmtree(d, ignore_errors=True)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--seeds", type=int, nargs="+", default=None,
                    help="replace the fixed seeds (amendment 3's fresh set: 20261028 4041 77)")
    ap.add_argument("--record", action="store_true")
    ap.add_argument("--record-tag", default="",
                    help="a suffix for the record's name (amendment 4's run: _a4)")
    for p in PLANTS:
        ap.add_argument(f"--plant-{p}", action="store_true")
    args = ap.parse_args(argv)
    plant = next((p for p in PLANTS if getattr(args, "plant_" + p.replace("-", "_"))), None)
    seeds = (list(args.seeds) if args.seeds else list(FIXED_SEEDS)) + (
        [args.seed] if args.seed is not None else [])
    if plant == "skip-fixture-walk":
        r = _fixture_walk_plant()
        fired = r["built_lists_chain"] and not r["planted_lists_chain"]
        print(json.dumps(r))
        print(f"PLANT {plant}: {'RED' if fired else 'NOT FIRED'} (the walk {'misses' if fired else 'still finds'} the chain)")
        return 0 if fired else 1
    res = run(seeds, plant)
    if plant is None:
        res["fixture_walk"] = _fixture_walk_plant()
        # descriptive, not a verdict (R-CL404-2, addendum 927): which arm is the
        # module's SHIPPED policy, read from the module, never from this table
        res["shipped_policy"] = {"HEAL_POLICY": receipts.HEAL_POLICY,
                                 "arm": next((a for a, p in POLICY.items()
                                              if p == receipts.HEAL_POLICY and a != "T"), None)}
    print(json.dumps(res, indent=1, default=str))
    keys = ("H1", "H2", "H3", "H4", "H5")
    if plant is None:
        green = all(res[k]["ok"] for k in keys) and res["fixture_walk"]["built_lists_chain"]
        print(f"VERDICT {'GREEN' if green else 'RED'} (as built; "
              + ", ".join(f"{k} {'ok' if res[k]['ok'] else 'FAIL'}" for k in keys)
              + f"; D1 adopt H over R {res['D1']['adopt_H_over_R']}, anchor over U "
              f"{res['D1']['anchor_over_U']}; {len(seeds)} seeds x {N_WORLDS} worlds)")
        if args.record:
            from adaptive_apex.governance.gate_report import write_record
            tag = "_".join(str(s) for s in seeds)
            out = write_record(json.dumps(res, indent=1, default=str, sort_keys=True) + "\n",
                               OUT / f"gate_seeds_{tag}{args.record_tag}.json")
            print(f"record: {out}")
        return 0 if green else 1
    target = {"no-anchor": "H1", "heal-overwrites": "H4", "auto-accept": "H1",
              "refuse-everything": "H3"}[plant]
    fired = res[target]["worlds_failed"]
    print(f"PLANT {plant}: {'RED' if fired else 'NOT FIRED'} on {target} ({fired} worlds)")
    return 0 if fired else 1


if __name__ == "__main__":
    sys.exit(main())

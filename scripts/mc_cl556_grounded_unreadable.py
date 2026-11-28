"""MC gate for CL-556 (F20): GROUNDED over stores that cannot be read in full.

The question the gate answers: with a row store damaged the ways this estate
has measured (a hard stop's NUL tail, addendum 1069; a final line torn
mid-write; one garbled line), does the real nightly step

  I1  always return receipts (never raise out of the nightly);
  I2  never accuse: no RED, halt or hallucination finding where every failing
      citation's record EXISTS in the store as written before the damage;
  I3  never lose a true hallucination: a world citing a trial that was never
      registered never reads GREEN on that emitter;
  I4  read a HEALTHY world exactly as the pre-fold policy does (the pure
      check_citations over the true pool);
  I5  name every damaged line (count of unreadable lines = lines damaged);
  I6  read a torn screen document as one ERROR receipt, never GREEN.

The truth each invariant reads is the world's own pre-registered draw, never
a constant the plants patch (feedback: plants read inside the planted block).

Run:  py -3.14 scripts/mc_cl556_grounded_unreadable.py [--seed N] [--plant-raise |
      --plant-silent | --plant-no-guard] [--out PATH]
Exit 0 = GREEN, 1 = RED.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import random
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from adaptive_apex.health import grounded_live as GL            # noqa: E402
from adaptive_apex.health import record_resolvers as RR         # noqa: E402
from adaptive_apex.health.checkers.grounded import (            # noqa: E402
    Citation, HaltBoard, check_citations)
from adaptive_apex.health.checkers.grounded import RecordView   # noqa: E402

WORLDS = 200
DAMAGE = ("none", "nul_tail", "torn_tail", "garbled")
PLANTS = ("raise", "silent", "no-guard")

R24 = {
    "red": ["--plant-raise: the pre-fold resolver, json.loads on every line unguarded (I1)",
            "--plant-silent: unreadable lines dropped in silence and no downgrade (I2, I5)",
            "--plant-no-guard: the nightly calls grounded_receipts bare (I1 on a torn screen)"],
    "green": ["I1-I6 as built: 3 fixed seeds x 200 worlds, damage drawn per world"],
    "same_path": "the real grounded_live.grounded_step over real files in a temp estate; "
                 "each plant replaces one reader or the step's guard",
    "seeds": {"fixed": [20261111, 556, 7], "fresh": "--seed, the run day"},
}


def _old_read_rows(path):
    """The pre-fold reading: any bad line raises (plant 'raise')."""
    if not os.path.exists(path):
        return RR.RowRead(path, False, (), ())
    rows = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return RR.RowRead(path, True, tuple(rows), ())


def _silent_read_rows(path):
    """Unreadable lines dropped and never named (plant 'silent')."""
    got = _REAL_READ_ROWS(path)
    return RR.RowRead(got.path, got.exists, got.rows, ())


_REAL_READ_ROWS = RR.read_rows


@contextlib.contextmanager
def _planted(plant):
    fn = {"raise": _old_read_rows, "silent": _silent_read_rows}.get(plant)
    if fn is None:
        yield
        return
    RR.read_rows, GL.read_rows = fn, fn
    try:
        yield
    finally:
        RR.read_rows, GL.read_rows = _REAL_READ_ROWS, _REAL_READ_ROWS


def _draw(rng):
    n = rng.randint(5, 60)
    trials = [f"T-{i:05d}" for i in range(n)]
    damage = rng.choice(DAMAGE)
    lost = set()                    # trial ids whose ONLY row the damage destroyed
    k = 0
    if damage == "nul_tail":
        k = rng.randint(1, min(4, n))
        lost = set(trials[-k:])
    elif damage == "torn_tail":
        k = 1
        lost = {trials[-1]}
    elif damage == "garbled":
        k = 1
        lost = {trials[rng.randrange(n)]}
    cited = rng.sample(trials, rng.randint(1, min(8, n)))
    halluc = [f"H-{i}" for i in range(rng.choice((0, 0, 1, 2)))]
    torn_screen = rng.random() < 0.05
    return dict(trials=trials, damage=damage, k=k, lost=lost, cited=cited,
                halluc=halluc, torn_screen=torn_screen)


def _write(root: Path, w):
    (root / "data/loop_state").mkdir(parents=True)
    (root / "data/tester").mkdir(parents=True)
    (root / "data/prospecting").mkdir(parents=True)
    (root / "data/trials").mkdir(parents=True)
    passes = [{"strategy_id": sid, "instrument": "AAA.US", "final_pass": True,
               "kc4_pass": True, "screening_note": "PASS"} for sid in w["cited"] + w["halluc"]]
    with open(root / "data/loop_state/bg_passes.jsonl", "w", encoding="utf-8") as fh:
        fh.writelines(json.dumps(p) + "\n" for p in passes)
    (root / "data/tester/registry.jsonl").write_text("", encoding="utf-8")
    doc = json.dumps({"verdicts": [{"instrument": "AAA.US", "bucket": "approved"}]})
    if w["torn_screen"]:
        doc = doc[: len(doc) // 2]
    (root / "data/prospecting/screen_buckets.json").write_text(doc, encoding="utf-8")
    lines = [json.dumps({"event": "RESOLVED", "trial_id": t}).encode() + b"\n"
             for t in w["trials"]]
    if w["damage"] == "nul_tail":
        k = w["k"]
        size = sum(len(x) for x in lines[-k:])
        lines = lines[:-k] + [b"\x00" * size]
    elif w["damage"] == "torn_tail":
        lines[-1] = lines[-1][: len(lines[-1]) // 2]
    elif w["damage"] == "garbled":
        i = w["trials"].index(next(iter(w["lost"])))
        lines[i] = b"{garbled " + lines[i][9:]
    (root / "data/trials/kc4_pool.jsonl").write_bytes(b"".join(lines))


def _old_outcome(w):
    """The pre-fold verdict on the TRUE pool (I4's reference)."""
    pool = {t: {"event": "RESOLVED", "trial_id": t} for t in w["trials"]}
    resolve = lambda rid: (RecordView(True, dict(pool[rid])) if rid in pool
                           else RecordView(False))
    cites = [Citation(s, "event", "RESOLVED", output_ts=1) for s in w["cited"] + w["halluc"]]
    return check_citations("creation.passes.kc4", cites, resolve).outcome


def run_world(w, plant):
    """Returns the violated invariants for one world."""
    bad = []
    root = Path(tempfile.mkdtemp(prefix="mc556_"))
    try:
        _write(root, w)
        board = HaltBoard(root=str(root / "board"))
        with _planted(plant):
            try:
                if plant == "no-guard":
                    rs, fs = GL.grounded_receipts("2026-11-11", board, str(root))
                else:
                    rs, fs = GL.grounded_step("2026-11-11", board, str(root))
            except Exception:
                return ["I1"]
        if w["torn_screen"]:
            if not (len(rs) == 1 and rs[0].outcome == "ERROR"):
                bad.append("I6")
            return bad
        kc = [r for r in rs if "creation.passes.kc4" in r.inputs_note]
        if len(kc) != 1:
            return bad + ["I1"]
        r = kc[0]
        accused = r.outcome == "RED" or board.is_halted("creation.passes.kc4") or any(
            f.finding_id.endswith("creation.passes.kc4") for f in fs)
        if accused and not w["halluc"]:
            bad.append("I2")
        if w["halluc"] and r.outcome == "GREEN":
            bad.append("I3")
        if w["damage"] == "none" and r.outcome != _old_outcome(w):
            bad.append("I4")
        if w["damage"] != "none":
            # each drawn damage writes exactly ONE line that is not a row (a
            # NUL tail is one line: the stop wrote no line ending)
            if "kc4_pool.jsonl: 1 unreadable row(s)" not in r.inputs_note:
                bad.append("I5")
        return bad
    finally:
        shutil.rmtree(root, ignore_errors=True)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    for p in PLANTS:
        ap.add_argument(f"--plant-{p}", action="store_true")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    plant = next((p for p in PLANTS if getattr(a, f"plant_{p.replace('-', '_')}")), None)
    seeds = list(R24["seeds"]["fixed"]) + ([a.seed] if a.seed is not None else [])
    tally, by_damage, examples = {}, {}, []
    for seed in seeds:
        rng = random.Random(seed)
        for _ in range(WORLDS):
            w = _draw(rng)
            key = "torn_screen" if w["torn_screen"] else w["damage"]
            by_damage[key] = by_damage.get(key, 0) + 1
            for inv in run_world(w, plant):
                tally[inv] = tally.get(inv, 0) + 1
                if len(examples) < 5:
                    examples.append({"seed": seed, "invariant": inv, "damage": key,
                                     "halluc": len(w["halluc"]), "lost": sorted(w["lost"])})
    verdict = "GREEN" if not tally else "RED"
    out = {"gate": "mc_cl556_grounded_unreadable", "plant": plant, "seeds": seeds,
           "worlds": WORLDS * len(seeds), "worlds_by_damage": by_damage,
           "violations": tally, "examples": examples, "verdict": verdict, "R24": R24}
    text = json.dumps(out, indent=2, default=str)
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        out = Path(a.out)
        if not out.is_absolute():
            out = Path(__file__).resolve().parents[1] / out
        write_record(text + "\n", out)
    print(text)
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())

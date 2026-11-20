"""F236 / CL-888 gate: five ways to read a research note's SIMULATION leg, and two
landing points, simulated as pre-registered in research/R-CL888-sim-leg-scope.md
("Step 4 - pre-registration", commit 0a5e79bd). Written after that commit;
committed alone before any scored run. Nothing here is built in the estate: the
readers F1, F2 and F2B live in this script only, and the reader W is IMPORTED
from `tools/r24_conformance.py` (its `_SIMULATION`), never copied.

Readers:  W    today's words
          X    a scripts/mc_*.py that exists is named anywhere in the note
          F1   a declared line names an existing gate with a conforming R24
          F2   F1, or a declared planted-run line names an existing test
          F2B  F2, and the gate names the note
Landing:  L_add    reads a note's first commit only
          L_every  reads every commit that touches the note

Things the pre-registration left to this file, fixed here BEFORE any run:
  * The Dirichlet is drawn as normalised gamma variates with shape
    centre_share * 50; a note's class is then drawn from those shares.
  * "Names an unrelated existing gate elsewhere" names a gate of another note
    in the same world, or the world's one shared gate when there is no other.
    It is written in a paragraph of its own, never on a declared line.
  * BORROWED names another note's gate, or the shared gate. The shared gate
    carries a conforming R24 and names no note.
  * PLANNED's gate is absent from the world's tree by construction.
  * WORD writes, with equal chance, the bare word in prose or a peer's world
    count ("4,000 worlds").
  * Off-spec forms are drawn with equal chance among the three the
    pre-registration lists for the class.
  * A refusal "for the line's form" is one whose reason is `no_line` or
    `wrong_kind`.
  * A four-step note's first commit is its marker and its measurement only.
  * An unmarked note's second edit that "removes its leg line" deletes every
    line beginning `**Simulation leg`.
  * P3's SIM population is in-spec SIM notes whose gate has a conforming R24.
    SIM notes whose gate lacks one are reported apart and are refused by design.

Run:  py -3.14 scripts/mc_cl888_sim_leg_readers.py              # the fixed seeds
      py -3.14 scripts/mc_cl888_sim_leg_readers.py --fresh      # one OS-drawn seed, printed
      py -3.14 scripts/mc_cl888_sim_leg_readers.py --seed N
      ... --plant-presence | --plant-anywhere | --plant-add-only
      ... --record PATH   # also publish the run's JSON as a NEW record under artifacts/
Prints one JSON line per seed and PASS or FAIL. Exit 0 only when P1 to P5 hold on
every seed run; a plant is seen when the run FAILS on the criterion it names.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "tools"))

import r24_conformance as r24                                          # noqa: E402

R24 = {
    "red": [
        "--plant-presence: F1 and F2 admit on the declared line's presence; P2 must fail",
        "--plant-anywhere: F1 and F2 fall back to any existing gate named anywhere; P2 must fail",
        "--plant-add-only: L_every reads only the first commit; P5 must fail",
    ],
    "green": ["no plant: P1 to P5 hold on every seed; the BORROWED, F2B, off-spec and no-R24 rates "
              "are reported and are not bars"],
    "same_path": "the same synthetic notes, trees and commit histories, read by the same reader "
                 "functions; a plant changes one branch of F or of L_every and nothing else",
    "seeds": {"fixed": [888, 20261120], "fresh": "--fresh (drawn from the operating system, printed)"},
}

WORLDS = 2000                 # chosen a priori (pre-registration 4.1)
NOTES = 60                    # derived from data: 57 notes added in the two days measured
CONCENTRATION = 50.0          # chosen a priori
CENTRE = {"SIM": 381, "PLANT": 32, "NONE": 24, "WORD": 21, "PLANNED": 1, "BORROWED": 24}
MUST_REFUSE = ("NONE", "WORD", "PLANNED")
P_HEADING = 0.5               # chosen a priori
P_STRAY = 11 / 46             # derived from data (step 1 continued)
P_OFF_SPEC = 0.1              # chosen a priori
P_NO_R24 = 3 / 34             # derived from data
P_NOT_NAMED = 14 / 34         # derived from data
P_MARKED = 11 / 57            # derived from data
P_EDITED = 34 / 57            # derived from data
P_EDIT_DROPS_LINE = 0.1       # chosen a priori
P1_FLOOR = 0.90               # chosen a priori

NO_FILE_FORMS = (             # the five no-file forms measured in the stores at fd0b8887
    "**Simulation leg.** None owed: no figure, threshold or policy moves.",
    "**Simulation leg:** not applicable. No figure, threshold or policy value moves.",
    "**Simulation leg: none run, by design.** Drill step 13 asks for one where a figure moves.",
    "**Simulation leg:** none run. No proposal here moves a figure or threshold.",
    "**Simulation leg.** The measurement above is the simulation: a counterfactual replay.",
)

_SIM_LINE = re.compile(r"^\*\*Simulation leg:\*\*(.*)$", re.M)
_PLANT_LINE = re.compile(r"^\*\*Simulation leg \(planted run\):\*\*(.*)$", re.M)
_ANY_LINE = re.compile(r"^\*\*Simulation leg", re.M)
_PATH = re.compile(r"(scripts/mc_[a-z0-9_]+\.py|tests/test_[A-Za-z0-9_]+\.py)")
_GATE = re.compile(r"scripts/mc_[a-z0-9_]+\.py")
MARKER = "**Four-step: step 1 of 4**"


# ---------------------------------------------------------------- the readers
def read_w(text, tree):
    return bool(r24._SIMULATION.search(text))


def read_x(text, tree):
    return any(g in tree["gates"] for g in _GATE.findall(text))


def read_f(text, tree, note, planted, backref, plant):
    """(admitted, kind, reason). `planted` admits a planted-run line; `backref` asks the gate to
    name the note."""
    reasons = []
    for rest in _SIM_LINE.findall(text):
        if plant == "presence":
            return True, "simulation", "ok"
        m = _PATH.search(rest)
        if not m:
            reasons.append("no_file")
        elif not m.group(1).startswith("scripts/"):
            reasons.append("wrong_kind")
        elif m.group(1) not in tree["gates"]:
            reasons.append("file_missing")
        elif not tree["gates"][m.group(1)]["r24"]:
            reasons.append("no_r24")
        elif backref and note not in tree["gates"][m.group(1)]["names"]:
            reasons.append("not_named")
        else:
            return True, "simulation", "ok"
    for rest in _PLANT_LINE.findall(text):
        if not planted:
            reasons.append("planted_not_admitted")
            continue
        if plant == "presence":
            return True, "planted", "ok"
        m = _PATH.search(rest)
        if not m:
            reasons.append("no_file")
        elif not m.group(1).startswith("tests/"):
            reasons.append("wrong_kind")
        elif m.group(1) not in tree["tests"]:
            reasons.append("file_missing")
        else:
            return True, "planted", "ok"
    if plant == "anywhere" and read_x(text, tree):
        return True, "simulation", "ok"
    return False, None, (reasons[0] if reasons else "no_line")


# ---------------------------------------------------------------- the worlds
def shares(rng):
    total = float(sum(CENTRE.values()))
    g = {k: rng.gammavariate(max(v / total * CONCENTRATION, 1e-9), 1.0) for k, v in CENTRE.items()}
    s = sum(g.values()) or 1.0
    return {k: v / s for k, v in g.items()}


def draw_class(rng, sh):
    u, acc = rng.random(), 0.0
    for k, v in sh.items():
        acc += v
        if u < acc:
            return k
    return "SIM"


def in_spec(rng, head, path):
    p = f"`{path}`" if rng.random() < 0.5 else path
    gap = " " if rng.random() < 0.5 else "  "
    tail = "; fixed and fresh seed, plants RED and twins GREEN." if rng.random() < 0.5 else ""
    return f"{head}{gap}{p}{tail}"


def leg_line(rng, klass, path):
    """(line, in_spec?) for a SIM or PLANT author."""
    plain, planted = "**Simulation leg:**", "**Simulation leg (planted run):**"
    head = plain if klass == "SIM" else planted
    if rng.random() >= P_OFF_SPEC:
        return in_spec(rng, head, path), True
    form = rng.randrange(3)
    if form == 0:                                   # a full stop for the colon
        return f"{head.replace(':**', '.**')} {path}", False
    if form == 1:                                   # the line without bold
        return f"{head.replace('**', '')} {path}", False
    return in_spec(rng, planted if klass == "SIM" else plain, path), False     # the other kind's line


def build_world(rng):
    sh = shares(rng)
    classes = [draw_class(rng, sh) for _ in range(NOTES)]
    tree = {"gates": {"scripts/mc_shared.py": {"r24": True, "names": set()}}, "tests": set()}
    own = {}
    for i, k in enumerate(classes):
        name = f"R-N{i}.md"
        if k == "SIM":
            g = f"scripts/mc_n{i}.py"
            tree["gates"][g] = {"r24": rng.random() >= P_NO_R24,
                                "names": set() if rng.random() < P_NOT_NAMED else {name}}
            own[i] = g
        elif k == "PLANT":
            t = f"tests/test_n{i}.py"
            tree["tests"].add(t)
            own[i] = t
    sim_gates = [own[i] for i, k in enumerate(classes) if k == "SIM"]
    notes = []
    for i, k in enumerate(classes):
        name = f"R-N{i}.md"
        others = [g for g in sim_gates if g != own.get(i)] or ["scripts/mc_shared.py"]
        parts = [f"# {name}", "Measured on this tree: 3 of 9."]
        if rng.random() < P_HEADING:
            parts.append("## Simulation")
        spec = None
        if k in ("SIM", "PLANT"):
            parts.append("The simulation is described below.")
            line, spec = leg_line(rng, k, own[i])
            parts.append(line)
        elif k == "BORROWED":
            parts.append("The simulation is described below.")
            parts.append(in_spec(rng, "**Simulation leg:**", rng.choice(others)))
        elif k == "PLANNED":
            parts.append("The simulation is planned and not yet run.")
            parts.append(in_spec(rng, "**Simulation leg:**", f"scripts/mc_planned_n{i}.py"))
        elif k == "NONE":
            parts.append("No simulation was run.")
            parts.append(rng.choice(NO_FILE_FORMS))
        else:                                       # WORD
            parts.append("The simulation is the argument above." if rng.random() < 0.5
                         else "A peer's simulation covered 4,000 worlds.")
        if rng.random() < P_STRAY:
            parts.append(f"See also `{rng.choice(others)}`, another row's gate.")
        final = "\n\n".join(parts) + "\n"
        # the commit history
        if rng.random() < P_MARKED:
            commits = [f"# {name}\n\n{MARKER}\n\nMeasured on this tree: 3 of 9.\n", final]
        elif rng.random() < P_EDITED:
            if rng.random() < P_EDIT_DROPS_LINE:
                kept = "\n".join(ln for ln in final.split("\n") if not _ANY_LINE.match(ln))
                commits = [final, kept]
            else:
                commits = [final, final]
        else:
            commits = [final]
        notes.append({"name": name, "klass": k, "in_spec": spec, "text": final, "commits": commits,
                      "gate": own.get(i) if k == "SIM" else None})
    return tree, notes


def landing_escapes(notes, tree, plant):
    """(L_add escapes, L_every escapes, notes whose final text F2 refuses)."""
    def f2(text, name):
        return read_f(text, tree, name, True, False, None)[0]

    add = every = bad = 0
    for n in notes:
        final_ok = f2(n["commits"][-1], n["name"])
        if final_ok:
            continue
        bad += 1
        first = n["commits"][0]
        refused_add = r24.four_step_step(first) is None and not f2(first, n["name"])
        read = n["commits"][:1] if plant == "add-only" else n["commits"]
        refused_every = any(r24.four_step_step(c) is None and not f2(c, n["name"]) for c in read)
        add += 0 if refused_add else 1
        every += 0 if refused_every else 1
    return add, every, bad


# ---------------------------------------------------------------- one seed
def run(seed, plant):
    rng = random.Random(seed)
    readers = ("W", "X", "F1", "F2", "F2B")
    seen = {k: 0 for k in CENTRE}
    admit = {r: {k: 0 for k in CENTRE} for r in readers}
    must = {r: 0 for r in readers}
    n_must = 0
    p3 = {"sim": 0, "sim_f1": 0, "sim_f2": 0, "plant": 0, "plant_f1": 0, "plant_f2": 0}
    off = {"n": 0, "refused": 0, "for_form": 0}
    no_r24 = {"n": 0, "refused": 0}
    backref = {"n": 0, "refused": 0}
    planted_kind = 0
    esc = {"add": 0, "every": 0, "final_refused": 0}
    for _ in range(WORLDS):
        tree, notes = build_world(rng)
        for n in notes:
            k, text, name = n["klass"], n["text"], n["name"]
            seen[k] += 1
            got = {"W": read_w(text, tree), "X": read_x(text, tree)}
            f1 = read_f(text, tree, name, False, False, plant)
            f2 = read_f(text, tree, name, True, False, plant)
            f2b = read_f(text, tree, name, True, True, plant)
            got.update(F1=f1[0], F2=f2[0], F2B=f2b[0])
            for r in readers:
                admit[r][k] += got[r]
            if k in MUST_REFUSE:
                n_must += 1
                for r in readers:
                    must[r] += got[r]
            if f2[1] == "planted":
                planted_kind += 1
            if k == "SIM":
                ok_gate = tree["gates"][n["gate"]]["r24"]
                if n["in_spec"] and ok_gate:
                    p3["sim"] += 1
                    p3["sim_f1"] += f1[0]
                    p3["sim_f2"] += f2[0]
                    backref["n"] += 1
                    backref["refused"] += not f2b[0]
                if n["in_spec"] and not ok_gate:
                    no_r24["n"] += 1
                    no_r24["refused"] += not f2[0]
            if k == "PLANT" and n["in_spec"]:
                p3["plant"] += 1
                p3["plant_f1"] += f1[0]
                p3["plant_f2"] += f2[0]
            if k in ("SIM", "PLANT") and n["in_spec"] is False:
                off["n"] += 1
                off["refused"] += not f2[0]
                off["for_form"] += (not f2[0]) and f2[2] in ("no_line", "wrong_kind")
        a, e, b = landing_escapes(notes, tree, plant)
        esc["add"] += a
        esc["every"] += e
        esc["final_refused"] += b

    def rate(a, b):
        return round(a / b, 6) if b else None

    crit = {
        "P1": {"pass": n_must > 0 and must["W"] / n_must >= P1_FLOOR, "W_admits_must_refuse": rate(must["W"], n_must)},
        "P2": {"pass": must["F1"] == 0 and must["F2"] == 0, "F1_admits": must["F1"], "F2_admits": must["F2"]},
        "P3": {"pass": p3["sim"] > 0 and p3["plant"] > 0 and p3["sim_f2"] == p3["sim"]
               and p3["plant_f2"] == p3["plant"] and p3["sim_f1"] == p3["sim"] and p3["plant_f1"] == 0, **p3},
        "P4": {"pass": must["X"] > 0, "X_admits_must_refuse": must["X"], "rate": rate(must["X"], n_must)},
        "P5": {"pass": esc["every"] == 0 and esc["add"] > 0, **esc},
    }
    reported = {
        "notes": sum(seen.values()), "by_class": seen, "must_refuse_notes": n_must,
        "admit_rate_by_reader_and_class": {r: {k: rate(admit[r][k], seen[k]) for k in CENTRE} for r in readers},
        "borrowed_admit_rate": {r: rate(admit[r]["BORROWED"], seen["BORROWED"]) for r in readers},
        "f2b_refuses_honest_sim": rate(backref["refused"], backref["n"]),
        "off_spec": {**off, "refused_rate": rate(off["refused"], off["n"]),
                     "refused_for_the_lines_form": rate(off["for_form"], off["refused"])},
        "sim_gate_without_r24": {**no_r24, "refused_rate": rate(no_r24["refused"], no_r24["n"])},
        "notes_admitted_as_planted_under_f2": planted_kind,
    }
    return {"gate": "mc_cl888_sim_leg_readers", "seed": seed, "plant": plant, "worlds": WORLDS,
            "criteria": crit, "reported": reported, "pass": all(c["pass"] for c in crit.values())}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--fresh", action="store_true")
    ap.add_argument("--record")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--plant-presence", action="store_true")
    g.add_argument("--plant-anywhere", action="store_true")
    g.add_argument("--plant-add-only", action="store_true")
    a = ap.parse_args()
    plant = ("presence" if a.plant_presence else "anywhere" if a.plant_anywhere
             else "add-only" if a.plant_add_only else None)
    seeds = list(a.seed or [])
    if a.fresh:
        seeds.append(int.from_bytes(os.urandom(4), "big"))
    if not seeds:
        seeds = list(R24["seeds"]["fixed"])
    out, bad = [], False
    for s in seeds:
        res = run(s, plant)
        out.append(res)
        bad = bad or not res["pass"]
        print(json.dumps(res, sort_keys=True))
    print("FAIL" if bad else "PASS")
    if a.record:
        from adaptive_apex.governance import gate_report
        print(gate_report.write_report(out, "mc_cl888_sim_leg_readers.json", record=a.record))
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())

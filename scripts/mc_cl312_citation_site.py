"""CL-312 CITATION-SITE — the gate (F20-HEALTH-ESTATE; the wired-reach checker
read a station's NAME in prose as the loop reaching it).

    py -3.14 scripts/mc_cl312_citation_site.py                        # GREEN expected
    py -3.14 scripts/mc_cl312_citation_site.py --plant-text-reach     # must go RED
    py -3.14 scripts/mc_cl312_citation_site.py --plant-contains-string  # must go RED
    py -3.14 scripts/mc_cl312_citation_site.py --plant-no-declared    # must go RED
    py -3.14 scripts/mc_cl312_citation_site.py --plant-first-match    # must go RED
    py -3.14 scripts/mc_cl312_citation_site.py --out artifacts/<folder>/result.json

WORLDS. Each world is one planted repository: a creation spec naming `k`
stations and nodes; a standing loop (`scripts/loop_background.py`) importing
`m` closure modules; `n` modules outside the closure; a tests folder; a
creation ledger with two rows. Every name is DECLARED (its own module under
`adaptive_apex/`) or not, by a draw, and is placed in the closure by none, one
or two of these SITE kinds, drawn independently of the declaration:
  reference   an import of its module from the loop (declared only), an
              identifier use `x = NAME`, a `def NAME` in a closure module, or
              an exact key string `K = "NAME"`;
  prose       a docstring, a comment, or a sentence string containing it.
Outside the closure the same kinds are drawn, so the ORACLE below has every
cell: declared x {reference, prose, both, none in closure} x {test by
reference, test by prose, no test}. The oracle is the pre-registered rule
(research/R-CL312-citation-site.md §0) computed from the world's own draws,
never from the checker's output.

INVARIANTS (every world, every seed; a fail is the world's number)
  I1  a DECLARED name whose only sites in the closure are prose never grades
      WIRED or MEASURED; its row reads reach_basis none and lists those sites
      as prose_in_closure
  I2  a reference site in the closure grades MEASURED with reach_basis
      reference — whatever prose sits beside it, and wherever in the file
  I3  an UNDECLARED name cited in the closure grades MEASURED with
      reach_basis citation, and meta lists it under citation_reached
  I4  every row's grade AND reach_basis equal the oracle's — the whole table,
      ABSENT and TESTED and PRESENT included
  I5  a sentence string that CONTAINS the token in the closure is a citation,
      never a reference (the known limit, pinned in the permissive direction)
  I6  two runs on one seed give the same report digest

PLANTS (R24 — each must go RED on at least one invariant, on the SAME worlds)
  --plant-text-reach       a citation in the closure reaches a DECLARED name —
                           the rule before 2026-10-19 (I1, I4)
  --plant-contains-string  a string that merely contains the token is a
                           reference (I5, I4)
  --plant-no-declared      the declared set is empty, so every name falls to
                           the citation channel (I1, I4)
  --plant-first-match      the scan keeps the FIRST site in file order, not
                           the strongest — the old scan's shape (I2, I4)

REAL LEG (no plant): the live tree under the shipped rule and under the text
rule of before (`grade_all` with flat hits), every grade compared; the twelve
citation-reached names and that each is undeclared; the two stations CL-312
was measured on; the declared names with prose in the closure, LISTED.

R24: the literal below. Scratch worlds under `tempfile`, removed per run,
every file through ONE helper (`_put`); the record through
`gate_report.write_record` (`--out`, never over a committed record).
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as _dt
import hashlib
import json
import os
import random
import shutil
import sys
import tempfile
from pathlib import Path

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.governance import gate_report                     # noqa: E402
from adaptive_apex.health import spec_requirements as sr             # noqa: E402

R24 = {
    "red": ["--plant-text-reach: a citation in the closure reaches a DECLARED name (I1, I4)",
            "--plant-contains-string: a string containing the token is a reference (I5, I4)",
            "--plant-no-declared: the declared set is empty (I1, I4)",
            "--plant-first-match: the first site in file order is kept, not the strongest (I2, I4)"],
    "green": ["the shipped site rule on the same worlds: I1-I6 hold on every world"],
    "same_path": "the same drawn planted repositories graded by the real requirements_report, with one "
                 "rule of the reader substituted",
    "seeds": {"fixed": [7, 312], "fresh": "the run day"},
}

WORLDS = 120
SITE_KINDS = ("import", "ident", "def", "key", "docstring", "comment", "sentence")
REFERENCE = {"import", "ident", "def", "key"}


# ---- one scratch writer -------------------------------------------------------
def _put(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


# ---- worlds --------------------------------------------------------------------
def _draw_world(rng: random.Random, k: int) -> dict:
    names = [f"st{rng.choice('abcdefgh')}{i}{rng.choice('xyz')}_{rng.randint(10, 99)}"
             for i in range(k)]
    cells = []
    for i, name in enumerate(names):
        declared = rng.random() < 0.6
        kinds = list(SITE_KINDS) if declared else [x for x in SITE_KINDS if x != "import"]
        n_in = rng.choice([0, 1, 1, 2])
        in_closure = rng.sample(kinds, n_in)
        n_out = rng.choice([0, 1, 2])
        out_closure = rng.sample([x for x in kinds if x != "import"], n_out)
        test = rng.choice(["none", "reference", "prose", "none"])
        cells.append({"name": name, "kind": "station" if i % 2 else "node", "declared": declared,
                      "in_closure": in_closure, "out_closure": out_closure, "test": test})
    return {"k": k, "cells": cells}


def _site_line(kind: str, name: str, i: int) -> str:
    """No identifier may EMBED the name: the token rule's boundary admits an
    underscore, so `S_<name>` would itself be a reference site."""
    return {
        "ident": f"x{i} = {name}\n",
        "def": f"def {name}():\n    return 1\n",
        "key": f'k{i} = "{name}"\n',
        "docstring": f'"""{name} is applied by another module, not this one."""\n',
        "comment": f"# {name}: see the research note; nothing here calls it\ny{i} = 1\n",
        "sentence": f's{i} = "the {name} module exists and is not wired"\n',
    }[kind]


def _side(name: str) -> int:
    """A deterministic 0/1 from the name (never `hash`, which is salted)."""
    return sum(map(ord, name)) % 2


def _build(world: dict, root: Path) -> None:
    cells = world["cells"]
    stations = [c for c in cells if c["kind"] == "station"]
    nodes = [c for c in cells if c["kind"] == "node"]
    spec = "meta:\n  version: v21\nchecklist_fields_by_station:   # R-EST-3w\n"
    for c in stations:
        spec += f'  {c["name"]}: "[fields]"\n'
    spec += "nodes:\n"
    for c in nodes:
        spec += f'  - id: {c["name"]}\n    label: a node\n    grade: ""\n'
    _put(root / "amos_creation_loop_v21.yaml", spec)
    pkg = root / "adaptive_apex"
    _put(pkg / "__init__.py", "")
    loop = ["from adaptive_apex import c1, c2\n"]
    mods = {"c1": [], "c2": [], "o1": [], "o2": []}
    tests = []
    for i, c in enumerate(cells):
        n = c["name"]
        if c["declared"]:
            _put(pkg / f"{n}.py", "def run():\n    return 1\n")
        for kind in c["in_closure"]:
            if kind == "import":
                loop.append(f"from adaptive_apex.{n} import run as r{i}\n")
            else:
                mods["c1" if _side(n) else "c2"].append(_site_line(kind, n, i))
        for kind in c["out_closure"]:
            mods["o1" if _side(n) else "o2"].append(_site_line(kind, n, i))
        if c["test"] == "reference":
            tests.append(f"def test_{i}():\n    assert {n}\n")
        elif c["test"] == "prose":
            tests.append(f'def test_{i}():\n    """{n} is covered elsewhere."""\n')
    for m, lines in mods.items():
        # a docstring must be the FIRST statement to be one: put prose first,
        # code after, so the first-match plant has something to be first
        doc = [l for l in lines if l.startswith('"""')]
        rest = [l for l in lines if not l.startswith('"""')]
        _put(pkg / f"{m}.py", "".join(doc[:1] + rest + doc[1:]) or "Z = 0\n")
    _put(root / "scripts" / "loop_background.py", "".join(loop))
    _put(root / "tests" / "test_w.py", "".join(tests) or "def test_z():\n    pass\n")
    _put(root / "data" / "loop_state" / "bg_progress.jsonl", '{"a":1}\n{"a":2}\n')


def _oracle(c: dict) -> dict:
    ref_in = any(k in REFERENCE for k in c["in_closure"])
    prose_in = any(k not in REFERENCE for k in c["in_closure"])
    anywhere = bool(c["in_closure"] or c["out_closure"] or c["declared"])
    # DECLARED by the rule: a module stem OR a def/class name anywhere under
    # the code roots — so a `def` placed outside the closure declares it too
    # (the gate's first run read this as the world's own `declared` draw
    # alone and failed I3/I4 on exactly those cells)
    decl = c["declared"] or "def" in c["in_closure"] or "def" in c["out_closure"]
    c = dict(c, declared=decl)
    reached = ref_in or (prose_in and not decl)
    if decl:
        pinned = c["test"] == "reference"
    else:
        pinned = c["test"] != "none"
    # ABSENT is "cited nowhere under the code roots": a name only a test
    # names is ABSENT, whatever the test does (the checker's own order)
    if not anywhere:
        grade = "ABSENT"
    elif reached:
        grade = "MEASURED"
    elif pinned:
        grade = "TESTED"
    else:
        grade = "PRESENT"
    basis = "reference" if ref_in else ("citation" if (prose_in and not c["declared"]) else "none")
    if grade not in ("WIRED", "MEASURED"):
        basis = "none"
    return {"grade": grade, "basis": basis, "prose_only": c["declared"] and prose_in and not ref_in,
            "contains": "sentence" in c["in_closure"] and not ref_in and c["declared"]}


# ---- plants ------------------------------------------------------------------
@contextlib.contextmanager
def plant(name: str):
    saved = {}
    try:
        if name == "text-reach":
            saved["PROSE_REACHES_DECLARED"] = sr.PROSE_REACHES_DECLARED
            sr.PROSE_REACHES_DECLARED = True
        elif name == "contains-string":
            saved["STRING_REFERENCE_RULE"] = sr.STRING_REFERENCE_RULE
            sr.STRING_REFERENCE_RULE = "contains"
        elif name == "no-declared":
            saved["declared_names"] = sr.declared_names
            sr.declared_names = lambda files: set()
        elif name == "first-match":
            saved["scan_sites"] = sr.scan_sites

            def first_match(files, reqs, repo):
                needles = {r.req_id: sr._needles(r) for r in reqs}
                hits = {r.req_id: {"reference": [], "citation": []} for r in reqs}
                for f in files:
                    sites = sorted(sr.file_sites(f), key=lambda s: s[1])
                    rel = f.relative_to(repo).as_posix()
                    for rid, pats in needles.items():
                        for kind, ln, text in sites:
                            if any(p.search(text) for p in pats):
                                hits[rid]["reference" if kind == "reference" else "citation"
                                          ].append(f"{rel}:{ln}")
                                break
                return hits
            sr.scan_sites = first_match
        elif name:
            raise SystemExit(f"unknown plant {name}")
        yield
    finally:
        for k, v in saved.items():
            setattr(sr, k, v)


# ---- one seed ----------------------------------------------------------------
def run_seed(seed: int, worlds: int, run_on: str) -> dict:
    rng = random.Random(seed)
    fails = {f"I{i}": [] for i in range(1, 6)}
    counts = {"cells": 0, "declared": 0, "prose_only": 0, "citation_reached": 0, "reference": 0}
    digest = hashlib.sha256()
    base = Path(tempfile.mkdtemp(prefix="cl312_"))
    try:
        for w in range(worlds):
            world = _draw_world(rng, rng.randint(4, 9))
            root = base / f"w{w}"
            _build(world, root)
            out = root / "out.json"
            _r, _f, meta = sr.requirements_report(run_on, root, out_path=out)
            rows = {r["req_id"].rsplit(".", 1)[1]: r for r in
                    json.loads(out.read_text(encoding="utf-8"))["requirements"]}
            for c in world["cells"]:
                o = _oracle(c)
                row = rows[c["name"]]
                counts["cells"] += 1
                counts["declared"] += c["declared"]
                counts["prose_only"] += o["prose_only"]
                counts["citation_reached"] += o["basis"] == "citation"
                counts["reference"] += o["basis"] == "reference"
                if o["prose_only"]:
                    if row["grade"] in ("WIRED", "MEASURED") or row["reach_basis"] != "none" \
                            or not row["prose_in_closure"]:
                        fails["I1"].append(w)
                if any(k in REFERENCE for k in c["in_closure"]):
                    if row["grade"] != "MEASURED" or row["reach_basis"] != "reference":
                        fails["I2"].append(w)
                if o["basis"] == "citation":
                    if row["grade"] != "MEASURED" or row["reach_basis"] != "citation" \
                            or row["req_id"] not in meta["citation_reached"]:
                        fails["I3"].append(w)
                if row["grade"] != o["grade"] or row["reach_basis"] != o["basis"]:
                    fails["I4"].append(w)
                if o["contains"] and row["reach_basis"] == "reference":
                    fails["I5"].append(w)
                digest.update(f"{w}:{c['name']}:{row['grade']}:{row['reach_basis']}".encode())
    finally:
        shutil.rmtree(base, ignore_errors=True)
    return {"seed": seed, "worlds": worlds, "counts": counts,
            "fails": {k: sorted(set(v)) for k, v in fails.items()},
            "digest": digest.hexdigest()}


def real_leg(run_on: str) -> dict:
    """The live tree under the shipped rule and under the text rule of before."""
    repo = Path(REPO)
    with tempfile.TemporaryDirectory(prefix="cl312_real_") as d:
        out = Path(d) / "sr.json"
        _r, _f, meta = sr.requirements_report(run_on, repo, out_path=out)
        rows = json.loads(out.read_text(encoding="utf-8"))["requirements"]
    reqs, _m = sr.derive_requirements(repo)
    by = {r["req_id"]: r for r in rows}
    # the text rule of before: flat hits over EVERY file (the row's refs are
    # capped at twelve, so they are not the old rule's input)
    code_files, _ = sr._py_files(repo, sr.CODE_ROOTS, exclude=[sr.SELF])
    test_files, _ = sr._py_files(repo, ("tests",),
                                 exclude=[repo / "tests" / "test_health_spec_requirements.py"])
    code_hits = sr.scan_citations(code_files, reqs, repo)
    test_hits = sr.scan_citations(test_files, reqs, repo)
    from adaptive_apex.governance.import_closure import closure as _closure
    entries = [repo / "scripts" / n for n in ("loop_background.py", "loop_tester.py", "t0_parity_run.py",
               "t1_paper_run.py", "t2_live_run.py", "loop_fabric.py", "run_prospecting.py")]
    files, modules = _closure([e for e in entries if e.exists()], repo, follow_subprocesses=False)
    cf = set()
    for f in files:
        try:
            cf.add(f.relative_to(repo.resolve()).as_posix())
        except ValueError:
            pass
    old = {r["req_id"]: r["grade"] for r in sr.grade_all(
        reqs, code_hits=code_hits, test_hits=test_hits, closure=set(modules),
        ledger_rows=meta["ledger_rows"], closure_files=cf)}
    moves = sorted((k, old[k], by[k]["grade"]) for k in old if old[k] != by[k]["grade"])
    cit = meta["citation_reached"]
    return {
        "line": meta["line"], "reach_basis_counts": meta["reach_basis_counts"],
        "citation_reached": cit,
        "citation_reached_all_undeclared": all(by[k]["declared"] is False for k in cit),
        "declared_prose_only_in_closure": meta["declared_prose_only_in_closure"],
        "declared_names": meta["declared_names"],
        "grade_moves_vs_text_rule": moves,
        "stations_cl312_measured_on": {k: (by[k]["grade"], by[k]["reach_basis"], by[k]["declared"])
                                       for k in ("creation.station.regime_weight_test",
                                                 "creation.station.spec_ensemble")},
        "head": meta["head"],
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=WORLDS)
    ap.add_argument("--out")
    ap.add_argument("--no-real", action="store_true")
    for p in ("text-reach", "contains-string", "no-declared", "first-match"):
        ap.add_argument(f"--plant-{p}", action="store_true")
    a = ap.parse_args(argv)
    plants = [p for p in ("text-reach", "contains-string", "no-declared", "first-match")
              if getattr(a, f"plant_{p.replace('-', '_')}")]
    if len(plants) > 1:
        raise SystemExit("one plant at a time")
    run_on = _dt.date.today().isoformat()
    seeds = list(R24["seeds"]["fixed"]) + [int(run_on.replace("-", ""))]
    report = {"gate": "mc_cl312_citation_site", "run_on": run_on, "plant": plants[0] if plants else None,
              "R24": R24, "seeds": []}
    with plant(plants[0] if plants else ""):
        for s in seeds:
            r = run_seed(s, a.worlds, run_on)
            if s == seeds[0]:
                again = run_seed(s, a.worlds, run_on)
                r["I6_same_digest_on_rerun"] = again["digest"] == r["digest"]
            report["seeds"].append(r)
        if not a.no_real and not plants:
            report["real_leg"] = real_leg(run_on)
    failed = sorted({k for r in report["seeds"] for k, v in r["fails"].items() if v}
                    | ({"I6"} if any(r.get("I6_same_digest_on_rerun") is False for r in report["seeds"])
                       else set()))
    plants_ran = 1 if plants else 0
    report["verdict"] = ("RED" if failed else "GREEN") + (
        f" on {len(seeds)} seeds x {a.worlds} worlds; failed invariants {failed}; "
        f"plants run this invocation {plants_ran}")
    text = json.dumps(report, indent=1, sort_keys=True)
    path = gate_report.write_record(text, a.out) if a.out else gate_report.write_report(report, "mc_cl312_citation_site")
    print(report["verdict"])
    for r in report["seeds"]:
        print(f"  seed {r['seed']}: counts {r['counts']} fails {r['fails']}")
    if "real_leg" in report:
        rl = report["real_leg"]
        print(f"  real leg: {rl['reach_basis_counts']}; citation-reached {len(rl['citation_reached'])} "
              f"all undeclared {rl['citation_reached_all_undeclared']}; grade moves vs text rule "
              f"{len(rl['grade_moves_vs_text_rule'])}; stations {rl['stations_cl312_measured_on']}")
    print(f"  written {path}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

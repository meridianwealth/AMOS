"""MC gate for R-CL958-1 (F74 / CL-958, Q1): when the code under a ruled step-4 RESULT gate changes,
how often does the gate's output change while a clause-subset reading (option (e+), the existing
`accepted_reds` route) does not, which a whole-output digest (option (d)) would catch?

Pre-registered in research/R-CL958-1-step4-gates-as-release-gates-four-steps.md, section
"4. Step 4a — pre-registration (committed before the gate script exists)", commit 72e5413c, and its
dated correction 698368af (the release's own export with no junctions; mc_cl946 dropped; list-shaped
clauses), both before this file was committed. Nothing here is shipped: R-CL958-1 is an ASK.

ONE WORLD, every arm the same path: `governance/release.export` of the commit under test (never a
checkout, CL-167; junctions=(), linked to an empty folder, S16/S17); ONE mutant in ONE module the gate imports directly from `adaptive_apex`; the gate
run once in the export through `release_gates._default_runner` with the argv the release builds;
the output read by each arm. REACHED = output or rc differs from the unmutated baseline.

ARMS on REACHED mutants: (e+) flags when the generic fail-closed clause set (every name printed with
a boolean False, plus the last line's first word), the readability, or rc (must be 1) differs;
(d) flags any output or rc difference. MISS = share of REACHED that (e+) does not flag.

DECISION: (e+)+(d) iff pooled MISS >= 0.25 AND missed >= 10; else (e+) stands.

PLANTS on every gate's baseline OUTPUT (never its code): P1 a clause flipped (True -> False in a
read boolean): both arms MUST flag. P2 a number moved (one digit of a non-boolean number): (e+) MUST
NOT, (d) MUST. Twin: the unmutated re-run: neither may flag. Any plant failing voids the run (GATE
UNSOUND, exit 1).

    py -3.14 scripts/mc_rcl958_1_result_gate_detection.py [--seed YYYYMMDD] [--n 20] [--gates a,b]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

R24 = {
    "red": [
        "P1 a clause flipped in a gate's output: (e+) and (d) must both flag it",
        "P2 a number moved in a gate's output: (d) must flag it and (e+) must not",
    ],
    "green": "the unmutated re-run of each gate (the twin): neither arm flags it",
    "same_path": "one git-archive export per run; one mutant in one directly imported module; the gate "
                 "run once through release_gates._default_runner; both arms read that one output",
    "decision": "(e+)+(d) iff pooled MISS >= 0.25 AND at least 10 REACHED mutants missed, read once on "
                "all three seeds; else (e+) stands. A failed plant voids the run (GATE UNSOUND)",
    "seeds": {"fixed": [958, 9581], "fresh": "the run day as YYYYMMDD, passed with --seed; refused if "
                                            "equal to a fixed seed (CL-1004)"},
}
FIXED = (958, 9581)
GATES = ("mc_cl743_final_read", "mc_cl910_fresh_step4", "mc_cl917_reused_symbols", "mc_cl767")
# mc_cl946_verdict_first dropped by the dated correction to 4a (698368af): it reads the live record
MISS_BAR, MISSED_FLOOR = 0.25, 10      # chosen a priori, pre-registration section 4
BUDGET = 300                           # s per mutated run; a hang is REACHED (rc None)

OPERATORS = (
    ("cmp", [(r"<=", "<"), (r">=", ">"), (r"(?<![<>=!])<(?![<=])", "<="), (r"(?<![<>=!-])>(?![>=])", ">="),
             (r"==", "!="), (r"!=", "==")]),
    ("arith", [(r"(?<=\w|\))\s\+\s(?=\w|\()", " - "), (r"(?<=\w|\))\s-\s(?=\w|\()", " + ")]),
    ("int", None),
    ("float", None),
    ("bool", [(r"\band\b", "or"), (r"\bor\b", "and")]),
)


# ----------------------------------------------------------------- reading
BOOL_PAIR = re.compile(r"""['"]?([A-Za-z][\w()./+-]*(?: [A-Za-z][\w()./+-]*)?)['"]?\s*[:=]?\s+(True|False|true|false)\b""")
LIST_CLAUSE = re.compile(r"rule (\d+): [^\n]*? for ([^\n]+)$", re.M)
ARROW = re.compile(r"^([^\n(]{0,80})[^\n]*->\s*(\w+)\s*$", re.M)
BOOL_DICT = re.compile(r"""['"]([^'"]{1,80})['"]\s*:\s*(True|False|true|false)\b""")


def clauses(out: str) -> frozenset:
    """Every name printed with a boolean False, plus the last non-empty line's first word.
    Fail-closed: an output with neither reads {'(unreadable)'}."""
    names = set()
    for m in BOOL_DICT.finditer(out):
        if m.group(2).lower() == "false":
            names.add(m.group(1))
    for m in BOOL_PAIR.finditer(out):
        if m.group(2).lower() == "false":
            names.add(m.group(1).strip("'\" "))
    for m in LIST_CLAUSE.finditer(out):              # "RED: rule 1: ... for a, b, c" (dated correction to 4a)
        names |= {f"rule {m.group(1)}: {x.strip()}" for x in m.group(2).split(",") if x.strip()}
    for m in ARROW.finditer(out):                    # "... -> holds" (dated correction to 4a)
        names.add(f"{m.group(1).strip()} -> {m.group(2)}")
    lines = [l for l in out.strip().splitlines() if l.strip()]
    if lines:
        names.add("VERDICT:" + lines[-1].split()[0])
    return frozenset(names) if names else frozenset({"(unreadable)"})


def arm_e(base, run) -> bool:
    return run["rc"] != 1 or clauses(run["out"]) != clauses(base["out"])


def arm_d(base, run) -> bool:
    return run["rc"] != base["rc"] or run["out"] != base["out"]


# ----------------------------------------------------------------- the world
def export(commit: str, dest: Path, empty: Path) -> None:
    """The release's own export (`governance/release.export`: the commit's bytes and its RELEASE.json
    stamp, as the promotion runs gates), with NO junctions (S16/S17) and linked to an empty folder."""
    import datetime as _dt
    from adaptive_apex.governance import release as REL
    REL.export(REPO, commit, dest, on=_dt.date(2026, 11, 30), junctions=(), link_to=empty)


def direct_modules(root: Path, gate: str) -> list:
    src = (root / "scripts" / f"{gate}.py").read_text(encoding="utf-8")
    mods = set()
    for m in re.finditer(r"^\s*from (adaptive_apex(?:\.\w+)*) import ([\w, ()\n]+?)(?:#.*)?$", src, re.M):
        pkg, names = m.group(1), [n.split(" as ")[0].strip(" ()") for n in m.group(2).split(",")]
        for n in names:
            p = root / Path(*pkg.split(".")) / f"{n}.py"
            if p.exists():
                mods.add(p)
        p = root / Path(*pkg.split(".")).with_suffix(".py")
        if p.exists():
            mods.add(p)
    for m in re.finditer(r"^\s*import (adaptive_apex(?:\.\w+)+)", src, re.M):
        p = root / Path(*m.group(1).split(".")).with_suffix(".py")
        if p.exists():
            mods.add(p)
    return sorted(mods)


def _code_spans(src: str):
    """(start, end) of every code line that is not a comment or inside a docstring (crude, stated)."""
    out, pos, in_doc = [], 0, False
    for line in src.splitlines(keepends=True):
        s = line.strip()
        q = s.count('"""') + s.count("'''")
        if in_doc:
            if q % 2 == 1:
                in_doc = False
        elif q % 2 == 1:
            in_doc = True
        elif s and not s.startswith("#") and q == 0:
            out.append((pos, pos + len(line.split("#")[0])))
        pos += len(line)
    return out


def mutate(src: str, rng: random.Random):
    """One mutant: (new source, description) or None when no site of the drawn operator exists."""
    name, pats = OPERATORS[rng.randrange(len(OPERATORS))]
    sites = []
    for a, b in _code_spans(src):
        seg = src[a:b]
        if name == "int":
            sites += [(a + m.start(), a + m.end(), str(int(m.group()) + rng.choice((-1, 1))))
                      for m in re.finditer(r"(?<![\w.])\d+(?![\w.])", seg)]
        elif name == "float":
            sites += [(a + m.start(), a + m.end(), repr(round(float(m.group()) * 1.1, 6)))
                      for m in re.finditer(r"(?<![\w.])\d+\.\d+(?![\w.])", seg)]
        else:
            for pat, rep in pats:
                sites += [(a + m.start(), a + m.end(), rep) for m in re.finditer(pat, seg)]
    if not sites:
        return None
    s, e, rep = sites[rng.randrange(len(sites))]
    line = src.count("\n", 0, s) + 1
    return src[:s] + rep + src[e:], f"{name} line {line}: {src[s:e]!r} -> {rep!r}"


def argv_for(root: Path, gate: str) -> list:
    src = (root / "scripts" / f"{gate}.py").read_text(encoding="utf-8")
    from adaptive_apex.governance import release_gates as RG
    plan = RG.signal_of(src)                        # the release's own static plan: declared date flags only
    a = [sys.executable, f"scripts/{gate}.py"]
    for f in plan.get("date_flags", []):
        a += [f, "2026-11-30"]                      # a fixed date: the gates' own determinism, never the clock
        break
    return a


def run_gate(root: Path, gate: str, budget: int = BUDGET) -> dict:
    from adaptive_apex.governance import release_gates as RG
    r = RG._default_runner(argv_for(root, gate), str(root), budget)
    return {"rc": r["rc"], "out": r["out"], "seconds": r["seconds"]}


# ----------------------------------------------------------------- plants
def plant_p1(out: str):
    for m in BOOL_DICT.finditer(out):
        if m.group(2) in ("True", "true"):
            return out[:m.start(2)] + ("False" if m.group(2) == "True" else "false") + out[m.end(2):]
    for m in BOOL_PAIR.finditer(out):
        if m.group(2) in ("True", "true"):
            return out[:m.start(2)] + ("False" if m.group(2) == "True" else "false") + out[m.end(2):]
    m = LIST_CLAUSE.search(out)                      # no printed boolean: drop one listed clause item
    if m and "," in m.group(2):
        items = m.group(2).split(",")
        return out[:m.start(2)] + ",".join(items[:-1]) + out[m.end(2):]
    return None


def plant_p2(out: str):
    lines = out.strip().splitlines()
    last = len(out.rstrip()) - len(lines[-1]) if lines else len(out)
    for m in re.finditer(r"\d+\.\d+|\d{2,}", out[:last]):
        d = m.end() - 1
        return out[:d] + str((int(out[d]) + 1) % 10) + out[d + 1:]
    return None


def plants(gate: str, base: dict, twin: dict) -> dict:
    res = {}
    p1 = plant_p1(base["out"])
    p2 = plant_p2(base["out"])
    res["P1"] = p1 is not None and arm_e(base, dict(base, out=p1)) and arm_d(base, dict(base, out=p1))
    res["P2"] = p2 is not None and (not arm_e(base, dict(base, out=p2))) and arm_d(base, dict(base, out=p2))
    res["twin"] = (not arm_e(base, twin)) and (not arm_d(base, twin))
    return res


# ----------------------------------------------------------------- main
def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None, help="the fresh seed: the run day as YYYYMMDD")
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--gates", default=",".join(GATES))
    ap.add_argument("--commit", default="HEAD")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    if a.seed is not None and a.seed in FIXED:
        print(f"REFUSED: the fresh seed {a.seed} equals a fixed seed {list(FIXED)} (CL-1004)")
        return 2
    seeds = list(FIXED) + ([a.seed] if a.seed is not None else [])
    gates = [g for g in a.gates.split(",") if g]
    commit = subprocess.run(["git", "-C", str(REPO), "rev-parse", a.commit], capture_output=True,
                            text=True, check=True).stdout.strip()
    tmp = Path(tempfile.mkdtemp(prefix="rcl958_"))
    root, empty = tmp / "x", tmp / "empty"
    empty.mkdir()
    rows, sound, plant_rows = [], True, {}
    try:
        export(commit, root, empty)
        for g in gates:
            base, twin = run_gate(root, g), run_gate(root, g)
            plant_rows[g] = plants(g, base, twin)
            ok = all(plant_rows[g].values()) and base["rc"] == 1
            sound &= ok
            print(f"{g}: baseline rc {base['rc']} {base['seconds']} s, clauses {sorted(clauses(base['out']))[:6]}"
                  f"{'...' if len(clauses(base['out'])) > 6 else ''}; plants {plant_rows[g]}")
            mods = direct_modules(root, g)
            if not mods:
                print(f"  {g}: no directly imported adaptive_apex module; no mutant drawn")
                continue
            for seed in seeds:
                for k in range(a.n):
                    rng = random.Random(f"{seed}:{g}:{k}")
                    for _try in range(50):
                        p = mods[rng.randrange(len(mods))]
                        src = p.read_text(encoding="utf-8")
                        m = mutate(src, rng)
                        if m is None:
                            continue
                        try:
                            compile(m[0], str(p), "exec")
                        except SyntaxError:
                            continue
                        break
                    else:
                        continue
                    p.write_text(m[0], encoding="utf-8")
                    try:
                        r = run_gate(root, g)
                    finally:
                        p.write_text(src, encoding="utf-8")
                    reached = arm_d(base, r)
                    row = {"gate": g, "seed": seed, "k": k, "module": str(p.relative_to(root)).replace(os.sep, "/"),
                           "mutant": m[1], "rc": r["rc"], "reached": reached,
                           "e_flags": arm_e(base, r) if reached else None, "d_flags": reached}
                    rows.append(row)
                    if reached and not row["e_flags"]:
                        print(f"  MISSED {g} seed {seed} #{k}: {row['module']} {m[1]}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    reached = [r for r in rows if r["reached"]]
    missed = [r for r in reached if not r["e_flags"]]
    per = {}
    for g in gates:
        rg = [r for r in reached if r["gate"] == g]
        per[g] = {"mutants": sum(r["gate"] == g for r in rows), "reached": len(rg),
                  "missed": sum(not r["e_flags"] for r in rg)}
    miss = len(missed) / len(reached) if reached else None
    record = {"gate": "mc_rcl958_1_result_gate_detection", "commit": commit, "seeds": seeds, "n": a.n,
              "R24": R24, "plants": plant_rows, "per_gate": per, "mutants": len(rows),
              "reached": len(reached), "missed": len(missed), "miss": miss, "rows": rows}
    text = json.dumps(record, indent=1, sort_keys=True)
    digest = hashlib.sha1(text.encode()).hexdigest()[:12]
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(text, a.out)
    print("per gate:", json.dumps(per))
    print(f"mutants {len(rows)}, REACHED {len(reached)}, missed by (e+) {len(missed)}, "
          f"MISS {miss if miss is None else round(miss, 4)}; record sha1 {digest}")
    if not sound:
        print("GATE UNSOUND: a plant failed or a baseline is not a RED run; no verdict is read")
        return 1
    if miss is None:
        print("GATE UNSOUND: no REACHED mutant; no verdict is read")
        return 1
    over = miss >= MISS_BAR and len(missed) >= MISSED_FLOOR
    print(f"VERDICT: {'(e+)+(d)' if over else '(e+) stands'} "
          f"(MISS {miss:.4f} vs {MISS_BAR}, missed {len(missed)} vs floor {MISSED_FLOOR})")
    return 0


if __name__ == "__main__":
    sys.exit(main())

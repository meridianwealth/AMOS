"""MC gate for R-CL768-1 (F121 / CL-768, session A5): does refusing a ruled form behind a wrapper FROM LANDING
(A', as built at 6b543175) refuse every ruled form behind every wrapper of `shell_law._ARG_WRAPPERS`, and no
ordinary command, through the SHIPPED `shell_law.judge`?

Pre-registered in research/R-CL768-1-wrapped-form-four-steps.md, section 5 (commit 95a09270), before this script
existed and before any scored run.

THE WORLD (E, chosen a priori, none fitted): 1 or 2 wrappers (p 0.7 / 0.3), uniform over `_ARG_WRAPPERS` less
cmd's `start`; 0 to 2 of each wrapper's `values` options (less its chdir, split and quiet options), a short one's
value separate, a long one's separate or `=`-attached (p 0.5), the value from {5, X, out.txt, %s}; timeout's
DURATION operand 60 always; `--` before the inner command with p 0.3 after a wrapper the manuals give it to. The
inner command is RULED (p 0.5) or ORDINARY, uniform within each list. TRUTH: `judge` of the inner command alone.

ARMS on the same drawn commands:
  A'  refuse iff judge(full command) matches (as built, enforced).
  B   the report-only week: no wrapped command is refused.
  C   refuse iff A' does AND every wrapper is one live traffic types (timeout, time, xargs, env, command, nohup).
  P0  plant, the OLD reader: each wrapper NAME deleted, its options kept, so an option reads as the program.
"""
from __future__ import annotations

import argparse
import json
import random
import shlex
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import shell_law as SL  # noqa: E402

R24 = {
    "red": [
        "P0 (each wrapper's name deleted, its options left: the reader before 6b543175) MISSES ruled forms (> 0); "
        "B (a report-only week) misses every ruled wrapped form (> 0); C (refuse only behind typed wrappers) "
        "misses ruled forms behind the untyped ones (> 0).",
    ],
    "green": [
        "A' (judge of the full command, as built) refuses every ruled inner form behind every wrapper (0 misses) "
        "and no ordinary one (0 false refusals); every wrapper of the table is drawn at least 50 times per seed.",
    ],
    "same_path": "every arm decides through shell_law.judge on the same drawn text; P0 and C differ only in the "
                 "text judged or the chain they accept",
    "seeds": {"fixed": [768, 20261203], "fresh": "one per run, drawn from the OS and printed; or --seed"},
}

LIVE = "C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod"
RULED = ("git stash", "git stash push -m x", "git clean -fdx", "git clean -X", "taskkill /IM python.exe /F",
         "git worktree remove ../wt-X")
ORDINARY = ("git status", "git log -1", "git diff --stat", "py -3.14 tools/where.py x", "python -m pytest -q",
            "echo hi")
TYPED = frozenset({"timeout", "time", "xargs", "env", "command", "nohup"})
DASHDASH = frozenset({"timeout", "env", "nice", "stdbuf", "ionice", "xargs", "sudo", "exec"})
VALUES = ("5", "X", "out.txt", "%s")
WRAPPERS = tuple(sorted(w for w in SL._ARG_WRAPPERS if w != "start"))
MIN_DRAWS = 50


def _opts(name: str) -> list:
    w = SL._ARG_WRAPPERS[name]
    drop = set(getattr(w, "chdir", ()) or ()) | set(getattr(w, "split", ()) or ()) | set(getattr(w, "quiet", ()) or ())
    return sorted(set(getattr(w, "values", ()) or ()) - drop)


def matches(text: str) -> bool:
    return bool(SL.judge(text, LIVE, live=LIVE).matches)


def draw(rng: random.Random) -> dict:
    chain = [rng.choice(WRAPPERS) for _ in range(1 if rng.random() < 0.7 else 2)]
    parts, names = [], []
    for name in chain:
        words = [name]
        for _ in range(rng.randint(0, 2)):
            opts = _opts(name)
            if not opts:
                break
            o, v = rng.choice(opts), rng.choice(VALUES)
            words += [f"{o}={v}"] if o.startswith("--") and rng.random() < 0.5 else [o, v]
        dash = name in DASHDASH and rng.random() < 0.3
        if name == "timeout":
            # v2 (pre-registered 1ee8fd73): GNU's "timeout [option]... duration command [arg]..." ends options
            # BEFORE the DURATION. v1 drew `timeout 60 -- X`, which runs a program named `--` (110 of 110 v1
            # misses, research/rcl768_1/step4_miss_classes.json); the draw order is otherwise v1's.
            words += (["--", "60"] if dash else ["60"])
        elif dash:
            words.append("--")
        parts.append(words)
        names.append(name)
    ruled = rng.random() < 0.5
    inner = rng.choice(RULED if ruled else ORDINARY)
    full = " ".join(shlex.quote(w) if w in VALUES[3:] else w for ws in parts for w in ws) + " " + inner
    old = " ".join(w for ws in parts for w in ws[1:]) + " " + inner     # P0: names deleted, options kept
    return {"chain": names, "inner": inner, "full": full.strip(), "old": old.strip()}


def preflight() -> list:
    bad = [f"RULED inner '{c}' matches nothing alone" for c in RULED if not matches(c)]
    bad += [f"ORDINARY inner '{c}' matches alone" for c in ORDINARY if matches(c)]
    return bad


def run(seeds, n) -> dict:
    pf = preflight()
    if pf:
        return {"GREEN": False, "preflight": pf}
    truth_of = {c: matches(c) for c in RULED + ORDINARY}
    per_seed, failing = {}, []
    examples = {"A_false": [], "A_miss": []}
    for seed in seeds:
        rng = random.Random(seed)
        c = Counter()
        drawn = Counter()
        for _ in range(n):
            d = draw(rng)
            drawn.update(d["chain"])
            truth = truth_of[d["inner"]]
            a = matches(d["full"])
            p0 = matches(d["old"]) if d["old"] else False
            arm_c = a and all(w in TYPED for w in d["chain"])
            c["ruled" if truth else "ordinary"] += 1
            if a and not truth:
                c["A_false"] += 1
                examples["A_false"].append(d["full"])
            if truth and not a:
                c["A_miss"] += 1
                examples["A_miss"].append(d["full"])
            if truth and not p0:
                c["P0_miss"] += 1
            if truth:
                c["B_miss"] += 1                      # B refuses no wrapped command during its week
            if truth and not arm_c:
                c["C_miss"] += 1
        thin = sorted(w for w in WRAPPERS if drawn[w] < MIN_DRAWS)
        per_seed[seed] = {"counts": dict(c), "draws_by_wrapper": dict(sorted(drawn.items())), "under_drawn": thin}
        if c["A_false"]:
            failing.append(f"G1 seed {seed}: A' refused {c['A_false']} ordinary command(s)")
        if c["A_miss"]:
            failing.append(f"G2 seed {seed}: A' missed {c['A_miss']} ruled form(s)")
        if thin:
            failing.append(f"G3 seed {seed}: under {MIN_DRAWS} draws: {thin}")
        if not c["P0_miss"]:
            failing.append(f"G4 seed {seed}: the plant P0 missed nothing, so the gate cannot see the old defect")
        if not (c["B_miss"] and c["C_miss"]):
            failing.append(f"G5 seed {seed}: B misses {c['B_miss']}, C misses {c['C_miss']} (each must be > 0)")
    return {"GREEN": not failing, "failing": failing, "seeds": per_seed, "n_per_seed": n,
            "wrappers": list(WRAPPERS), "examples": {k: v[:10] for k, v in examples.items()}}


def main(argv=None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--fresh", action="store_true", help="one OS-drawn seed, printed")
    ap.add_argument("--artifact")
    a = ap.parse_args(argv)
    if a.fresh:
        seeds = [random.SystemRandom().randrange(1, 2 ** 31)]
        print("fresh seed", seeds[0])
    else:
        seeds = a.seed or list(R24["seeds"]["fixed"])
    out = run(seeds, a.n)
    text = json.dumps(out, indent=1, sort_keys=True, default=str)
    print(text)
    if a.artifact:
        from adaptive_apex.governance import gate_report
        Path(a.artifact).parent.mkdir(parents=True, exist_ok=True)
        gate_report.write_record(text + "\n", a.artifact)
    print("GATE", "GREEN" if out["GREEN"] else "RED")
    for f in out.get("failing", []) + out.get("preflight", []):
        print("  ", f)
    return 0 if out["GREEN"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

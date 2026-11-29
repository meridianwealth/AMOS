"""F150 / CL-708 gate — is the write-before-read trap refused when the source
and destination are one path under two names, and is nothing else refused?

    py -3.14 scripts/mc_cl708_write_trap_alias.py                  # fixed seeds, GREEN or RED
    py -3.14 scripts/mc_cl708_write_trap_alias.py --seed 99        # a fresh seed
    py -3.14 scripts/mc_cl708_write_trap_alias.py --plant-written  # see R24

THE WORLD. Each seed draws N cases. A TRAP is a write and a read of one file
reached through names the text determines, in the shapes the incident of
2026-11-13 15:23 and its neighbours take: a `for` over a literal sequence of
pairs where ONE element pairs a name with itself (inline or through a named
literal, call or `with` form, 1 to 4 elements), an alias chain `q1 = p;
q2 = q1; ...` (depth 1 to 3), a tuple assignment `s, d = p, p`, and two names
bound to one constant. Its TWIN is drawn from the same parameters and is
healthy, and each twin is one way the strict rule must stay quiet: every pair
distinct; pairs CROSSED (`(a, b), (b, a)`: each name meets the other's file
only in another iteration); the alias rebound; names bound to CALLS
(`a = g(); b = g()`); a list of pairs mutated after it was written. Each case
is carried by a Python heredoc or a Write of a `.py` file and judged by
`write_trap.scan_call`, the hook's own call.

INVARIANTS:
  I1 every trap is refused
  I2 no twin is refused

The transcript replay (`research/R-CL708-write-trap-alias.md`: 56,921 calls,
the one new refusal is the incident) is the measurement; this gate covers the
alias shapes the one incident did not happen to use. R1: N = 2,000 a seed,
chosen a priori as in the CL-620 gate (`scripts/mc_f150_write_trap.py`): a
1-in-1,000 miss is seen with probability > 0.86 per seed. Pure: it writes
nothing.
"""
from __future__ import annotations

import argparse
import ast
import random
import sys
from pathlib import Path

ROOT = str(Path(__file__).resolve().parents[1])
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from adaptive_apex.governance import write_trap as WT  # noqa: E402

N = 2000

R24 = {
    "red": [
        "--plant-written: resolve no names (the CL-620 key, the path as written). I1 RED - every "
        "alias trap passes, which proves the resolution, not the world, is what refuses them.",
        "--plant-unpaired: resolve a loop's target names INDEPENDENTLY, each over its own column, "
        "instead of per element. I2 RED - crossed pairs are refused, which proves the rule must "
        "keep a loop's names paired.",
        "--plant-calls-pure: treat every call as a pure path expression. I2 RED - names bound to "
        "two calls of one function are refused, which proves the purity test is load-bearing.",
    ],
    "green": ["the base point: both invariants on the fixed seeds, N = 2,000 a seed"],
    "same_path": ("each twin is drawn from the same parameters as its trap and judged by the same "
                  "write_trap.scan_call; a plant swaps a part of the judge, never the world"),
    "seeds": {"fixed": [20261113, 20261114], "fresh": "--seed, any value; a repeat reproduces exactly"},
}

NAMES = ["h", "m", "wc", "reg", "head", "mine", "base", "tgt"]
FUNCS = ["fix", "apply", "fold", "strike"]


def _rw(r, s, d, fn):
    """A write of `d` whose argument reads `s`, in the call or the `with` form."""
    rmode, wmode = r.choice([('"rb"', '"wb"'), ("", '"w"'), ('"r"', 'mode="w"')])
    rd = f"open({s}, {rmode})" if rmode else f"open({s})"
    if r.random() < 0.5:
        return [f"open({d}, {wmode}).write({fn}({rd}.read()))"]
    return [f"with open({d}, {wmode}) as o:", f"    o.write({fn}({rd}.read()))"]


def _case(r):
    """(head, trap body, twin body): the trap and its twin share every drawn
    parameter but the one that makes two names one file."""
    fn = r.choice(FUNCS)
    a, b, c = r.sample(NAMES, 3)
    head = f"{a}, {b}, {c} = 'x.head', 'x.mine', 'reg.md'\ndef {fn}(t):\n    return t\ndef g():\n    return input()\n"
    shape = r.choice(["loop", "loop_named", "alias", "tuple", "const"])
    if shape in ("loop", "loop_named"):
        k = r.randint(1, 4)
        # five names besides a, b, c: consecutive ones always differ, so every
        # pair below is two files (the first draw of this gate filtered a
        # sample and could leave one name, pairing it with itself in a twin)
        names = [n for n in NAMES if n not in (a, b, c)]
        r.shuffle(names)
        distinct = [(names[i % len(names)], names[(i + 1) % len(names)]) for i in range(k)]
        same = list(distinct)
        same[r.randrange(k)] = (c, c)
        crossed = [(a, b), (b, a)]
        twin_pairs = distinct if r.random() < 0.5 else crossed
        def lit(pairs):
            body = ", ".join(f"({x}, {y})" for x, y in pairs)
            return f"[{body}]" if r.random() < 0.5 else f"({body}{',' if len(pairs) == 1 else ''})"
        src, dst = r.choice([("s", "d"), ("src", "dst"), ("i", "o2")])
        rw = _rw(r, src, dst, fn)
        loop = lambda it: [f"for {src}, {dst} in {it}:"] + ["    " + l for l in rw]
        if shape == "loop_named":
            mut = r.random() < 0.3
            trap = [f"pairs = {lit(same)}"] + loop("pairs")
            if mut:                          # a mutated list is not its literal: twin only
                twin = [f"pairs = {lit(same)}", "pairs.clear()", f"pairs.append(({a}, {b}))"] + loop("pairs")
            else:
                twin = [f"pairs = {lit(twin_pairs)}"] + loop("pairs")
        else:
            trap, twin = loop(lit(same)), loop(lit(twin_pairs))
    elif shape == "alias":
        depth = r.randint(1, 3)
        chain = [f"q1 = {c}"] + [f"q{i + 1} = q{i}" for i in range(1, depth)]
        rw = _rw(r, c, f"q{depth}", fn)
        trap = chain + rw
        twin = (chain + [f"q{depth} = {a}"] + rw) if depth == 1 else (chain[:-1] + [f"q{depth} = {a}"] + rw)
        if depth == 1:                       # q1 bound twice: never resolved
            twin = chain + [f"q1 = {a}"] + rw
    elif shape == "tuple":
        trap = [f"s, d = {c}, {c}"] + _rw(r, "s", "d", fn)
        twin = [f"s, d = {a}, {b}"] + _rw(r, "s", "d", fn)
    else:
        trap = ["u = 'reg.md'", "v = 'reg.md'"] + _rw(r, "u", "v", fn)
        twin = (["u = 'reg.md'", "v = 'reg.bak'"] if r.random() < 0.5
                else ["u = g()", "v = g()"]) + _rw(r, "u", "v", fn)
    return head, "\n".join(trap) + "\n", "\n".join(twin) + "\n"


def _carry(r, head, body):
    src = head + body
    if r.random() < 0.6:
        tag = r.choice(["EOF", "PY"])
        return "Bash", {"command": f"cd /c/x && py -3.14 - <<'{tag}'\n{src}{tag}"}
    return "Write", {"file_path": "C:/s/fold.py", "content": src}


# ---------------------------------------------------------------- the plants
class _Unpair(ast.NodeTransformer):
    """`for a, b in ((x, y), (z, w)):` becomes `for a in (x, z): for b in (y, w):`."""

    def visit_For(self, node):
        self.generic_visit(node)
        t, elems = node.target, WT._seq(node.iter)
        if not isinstance(t, (ast.Tuple, ast.List)) or not elems:
            return node
        cols = []
        for i in range(len(t.elts)):
            col = [WT._seq(e)[i] for e in elems if WT._seq(e) is not None and len(WT._seq(e)) == len(t.elts)]
            cols.append(ast.Tuple(elts=col, ctx=ast.Load()))
        body = node.body
        for name, col in reversed(list(zip(t.elts, cols))):
            body = [ast.For(target=name, iter=col, body=body, orelse=[])]
        return body[0]


def _planted(plant):
    """Swap one part of the judge; return the undo."""
    saved = {k: getattr(WT, k) for k in ("_environments", "_pure")}
    if plant == "written":
        WT._environments = lambda tree: [{}]
    elif plant == "unpaired":
        orig = saved["_environments"]
        import copy
        WT._environments = lambda tree: orig(_Unpair().visit(copy.deepcopy(tree)))
    elif plant == "calls-pure":
        WT._pure = lambda node: True
    return lambda: [setattr(WT, k, v) for k, v in saved.items()]


def run(seed: int, plant=None, n: int = N) -> dict:
    r = random.Random(seed)
    undo = _planted(plant)
    try:
        missed, false, shapes = [], [], {}
        for k in range(n):
            head, trap, twin = _case(r)
            tool, inp = _carry(r, head, trap)
            shapes[tool] = shapes.get(tool, 0) + 1
            if not WT.scan_call(tool, inp):
                missed.append((k, trap.splitlines()[0][:60]))
            ttool, tinp = _carry(r, head, twin)
            if WT.scan_call(ttool, tinp):
                false.append((k, twin.splitlines()[0][:60]))
    finally:
        undo()
    return {"seed": seed, "n": n, "carriers": shapes, "missed": len(missed), "false_refusals": len(false),
            "I1": not missed, "I2": not false, "first_missed": missed[:3], "first_false": false[:3]}


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--n", type=int, default=N)
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--plant-written", action="store_const", const="written", dest="plant")
    g.add_argument("--plant-unpaired", action="store_const", const="unpaired", dest="plant")
    g.add_argument("--plant-calls-pure", action="store_const", const="calls-pure", dest="plant")
    a = ap.parse_args(argv)
    ok = True
    for s in a.seed or R24["seeds"]["fixed"]:
        res = run(s, a.plant, a.n)
        ok = ok and res["I1"] and res["I2"]
        print(res)
    print("GREEN" if ok else "RED", "plant:", a.plant or "none")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

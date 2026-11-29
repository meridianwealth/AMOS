"""F150 / CL-620 gate — does the write-before-read rule refuse every trap and no
quotation of one, over generated worlds?

    py -3.14 scripts/mc_f150_write_trap.py                    # fixed seeds, GREEN or RED
    py -3.14 scripts/mc_f150_write_trap.py --seed 99          # a fresh seed
    py -3.14 scripts/mc_f150_write_trap.py --plant-regex      # see R24

THE WORLD. Each seed draws N calls. A TRAP world is the strict form written the
ways the transcripts show it: a path expression (a name, `os.path.join(...)`,
`Path(name)`), a truncating mode (positional or `mode=`), a read of the same
path (`open(x).read()`, `open(x, "rb").read()`, `Path(x).read_text()`), wrapped
in a helper call, as one statement or a `with` (body or second item), carried
by a Python heredoc, a `-c` argument, a Write of a `.py` file or an Edit
fragment. Its TWIN is drawn from the same parameters and is healthy: either the
same write done safely (read into a variable first), or the trap's exact text
QUOTED — in a string a fix script holds, in a comment, or in a markdown heredoc.

INVARIANTS:
  I1 every trap world is refused (recall 1.0 on the strict form)
  I2 no twin is refused (false refusals 0)

The incident replay over the real transcripts (3 of 3, 0 of 69,273 others) is
the measurement; this gate is the simulation leg: it covers forms the three
incidents did not happen to use. R1: N = 2,000 a seed, chosen a priori so that a
1-in-1,000 miss is seen with probability > 0.86 per seed.
"""
from __future__ import annotations

import argparse
import random
import re
import sys
from pathlib import Path

ROOT = str(Path(__file__).resolve().parents[1])
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from adaptive_apex.governance import write_trap as WT  # noqa: E402

N = 2000

R24 = {
    "red": [
        "--plant-regex: judge with the first, text-pattern detector (the research note's T2 regex) "
        "instead of the syntax tree. I2 RED - quoted twins are refused, which proves the twins "
        "carry the trap's exact text and that the parse, not the twins, is what keeps them quiet.",
        "--plant-no-bodies: read the shell command with heredoc bodies dropped, as the shell law's "
        "own tokenizer does. I1 RED - heredoc traps pass, which proves the rule must read bodies.",
        "--plant-shell-only: judge only Bash calls. I1 RED - Write and Edit traps pass, which "
        "proves the matcher must include the file tools.",
    ],
    "green": ["the base point: both invariants on the fixed seeds, N = 2,000 a seed"],
    "same_path": ("each twin is drawn from the same parameters as its trap and judged by the same "
                  "write_trap.scan_call; a plant swaps the judge or the carrier set, never the world"),
    "seeds": {"fixed": [20261110, 20261111], "fresh": "--seed, any value; a repeat reproduces exactly"},
}

NAMES = ["p", "path", "f", "reg", "target", "p2"]
FUNCS = ["fix", "edit", "disp", "ratchet", "transform"]


def _path_expr(r, v):
    return r.choice([v, f"os.path.join(root, {v})", f"Path({v})"])


def _trap(r):
    v, fn = r.choice(NAMES), r.choice(FUNCS)
    x = _path_expr(r, v)
    wmode = r.choice(['"w"', "'w'", '"wb"', "'w+'", 'mode="w"'])
    enc = r.choice(["", ", encoding='utf-8'", ', encoding="utf-8", newline=""'])
    # the read names the SAME path expression as the write: the rule is strict
    # (first run of this gate read `Path(v)` against `os.path.join(root, v)`,
    # two expressions, and counted the rule's stated limit as 7.5% misses)
    read = r.choice([f"open({x}{enc}).read()", f"open({x}, 'rb').read()", f"Path({x}).read_text()"])
    head = f"import os\nfrom pathlib import Path\nroot = '.'\n{v} = 'a.md'\ndef {fn}(t):\n    return t\n"
    form = r.choice(["call", "with_body", "with_items"])
    if form == "call":
        stmt = f"open({x}, {wmode}{enc}).write({fn}({read}))\n"
        safe = f"_t = {fn}({read})\nopen({x}, {wmode}{enc}).write(_t)\n"
    elif form == "with_body":
        stmt = f"with open({x}, {wmode}{enc}) as fh:\n    fh.write({fn}({read}))\n"
        safe = f"_t = {fn}({read})\nwith open({x}, {wmode}{enc}) as fh:\n    fh.write(_t)\n"
    else:
        rd = f"open({x}{enc})"
        stmt = f"with {rd} as r, open({x}, {wmode}{enc}) as w:\n    w.write({fn}(r.read()))\n"
        safe = f"with {rd} as r:\n    _t = {fn}(r.read())\nwith open({x}, {wmode}{enc}) as w:\n    w.write(_t)\n"
    return head, stmt, safe


def _carry(r, head, body):
    """(tool, tool_input) carrying the Python `head + body`."""
    kind = r.choice(["heredoc", "dash_c", "write", "edit"])
    src = head + body
    if kind == "heredoc":
        tag = r.choice(["EOF", "PY", "PYEOF"])
        return "Bash", {"command": f"cd /c/x && py -3.14 - <<'{tag}'\n{src}{tag}"}
    if kind == "dash_c" and "\n    " not in body:
        one = "; ".join(l for l in src.splitlines() if l and not l.startswith(("def ", "    ")))
        one = one.replace('"', "'")
        return "Bash", {"command": f'python -c "{one}"'}
    if kind == "edit":
        return "Edit", {"file_path": "C:/s/fold.py", "old_string": "pass", "new_string": body}
    return "Write", {"file_path": "C:/s/fold.py", "content": src}


def _quote(r, head, stmt):
    """The trap's exact text, quoted rather than run."""
    first = stmt.splitlines()[0]
    kind = r.choice(["string", "comment", "markdown"])
    if kind == "string":
        lit = repr(stmt)
        return "Bash", {"command": f"py -3.14 - <<'EOF'\ns = open('fold.py').read()\na = {lit}\n"
                                   "t = s.replace(a, '')\nprint(len(t))\nEOF"}
    if kind == "comment":
        return "Write", {"file_path": "C:/s/note.py",
                         "content": head + "".join("# " + l + "\n" for l in stmt.splitlines()) + "x = 1\n"}
    return "Bash", {"command": f"cat > note.md <<'EOF'\nNever `{first}`: it truncates first.\nEOF"}


# ---------------------------------------------------------------- the plants
_RE_W = re.compile(r"open\(\s*(?P<x>[^,()]+?(?:\([^()]*\))?[^,()]*?)\s*,\s*(?:mode\s*=\s*)?[\"'](?:w|wb|w\+|wt)[\"']")


def _regex_judge(tool, inp):
    """The research note's first detector: a text pattern, quotes and all."""
    txt = inp.get("command") or inp.get("content") or inp.get("new_string") or ""
    for m in _RE_W.finditer(txt):
        if re.search(r"open\(\s*" + re.escape(m.group("x").strip()) + r"\s*[,)]", txt[m.end():]) or \
                re.search(re.escape(m.group("x").strip()) + r"\s*\)?\.read", txt[m.end():]):
            return True
    return False


def _no_bodies_judge(tool, inp):
    if tool in ("Bash", "PowerShell"):
        from adaptive_apex.governance.shell_law import _without_bodies
        inp = dict(inp, command=_without_bodies(inp.get("command") or ""))
    return bool(WT.scan_call(tool, inp))


def _judge(plant):
    if plant == "regex":
        return _regex_judge
    if plant == "no-bodies":
        return _no_bodies_judge
    if plant == "shell-only":
        return lambda t, i: t in ("Bash", "PowerShell") and bool(WT.scan_call(t, i))
    return lambda t, i: bool(WT.scan_call(t, i))


def run(seed: int, plant=None, n: int = N) -> dict:
    r = random.Random(seed)
    judge = _judge(plant)
    missed, false, kinds = [], [], {}
    for k in range(n):
        head, stmt, safe = _trap(r)
        tool, inp = _carry(r, head, stmt)
        kinds[tool] = kinds.get(tool, 0) + 1
        if not judge(tool, inp):
            missed.append((k, tool))
        twin = _carry(r, head, safe) if r.random() < 0.5 else _quote(r, head, stmt)
        if judge(*twin):
            false.append((k, twin[0]))
    return {"seed": seed, "n": n, "carriers": kinds, "missed": len(missed), "false_refusals": len(false),
            "I1": not missed, "I2": not false, "first_missed": missed[:3], "first_false": false[:3]}


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--n", type=int, default=N)
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--plant-regex", action="store_const", const="regex", dest="plant")
    g.add_argument("--plant-no-bodies", action="store_const", const="no-bodies", dest="plant")
    g.add_argument("--plant-shell-only", action="store_const", const="shell-only", dest="plant")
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

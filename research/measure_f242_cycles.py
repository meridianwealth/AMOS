r"""F242 / CL-902, read-only: what the cycle naming says on the stores.

    py -3.14 research/measure_f242_cycles.py

Four readings, none of which writes anything (the fourth is at `_oracle_and_mutants`):

  1. the live vault register: its declared cycles, and whether the order the
     built tool computes equals the order the tool at git HEAD computes (the
     build names a cycle and must not move one Order cell);
  2. the register as it stood at vault commit 2c59517e, the bytes on which the
     order test failed on 2026-11-20 with "L28 is ordered before its live
     blocker L32": does the built tool NAME that pair;
  3. the same register one commit after the cell was reworded (vault 99a4e93).

The vault is read through `git show`, never checked out.
"""
from __future__ import annotations

import importlib.util
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import register_order as RO  # noqa: E402

REL = "05-build/open-items.md"


def _git(repo, *args) -> bytes:
    return subprocess.run(["git", "-C", str(repo), *args], check=True,
                          capture_output=True).stdout


def _rows(text: str):
    return RO._parse_lines([b for b, _e in RO.split_lines(text)])[2]


def _head_module(tmp: pathlib.Path):
    src = _git(ROOT, "show", "HEAD:tools/register_order.py")
    path = tmp / "register_order_at_head.py"
    path.write_bytes(src)
    spec = importlib.util.spec_from_file_location("register_order_at_head", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main() -> int:
    vault = RO.DEFAULT_REGISTER.parents[1]
    live = RO.DEFAULT_REGISTER.read_bytes().decode("utf-8")
    rows = _rows(live)
    n_live = sum(1 for r in rows if not r.settled)
    print(f"tree HEAD {_git(ROOT, 'rev-parse', '--short', 'HEAD').decode().strip()}"
          f", vault HEAD {_git(vault, 'rev-parse', '--short', 'HEAD').decode().strip()}")
    print(f"1. live register: {len(rows)} rows, {n_live} live; declared cycles: "
          f"{[c.path for c in RO.declared_cycles(rows)]}")
    with tempfile.TemporaryDirectory() as d:
        head = _head_module(pathlib.Path(d))
        had = hasattr(head, "declared_cycles")
        same = head._orders(_rows(live)) == RO._orders(rows)
    print(f"   tool at git HEAD names cycles: {had}; Order cells equal under "
          f"both: {same}")
    for label, sha in (("2. the failing bytes", "2c59517e"),
                       ("3. after the reword", "99a4e93")):
        text = _git(vault, "show", f"{sha}:{REL}").decode("utf-8")
        old = _rows(text)
        cycles = RO.declared_cycles(old)
        print(f"{label}, vault {sha}: {len(old)} rows; declared cycles: "
              f"{[c.path for c in cycles]}")
        for line in RO.cycle_lines(cycles)[1:-1]:
            print("  " + line)
    _oracle_and_mutants()
    return 0


MUTANTS = {
    "low-link not propagated to the parent":
        ("low[parent] = min(low[parent], low[node])", "pass"),
    "back edge not recorded":
        ("low[node] = min(low[node], index[nxt])", "pass"),
    "a two-row knot dropped":
        ("if len(knot) > 1:", "if len(knot) > 2:"),
}


def _oracle_and_mutants() -> None:
    """4. The detector against plain reachability on random registers, on the
    test's fixed seed and on a FRESH seed (printed), and three broken copies
    of the detector that the same comparison must catch."""
    import random
    import tests.test_register_order_cycles as T

    def disagreements(mod, rng, n, sizes=False):
        bad = knots = 0
        for _ in range(n):
            kw = {"edges": rng.randrange(0, 22)}
            if sizes:
                kw = {"n": rng.randrange(2, 30), "edges": rng.randrange(0, 40)}
            rows = T.random_register(rng, **kw)
            try:
                got = [c.members for c in mod.declared_cycles(rows)]
            except Exception:
                got = None
            knots += bool(got)
            bad += got != T._oracle_knots(rows)
        return bad, knots

    bad, knots = disagreements(RO, random.Random(20261120), 300)
    print(f"4. oracle, fixed seed 20261120: 300 registers, {knots} with a "
          f"knot, {bad} disagreement(s)")
    seed = random.SystemRandom().randrange(10 ** 9)
    bad, knots = disagreements(RO, random.Random(seed), 2000, sizes=True)
    print(f"   oracle, fresh seed {seed}: 2000 registers of 2 to 29 rows, "
          f"{knots} with a knot, {bad} disagreement(s)")
    src = (ROOT / "tools" / "register_order.py").read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory() as d:
        for name, (old, new) in MUTANTS.items():
            assert src.count(old) == 1, name
            path = pathlib.Path(d) / "register_order_mutant.py"
            path.write_text(src.replace(old, new), encoding="utf-8")
            spec = importlib.util.spec_from_file_location("ro_mutant", path)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            bad, _k = disagreements(mod, random.Random(20261120), 300)
            print(f"   mutant, {name}: caught on {bad} of 300")


if __name__ == "__main__":
    raise SystemExit(main())

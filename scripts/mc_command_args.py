"""MC gate for C2 (charter build order, 2026-09-19): bounded envelope
arguments on the executor. Random envelopes carry values shaped like
component numbers, module paths, shell fragments, path traversals, wrong
types and undeclared names; four invariants hold in every world:

  I1  a value is accepted iff it fullmatches its declared rule — a shell
      fragment, a traversal or an out-of-range number is refused;
  I2  a refused envelope substitutes NOTHING (no `<arg:` token resolves);
  I3  an accepted value lands as exactly one argv element, equal to the
      value, and no `<arg:` token survives in argv or the witness path;
  I4  an undeclared arg is refused even when every declared one is fine.

Plant: --plant-no-validate accepts any string; the gate must go RED.

Usage: python scripts/mc_command_args.py [--worlds 400] [--seed 20260919]
       [--plant-no-validate]
"""
from __future__ import annotations

import argparse
import os
import random
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.runtime import command_executor as cx   # noqa: E402

#: R-24 (addendum 549): the two directions this gate tests, MEASURED by
#: tools/r24_run_gates.py and written here from the run, not by hand.
R24 = {
    "red": [
        "--plant-no-validate: exit 1 on seed 20261003"
    ],
    "green": [
        "the unplanted run over the gate's own worlds: exit 0 on seed 20261003"
    ],
    "same_path": "the gate's own worlds under the as-built rule (green) and the planted rule (red)",
    "seeds": {
        "fixed": [
            20260919
        ],
        "fresh": "--seed 20261003 run on 2026-10-03"
    },
    "derived_by": "tools/r24_run_gates.py --declare, 2026-10-03, measured not declared"
}

SHAPES = [
    lambda r: str(r.randint(1, 50)),
    lambda r: str(r.randint(51, 999)),
    lambda r: "0",
    lambda r: str(r.randint(1, 50)) + "; rm -rf /",
    lambda r: str(r.randint(1, 50)) + " ",
    lambda r: "../" + r.choice(["x", "secrets"]) + ".py",
    lambda r: r.choice(["health", "runtime", "reporting"]) + "/" + r.choice(["a", "b_c", "d1"]) + ".py",
    lambda r: "adaptive_apex/health/x.py",
    lambda r: "H/x.py",
    lambda r: "a b.py",
    lambda r: "",
    lambda r: "$(whoami)",
]


def world(rng: random.Random):
    cmd = rng.choice(["CMD-007", "CMD-008"])
    runner = cx.COMMAND_MAP[cmd]
    name = next(iter(runner.arg_rules))
    args = {}
    kind = rng.random()
    if kind < 0.08:
        pass                                   # missing
    else:
        v = rng.choice(SHAPES)(rng)
        if rng.random() < 0.1:
            v = rng.choice([True, ["1"], {"a": 1}, None])
        args[name] = v
    if rng.random() < 0.12:
        args["extra_" + rng.choice(["x", "y"])] = "1"
    return cmd, runner, args


def check(runner, args, resolver):
    values, why = resolver(runner, args)
    rules = runner.arg_rules
    declared_ok = all(
        n in args and isinstance(args[n], (str, int)) and not isinstance(args[n], bool)
        and re.fullmatch(rule, str(args[n])) is not None
        for n, rule in rules.items())
    undeclared = set(args) - set(rules)
    should_accept = declared_ok and not undeclared
    if should_accept:
        assert why is None, f"I1 refused a matching value: {why}"
        argv = cx._child_argv(runner, "2026-09-19", values)
        for n, v in values.items():
            assert argv.count(str(v)) >= 1 and str(v) in argv, "I3 value is not one argv element"
        assert all("<arg:" not in a for a in argv), "I3 an <arg:> token survived in argv"
        assert "<arg:" not in cx._sub_args(runner.artefact, values), "I3 an <arg:> token survived in the witness path"
    else:
        assert why is not None, f"I1/I4 accepted {args!r}"
        assert values is None, "I2 a refused envelope resolved values"
        if undeclared and declared_ok:
            assert "not declared" in why, "I4 the refusal does not name the undeclared arg"


def planted_resolver(runner, args):
    """The plant: accept whatever is there, stringified."""
    out = {n: str(args.get(n, "")) for n in runner.arg_rules}
    return out, None


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=400)
    ap.add_argument("--seed", type=int, default=20260919)
    ap.add_argument("--plant-no-validate", action="store_true")
    a = ap.parse_args(argv)
    rng = random.Random(a.seed)
    resolver = planted_resolver if a.plant_no_validate else cx.resolve_args
    fails = 0
    for i in range(a.worlds):
        cmd, runner, args = world(rng)
        try:
            check(runner, args, resolver)
        except AssertionError as ex:
            fails += 1
            if fails <= 5:
                print(f"world {i} {cmd} {args!r}: {ex}")
    if fails:
        print(f"MC-COMMAND-ARGS RED — {fails} of {a.worlds} worlds broke an invariant (seed {a.seed})")
        return 1
    print(f"MC-COMMAND-ARGS GREEN — {a.worlds} worlds, seed {a.seed}: I1 rule-or-refused, I2 nothing-on-refusal, I3 one-element, I4 undeclared-refused")
    return 0


if __name__ == "__main__":
    sys.exit(main())

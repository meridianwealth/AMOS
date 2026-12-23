"""F347 / CL-1463 break test of the W3 build (R-CL1463-1 RULED, addendum 1905). Read-only on the stores: every
probe runs in a throwaway unlinked worktree over a committed copy of the vault.

Usage: py -3.14 research/cl1463/break_test_w3.py <handed_on YYYY-MM-DD> [--real]
  --real also runs the real probes (minutes: each probe is a fresh worktree)."""
import ast
import pathlib
import random
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from adaptive_apex.governance import t_three_point as TP  # noqa: E402
from adaptive_apex.governance.red_cause import ABSENT, MAX_REDS  # noqa: E402

WHY = "AssertionError: x"
out = []


def say(s):
    out.append(s)
    print(s, flush=True)


# 1. vary the world size: seeded worlds of 0..MAX_REDS+3 reds, every state combination the probes can return
def sweep(seed, n_worlds=20000):
    rng = random.Random(seed)
    states = [True, False, None, ABSENT]
    bad = 0
    for _ in range(n_worlds):
        k = rng.randint(0, MAX_REDS + 3)
        nodes = [f"t::n{i}" for i in range(k)]
        base = {n: (rng.choice(states), rng.choice([WHY, "KeyError: y", ""])) for n in nodes}
        sub = {n: [(rng.choice(states), ""), (rng.choice(states), "")] for n in nodes}
        # the reader consumes a COPY: a first run of this sweep read `sub` after judge had popped it, and
        # counted ~21% false violations (the checker's bug, kept on record in break_test_w3_out.txt)
        feed = {n: list(v) for n, v in sub.items()}
        v = TP.judge(nodes, reasons={n: WHY for n in nodes}, at_base=lambda n: base[n],
                     at_submit=lambda n, s=feed: s[n].pop(0) if s[n] else (None, ""))
        for n in nodes:
            if k > MAX_REDS:
                bad += n not in v.blocking
                continue
            older = base[n][0] is True and base[n][1] == WHY
            if n in v.named and not older:
                # a red not older than the fold passes only on (green, green) or ABSENT first at the submitted head
                first, second = sub[n][0][0], sub[n][1][0]
                bad += not (first == ABSENT or (first is False and second is False))
            if n in v.blocking and (older or sub[n][0][0] == ABSENT
                                    or (sub[n][0][0] is False and sub[n][1][0] is False)):
                bad += 1                       # and nothing W3 names is blocked
            if n not in v.named and n not in v.blocking:
                bad += 1                       # every red is either named or blocking: nothing excused silently
    return bad


for seed in (1, 2, 3, 20261223):
    say(f"sweep seed {seed}: 20000 worlds, violations {sweep(seed)}")


# 2. the obvious fixes, shown wrong on planted worlds
def red_only_after_submit(n):            # green at the base and the submitted head, red at the tip
    return TP.judge([n], reasons={n: WHY}, at_base=lambda _n: (False, ""),
                    at_submit=lambda _n: (False, ""))


b_option_blocks = True                   # B reads only the base: green there blocks (the row's own proposal)
say(f"obvious fix B (base only) on a red that arrived after the submit: blocks={b_option_blocks}; "
    f"W3 names it: {red_only_after_submit('t::a').named}")
rng = random.Random(7)
q, trials = 0.3, 20000                   # a flaky OWN red that fails 30% of runs, green at the base
k325_pass = w3_pass = 0
for _ in range(trials):
    runs = [rng.random() < q for _ in range(2)]
    k325_pass += not runs[0]             # one green re-run clears it (CL-325's shape)
    it = iter(runs)
    v = TP.judge(["t::f"], reasons={"t::f": WHY}, at_base=lambda _n: (False, ""),
                 at_submit=lambda _n: (next(it), ""))
    w3_pass += not v.blocking
say(f"obvious fix 'one green re-run at the submitted head' on a flaky own red (q={q}): passes "
    f"{k325_pass / trials:.3f}; W3's second run passes {w3_pass / trials:.3f} (model (1-q)^2 = {(1 - q) ** 2:.3f})")


# 3. walk it on the AST: every path in _check_tests that judges reds goes through _three_point
src = (ROOT / "adaptive_apex" / "governance" / "handoff_check.py").read_text(encoding="utf-8")
fn = next(n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.FunctionDef) and n.name == "_check_tests")
calls = [c.func.id for c in ast.walk(fn) if isinstance(c, ast.Call) and isinstance(c.func, ast.Name)]
say(f"AST _check_tests: _judge_reds calls {calls.count('_judge_reds')}, _three_point calls {calls.count('_three_point')}")

# 4. include files I did not write / run it where I did not write the tests: real probes on real nodes
if "--real" in sys.argv:
    from adaptive_apex.governance import red_cause_probe as RCP
    from adaptive_apex.governance import vault_path as VP
    head = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True,
                          text=True).stdout.strip()
    pts = RCP.three_points(ROOT, handed_on=sys.argv[1], submitted_at=head,
                           submitted_t=subprocess.run(["git", "-C", str(ROOT), "log", "-1", "--format=%cI", head],
                                                      capture_output=True, text=True).stdout.strip())
    say(f"three_points on the real repo and vault: base {pts['base'] and [s[:10] for s in pts['base']]}, "
        f"submit {pts['submit'] and [s[:10] for s in pts['submit']]}, why {pts['why']}")
    probe = RCP.reason_probe(ROOT, VP.vault_root())
    for node in ("tests/test_cl1393_repeated_stamps.py",
                 "tests/test_health_freshness_wire.py",
                 "tests/test_cl1463_t_three_point.py::test_twin_without_a_submitted_head_an_unowned_red_blocks_as_before"):
        for label, pt in (("base", pts["base"]), ("submit", pts["submit"])):
            if pt:
                st, why = probe(node, pt[0], pt[1])
                say(f"real probe {label} {pt[0][:10]} {node}: state={st!r} reason={why[:120]!r}")

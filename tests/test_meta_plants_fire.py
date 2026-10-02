"""Pins for the gate over the gates — including the two defects it had.

`scripts/mc_meta_plants_fire.py` runs every `mc_*` gate clean and once per
plant, and reports any plant that fails to turn its gate RED. It found two
defects in itself before it found anything about anyone else, and both are
pinned here because both would return silently:

**1. It judged by the printed word rather than the exit code.** The first
spelling searched the whole output for `RED` before checking `GREEN`, on a
comment asserting *"a gate's own verdict word wins over its exit code,
because several print RED and still exit 0 or vice versa"* — never checked.
Gates print RED routinely: in prose, in a column, and while reporting their
own plant results. **Eight gates were reported RED and all eight were
false**, among them `mc_health_visibility`, whose own last line reads
`MC HEALTH-VISIBILITY GREEN`. Measured across five gates: clean exits 0,
planted exits 1, a bad argument exits 2.

**2. Its plant DISCOVERY had the blind spot it exists to hunt.** The first
spelling parsed argparse calls and reported `mc_activity_stamps` as having
NO PLANTS. It has six, declared `"--plant-" + f` over a tuple rather than as
literals — a third style the parser did not know. A tool that reports a
gate as never-tested because it cannot read that gate's declaration style is
the same false negative it was built to find.
"""

import io
import os
import subprocess
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from scripts import mc_meta_plants_fire as meta           # noqa: E402


# ---- 1. the verdict is the EXIT CODE, never the printed word ------------

def _gate(tmp_path, name, body):
    p = tmp_path / name
    io.open(p, "w", encoding="utf-8", newline="\n").write(body)
    return str(p)


def test_a_gate_that_prints_red_but_exits_zero_reads_GREEN(tmp_path):
    """The exact shape of the eight false positives: a gate reporting its
    own plant results, or a column header, while passing."""
    g = _gate(tmp_path, "mc_fake_ok.py",
              "import sys\n"
              "print('PLANT band-0 must go RED when injected')\n"
              "print('MC FAKE GREEN - seed 1, 40 worlds')\n"
              "sys.exit(0)\n")
    v, d = meta.run(g, [], worlds=0, timeout=60)
    assert v == "GREEN", (v, d)


def test_a_gate_that_prints_green_but_exits_one_reads_RED(tmp_path):
    """The inverse: the text must not rescue a failing gate either."""
    g = _gate(tmp_path, "mc_fake_bad.py",
              "import sys\n"
              "print('calibration GREEN on arm N')\n"
              "print('MC RED - 4 of 40 worlds broke an invariant')\n"
              "sys.exit(1)\n")
    v, d = meta.run(g, [], worlds=0, timeout=60)
    assert v == "RED", (v, d)


def test_a_bad_argument_is_BAD_ARG_and_never_a_no_op(tmp_path):
    """A scraped token that is not a real flag is this tool's own noise.
    `mc_asset_class --plant-approx` was reported as a no-op plant; the flag
    belongs to `mc_venue_fee_adapters` and was scraped from a cross
    reference."""
    g = _gate(tmp_path, "mc_fake_args.py",
              "import argparse, sys\n"
              "a = argparse.ArgumentParser()\n"
              "a.add_argument('--plant-real', action='store_true')\n"
              "a.parse_args()\n"
              "sys.exit(0)\n")
    assert meta.run(g, ["--plant-real"], worlds=0, timeout=60)[0] == "GREEN"
    assert meta.run(g, ["--plant-nope"], worlds=0, timeout=60)[0] == "BAD-ARG"


def test_another_exit_code_is_an_error_not_a_verdict(tmp_path):
    g = _gate(tmp_path, "mc_fake_crash.py",
              "import sys\nprint('GREEN')\nsys.exit(7)\n")
    v, d = meta.run(g, [], worlds=0, timeout=60)
    assert v == "ERROR" and "exit 7" in d


def test_a_timeout_is_reported_and_not_counted_as_a_verdict(tmp_path):
    g = _gate(tmp_path, "mc_fake_slow.py",
              "import time\ntime.sleep(30)\n")
    v, _ = meta.run(g, [], worlds=0, timeout=2)
    assert v == "TIMEOUT"


def test_worlds_is_passed_only_where_the_gate_declares_it(tmp_path):
    """It was injected wherever the STRING '--worlds' appeared anywhere,
    which fed it to gates that do not accept it and turned their exit 2 into
    a phantom verdict."""
    takes = _gate(tmp_path, "mc_fake_w.py",
                  "import argparse, sys\n"
                  "a = argparse.ArgumentParser()\n"
                  "a.add_argument('--worlds', type=int, default=1)\n"
                  "sys.exit(0 if a.parse_args().worlds == 40 else 1)\n")
    assert meta.run(takes, [], worlds=40, timeout=60)[0] == "GREEN"
    # mentions --worlds in prose only, and would exit 2 if it were passed
    mentions = _gate(tmp_path, "mc_fake_nw.py",
                     '"""Usage: not --worlds, this gate has none."""\n'
                     "import argparse, sys\n"
                     "argparse.ArgumentParser().parse_args()\n"
                     "sys.exit(0)\n")
    assert meta.run(mentions, [], worlds=40, timeout=60)[0] == "GREEN"


# ---- 2. discovery must read EVERY declaration style --------------------

def test_plants_are_found_however_they_are_declared(tmp_path):
    g = _gate(tmp_path, "mc_fake_decl.py", '''"""Doc mentions --plant-doconly.

  --plant-tabled   described in the usage block
"""
import argparse
PLANTS = ("from_tuple", "second_one")
a = argparse.ArgumentParser()
a.add_argument("--plant-literal", action="store_true")
for f in PLANTS:
    a.add_argument("--plant-" + f.replace("_", "-"), action="store_true")
for f in PLANTS:
    a.add_argument(f"--plant-{f}", action="store_true")
''')
    found = set(meta.plants_of(g))
    for want in ("--plant-literal", "--plant-doconly", "--plant-tabled",
                 "--plant-from-tuple", "--plant-second-one",
                 "--plant-from_tuple"):
        assert want in found, (want, sorted(found))


def test_the_real_gates_plants_are_all_discovered():
    """The regression that started this: `mc_activity_stamps` declares six
    plants with string concatenation and was reported as having none."""
    for name, least in (("mc_activity_stamps.py", 6),
                        ("mc_productive_increment.py", 6),
                        ("mc_lesson_resolution.py", 2),
                        ("mc_allocator_counterfactual.py", 5)):
        path = os.path.join(os.path.dirname(__file__), "..", "scripts", name)
        if not os.path.exists(path):
            pytest.skip(f"{name} absent")
        got = [p for p in meta.plants_of(path) if p != "--plant"]
        assert len(got) >= least, (name, got)


def test_a_bare_plant_token_counts_only_when_it_is_the_only_one(tmp_path):
    only = _gate(tmp_path, "mc_fake_bare.py",
                 "import argparse\n"
                 "argparse.ArgumentParser().add_argument('--plant')\n")
    assert meta.plants_of(only) == ["--plant"]
    both = _gate(tmp_path, "mc_fake_both.py",
                 "import argparse\n"
                 "a = argparse.ArgumentParser()\n"
                 "a.add_argument('--plant-real')\n"
                 "# the word --plant appears here too\n")
    assert meta.plants_of(both) == ["--plant-real"]


def test_the_sweep_excludes_itself():
    """It must not run itself recursively."""
    src = io.open(os.path.join(os.path.dirname(__file__), "..", "scripts",
                               "mc_meta_plants_fire.py"),
                  encoding="utf-8").read()
    assert "meta_plants_fire" in src and 'if "meta_plants_fire" not in g' in src

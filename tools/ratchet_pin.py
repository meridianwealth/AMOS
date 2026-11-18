r"""Measure the fault ratchet at a vault COMMIT, and name what the pin does not see.

    py -3.14 tools/ratchet_pin.py measure            # at the vault HEAD
    py -3.14 tools/ratchet_pin.py measure --commit <sha>
    py -3.14 tools/ratchet_pin.py since              # rows logged since the pin

CL-335 (R-CL335-1, RULED by Hussain 2026-10-20, ledger addendum 819, "adopt
e."). `tests/test_one_register.py` records `UNFOLDED_CL_VAULT`, the vault
commit its literal `UNFOLDED_CL_BASELINE` was measured at, and both ratchet
tests read the registers AT THAT COMMIT. A fold that moves the literal moves
the pin in the same act: commit the vault rows first, then run `measure` from
the tree that carries the fold's dispositions (a throwaway worktree of
HEAD-plus-mine), and write the two lines it prints, striking the old ones.

`measure` REFUSES a commit that does not descend from the current pin
(`id_registry.measure_pin`). `since` is the non-gating line: the fault rows on
the vault working copy that are not at the pin. It emits; it never writes the
test file (the literal's comment carries the fold's own words).
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance.id_registry import (  # noqa: E402
    DEFAULT_VAULT, PinRefused, build_index, build_index_at, cl_ids_since_pin,
    measure_pin)

TEST = REPO / "tests" / "test_one_register.py"


def head_disposition_keys() -> set:
    """The CL_DISPOSITION keys at repo HEAD - what the current literal was
    measured against - read from git, never from the working copy's import."""
    import subprocess
    r = subprocess.run(["git", "-C", str(REPO), "show",
                        "HEAD:adaptive_apex/governance/id_registry.py"],
                       capture_output=True, text=True, encoding="utf-8")
    m = re.search(r"^CL_DISPOSITION: dict = \{\n(.*?)^\}", r.stdout, re.S | re.M)
    if r.returncode != 0 or not m:
        raise SystemExit("cannot read CL_DISPOSITION at repo HEAD")
    return set(re.findall(r'^\s+"([0-9]+)":', m.group(1), re.M))


def current() -> tuple:
    text = TEST.read_text(encoding="utf-8")
    lit = re.search(r"^UNFOLDED_CL_BASELINE = (\d+)", text, re.M)
    pin = re.search(r'^UNFOLDED_CL_VAULT = "([0-9a-f]+)"', text, re.M)
    return (int(lit.group(1)) if lit else None, pin.group(1) if pin else None)


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("verb", choices=("measure", "since"))
    ap.add_argument("--commit", default="HEAD", help="vault commit (default HEAD)")
    ap.add_argument("--vault", type=Path, default=DEFAULT_VAULT)
    a = ap.parse_args(argv)
    lit, pin = current()
    if a.verb == "since":
        if not pin:
            print("no UNFOLDED_CL_VAULT in the test file")
            return 2
        since = cl_ids_since_pin(build_index_at(a.vault, pin), build_index(a.vault))
        print(f"{len(since)} fault row(s) on the vault working copy are not at the "
              f"ratchet pin {pin[:7]} (non-gating): "
              + (", ".join(f"CL-{n}" for n in since) or "none"))
        return 0
    try:
        old = dict.fromkeys(head_disposition_keys(), "HEAD")
        m = measure_pin(a.vault, a.commit, pin, old_disposition=old)
    except PinRefused as e:
        print(f"REFUSED: {e}")
        return 2
    print(f"at vault {m['pin'][:7]}: {m['count']} unfolded (literal now {lit}, pin "
          f"{(pin or '-')[:7]})")
    if "left" in m:
        print("  left since the pin (folded):   "
              + (", ".join(f"CL-{n}" for n in m["left"]) or "none"))
        print("  arrived since the pin (logged): "
              + (", ".join(f"CL-{n}" for n in m["arrived"]) or "none"))
    print("write, striking the old lines:")
    print(f"UNFOLDED_CL_BASELINE = {m['count']}   # <date> by <fold> MEASURED with "
          f"tools/ratchet_pin.py at vault {m['pin'][:7]}")
    print(f'UNFOLDED_CL_VAULT = "{m["pin"]}"')
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

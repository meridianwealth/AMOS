"""The reference pack must be THERE, not merely skipped over.

`test_scenario_oracle_fidelity.py` runs two checks per port. The first pins a
hash and always runs. The second compares the ported body against the
reference file itself, and it is decorated `skipif(not _REFERENCE_ROOT.exists())`
— which is correct in itself, because only the second check can catch a hash
pinned from the wrong source.

**The failure mode that decorator creates.** If the pack is absent the second
check silently does not run, and the suite is green with the byte-comparison
never performed. Nothing in the output distinguishes "13 ports verified against
the reference" from "13 hashes verified against themselves". A check that
passes vacuously because a path is not set is the pattern this programme has
hit three times.

**This blocks rather than skips** *(ruled 2026-08-12)*. It does not edit the
fidelity module, which stays green and unedited: it reads that module's own
`_REFERENCE_ROOT` and asserts the pack is really there, so the skip arm can
never be taken without something going red.

Set `MERIDIAN_REFERENCE_PATH` to the pack root, or have it at the location the
fidelity module names. The pack is granted to a session via `--add-dir` and is
not part of this repository.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from tests.test_scenario_oracle_fidelity import _PORTS, _REFERENCE_ROOT

ENV_VAR = "MERIDIAN_REFERENCE_PATH"


def _configured_root() -> Path:
    """`MERIDIAN_REFERENCE_PATH` if set, else the fidelity module's own root.

    The env var wins so the pack can live anywhere, but it is not REQUIRED to
    be set — requiring it would fail every environment that already has the
    pack where the fidelity module expects it, which is a false alarm rather
    than a control.
    """
    env = os.environ.get(ENV_VAR)
    return Path(env) if env else _REFERENCE_ROOT


def test_the_reference_pack_resolves_so_the_fidelity_comparison_actually_runs():
    """**The block.** Without the pack, `test_ported_body_matches_the_reference
    _file_itself` silently does not run for any of the thirteen ports, and a
    hash pinned from the wrong source survives untested."""
    root = _configured_root()
    assert root.is_dir(), (
        f"the Meridian reference pack is not at {root}.\n"
        f"Set {ENV_VAR} to the pack root, or grant it to the session with "
        "--add-dir.\n"
        "This BLOCKS rather than skips deliberately. Without the pack, "
        "test_scenario_oracle_fidelity's direct-comparison arm is skipped for "
        f"all {len(_PORTS)} ports and the suite stays green having compared "
        "nothing against the reference — which is indistinguishable, in the "
        "output, from having compared everything.")


def test_every_pinned_port_has_its_reference_file_on_disk():
    """The pack being a directory is not the same as the pack being complete.
    A truncated or wrong-version pack would let the comparison run against
    files that are not there and skip per-file instead."""
    root = _configured_root()
    missing = [name for name, (_rel, ref_rel, _sha, _len) in _PORTS.items()
               if not (root / ref_rel).is_file()]
    assert not missing, (
        f"the pack at {root} is missing reference files for: {sorted(missing)}. "
        "The fidelity comparison cannot verify a port whose reference is "
        "absent.")


def test_the_env_var_and_the_fidelity_module_do_not_disagree():
    """If both are set and they point at different trees, one of the two is
    checking something nobody intended — and the fidelity module's copy is the
    one that governs, because it is what the skipif reads."""
    env = os.environ.get(ENV_VAR)
    if not env:
        pytest.skip(f"{ENV_VAR} not set; the fidelity module's own root governs")
    assert Path(env).resolve() == _REFERENCE_ROOT.resolve(), (
        f"{ENV_VAR}={env} but the fidelity module compares against "
        f"{_REFERENCE_ROOT}. The skipif reads the module's copy, so setting "
        "the env var to a different tree would leave the comparison running "
        "against the old one while the operator believes otherwise.")


def test_the_skipif_condition_the_fidelity_module_uses_is_currently_false():
    """Stated as its own assertion so the reason a green suite is meaningful
    is visible in the test names, not only in the fidelity module's decorator."""
    assert _REFERENCE_ROOT.exists(), (
        "the fidelity module's skip condition is TRUE, so its direct "
        "comparison is being skipped right now.")

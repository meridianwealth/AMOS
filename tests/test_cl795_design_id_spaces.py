"""CL-795 / R-CL795-1 (F203; RATIFIED by Hussain, ledger addendum 1542 item 4):
*"four id spaces are declared in id_registry; nothing is renamed."*

The gap (R3): a bare code such as `G4` has three meanings in this estate — the
§43 gate, the scenario family of vault `02-scenarios/`, and the register row
GOV-G4 — and the one resolver the estate has (`tools/id_namespace.py --check`)
returned only GOV-G4; `--check D5` and `--check E1` said NOTHING ISSUES IT,
although §28 D5 and Fix 3's E1 are both written. The research note had to
disambiguate §28's D5 from scenario D5-2 by hand.

The four spaces (note 13.3): scenario family, gate (§43), ARCH-06 design
decision, Fix 3 escalation path. `--check` must return every meaning and refuse
to pick, as it already does for `33`. Research:
`research/R-F203-arch-ratifications.md` sections 11.3, 12.3, 13.3.
"""
from __future__ import annotations

import io
from contextlib import redirect_stdout
from pathlib import Path

import pytest

from adaptive_apex.governance import id_registry as reg


def _plant_vault(root: Path) -> Path:
    """A four-file vault carrying one of each source, shaped as the live one."""
    (root / "01-architecture").mkdir(parents=True)
    (root / "02-scenarios").mkdir()
    (root / "03-decisions").mkdir()
    (root / "01-architecture" / "S43-governance-gates.md").write_text(
        "Gate | Purpose\nG0 | Mission.\nG4 | Micro-live or controlled operational mode.\n"
        "G6 | Scale increase.\n", encoding="utf-8")
    (root / "01-architecture" / "S28-infrastructure-and-deployment.md").write_text(
        "[AMENDED v1.3] D5. Authority is capped by ENVIRONMENT as well as by stage.\n",
        encoding="utf-8")
    (root / "01-architecture" / "S21-decision-architecture.md").write_text(
        "[AMENDED v1.4] D7. Adaptive COMPUTATION is separated from adaptive AUTHORITY.\n",
        encoding="utf-8")
    (root / "03-decisions" / "FIX3-progression-axis-mapping.md").write_text(
        "| **E1** | **A4 reachable through G4** | text | **Critical** |\n"
        "**D1 — Controlled resolves to A3, not \"A3/A4\".** A4 is\n",
        encoding="utf-8")
    (root / "02-scenarios" / "domain-G.md").write_text(
        "## G4-3 concentration\nD5-2 fee change; E1-3 is the one nobody builds\n",
        encoding="utf-8")
    return root


# ------------------------------------------------------------------ plants

def test_plant_four_design_spaces_are_declared_and_collide_with_no_register_space():
    prefixes = {n.prefix for n in reg.DESIGN_SPACES}
    assert len(reg.DESIGN_SPACES) == 4
    assert not prefixes & set(reg.NAMESPACE_BY_PREFIX)


@pytest.mark.parametrize("token,spaces", [
    ("G4", {"GATE", "SCN"}),
    ("D5", {"DD", "SCN"}),
    ("E1", {"ESC", "SCN"}),
    ("D1", {"DD"}),
    ("G0", {"GATE"}),
])
def test_plant_a_bare_design_code_resolves_to_every_space_that_writes_it(
        tmp_path, token, spaces):
    vault = _plant_vault(tmp_path)
    got = {m.space for m in reg.design_meanings(token, vault)}
    assert got == spaces


def test_plant_check_lists_every_meaning_and_refuses_to_pick(tmp_path):
    """GOV-G4 from the register index, plus the gate and the family."""
    import tools.id_namespace as tool
    vault = _plant_vault(tmp_path)
    index = reg.build_index(reg.DEFAULT_VAULT) if reg.vault_present() else None
    if index is None:
        pytest.skip("no live vault for the register index")
    buf = io.StringIO()
    with redirect_stdout(buf):
        rc = tool.cmd_check(index, "G4", vault=vault)
    out = buf.getvalue()
    assert rc == 0
    assert "GOV-G4" in out and "GATE G4" in out and "SCN G4" in out
    assert "AMBIGUOUS" in out


def test_plant_a_design_code_no_register_issues_is_not_nothing(tmp_path):
    import tools.id_namespace as tool
    vault = _plant_vault(tmp_path)
    index = reg.build_index(reg.DEFAULT_VAULT) if reg.vault_present() else None
    if index is None:
        pytest.skip("no live vault for the register index")
    buf = io.StringIO()
    with redirect_stdout(buf):
        rc = tool.cmd_check(index, "E1", vault=vault)
    out = buf.getvalue()
    assert rc == 0 and "NOTHING ISSUES IT" not in out
    assert "ESC E1" in out and "AMBIGUOUS" in out


def test_plant_a_source_that_no_longer_parses_raises_rather_than_reads_empty(tmp_path):
    vault = _plant_vault(tmp_path)
    (vault / "03-decisions" / "FIX3-progression-axis-mapping.md").write_text(
        "nothing in the declared shape\n", encoding="utf-8")
    with pytest.raises(reg.RegisterShapeChanged):
        reg.design_meanings("E1", vault)


# ------------------------------------------------------------- green twins

def test_twin_a_code_no_design_space_writes_is_unaffected(tmp_path):
    vault = _plant_vault(tmp_path)
    assert reg.design_meanings("33", vault) == []
    assert reg.design_meanings("G9", vault) == []
    assert reg.design_meanings("G4-3", vault) == [], "a member id is not a bare code"


def test_twin_check_without_a_vault_for_design_codes_prints_as_before():
    """`cmd_check(index, token)` with no vault reads the register index only,
    as it did before CL-795; nothing is renamed and no register row moves."""
    import tools.id_namespace as tool
    index = reg.build_index(reg.DEFAULT_VAULT) if reg.vault_present() else None
    if index is None:
        pytest.skip("no live vault for the register index")
    buf = io.StringIO()
    with redirect_stdout(buf):
        tool.cmd_check(index, "G4")
    assert "GATE G4" not in buf.getvalue()


def test_the_live_vault_carries_the_three_measured_collisions():
    if not reg.vault_present():
        pytest.skip("no live vault")
    for token, spaces in (("G4", {"GATE", "SCN"}), ("D5", {"DD", "SCN"}),
                          ("E1", {"ESC", "SCN"})):
        assert {m.space for m in reg.design_meanings(token)} == spaces, token

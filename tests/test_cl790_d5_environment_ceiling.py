"""CL-790 / R-CL790-1 (F203; RATIFIED by Hussain, ledger addendum 1542 item 2):
ARCH-06 §28 [AMENDED v1.3] D5 governs — *"Authority is capped by ENVIRONMENT as
well as by stage. The effective ceiling is the lower of the two. Changing
environment lowers held authority to the new ceiling; authority is never
stranded above the ceiling of the environment it sits in."*

The gap (R3): the resolver capped authority by stage only, so 25 of the 34
(stage, permitted environment) cells granted above D5 — Stage 2 in PAPER
resolved A3, the exact state D5's rationale names. Research and step-4 gate:
`research/R-F203-arch-ratifications.md` sections 11.1, 13.1 and 16.

Plants (RED on the stage-only resolver) and their GREEN twins (same path,
healthy): the twin cells are those where stage and environment already agree,
which must not move.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from adaptive_apex.governance import authority as mod
from adaptive_apex.governance.authority import (
    ActionLevel, AuthorityClass, AuthorityRequest, Environment, Gate,
    STAGE_RULES,
)

# §28 D5's table as the vault states it (S28 lines 29-34), transcribed here by
# hand as the test's own independent copy; the code's copy is checked against
# it, and both against the vault text when the vault is present.
D5_AS_WRITTEN = {
    "LOCAL": "A1", "DEVELOPMENT": "A1", "TEST": "A1", "REPLAY": "A1",
    "SHADOW": "A2", "PAPER": "A2", "MICRO_LIVE": "A3", "CONTROLLED": "A4",
    "RECOVERY": "A0",
}
_RANK = ["A0", "A1", "A2", "A3", "A4", "A5"]


def _req(stage, env, want, gates=(), level=None):
    return AuthorityRequest(program_stage=stage, environment=env,
                            authority_requested=want,
                            gates_passed=tuple(gates), action_level=level)


def _lower(a: str, b: str) -> str:
    return min(a, b, key=_RANK.index)


# ------------------------------------------------------------------ plants

def test_plant_stage2_in_paper_is_capped_at_a2_not_a3():
    """D5's own rationale: 'Without D5 the system could hold A3 in the PAPER
    environment by a legal transition sequence'. RED on the stage-only
    resolver, which reported A3 here."""
    m = mod.build_default_model()
    r = m.resolve(_req(2, Environment.PAPER, AuthorityClass.A3))
    assert r.max_authority is AuthorityClass.A2
    assert not r.permitted
    assert "ENVIRONMENT_CEILING_PAPER_A2" in r.reasons


def test_plant_every_cell_resolves_the_lower_of_stage_and_environment():
    """All 34 (stage, permitted environment) cells. On the stage-only resolver
    25 of them were above D5 (item #16's count and step 1's measurement)."""
    m = mod.build_default_model()
    wrong = []
    for stage, rule in sorted(STAGE_RULES.items()):
        for env in sorted(rule.environments, key=lambda e: e.value):
            want = _lower(rule.max_authority.value, D5_AS_WRITTEN[env.value])
            got = m.resolve(_req(stage, env, AuthorityClass.A0)).max_authority
            if got.value != want:
                wrong.append((stage, env.value, got.value, want))
    assert not wrong, wrong


def test_plant_changing_environment_lowers_held_authority_never_raises():
    """D5's third sentence, which the resolver alone does not carry:
    'Changing environment lowers held authority to the new ceiling'."""
    lower = mod.authority_after_environment_change
    assert lower(AuthorityClass.A3, Environment.PAPER) is AuthorityClass.A2
    assert lower(AuthorityClass.A4, Environment.LOCAL) is AuthorityClass.A1
    assert lower(AuthorityClass.A1, Environment.CONTROLLED) is AuthorityClass.A1
    assert lower(AuthorityClass.A3, Environment.RECOVERY) is AuthorityClass.A0


def test_plant_the_code_table_is_d5_as_written():
    assert {e.value: a.value for e, a in mod.ENVIRONMENT_MAX_AUTHORITY.items()} \
        == D5_AS_WRITTEN
    assert set(mod.ENVIRONMENT_MAX_AUTHORITY) == set(Environment)


def test_the_code_table_matches_the_vault_text_when_the_vault_is_present():
    from adaptive_apex.governance.vault_path import vault_root
    try:
        root = Path(vault_root())
    except Exception:                                   # pragma: no cover
        pytest.skip("no vault on this machine")
    s28 = root / "01-architecture" / "S28-infrastructure-and-deployment.md"
    if not s28.exists():
        pytest.skip("no vault §28 on this machine")
    text = s28.read_text(encoding="utf-8")
    start = text.index("D5. Authority is capped by ENVIRONMENT")
    block = text[start:text.index("Rationale:", start)]
    read = {}
    for line in block.splitlines():
        m = re.match(r"^([A-Z_, ]+) \| (A\d)$", line.strip())
        if m:
            for env in m.group(1).split(","):
                read[env.strip()] = m.group(2)
    assert read == D5_AS_WRITTEN


# ------------------------------------------------------------- green twins

def test_twin_stage3_in_controlled_still_reaches_a4():
    """Addendum 531's refuted route derived CONTROLLED's ceiling as A3; D5
    states A4, so Stage 3 keeps its own ceiling (gate arm E3)."""
    m = mod.build_default_model()
    r = m.resolve(_req(3, Environment.CONTROLLED, AuthorityClass.A4))
    assert r.max_authority is AuthorityClass.A4
    assert not any(x.startswith("ENVIRONMENT_CEILING") for x in r.reasons)


@pytest.mark.parametrize("stage,env,ceiling", [
    (0, Environment.LOCAL, AuthorityClass.A1),
    (1, Environment.PAPER, AuthorityClass.A2),
    (2, Environment.MICRO_LIVE, AuthorityClass.A3),
])
def test_twin_cells_where_stage_and_environment_agree_do_not_move(stage, env, ceiling):
    m = mod.build_default_model()
    r = m.resolve(_req(stage, env, ceiling))
    assert r.max_authority is ceiling
    assert not any(x.startswith("ENVIRONMENT_CEILING") for x in r.reasons)


def test_twin_recovery_still_pins_a0_with_its_own_reason():
    m = mod.build_default_model()
    r = m.resolve(_req(3, Environment.RECOVERY, AuthorityClass.A1))
    assert r.max_authority is AuthorityClass.A0
    assert "RECOVERY_AUTHORITY_PINNED_A0" in r.reasons


def test_a5_stays_unreachable_and_is_said_so():
    """With no environment above CONTROLLED (A4), Stage 4's A5 is reached by
    no state. A5 is 'deferred; no A5 path is built', so nothing is lost; the
    day it is built §28 needs a ceiling above A4 (note 13.1)."""
    m = mod.build_default_model()
    reach = max((m.resolve(_req(4, e, AuthorityClass.A0)).max_authority
                 for e in STAGE_RULES[4].environments),
                key=mod.authority_rank)
    assert reach is AuthorityClass.A4


def test_the_mapping_version_moved_with_the_cells():
    assert mod.MAPPING_VERSION != "1.0"


# ------------------------------------- the step-4 gate after the build (accepted_reds)
#
# R-CL790-1's step-4 gate pre-registered E1 = "exactly 25 cells above D5 on the
# shipped resolver", a measurement of the gap this build closes, so it reads 0
# from here on. It is entered in accepted_reds on E1 ALONE (PROVISIONAL as an
# entry, routed to amos-assistant): every other clause and both plants still
# fail. Outputs below are the gate's own print shape.

_GATE = "scripts/mc_f203_arch_readings.py"


def _crit(**over):
    c = {"E1": False, "E2": True, "E3": True, "B1": True, "B2": True, "B3": True,
         "X1": True, "plant_E_DERIVED_red": True, "plant_B_ORDER_BLIND_red": True}
    c.update(over)
    return f"seed 203: {{}}\ncriteria {c!r}\n"


def test_twin_the_gate_red_on_e1_alone_reads_accepted_under_r_cl790_1():
    from adaptive_apex.governance import accepted_reds as AR
    assert AR.red_clauses(_GATE, _crit()) == ["E1"]
    e = AR.ACCEPTED[_GATE]
    assert (e.ruling, e.addendum, set(e.clauses)) == ("R-CL790-1", 1542, {"E1"})


def test_plant_any_other_clause_or_a_plant_that_stops_firing_is_named():
    from adaptive_apex.governance import accepted_reds as AR
    assert AR.red_clauses(_GATE, _crit(E2=False)) == ["E1", "E2"]
    assert AR.red_clauses(_GATE, _crit(plant_B_ORDER_BLIND_red=False)) == \
        ["E1", "plant_B_ORDER_BLIND_red"]


def test_plant_an_unreadable_print_is_a_clause_no_entry_accepts():
    from adaptive_apex.governance import accepted_reds as AR
    assert AR.red_clauses(_GATE, "seed 203: {}\n") == [AR.UNREADABLE]
    assert AR.red_clauses(_GATE, "criteria not-a-dict\n") == [AR.UNREADABLE]

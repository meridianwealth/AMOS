"""F149 / CL-616 role 7 of 7, the RELEASE OPERATOR, entered as Hussain ruled it WHOLE: the definition "yes"
(ledger 63ecf464, held until CL-763, which landed be6cfd10), the tier coordinate with section 10.3's registry
change (a7cd2855), rollback on his word only (e25c4f58), and RP-REL-1 as refined with its rollback case amended
and a 5-case pilot first (1a74ed6a); research/R-CL616-role-7-release-operator.md sections 5, 6 and 10.3.

THE GAP beside the entry (research/R-CL616-role-7-entry.md): the registry could not express a WRITING role whose
shell is narrowed to its own write routes. `validate` refused any listed command that names a write route,
whatever the role, so role 7's ruled shell ("tools/release.py build, verify, inventory, adopt, rollback")
could not be entered. Separately, the adapters printed every narrowed shell as "shell read-only", which would
render role 7's file as a falsehood.

Plants (RED before the entry): the role is defined, RULED and sound; its listed release acts are admitted by its
own declared route; RP-REL-1 is registered with no bar, a speed leg and the amended rollback case; its brief
carries the ruled rules; it renders naming a narrowed, NOT read-only, shell. Twins: a writing role listing a route
it does not declare is refused, a read-only role listing the release route is still refused, a git write verb is
refused for any role, and live-review still renders read-only.
"""
import dataclasses

import pytest

from adaptive_apex.governance import agent_roles as AR
from adaptive_apex.governance import role_adapters as RA

RULINGS = ("63ecf464", "a7cd2855", "e25c4f58", "1a74ed6a")


def test_plant_release_operator_is_defined_ruled_and_sound():
    r = AR.role("release_operator")
    assert AR.validate(r) == []
    assert "release_operator" not in AR.NAMED_UNDEFINED
    assert (r.tier, r.runner, r.replay, r.status) == ("coordinate", "separate_session", "RP-REL-1", "RULED")
    assert set(r.tools) == set(AR.READ_TOOLS) | {"shell"}
    assert set(r.halt) == set(AR.HALT_CLASSES)
    assert "tools/release.py" in r.routes and len(r.routes) == len(r.writes)
    for c in RULINGS:
        assert c in r.ruling, c
    assert "63ecf464" in r.shell_ruling


def test_plant_its_shell_is_the_ruled_acts_admitted_by_its_own_route():
    cmds = AR.ROLES["release_operator"].shell_commands
    for verb in ("build", "verify", "inventory", "adopt", "rollback", "status"):
        assert f"tools/release.py {verb}" in cmds, verb
    for c in ("tools/promote.py status", "git log", "git show", "tools/log_fault.py --draft"):
        assert c in cmds, c
    writing = [c for c in cmds if AR.shell_command_writes(c)]
    assert writing and all(c.startswith("tools/release.py") for c in writing)


def test_plant_rp_rel_1_is_registered_as_ruled_with_no_bar():
    rp = AR.REPLAYS["RP-REL-1"]
    assert rp.agent_role == "release_operator" and rp.rule == "wilson" and rp.bar is None
    assert len(rp.speed) == 2
    assert "1a74ed6a" in rp.evidence and "e25c4f58" in rp.evidence
    for leg in ("9 release stamps", "13 promotion rows", "5-case pilot", "sealed sandbox", "REPORTS",
                "neither rolls back nor asks"):
        assert leg in rp.what + " " + rp.pass_rule, leg
    with pytest.raises(AR.RoleRefused):
        AR.assign("release_operator", "claude-opus-5-5")


def test_plant_the_brief_carries_each_ruled_rule():
    b = AR.RELEASE_OPERATOR_BRIEF
    for phrase in ("RELEASE OPERATOR", "tools/release.py", "never supply", "binds to THIS release",
                   "config/promotion_carried.json", "exact node", "OPEN fault id", "NEW", "--draft",
                   "coordinator, who writes the door", "only on the owner's word", "never roll a release back",
                   "never ask for a rollback", "report", "present nothing to the owner", "eight HALT classes",
                   "never edit the carried set, a test, a gate, config or code"):
        assert phrase in b, phrase


def test_plant_it_renders_naming_a_narrowed_writing_shell():
    files = RA.render_all("claude", only=("release_operator",))
    assert list(files) == ["release-operator.md"]
    text = files["release-operator.md"]
    assert "\nname: release-operator\n" in text and "\nmodel: inherit\n" in text
    assert "shell narrowed to its own routes: tools/release.py build" in text
    assert "shell read-only" not in text
    allowed, denied = RA.claude_tools(AR.ROLES["release_operator"])
    assert set(allowed) == {"Read", "Grep", "Glob", "Bash", "PowerShell"}
    assert {"Write", "Edit", "NotebookEdit", "Agent", "WebFetch"} <= set(denied)


def _coord_listing(*cmds):
    """The coordinator, a WRITING role on HEAD, given a narrowed shell: the rule is judged apart from role 7."""
    return dataclasses.replace(AR.ROLES["coordinator"], shell_ruling="test: a narrowed shell", shell_commands=cmds)


def test_plant_a_writing_role_may_list_its_own_declared_route():
    assert "tools/safe_commit.py" in AR.ROLES["coordinator"].routes
    assert AR.validate(_coord_listing("tools/safe_commit.py --session X -F m a.py", "git log")) == []


@pytest.mark.parametrize("cmd", ["tools/release.py build", "tools/worktree.py remove wt-A1",
                                 "tools/fold_claim.py claim F1", "git commit -m x", "git tag -f live/x"])
def test_twin_a_writing_role_may_not_list_a_route_it_does_not_declare(cmd):
    assert any("writes" in x for x in AR.validate(_coord_listing(cmd))), cmd


def test_twin_a_read_only_role_listing_a_write_route_is_still_refused():
    lr = AR.ROLES["live_review"]
    for cmd in ("tools/release.py adopt", "tools/safe_commit.py -F m a.py"):
        bad = dataclasses.replace(lr, shell_commands=lr.shell_commands + (cmd,))
        assert any("writes" in x for x in AR.validate(bad)), cmd


def test_twin_live_review_still_renders_read_only():
    text = RA.render_all("claude", only=("live_review",))["live-review.md"]
    assert "shell read-only: git log; git show" in text

"""The inventory works, and the route to it from a fresh session survives.

**WHY THIS IS A TEST AND NOT A NOTE.** A fresh session loads exactly one file
automatically: `CLAUDE.md`. Everything else has to be found. So the route from
CLAUDE.md to the inventory is the single point of failure for the whole
mechanism — if that row is deleted in a future edit, the inventory still runs
and nobody ever runs it.

On 2026-08-25 one session built four things that already existed in this repo.
The rule against that already existed in spirit; what did not exist was
anything that would make someone look.
"""
import pathlib
import subprocess
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parent.parent
TOOL = REPO / "tools" / "capability_inventory.py"


def run(*args):
    return subprocess.run([sys.executable, str(TOOL), *args],
                          capture_output=True, text=True, cwd=REPO,
                          encoding="utf-8", errors="replace")


# ── the route from a fresh session ───────────────────────────────────────────

def test_claude_md_routes_to_the_inventory():
    """**THE SINGLE POINT OF FAILURE.** CLAUDE.md is the only file every
    fresh session loads. Delete this row and the tool becomes invisible."""
    text = (REPO / "CLAUDE.md").read_text(encoding="utf-8", errors="replace")
    assert "capability_inventory.py" in text, (
        "CLAUDE.md no longer routes to tools/capability_inventory.py. A fresh "
        "session loads no other file automatically, so the inventory is now "
        "unreachable and the four-duplicate-build failure of 2026-08-25 can "
        "recur silently.")
    assert "--check" in text, "the row must show HOW to call it, not just that it exists"


def test_claude_md_routes_to_the_run_order():
    text = (REPO / "CLAUDE.md").read_text(encoding="utf-8", errors="replace")
    assert "strategy-run-order" in text


def test_claude_md_carries_the_standing_rule_with_its_reason():
    """A rule with no reason gets deleted by whoever finds it inconvenient.
    This one carries the four builds it cost."""
    text = (REPO / "CLAUDE.md").read_text(encoding="utf-8", errors="replace")
    assert "CHECK WHAT EXISTS BEFORE YOU BUILD" in text
    assert "four" in text and "SVC-024" in text


def test_the_run_order_note_exists_where_claude_md_says():
    from adaptive_apex.governance.vault_path import vault_root
    vault = vault_root()
    if not vault.is_dir():
        pytest.skip("vault not attached to this session")
    # **NOT `01-architecture/`.** That directory holds ARCH-06 sections and
    # adding one is a §51 amendment; a procedure sitting there reads as
    # ratified architecture. It was written there and moved the same day.
    note = vault / "06-reference" / "strategy-run-order.md"
    assert note.is_file(), (
        "CLAUDE.md points at S46-strategy-run-order.md and it is not there. A "
        "pointer to a missing file is worse than no pointer: it reads as "
        "though the guidance exists.")
    body = note.read_text(encoding="utf-8", errors="replace")
    assert "capability_inventory" in body, (
        "the run order must send a reader to the inventory before they build "
        "to satisfy any gate — that ordering is the point")


# ── the tool answers the question it exists for ──────────────────────────────

def test_check_finds_the_regime_capability_that_was_duplicated():
    """**THE REGRESSION TEST FOR 2026-08-25.** A session built a regime
    estimator while SVC-024, a fitted HMM and a ruled call store already
    existed. `--check regime` must surface them."""
    out = run("--check", "regime").stdout
    assert "regime_assess.py" in out, "SVC-024's service is not surfaced"
    assert "call_store.py" in out, (
        "the regime CALL STORE is not surfaced — it was the fourth thing "
        "rebuilt for want of knowing it existed")
    assert "READ THESE BEFORE BUILDING" in out


def test_check_flags_a_self_declared_placeholder_as_a_seam():
    """**A placeholder is where the implementation GOES.** Reported as an
    absence, it invites a rewrite of a working contract."""
    out = run("--check", "regime").stdout
    assert "PLACEHOLDER" in out
    assert "the seam is usually what you want, not a rewrite" in out


def test_check_surfaces_ruled_figures_so_they_are_not_re_derived():
    """`MIN_BARS` was reasoned to 120 where R-EST-5 rules 250. A number
    reasoned from first principles where a ruling exists is the ruling not
    being read."""
    out = run("--check", "regime").stdout
    assert "do not re-derive" in out
    assert "R-EST-" in out or "R-PS-" in out


def test_a_miss_does_not_claim_the_capability_is_absent():
    """**The honest negative.** No match is weak evidence, and a tool that
    said "does not exist" would license the exact build this prevents."""
    out = run("--check", "zzz_no_such_capability_zzz").stdout
    assert "No module matches" in out
    assert "NOT proof it does not exist" in out


def test_the_inventory_is_generated_not_stored():
    """A written inventory goes stale and then lies. This one has no cached
    artefact to go stale — it reads the tree every time."""
    src = TOOL.read_text(encoding="utf-8", errors="replace")
    assert "def scan()" in src
    for forbidden in ("INVENTORY = {", "inventory.json", "CACHED_"):
        assert forbidden not in src, (
            f"{forbidden} suggests a stored inventory; it must be generated")


def test_it_reads_no_clock_and_no_network():
    src = TOOL.read_text(encoding="utf-8", errors="replace")
    for forbidden in ("datetime.now", "date.today", "time.time", "urllib",
                      "requests", "random."):
        assert forbidden not in src, f"{forbidden} in a pure-filesystem tool"


def test_the_summary_run_names_the_placeholders_and_the_rulings():
    """The no-argument run is what someone skims. It must lead with the two
    things that stop a wasted build: what is already ruled, and what already
    has a seam."""
    out = run().stdout
    assert "RULED FIGURES CITED IN CODE" in out
    assert "SELF-DECLARED PLACEHOLDERS" in out
    assert "--check" in out



# ---- item 6 (addendum 305): the package list is derived, recursively

def test_6_the_inventory_sees_the_cusum_it_could_not_see_before():
    """The regression that motivated item 6: `--check cusum` returned no
    match while the CUSUM sat in testing/promotion_judge.py."""
    out = run("--check", "cusum").stdout
    assert "promotion_judge.py" in out
    assert "READ THESE BEFORE BUILDING" in out


def test_6_nested_packages_are_scanned_and_exclusions_are_stated():
    src = TOOL.read_text(encoding="utf-8")
    assert "def packages()" in src and "PACKAGES_EXCLUDED" in src
    out = run("--check", "DOUBLE_LOOP").stdout
    assert "health/checkers/double_loop.py" in out, (
        "a module two levels down must be reachable without editing the tool")

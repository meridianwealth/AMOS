"""Everything built can be FOUND by a session that starts cold.

**WHY THIS IS A TEST AND NOT A NOTE.** A fresh session loads exactly one file
automatically: `CLAUDE.md`. Everything else must be discovered. So the route
from that file to the capability is the single point of failure for the whole
estate — if a row is dropped in a later edit, the capability still works and
nobody ever finds it, and the next session builds a second one.

**THIS ALREADY HAPPENED TWICE.**

On 2026-08-25 one session built four things that existed: a regime estimator
(SVC-024 had shipped with a fitted HMM beside it), a prose asset-class
classifier (a structured column was already on every row), an escalation of 25
instrument decisions, and regime scoring (`call_store.py`). The inventory was
built in response.

On 2026-08-26 the inventory itself was found to scan `adaptive_apex/` ONLY.
Every runner and pipeline was invisible to it — `run_specifications.py`, both
regime loops, the breadth builder, the vendor fetchers. Asking "do we have a
regime loop?" returned nothing. **The tool built to stop duplicate builds had
the same blind spot it existed to remove.**

These tests assert the capability is reachable, not that it is good.
"""
import pathlib
import subprocess
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parent.parent
TOOL = REPO / "tools" / "capability_inventory.py"


def check(term: str) -> str:
    return subprocess.run([sys.executable, str(TOOL), "--check", term],
                          capture_output=True, text=True, cwd=REPO,
                          encoding="utf-8", errors="replace").stdout


#: Every capability the estate depends on, with the term someone would
#: plausibly search and the file that must surface. **The term is the part
#: that matters** — a capability findable only by its exact filename is not
#: findable by someone who does not know the filename.
ROUTES = [
    ("regime detection",      "filtered_labels",  "regime_estimator.py"),
    ("live regime loop",      "regime loop",      "regime_loop.py"),
    ("cross-asset regime",    "cross_asset",      "cross_asset_regime.py"),
    ("library backtester",    "specification",    "run_specifications.py"),
    ("monte carlo",           "monte carlo",      "monte_carlo.py"),
    ("KC4 decomposition",     "spa_decompose",    "hansen_spa.py"),
    ("breadth / TRIN",        "breadth",          "build_breadth_series.py"),
    ("on-chain series",       "hash rate",        "onchain_adapter.py"),
    ("sharia crypto screen",  "crypto_screening", "crypto_screening.py"),
    ("walk-forward",          "walk forward",     "walk_forward.py"),
    ("cost registry",         "cost_registry",    "cost_registry.py"),
    ("PIT membership",        "index_membership", "index_membership.py"),
]


@pytest.mark.parametrize("label,term,expected", ROUTES,
                         ids=[r[0] for r in ROUTES])
def test_the_capability_is_discoverable(label, term, expected):
    """**THE REGRESSION GUARD.** Search the term a person would actually use
    and require the file to surface."""
    out = check(term)
    assert expected in out, (
        f"searching {term!r} does not surface {expected}. A capability that "
        "cannot be found by a plausible search term will be built again — "
        "which is what happened on 2026-08-25 (four rebuilds) and again on "
        "2026-08-26 (scripts/ invisible to the inventory).")


def test_the_inventory_scans_scripts_and_tools_not_only_the_package():
    """**THE 2026-08-26 DEFECT.** Scripts are where the WIRING lives: a
    library module says a capability exists, a script says how it is invoked,
    with what inputs, and what it writes."""
    src = TOOL.read_text(encoding="utf-8", errors="replace")
    assert "SCRIPT_DIRS" in src
    for d in ("scripts", "tools"):
        assert f'"{d}"' in src, f"{d}/ is not scanned"
    out = check("run_specifications")
    assert "scripts/" in out, "no scripts/ path appears in a --check result"


# ── the route from a cold start ──────────────────────────────────────────────

CLAUDE_ROWS = [
    ("the backtest runner",   "run_specifications.py"),
    ("where measurements live", "post_test.jsonl"),
    ("the regime loops",      "regime_loop.py"),
    ("the §8 crypto screen",  "crypto_screening.py"),
    ("monte carlo",           "monte_carlo.py"),
    ("the KC4 decomposition", "spa_decompose"),
    ("the definition of edge", "G6-2"),
]


@pytest.mark.parametrize("label,needle", CLAUDE_ROWS,
                         ids=[r[0] for r in CLAUDE_ROWS])
def test_claude_md_routes_to_it(label, needle):
    """**CLAUDE.md IS THE ONLY FILE A FRESH SESSION LOADS.** A capability
    absent from it is reachable only by someone who already knows to look."""
    text = (REPO / "CLAUDE.md").read_text(encoding="utf-8", errors="replace")
    assert needle in text, (
        f"CLAUDE.md no longer routes to {needle}. A fresh session loads no "
        "other file automatically, so this capability is now invisible at the "
        "moment someone decides whether to build it.")


def test_the_edge_definition_is_read_from_the_architecture_not_invented():
    """**EDGE IS DEFINED BY ARCH-06 §43, NOT BY WHOEVER IS BUILDING.** G6-2
    states it: the lower 95% bound on realised NET Sharpe, after
    registry-resolved costs, over a PRE-REGISTERED window. A build that
    invents its own definition of edge is measuring something else."""
    text = (REPO / "CLAUDE.md").read_text(encoding="utf-8", errors="replace")
    assert "G6-2" in text
    for clause in ("lower 95%", "NET Sharpe", "pre-registered"):
        assert clause in text, (
            f"the routed definition of edge omits {clause!r}; all four "
            "clauses bind and dropping one changes what is being measured")


def test_every_named_file_actually_exists():
    """A pointer to a missing file is worse than no pointer: it reads as
    though the capability exists."""
    for _, _, expected in ROUTES:
        hits = list(REPO.rglob(expected))
        hits = [h for h in hits if "legend" not in h.parts]
        assert hits, f"{expected} is routed to and does not exist"

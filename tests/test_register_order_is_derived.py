r"""The register's `Order` column is GENERATED, and this is what stops it drifting.

`tools/register_order.py` computes the compounding build order over the one
register. The column is written into `vault 05-build/open-items.md` so it can be
read at a glance — which means it is **a stored copy of a computed fact**, and
this estate's whole diagnosis (R-002) is that every such copy drifts unless
something compares it back to its source.

WHY AN `Order` COLUMN AT ALL, RATHER THAN A RENUMBERED `Seq`
============================================================
`Seq` is the row's IDENTITY. `G09` is cited **37 times in `MILESTONE_LEDGER.md`
and across 27 files** under `adaptive_apex/`, `scripts/` and `tests/`.
Renumbering it to express a new order would orphan every citation — the
id-collision defect addendum 430 paid for, and the reason
`tools/id_namespace.py` exists. So `Seq` never moves.

WHY `Order` CARRIES DONE-NESS RATHER THAN A SEPARATE `Done` COLUMN
==================================================================
`Status` already says whether a row is finished, and `tools/register.py`'s
`_is_settled` already derives it from `SETTLED_STATUS`. **A stored `Done` column
would be a second source for a fact the register already holds**, free to
disagree the first time one is edited and not the other. `Order` reads `DONE` for
a settled row and is computed FROM `Status`, so it cannot contradict it — which
`test_done_ness_is_derived_from_status_and_cannot_disagree` pins directly.
"""
from __future__ import annotations

import os
import pathlib

import pytest

from tools.register import SETTLED_STATUS
from tools.register_order import (
    DONE,
    ORDER_COL,
    _orders,
    analyse,
    check_column,
    parse,
    plan,
    ready,
)

from adaptive_apex.governance.vault_path import vault_file  # noqa: E402

REGISTER = vault_file("05-build", "open-items.md")   # F100: the one resolver

pytestmark = pytest.mark.skipif(
    not REGISTER.exists(),
    reason="the vault is granted by --add-dir and is absent in this environment")


@pytest.fixture(scope="module")
def rows():
    return parse(REGISTER)[2]


# ------------------------------------------------- the stored copy is current

def test_the_written_column_matches_what_the_register_implies():
    """**The anti-drift pin.** If this fails, the column was hand-edited or the
    register moved under it: re-run `tools/register_order.py --write`. It must
    never be fixed by editing the column, which is the stored copy."""
    assert check_column(REGISTER) == 0


def test_the_column_exists_and_sits_immediately_after_Seq(rows):
    header = parse(REGISTER)[1]
    assert header[0] == "Seq"
    assert header[1] == ORDER_COL, (
        f"`{ORDER_COL}` must follow `Seq`; the declared shape in "
        "`id_registry.py` and its `id_column` index both depend on it")


def test_Seq_is_UNTOUCHED_and_still_carries_the_cited_handles(rows):
    """The handles the ledger cites must all still be present. A reorder that
    renamed them would break 37 citations of `G09` alone."""
    seqs = {r.seq for r in rows}
    for cited in ("G09", "X18", "Y03", "G21", "I02", "D07"):
        assert cited in seqs, f"{cited} is cited in the ledger and has vanished"


# ------------------------------------------------- done-ness cannot disagree

def test_done_ness_is_derived_from_status_and_cannot_disagree(rows):
    """`Order == DONE` exactly when `Status` leads with a settled word. Asserted
    in BOTH directions, because a one-way check would let a settled row keep a
    live number or a live row be marked done."""
    for r in rows:
        head = r.get("Status", "").strip().lstrip("*~ ").upper()
        settled = head.startswith(SETTLED_STATUS)
        marked = r.get(ORDER_COL, "").strip() == DONE
        assert settled == marked, (
            f"{r.seq}: Status says settled={settled} but Order says "
            f"done={marked} — the two have drifted apart")


def test_every_live_row_carries_a_DISTINCT_positive_integer(rows):
    live = [r for r in rows if r.get(ORDER_COL, "").strip() != DONE]
    nums = [r.get(ORDER_COL, "").strip() for r in live]
    assert all(n.isdigit() and int(n) >= 1 for n in nums), nums[:5]
    assert len(set(nums)) == len(nums), "two live rows share an order position"
    assert sorted(int(n) for n in nums) == list(range(1, len(live) + 1)), (
        "the live positions are not a contiguous 1..N run")


# ------------------------------------------------- the order actually compounds

def test_the_order_is_DETERMINISTIC_over_the_same_register(rows):
    """Recomputed twice must agree, or `--check` is meaningless and the column
    would churn on every run."""
    assert _orders(rows) == _orders(rows)


def test_a_row_comes_AFTER_every_live_row_it_declares_as_a_blocker(rows):
    """The compounding property proper: do the freeing work first.

    Only DECLARED blockers are checked, and only live ones. A row blocked by
    something already settled is not held at all — which is the whole finding
    `--freed` reports.
    """
    order, _unblocks, live_blockers = plan(rows)
    pos = {r.seq: i for i, r in enumerate(order)}
    for r in order:
        for b in live_blockers[r.seq]:
            if b in pos:
                assert pos[b] < pos[r.seq], (
                    f"{r.seq} is ordered before its live blocker {b}")


def test_a_row_whose_every_declared_blocker_is_SETTLED_counts_as_READY(rows):
    """**The finding this tool was built to surface.** Six rows read BLOCKED
    while every row they named had already finished, so they were startable and
    nothing said so. `ready()` must treat them as startable even though their
    `Blocked on` cell is not one of the not-blocked literals."""
    _by_seq, blockers, live_blockers, _u = analyse(rows)
    freed = [r for r in rows
             if not r.settled and not r.startable
             and blockers[r.seq] and not live_blockers[r.seq]]
    for r in freed:
        assert ready(r, live_blockers), (
            f"{r.seq}'s blockers are all settled but it is not treated as ready")


def test_a_row_held_by_a_LIVE_blocker_is_NOT_treated_as_ready(rows):
    """The other direction, so the above cannot pass by making everything ready."""
    _by_seq, _blockers, live_blockers, _u = analyse(rows)
    held = [r for r in rows
            if not r.settled and not r.startable and live_blockers[r.seq]]
    if not held:
        pytest.skip("no live row is held by a live blocker in this register")
    for r in held:
        assert not ready(r, live_blockers), r.seq


def test_the_tool_reads_DECLARED_blockers_only_and_says_so(rows):
    """**The honest limit, pinned.** A blocker named in prose that matches no
    row id is invisible. The docstring must keep saying so, because an order
    that silently ignored 20 of 61 rows' real dependencies while looking
    authoritative is worse than one that admits the gap.
    """
    import tools.register_order as mod
    assert "DECLARED blockers" in mod.__doc__
    assert "undeclared dependencies" in mod.__doc__
    _by_seq, blockers, _lb, _u = analyse(rows)
    undeclared = [r for r in rows
                  if not r.settled and not r.startable and not blockers[r.seq]]
    # Not a threshold on the count — only that the tool can still name them.
    assert isinstance(undeclared, list)

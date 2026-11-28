"""F140 / CL-678 — a fault row's class may not land before its vault row (`adaptive_apex/governance/fault_order.py`,
called by `tools/safe_commit.py` on an estate commit; pre-registration E5 in
`research/R-F140-rerun-pin-and-env-label.md`)."""
from __future__ import annotations

from pathlib import Path

import pytest

from adaptive_apex.governance import fault_order as FO

REPO = Path(__file__).resolve().parents[1]

HEAD = 'FAULT_CLASS = {\n    "CL-1": "K01", "CL-2": "K02",\n}\n'
NEW = 'FAULT_CLASS = {\n    "CL-1": "K01", "CL-2": "K02",\n    "CL-3": "K00:design",\n}\n'


def _refused(reasons_fn, vault_rows):
    return reasons_fn({FO.BENCHMARK: NEW}, HEAD, rows=lambda: set(vault_rows))


def _assert_refused_until_the_row_is_committed(reasons_fn):
    assert _refused(reasons_fn, {"CL-1", "CL-2"}), "a class landed before its vault row"
    assert not _refused(reasons_fn, {"CL-1", "CL-2", "CL-3"})


def test_e5_plant_the_route_before_cl678_never_refuses():
    with pytest.raises(AssertionError):
        _assert_refused_until_the_row_is_committed(lambda texts, head, rows=None: [])


def test_e5_twin_a_class_before_its_vault_row_is_refused_and_named():
    _assert_refused_until_the_row_is_committed(FO.class_order_reasons)
    words = _refused(FO.class_order_reasons, {"CL-1", "CL-2"})[0]
    assert "CL-3" in words and "Commit the vault row first" in words and "CL-678" in words


@pytest.mark.parametrize("texts, head", [
    ({"tools/other.py": "x"}, HEAD),                       # benchmark not in the commit
    ({FO.BENCHMARK: HEAD}, HEAD),                          # unchanged
    ({FO.BENCHMARK: 'FAULT_CLASS = {\n    "CL-1": "K01",\n}\n'}, HEAD),   # a class removed
])
def test_e5_a_commit_adding_no_class_is_never_refused(texts, head):
    def unreadable():
        raise AssertionError("the vault must not even be read")
    assert FO.class_order_reasons(texts, head, rows=unreadable) == []


def test_e5_an_unreadable_vault_refuses_nothing_and_says_so(capsys):
    def boom():
        raise OSError("no vault")
    assert FO.class_order_reasons({FO.BENCHMARK: NEW}, HEAD, rows=boom) == []
    assert "not checked" in capsys.readouterr().out


def test_e5_keys_are_read_from_the_dict_even_when_entries_share_a_line():
    assert FO.class_keys(NEW) == {"CL-1", "CL-2", "CL-3"}


def test_e5_the_real_benchmark_reads_every_class():
    from adaptive_apex.health import benchmark as bm
    assert FO.class_keys((REPO / FO.BENCHMARK).read_text(encoding="utf-8")) == set(bm.FAULT_CLASS)


def test_e5_safe_commit_asks_it_on_estate_commits_only():
    src = (REPO / "tools" / "safe_commit.py").read_text(encoding="utf-8")
    i = src.index("FO.class_order_reasons(texts, head_bm)")
    assert "if estate:" in src[i - 300:i]

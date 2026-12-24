"""F22 / CL-1684: `cost_blocks_for`'s docstring said it "Returns an EMPTY dict
where the stores are missing" while its code returns the `__error__` sentinel
there by design. The contract and the code must name the same shape.

  RED plant   the docstring names the sentinel the code returns, and no longer
              promises an empty dict (failed on HEAD 8259e3c87).
  GREEN twin  the code returns exactly the one-key `__error__` map for an
              absent store, its reason naming the exception (passed on HEAD).
"""
from __future__ import annotations

import datetime as dt

import pytest


@pytest.fixture
def lb(tmp_path):
    import scripts.loop_background as lb
    real = lb.REPO
    lb._COST_BLOCKS.clear()
    lb.REPO = tmp_path / "estate"
    yield lb
    lb.REPO = real
    lb._COST_BLOCKS.clear()


def test_docstring_names_the_sentinel_not_an_empty_dict(lb):
    doc = lb.cost_blocks_for.__doc__
    assert '"__error__"' in doc
    assert "Returns an EMPTY dict" not in doc


def test_absent_store_returns_the_one_key_sentinel(lb):
    b = lb.cost_blocks_for(dt.date(2026, 10, 9))
    assert list(b) == ["__error__"]
    assert b["__error__"]["reason"].startswith("FileNotFoundError")

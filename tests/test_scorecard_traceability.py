"""Every alpha model declares which scorecard row it implements, or that it
does not know.

**THE GAP THIS CLOSES (2026-08-19).** The estate holds a governed 244-strategy
library — `ARCHIVE_Strategy_Scorecard_v1.7_LLM_panel.xlsx` (archived
2026-08-27, was `Adaptive_Apex_Strategy_Scorecard_Final_3.xlsx`), read by
`tools/scorecard_rank.py` under an owner-signed ranking spec — and five
implemented alpha models. Exactly ONE link existed between them: a comment in
`breadth_thrust_v1.py` naming S023. For the other four the link was human
memory.

**The cost of that was already paid.** `ema_regime_v3` was ruled into
`strategy.active` on 2026-08-18, and only the following day's pass found it has
no slotted row and that its four nearest analogues were all REJECTED by the
panel. Nothing surfaced it, because nothing connected a model to a row.

**An unknown recorded as unknown is worth more than a plausible wrong ID**, so
four of the five declare `SCORECARD_ID_UNKNOWN` and the reasoning sits at each
declaration. Nearest-mechanism candidates exist for three of them and every one
is inference from prose: S076 was the closest offered for `trend_breakout_v1`
and is a Donchian 20-55 channel with an ATR stop, against a 20-bar high
breakout behind an ADX/EMA filter.

WHY THIS FILE READS THE WORKBOOK, AND THE BOUNDARY IT DOES NOT CROSS
---------------------------------------------------------------------
`adaptive_apex/` never touches the xlsx; only `tools/` does. This test reads
it, and that is not a new crossing — `tests/test_counterparty_column_excluded.py`
already imports `tools.scorecard_rank` and opens the workbook, under the same
two guards used here: `importorskip("openpyxl")` and a skip when the workbook
is absent. **The runtime boundary is untouched**: nothing in `adaptive_apex/`
gains a dependency on the file, and the workbook is opened READ ONLY and never
saved.
"""
from __future__ import annotations

import importlib
import inspect
import pkgutil

import pytest

import adaptive_apex.alpha as alpha_package
from adaptive_apex.alpha.base import SCORECARD_ID_UNKNOWN, BaseAlphaModel

pytest.importorskip("openpyxl")

from tools import scorecard_rank  # noqa: E402  (after importorskip, by design)

#: The one measured link. Asserted against the ROW TEXT below, never against a
#: literal copied into this file.
KNOWN = {"BreadthThrustModel": "S023 · v1.7"}


def concrete_models() -> dict:
    """Every `BaseAlphaModel` subclass defined under `adaptive_apex/alpha/`.

    Discovered rather than listed, and that distinction is load-bearing: the
    REGISTRY holds only three of the five — `BreadthThrustModel` and
    `EmpiricalBucketForecastModel` are not registered — so a list taken from
    `_STRATEGY_REGISTRY` would silently exempt the only model whose row is
    known.
    """
    found = {}
    for module_info in pkgutil.iter_modules(alpha_package.__path__):
        module = importlib.import_module(
            f"adaptive_apex.alpha.{module_info.name}")
        for _name, obj in vars(module).items():
            if (inspect.isclass(obj) and issubclass(obj, BaseAlphaModel)
                    and obj is not BaseAlphaModel
                    and obj.__module__ == module.__name__):
                found[obj.__name__] = obj
    return found


def test_the_discovery_finds_every_model_including_unregistered_ones():
    """Without this, `concrete_models()` could quietly return three."""
    from adaptive_apex.alpha.registry import _STRATEGY_REGISTRY

    models = concrete_models()
    assert len(models) == 5, sorted(models)
    registered = {c.__name__ for c in _STRATEGY_REGISTRY.values()}
    unregistered = set(models) - registered
    assert unregistered == {"BreadthThrustModel", "EmpiricalBucketForecastModel"}, (
        "the registered/unregistered split moved — if the registry now holds "
        "every model, this file's reason for discovering rather than listing "
        "has changed and should be re-argued, not quietly kept")


@pytest.mark.parametrize("name", sorted(concrete_models()))
def test_every_model_declares_a_scorecard_id(name):
    """**A known ID or an explicit unknown. Neither may be silently absent.**

    Checked on the class's OWN `__dict__`, not with `getattr`: `BaseAlphaModel`
    annotates `scorecard_id` without assigning it, so there is no default to
    inherit — and if one were ever added, an inheriting model would look
    declared while having declared nothing.
    """
    model = concrete_models()[name]
    assert "scorecard_id" in model.__dict__, (
        f"{name} declares no `scorecard_id`. Every alpha model states which "
        "scorecard row it implements, or states that it does not know. "
        "Silence is the condition that let the two estates drift.")
    value = model.__dict__["scorecard_id"]
    assert isinstance(value, str) and value.strip(), f"{name}: empty id"
    if name in KNOWN:
        assert value == KNOWN[name]
    else:
        assert value == SCORECARD_ID_UNKNOWN, (
            f"{name} declares {value!r}. Only {sorted(KNOWN)} has a measured "
            "row; anything else must be SCORECARD_ID_UNKNOWN until a row is "
            "established by measurement rather than by mechanism resemblance.")


def test_a_model_that_declares_nothing_would_fail_the_check():
    """**THE CONTROL.** All five models declare the field today, so the test
    above passes over a uniform collection — the shape this estate has now
    found four times, where a check is green because it measures nothing that
    varies.

    So a model that declares nothing is CONSTRUCTED here and put through the
    same assertion, which must fail on it.
    """
    class Undeclared(BaseAlphaModel):
        def forecast(self, features):        # pragma: no cover - never called
            raise NotImplementedError

    assert "scorecard_id" not in Undeclared.__dict__
    with pytest.raises(AssertionError, match="declares no `scorecard_id`"):
        assert "scorecard_id" in Undeclared.__dict__, (
            "Undeclared declares no `scorecard_id`.")

    # And inheritance must not satisfy it either: a subclass of a model that
    # DOES declare one still has nothing of its own.
    from adaptive_apex.alpha.ema_regime_v3 import EmaRegimeV3

    class Inheriting(EmaRegimeV3):
        pass

    assert getattr(Inheriting, "scorecard_id", None) == SCORECARD_ID_UNKNOWN
    assert "scorecard_id" not in Inheriting.__dict__, (
        "the check reads `__dict__` precisely so an inherited value cannot "
        "pass for a declaration")


@pytest.mark.skipif(not scorecard_rank.WORKBOOK.exists(),
                    reason="strategy scorecard workbook not present")
def test_a_declared_id_exists_in_the_scorecard_and_matches_its_mechanism():
    """**The link, checked against the workbook rather than against a literal.**

    Opened READ ONLY and never saved. Two assertions, and the second is the
    one that matters: an ID that merely EXISTS proves only that somebody typed
    a valid-looking string. This also requires the row's own mechanism text to
    describe what the module implements.
    """
    import openpyxl

    workbook = openpyxl.load_workbook(scorecard_rank.WORKBOOK,
                                      read_only=True, data_only=True)
    try:
        sheet = workbook[scorecard_rank.SHEET_SCORECARD]
        all_rows = list(sheet.iter_rows(values_only=True))
        header, body = all_rows[0], all_rows[1:]
        # The header's first cell is truthy, so it must be dropped explicitly
        # rather than filtered on emptiness — otherwise the library reads 245.
        assert str(header[0]).strip() == "Strategy ID & version", header[0]
        by_id = {str(r[0]).strip(): r for r in body if r and r[0]}
    finally:
        workbook.close()

    assert len(by_id) == 244, f"the library is {len(by_id)} rows, not 244"

    for name, declared in KNOWN.items():
        assert declared in by_id, (
            f"{name} declares {declared!r}, which is not a row in the "
            "scorecard. Either the ID is wrong or the library moved.")
        spec = str(by_id[declared][1]).lower()
        assert "breadth" in spec and "advance/decline" in spec, (
            f"{declared}'s mechanism text no longer describes what "
            f"{name} implements: {spec[:120]}")

    # Every UNKNOWN is genuinely absent from the library's ID space, so the
    # sentinel can never be mistaken for a row.
    assert SCORECARD_ID_UNKNOWN not in by_id

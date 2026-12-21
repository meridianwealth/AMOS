"""CL-1258 (F02, session A14): `ApprovalLedger.requires_approval` must not read a resolver failure as permission.

The row: the helper passed a bare decision-kind STRING to `AuthorityModel.resolve`, which takes a structured
`AuthorityRequest`, and mapped the resulting AttributeError to False ('no approval required'). With the real model,
every non-reserved decision kind read 'not required' while that model refused all capital. A gate that cannot refuse
(K01).

RED plants (fail on the code before the fix): a refused structured request must require approval; a resolver that
raises must require approval; the real model asked with a bare string must require approval; an answer with no
`permitted` must require approval. GREEN twins (pass before and after): a reserved kind requires approval; a
resolver that permits does not; no authority configured stays the reserved set alone (the scenario builders'
construction, unchanged).
"""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from adaptive_apex.governance.authority import (
    AuthorityClass, AuthorityModel, AuthorityRequest, Environment)
from adaptive_apex.runtime.approval_ledger import ApprovalLedger


def _request(cls: AuthorityClass) -> AuthorityRequest:
    return AuthorityRequest(program_stage=0, environment=Environment.LOCAL, authority_requested=cls)


class _Raises:
    def resolve(self, _q):
        raise RuntimeError("resolver down")


class _Permits:
    def resolve(self, _q):
        return SimpleNamespace(permitted=True)


class _NoVerdict:
    def resolve(self, _q):
        return SimpleNamespace()


# ---------------------------------------------------------------- RED plants


def test_plant_a_refused_structured_request_requires_approval():
    assert AuthorityModel().resolve(_request(AuthorityClass.A2)).permitted is False
    ledger = ApprovalLedger(authority=AuthorityModel())
    assert ledger.requires_approval(decision_kind="open_long", request=_request(AuthorityClass.A2)) is True


def test_plant_a_resolver_that_raises_requires_approval():
    assert ApprovalLedger(authority=_Raises()).requires_approval(decision_kind="open_long") is True


def test_plant_the_real_model_asked_with_a_bare_string_requires_approval():
    """The row's exact case: no structured request, so the model cannot answer - that is not a permission."""
    assert ApprovalLedger(authority=AuthorityModel()).requires_approval(decision_kind="open_long") is True


def test_plant_an_answer_with_no_permitted_field_requires_approval():
    assert ApprovalLedger(authority=_NoVerdict()).requires_approval(decision_kind="open_long") is True


def test_plant_a_resolver_failure_is_kept_on_record():
    ledger = ApprovalLedger(authority=_Raises())
    ledger.requires_approval(decision_kind="open_long")
    assert [f["decision_kind"] for f in ledger.resolver_failures()] == ["open_long"]
    assert "resolver down" in ledger.resolver_failures()[0]["error"]


# ---------------------------------------------------------------- GREEN twins


def test_twin_a_reserved_kind_requires_approval():
    assert ApprovalLedger().requires_approval(decision_kind="SIZE_OVERRIDE", reserved=("SIZE_OVERRIDE",)) is True


def test_twin_a_resolver_that_permits_needs_no_approval():
    assert ApprovalLedger(authority=_Permits()).requires_approval(decision_kind="open_long") is False


def test_twin_no_authority_is_the_reserved_set_alone():
    assert ApprovalLedger().requires_approval(decision_kind="open_long") is False


def test_after_fix_a_permitted_structured_request_needs_no_approval():
    """Only meaningful once `request` exists; the real model permits A0 at stage 0 in LOCAL."""
    assert AuthorityModel().resolve(_request(AuthorityClass.A0)).permitted is True
    ledger = ApprovalLedger(authority=AuthorityModel())
    assert ledger.requires_approval(decision_kind="open_long", request=_request(AuthorityClass.A0)) is False

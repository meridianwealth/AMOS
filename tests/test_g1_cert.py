"""
G1-CERT — the gate on the claim "Sharia-compliant" (ARCH-06 amendment,
ratified 2026-07-30).

Two tests carry the amendment's §7 Definition of Done directly:

  * test_g1_cert_does_not_fire_at_the_current_declared_position
  * test_g1_cert_fires_the_moment_external_reliance_is_declared

They exist as a **pair** for the reason M9's false-PASS sweep exists: a gate
that has never been tripped and a gate that cannot be tripped produce the same
green tick. The first test alone would only show G1-CERT wasn't triggered; the
second is the live-oracle proof that it can trigger, so the first one's silence
means something.

The first test is written as a **proof, not an assertion**. It does not take
"no external compliance claim is made" on trust from the config file — it
scans what Apex actually generates and shows the claim is absent there. A
declaration that could not be contradicted by evidence would be worth nothing,
which is the same reason M6 proves the shipped position resolves rather than
declaring that it does.

The rest exercise the amendment §4 registry schema — the certification levels,
the "Mr. Mufti" guard, and the output scan.
"""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

import pytest

from adaptive_apex.compliance.eligibility_registry import (
    CertificationLevel,
    EligibilityRecord,
    EligibilityRegistry,
    Evidence,
    Levels,
    RegistryMisuse,
    Status,
    build_default_registry,
)
from adaptive_apex.compliance.g1_cert import (
    APEX_DECLARED_CLAIM_POSTURE,
    Audience,
    ClaimPosture,
    ClaimPostureMisuse,
    ComplianceClaim,
    assert_no_uncertified_compliance_claim,
    evaluate_g1_cert,
    find_compliance_claims,
    posture_from_config,
)
from adaptive_apex.compliance.sharia import ShariaComplianceGate
from adaptive_apex.compliance.universe import InstrumentSpec
from adaptive_apex.config import get_compliance_config, load_yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
TODAY = date(2026, 7, 30)
ALL_PASS = lambda: Levels(True, True, True, True, True)


def _instrument(**overrides) -> InstrumentSpec:
    fields = dict(
        symbol="BTC-USD", asset_class="crypto", instrument_type="spot",
        venue="kraken", sharia_approved=True,
    )
    fields.update(overrides)
    return InstrumentSpec(**fields)


def _all_incomplete() -> EligibilityRegistry:
    """A register on which *every* record is INCOMPLETE — no source, no
    ruling, nothing certified. The amendment §7 requires both headline tests
    to hold in exactly this state."""
    r = EligibilityRegistry()
    r.register(EligibilityRecord(
        asset_id="BTC-USD", venue="kraken", status=Status.CONDITIONAL,
        evidence=Evidence.S4, levels=ALL_PASS(),
        assessed_on=date(2026, 5, 31), expires_on=date(2026, 11, 30),
        conditions=["interim"]))
    r.register(EligibilityRecord(
        asset_id="ETH-USD", venue="kraken", status=Status.REVIEW,
        evidence=Evidence.S4, levels=ALL_PASS(),
        assessed_on=date(2026, 5, 31), expires_on=date(2026, 11, 30)))
    assert all(rec.certification_level is CertificationLevel.INCOMPLETE
               for rec in r.records.values())
    return r


def _generated_output_surfaces() -> list:
    """Every surface Apex generates or publishes that a reader could take a
    compliance claim from.

    Deliberately includes hand-written external-facing documents alongside
    machine-generated artifacts. The amendment's trigger is *"asserted to any
    party outside the engineering team"*, and a README reaches such a party
    exactly as a generated report does; scanning only the machine output would
    check the surface least likely to editorialise.
    """
    surfaces: list = []

    # 1. What the eligibility registry renders for every shipped record.
    #
    # Each record is resolved **at its own assessment date**, not at one
    # shared constant. ~~`as_of=date(2026, 6, 15)`~~ **CHANGED 2026-08-06.**
    # Open item #48 gave the registry a lower date bound, and the shared
    # constant predated ISUS's record (assessed 2026-07-31) — so this helper
    # started raising, and it would have raised again for the next record
    # assessed after whatever new constant replaced it. A date derived from
    # each record cannot go stale as records are added, which is the property
    # a scan over "every shipped record" needs.
    reg = build_default_registry()
    for (asset, venue) in sorted(reg.records):
        answer = reg.resolve(asset_id=asset, venue=venue,
                             as_of=reg.records[(asset, venue)].assessed_on)
        surfaces.append((f"registry summary {asset}@{venue}", answer.summary()))

    # 2. What the compliance gate renders for the shipped instrument.
    decision = ShariaComplianceGate().evaluate(_instrument(), as_of=date(2026, 6, 15))
    surfaces.append(("ShariaComplianceGate decision", repr(decision)))

    # 3. Published documents.
    for name in ("README.md", "STRATEGY_HISTORY.md"):
        path = REPO_ROOT / name
        if path.exists():
            surfaces.append((name, path.read_text(encoding="utf8", errors="replace")))

    # 4. Run artifacts — the evidence record itself.
    artifacts = REPO_ROOT / "artifacts"
    if artifacts.exists():
        for path in sorted(artifacts.rglob("*")):
            if path.suffix.lower() not in (".json", ".jsonl", ".md", ".txt", ".csv"):
                continue
            if not path.is_file() or path.stat().st_size > 8_000_000:
                continue
            surfaces.append((
                str(path.relative_to(REPO_ROOT)),
                path.read_text(encoding="utf8", errors="replace"),
            ))
    return surfaces


# ══════════════════════════════════ the two Definition-of-Done tests (§7)


def test_g1_cert_does_not_fire_at_the_current_declared_position():
    """Apex's actual configuration — Stage 0-3, own capital only, no external
    'compliant' claim anywhere in generated output — never blocks on G1-CERT.

    Every clause of that sentence is checked, not assumed.
    """
    # The declared posture comes from the shipped config, not a constant.
    posture = posture_from_config(get_compliance_config(load_yaml("config/system.yaml")))
    assert posture == APEX_DECLARED_CLAIM_POSTURE
    assert posture.claim is ComplianceClaim.NONE
    assert posture.audience is Audience.ENGINEERING
    assert posture.external_capital is False

    # ...and the declaration is corroborated by what Apex actually emits.
    surfaces = _generated_output_surfaces()

    # Guard against the vacuous pass: a clean scan of nothing is not evidence.
    # This is the M9 false-PASS lesson — "no claim found" and "nothing was
    # looked at" must not produce the same green tick.
    names = [n for n, _ in surfaces]
    assert len(surfaces) >= 5, f"too few surfaces scanned to mean anything: {names}"
    assert "README.md" in names
    assert any(n.startswith("registry summary") for n in names)
    assert any(n.startswith("artifacts") for n in names)
    assert sum(len(t) for _, t in surfaces) > 10_000

    offences = assert_no_uncertified_compliance_claim(surfaces)
    assert offences == (), (
        "an uncertified compliance claim reached generated output:\n"
        + "\n".join(offences))

    verdict = evaluate_g1_cert(posture, build_default_registry())
    assert verdict.triggered is False
    assert verdict.blocks is False
    assert verdict.blocking_reasons == ()
    assert "dormant" in verdict.summary()


def test_g1_cert_fires_the_moment_external_reliance_is_declared():
    """Negative control. Without this, the test above would show only that
    G1-CERT wasn't tripped — never that it can be."""
    external = ClaimPosture(
        claim=ComplianceClaim.COMPLIANT,
        audience=Audience.EXTERNAL,
        external_capital=False,
        surfaces=("investor factsheet",),
    )
    verdict = evaluate_g1_cert(external, build_default_registry())

    assert verdict.triggered is True
    assert verdict.blocks is True
    assert any("EXTERNAL_COMPLIANCE_CLAIM" in r for r in verdict.trigger_reasons)
    assert any("investor factsheet" in r for r in verdict.trigger_reasons)
    # It names what is missing rather than only refusing.
    assert any("not\nCERTIFIED" in r or "not CERTIFIED" in r
               for r in verdict.blocking_reasons)
    assert verdict.uncertified_records
    assert "NOT SATISFIED" in verdict.summary()


# ══════════════════════════════ both hold with every record INCOMPLETE (§7)


@pytest.mark.parametrize("posture,expected_trigger", [
    (APEX_DECLARED_CLAIM_POSTURE, False),
    (ClaimPosture(claim=ComplianceClaim.COMPLIANT, audience=Audience.EXTERNAL), True),
])
def test_the_incomplete_flag_is_not_what_g1_cert_tests_for(posture, expected_trigger):
    """§7: 'The INCOMPLETE/certification flag remains visible throughout both
    tests. Its presence is not what G1-CERT checks for — only external
    reliance is.'

    So a fully INCOMPLETE register must leave the dormant case dormant and the
    triggered case triggered, exactly as the shipped SCREENED register does.
    """
    verdict = evaluate_g1_cert(posture, _all_incomplete())
    assert verdict.triggered is expected_trigger
    assert verdict.blocks is expected_trigger


# ══════════════════════════════════════════ the §7 boundary condition


def test_outside_capital_triggers_g1_cert_on_its_own():
    """§7: 'If either condition changes before Stage 3 — outside capital
    enters, or "compliant" is asserted to anyone outside engineering — G1-CERT
    correctly begins blocking at that moment, not at Stage 3.'

    Outside capital alone, with no compliance claim made at all.
    """
    verdict = evaluate_g1_cert(
        ClaimPosture(claim=ComplianceClaim.NONE, audience=Audience.ENGINEERING,
                     external_capital=True),
        build_default_registry())
    assert verdict.triggered is True
    assert verdict.blocks is True
    assert any("EXTERNAL_CAPITAL" in r for r in verdict.trigger_reasons)


def test_the_screened_claim_made_externally_does_not_trigger():
    """§2: the screened claim 'may appear internally, and in any external
    material, as long as it is not misrepresented as certification.' It is a
    factual, referenced claim requiring no ruling, so it must not trip a gate
    whose whole subject is certification."""
    verdict = evaluate_g1_cert(
        ClaimPosture(claim=ComplianceClaim.SCREENED, audience=Audience.EXTERNAL,
                     surfaces=("public methodology note",)),
        build_default_registry())
    assert verdict.triggered is False
    assert verdict.blocks is False


def test_a_compliant_claim_made_only_inside_engineering_does_not_trigger():
    """The trigger is external reliance, not the word appearing anywhere."""
    verdict = evaluate_g1_cert(
        ClaimPosture(claim=ComplianceClaim.COMPLIANT, audience=Audience.ENGINEERING),
        build_default_registry())
    assert verdict.triggered is False


def test_g1_cert_passes_once_every_record_is_genuinely_certified():
    """The gate is a gate, not a permanent refusal: satisfy it properly and it
    permits. Distinct from dormancy — `triggered` stays True."""
    reg = EligibilityRegistry()
    reg.register(EligibilityRecord(
        asset_id="BTC-USD", venue="kraken", status=Status.CONDITIONAL,
        evidence=Evidence.S3, levels=ALL_PASS(),
        assessed_on=TODAY, expires_on=TODAY + timedelta(days=120),
        source_ref="AAOIFI SS21 v2015 / house calc v1",
        ruling_authority="Mufti Taqi Usmani, Chairman — AAOIFI Shariah Board",
        certification_level=CertificationLevel.CERTIFIED,
        certification_note=(
            "Reviewed BTC-USD spot at Kraken specifically, including the exact "
            "custody and possession route; ruling issued 2026-07-30."),
        conditions=["spot only"]))

    verdict = evaluate_g1_cert(
        ClaimPosture(claim=ComplianceClaim.COMPLIANT, audience=Audience.EXTERNAL),
        reg)
    assert verdict.triggered is True
    assert verdict.blocks is False
    assert verdict.uncertified_records == ()


def test_an_empty_register_blocks_a_triggered_g1_cert():
    verdict = evaluate_g1_cert(
        ClaimPosture(claim=ComplianceClaim.COMPLIANT, audience=Audience.EXTERNAL),
        EligibilityRegistry())
    assert verdict.blocks is True
    assert any("empty" in r for r in verdict.blocking_reasons)


def test_resolution_is_deterministic_and_reads_no_clock():
    """Same posture as the cost registry and the authority model: a governance
    answer is a pure function of its inputs, so a replayed decision resolves
    identically."""
    posture = ClaimPosture(claim=ComplianceClaim.COMPLIANT, audience=Audience.EXTERNAL)
    assert (evaluate_g1_cert(posture, build_default_registry())
            == evaluate_g1_cert(posture, build_default_registry()))


def test_g1_cert_refuses_to_infer_a_posture():
    with pytest.raises(ClaimPostureMisuse):
        evaluate_g1_cert("COMPLIANT", build_default_registry())


def test_an_unrecognised_claim_in_config_raises_rather_than_defaulting():
    with pytest.raises(ClaimPostureMisuse):
        posture_from_config({"claim": "PROBABLY_FINE"})


def test_a_missing_compliance_block_reads_as_the_weakest_claim():
    """A config omission must never silently declare compliance."""
    assert posture_from_config(get_compliance_config({})) == APEX_DECLARED_CLAIM_POSTURE


# ══════════════════════════════════ amendment §4 — the registry schema


def test_every_record_defaults_to_incomplete():
    rec = EligibilityRecord(
        asset_id="X", venue="ibkr", status=Status.CONDITIONAL,
        evidence=Evidence.S4, levels=ALL_PASS(), assessed_on=TODAY,
        expires_on=TODAY + timedelta(days=30), conditions=["c"])
    assert rec.certification_level is CertificationLevel.INCOMPLETE


def test_the_shipped_interim_record_is_screened_not_certified():
    """Work-order task 1: SCREENED once task 2's source_ref is attached."""
    reg = build_default_registry()
    rec = reg.records[("BTC-USD", "kraken")]
    assert rec.certification_level is CertificationLevel.SCREENED
    assert rec.source_ref and "Approval Pack v1.0" in rec.source_ref
    # Screened is not certified, and the interim record still names nobody.
    assert rec.ruling_authority is None
    assert rec.certification_note is None

    answer = reg.resolve(asset_id="BTC-USD", venue="kraken", as_of=date(2026, 6, 15))
    assert answer.certification_level is CertificationLevel.SCREENED
    assert "no ruling authority" in answer.summary()


def test_screened_requires_a_stored_source_reference():
    with pytest.raises(RegistryMisuse, match="source reference"):
        EligibilityRegistry().register(EligibilityRecord(
            asset_id="X", venue="ibkr", status=Status.CONDITIONAL,
            evidence=Evidence.S4, levels=ALL_PASS(), assessed_on=TODAY,
            expires_on=TODAY + timedelta(days=30), conditions=["c"],
            certification_level=CertificationLevel.SCREENED))


def test_screened_requires_evidence_tier_s2_or_better():
    """S5 is 'unresolved or conflicting' — it cannot support any claim."""
    with pytest.raises(RegistryMisuse, match="evidence tier"):
        EligibilityRegistry().register(EligibilityRecord(
            asset_id="X", venue="ibkr", status=Status.CONDITIONAL,
            evidence=Evidence.S5, levels=ALL_PASS(), assessed_on=TODAY,
            expires_on=TODAY + timedelta(days=30), conditions=["c"],
            source_ref="a source", certification_level=CertificationLevel.SCREENED))


def test_certified_requires_a_named_ruling_authority():
    with pytest.raises(RegistryMisuse, match="named ruling"):
        EligibilityRegistry().register(EligibilityRecord(
            asset_id="X", venue="ibkr", status=Status.CONDITIONAL,
            evidence=Evidence.S4, levels=ALL_PASS(), assessed_on=TODAY,
            expires_on=TODAY + timedelta(days=30), conditions=["c"],
            certification_level=CertificationLevel.CERTIFIED))


def test_certified_requires_a_note_confirming_this_instrument_was_reviewed():
    """The exact gap the amendment §4 names: adding a name to an existing
    engineering-judgment record must not turn it into a certification."""
    with pytest.raises(RegistryMisuse, match="certification note"):
        EligibilityRegistry().register(EligibilityRecord(
            asset_id="X", venue="ibkr", status=Status.CONDITIONAL,
            evidence=Evidence.S4, levels=ALL_PASS(), assessed_on=TODAY,
            expires_on=TODAY + timedelta(days=30), conditions=["c"],
            ruling_authority="Mufti Taqi Usmani, Chairman — AAOIFI Shariah Board",
            certification_level=CertificationLevel.CERTIFIED))


# ------------------------------------------------------- the "Mr. Mufti" guard


@pytest.mark.parametrize("authority", [
    "Mr. Mufti",           # the Approval Pack §15/§16 signature block, verbatim
    "Mufti",
    "Sheikh",
    "Dr, Prof",            # separator present, but still nobody
    "The Mufti — Sheikh",
])
def test_a_bare_title_is_refused_as_a_ruling_authority(authority):
    with pytest.raises(RegistryMisuse):
        EligibilityRegistry().register(EligibilityRecord(
            asset_id="X", venue="ibkr", status=Status.CONDITIONAL,
            evidence=Evidence.S4, levels=ALL_PASS(), assessed_on=TODAY,
            expires_on=TODAY + timedelta(days=30), conditions=["c"],
            ruling_authority=authority))


def test_a_name_with_no_credential_or_affiliation_is_refused():
    with pytest.raises(RegistryMisuse, match="credential or"):
        EligibilityRegistry().register(EligibilityRecord(
            asset_id="X", venue="ibkr", status=Status.CONDITIONAL,
            evidence=Evidence.S4, levels=ALL_PASS(), assessed_on=TODAY,
            expires_on=TODAY + timedelta(days=30), conditions=["c"],
            ruling_authority="Mufti Taqi Usmani"))


def test_an_empty_credential_clause_is_refused():
    with pytest.raises(RegistryMisuse, match="empty"):
        EligibilityRegistry().register(EligibilityRecord(
            asset_id="X", venue="ibkr", status=Status.CONDITIONAL,
            evidence=Evidence.S4, levels=ALL_PASS(), assessed_on=TODAY,
            expires_on=TODAY + timedelta(days=30), conditions=["c"],
            ruling_authority="Mufti Taqi Usmani, "))


def test_a_named_and_credentialed_authority_is_accepted():
    reg = EligibilityRegistry()
    reg.register(EligibilityRecord(
        asset_id="X", venue="ibkr", status=Status.CONDITIONAL,
        evidence=Evidence.S4, levels=ALL_PASS(), assessed_on=TODAY,
        expires_on=TODAY + timedelta(days=30), conditions=["c"],
        ruling_authority="Mufti Taqi Usmani, Chairman — AAOIFI Shariah Board"))
    assert reg.records[("X", "ibkr")].ruling_authority.startswith("Mufti")


def test_the_guard_does_not_block_a_hyphenated_or_transliterated_name():
    """A guard that refused real names would be worse than none — the first
    real authority appointed is the one entry it has to accept."""
    reg = EligibilityRegistry()
    reg.register(EligibilityRecord(
        asset_id="Y", venue="ibkr", status=Status.CONDITIONAL,
        evidence=Evidence.S4, levels=ALL_PASS(), assessed_on=TODAY,
        expires_on=TODAY + timedelta(days=30), conditions=["c"],
        ruling_authority=(
            "Shaykh Abd al-Rahman ibn Nasir, Shariah Supervisory Board "
            "(Islamic Financial Services Board)")))
    assert reg.records[("Y", "ibkr")].ruling_authority


# ------------------------------------------------------- the output scan (§4)


@pytest.mark.parametrize("line", [
    "A modular, Sharia-compliant algorithmic crypto trading system.",   # the README, before
    "AMOS is Shariah Compliant.",
    "Every instrument is compliant.",
    "The universe is fully compliant with Sharia.",
    "Holdings are Sharia certified.",
])
def test_the_output_scan_catches_an_asserted_claim(line):
    hits = find_compliance_claims(f"line one\n{line}\nline three")
    assert len(hits) == 1
    assert "line 2" in hits[0]


@pytest.mark.parametrize("line", [
    "*Screened*, not *compliant*: instruments are evaluated against a standard.",
    "Compliant would mean an appointed Sharia authority had ruled.",
    "See ARCH-06's ratified screened/compliant claim split.",
    "exclude interest-bearing or non-compliant tokens",
    "No instrument here is Sharia-compliant, and none claims to be.",
])
def test_the_output_scan_does_not_flag_prose_discussing_the_claim(line):
    """The rule this scan enforces is the one the amendment's own corrective
    prose obeys. A scan that condemned the sentences doing the right thing
    would be turned off within a week, and then it would catch nothing."""
    assert find_compliance_claims(line) == ()


def test_the_scan_states_its_own_limits_rather_than_implying_completeness():
    """A phrasing that claims certification without the word passes. Recorded
    as a test so the limit is visible where the guarantee is, not only in a
    docstring — §6's human sweep is what covers this, and it stays."""
    assert find_compliance_claims("Approved by our scholars.") == ()


def test_the_scan_permits_the_claim_once_every_record_is_certified():
    reg = EligibilityRegistry()
    reg.register(EligibilityRecord(
        asset_id="BTC-USD", venue="kraken", status=Status.CONDITIONAL,
        evidence=Evidence.S3, levels=ALL_PASS(), assessed_on=TODAY,
        expires_on=TODAY + timedelta(days=120), source_ref="AAOIFI SS21 v2015",
        ruling_authority="Mufti Taqi Usmani, Chairman — AAOIFI Shariah Board",
        certification_level=CertificationLevel.CERTIFIED,
        certification_note="Reviewed BTC-USD spot at Kraken specifically.",
        conditions=["spot only"]))
    assert assert_no_uncertified_compliance_claim(
        [("factsheet", "Sharia-compliant")], reg) == ()


def test_the_scan_reports_an_offence_against_the_shipped_register():
    offences = assert_no_uncertified_compliance_claim(
        [("factsheet", "AMOS is Sharia-compliant")], build_default_registry())
    assert offences
    assert "factsheet" in offences[0]

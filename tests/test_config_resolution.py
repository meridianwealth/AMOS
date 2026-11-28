"""Configuration identity: derivation, the DEFAULT distinction, transitions.

The mechanism built for family G3 (Milestone 14, 2026-08-13). What was missing
is stated in `runtime/config_resolution.py`'s docstring; this file is the
evidence that what was built does it.

**The load-bearing test in this file is
`test_a_file_value_and_an_absent_key_of_the_same_value_are_different_versions`.**
Everything else supports it. If FILE and DEFAULT hash alike, the whole design
collapses back to a file digest and the 160-vs-80 hazard becomes invisible
again.
"""

import copy

import pytest
import yaml

from adaptive_apex.config import load_yaml
from adaptive_apex.runtime.config_resolution import (
    CONFIG_KEYS,
    ConfigIdentity,
    ConfigKeyUnknown,
    ConfigLedger,
    ConfigResolver,
    ConfigTransition,
    ValueSource,
    compute_version,
    resolve_identity,
    resolve_value,
)


@pytest.fixture
def real_cfg():
    return load_yaml("config/system.yaml")


def _write(path, cfg):
    path.write_text(yaml.safe_dump(cfg), encoding="utf-8")


# ═══════════════════════════════════════════════════ derivation and identity

def test_the_version_is_derived_from_content_not_declared(real_cfg):
    """Nothing can assert a version it does not hold.

    This is what separates this field from the run record's `config_version`,
    which is an opaque string the record accepts from whoever writes it.
    """
    a = resolve_identity(real_cfg, computed_at="T0")
    b = resolve_identity(copy.deepcopy(real_cfg), computed_at="T0")
    assert a.version == b.version
    assert a.version == compute_version(a.values)


def test_resolution_is_a_pure_function_of_content_and_moment(real_cfg):
    """Same content, same `computed_at` — identical identity, field for field.

    The determinism rule in one assertion: a replayed run must resolve to the
    configuration the original resolved, not to whatever the file says now.
    """
    a = resolve_identity(real_cfg, computed_at="2026-06-15T08:00:00Z")
    b = resolve_identity(real_cfg, computed_at="2026-06-15T08:00:00Z")
    assert a == b


def test_the_moment_is_carried_but_not_hashed(real_cfg):
    """`resolved_at` moves; the version does not.

    If the moment were hashed, every decision would resolve to a fresh
    version and `ConfigLedger` would report CHANGED on every bar — a change
    detector that fires always says nothing.
    """
    a = resolve_identity(real_cfg, computed_at="T0")
    b = resolve_identity(real_cfg, computed_at="T1")
    assert a.resolved_at != b.resolved_at
    assert a.version == b.version


def test_frozen_is_carried_but_not_hashed(real_cfg):
    """A backtest's identities stay comparable with a live run's.

    Freezing is a claim about HOW configuration was read, not about what it
    says. Hashing it would make byte-identical config look like two
    configurations.
    """
    live = resolve_identity(real_cfg, computed_at="T0", frozen=False)
    held = resolve_identity(real_cfg, computed_at="T0", frozen=True)
    assert live.version == held.version
    assert live.frozen is False and held.frozen is True


def test_every_declared_key_is_resolved(real_cfg):
    identity = resolve_identity(real_cfg, computed_at="T0")
    assert len(identity.values) == len(CONFIG_KEYS)
    assert {v.key for v in identity.values} == {k.key for k in CONFIG_KEYS}


def test_the_real_config_defaults_nothing(real_cfg):
    """Today every declared key is present in the file.

    Asserted so that a key silently dropping out of `system.yaml` shows up
    here as a change rather than as a quietly defaulted value.
    """
    assert resolve_identity(real_cfg, computed_at="T0").defaulted_keys == ()


# ═════════════════════════════════ the distinction the whole design rests on

def test_a_file_value_and_an_absent_key_of_the_same_value_are_different_versions():
    """THE LOAD-BEARING PROPERTY.

    A configuration where somebody wrote `min_net_edge_bps: 25.0` and one
    where the key is absent and the literal supplies 25.0 resolve to the same
    NUMBER and are not the same configuration. One is a decision; the other is
    an accident. A file digest cannot tell them apart. This can.
    """
    absent = {"gates": {"economics": {}}}
    written = {"gates": {"economics": {"min_net_edge_bps": 25.0}}}

    a = resolve_identity(absent, computed_at="T0")
    w = resolve_identity(written, computed_at="T0")

    assert a.value_of("gates.economics.min_net_edge_bps") == 25.0
    assert w.value_of("gates.economics.min_net_edge_bps") == 25.0
    assert a.source_of("gates.economics.min_net_edge_bps") is ValueSource.DEFAULT
    assert w.source_of("gates.economics.min_net_edge_bps") is ValueSource.FILE
    assert a.version != w.version


def test_defaulted_keys_names_exactly_what_the_file_did_not_carry():
    identity = resolve_identity({"gates": {"economics": {}}}, computed_at="T0")
    defaulted = set(identity.defaulted_keys)
    assert "gates.economics.min_net_edge_bps" in defaulted
    assert len(defaulted) == len(CONFIG_KEYS)          # nothing was carried


def test_removing_the_cost_key_is_visible_as_a_default_and_moves_the_version(real_cfg):
    """The registered hazard (operator ruling 3, 2026-08-13), from the
    identity's side. `tests/test_config_getters_unchanged.py` pins the same
    hazard from the getter's side, where it is INVISIBLE — which is the point
    of building this.
    """
    before = resolve_identity(real_cfg, computed_at="T0")
    assert before.source_of("costs.round_trip_cost_bps") is ValueSource.FILE
    assert before.value_of("costs.round_trip_cost_bps") == 160.0

    without = copy.deepcopy(real_cfg)
    del without["gates"]["costs"]["round_trip_cost_bps"]
    after = resolve_identity(without, computed_at="T0")

    assert after.source_of("costs.round_trip_cost_bps") is ValueSource.DEFAULT
    assert "costs.round_trip_cost_bps" in after.defaulted_keys
    assert after.version != before.version


def test_a_cost_default_records_that_it_defaulted_but_not_the_number(real_cfg):
    """The cost of keeping cost literals in `config.py` — stated as a
    limitation in `_DefaultOwnedElsewhere` and asserted here so it cannot
    drift into looking like a bug.

    The alarm fires; the number is one `config.py` line away.
    """
    without = copy.deepcopy(real_cfg)
    del without["gates"]["costs"]["round_trip_cost_bps"]
    identity = resolve_identity(without, computed_at="T0")

    assert identity.value_of("costs.round_trip_cost_bps") is None
    with pytest.raises(ConfigKeyUnknown):
        resolve_value(without, "costs.round_trip_cost_bps")


def test_an_undeclared_key_raises_rather_than_defaulting():
    """A value with no declared default cannot be versioned, and an
    unversioned value inside a versioned decision is the gap itself."""
    with pytest.raises(ConfigKeyUnknown):
        resolve_value({}, "gates.economics.no_such_key")


# ═══════════════════════════════════════════════════════════ the transitions

def test_the_first_resolution_is_not_a_change():
    """There was nothing for it to change from. Reporting one would put a
    CONFIG_CHANGED event on the opening decision of every run."""
    ledger = ConfigLedger()
    assert ledger.observe(resolve_identity({}, computed_at="T0")) is None


def test_an_unchanged_resolution_reports_nothing():
    ledger = ConfigLedger()
    identity = resolve_identity({}, computed_at="T0")
    ledger.observe(identity)
    assert ledger.observe(identity) is None


def test_a_new_version_is_a_change():
    ledger = ConfigLedger()
    ledger.observe(resolve_identity({}, computed_at="T0"))
    moved = resolve_identity(
        {"gates": {"economics": {"min_net_edge_bps": 99.0}}}, computed_at="T1")
    assert ledger.observe(moved) is ConfigTransition.CHANGED


def test_a_returning_version_is_a_rollback_and_is_derived_not_declared():
    """Nothing tells the ledger a rollback happened. It is visible only
    against everything seen so far, which is why this is a ledger and not a
    two-element comparison."""
    ledger = ConfigLedger()
    first = resolve_identity({}, computed_at="T0")
    second = resolve_identity(
        {"gates": {"economics": {"min_net_edge_bps": 99.0}}}, computed_at="T1")

    assert ledger.observe(first) is None
    assert ledger.observe(second) is ConfigTransition.CHANGED
    assert ledger.observe(first) is ConfigTransition.ROLLBACK


def test_a_rollback_is_not_reported_as_a_change():
    """The two are different facts about different failures. An operator
    reading one should not have to guess which happened."""
    ledger = ConfigLedger()
    a = resolve_identity({}, computed_at="T0")
    b = resolve_identity({"strategy": {"active": "mean_reversion_v2"}},
                         computed_at="T1")
    ledger.observe(a)
    ledger.observe(b)
    assert ledger.observe(a) is not ConfigTransition.CHANGED


# ══════════════════════════════════════════ the resolver, and its fast path

def test_the_resolver_resolves_at_each_call_by_default(tmp_path):
    """Not cached at construction. This is the half of the gap no G3 oracle
    requires: `g3_1_oracle` reads the stamped version and would accept one
    cached at session start."""
    path = tmp_path / "system.yaml"
    _write(path, {"gates": {"economics": {"min_net_edge_bps": 25.0}}})
    resolver = ConfigResolver(str(path))
    first = resolver.resolve(computed_at="T0")

    _write(path, {"gates": {"economics": {"min_net_edge_bps": 99.0}}})
    second = resolver.resolve(computed_at="T1")

    assert second.version != first.version
    assert second.value_of("gates.economics.min_net_edge_bps") == 99.0


def test_an_edit_is_detected_through_the_content_cache(tmp_path):
    """THE CACHE'S NEGATIVE CONTROL (ratified condition, 2026-08-13).

    `ConfigResolver` reuses resolved values while the file's BYTES are
    unchanged — measured at 3.825ms -> 0.062ms per decision, which is 19.6s
    across S023's 5,120 calls. A cache that could miss an edit would be a
    change detector blind to changes, so this asserts the fast path is taken
    AND that it steps aside the moment the bytes move.

    Deliberately content-addressed rather than mtime-addressed: two edits
    inside one mtime tick are one edit to a timestamp check and two to this.
    """
    path = tmp_path / "system.yaml"
    _write(path, {"gates": {"economics": {"min_net_edge_bps": 25.0}}})
    resolver = ConfigResolver(str(path))

    first = resolver.resolve(computed_at="T0")
    cached = resolver.resolve(computed_at="T1")

    # The fast path was taken: same values, same version, restamped moment.
    assert cached.version == first.version
    assert cached.values == first.values
    assert cached.resolved_at == "T1"

    # And it does not survive an edit.
    _write(path, {"gates": {"economics": {"min_net_edge_bps": 26.0}}})
    after = resolver.resolve(computed_at="T2")
    assert after.version != first.version
    assert after.value_of("gates.economics.min_net_edge_bps") == 26.0


def test_an_edit_that_only_removes_a_key_is_detected_through_the_cache(tmp_path):
    """The subtler half: an edit that changes no value, only presence.

    A cache keyed on resolved values rather than on bytes would miss this,
    and it is precisely the 160-vs-80 shape.
    """
    path = tmp_path / "system.yaml"
    _write(path, {"gates": {"economics": {"min_net_edge_bps": 25.0}}})
    resolver = ConfigResolver(str(path))
    before = resolver.resolve(computed_at="T0")
    resolver.resolve(computed_at="T1")                    # prime the cache

    _write(path, {"gates": {"economics": {}}})            # same value, absent
    after = resolver.resolve(computed_at="T2")

    assert after.value_of("gates.economics.min_net_edge_bps") == 25.0
    assert after.source_of("gates.economics.min_net_edge_bps") is ValueSource.DEFAULT
    assert after.version != before.version


def test_a_frozen_resolver_holds_its_first_resolution(tmp_path):
    """What a backtest declares. The declaration rides on every identity it
    produces, so a frozen run cannot be mistaken for a live one afterwards."""
    path = tmp_path / "system.yaml"
    _write(path, {"gates": {"economics": {"min_net_edge_bps": 25.0}}})
    resolver = ConfigResolver(str(path), frozen=True)
    first = resolver.resolve(computed_at="T0")

    _write(path, {"gates": {"economics": {"min_net_edge_bps": 99.0}}})
    second = resolver.resolve(computed_at="T1")

    assert second.version == first.version
    assert second.frozen is True


def test_frozen_is_not_the_default():
    """Defaulting to frozen would rebuild exactly the behaviour this closes."""
    assert ConfigResolver().frozen is False

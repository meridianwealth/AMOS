"""F245 / CL-1425: a failed acquisition fetch costs its one call on the
per-day data_fetch_cost line (EODHD: "Failed lookups are charged", quoted in
data_vendors/fetch_memory.py). Plant RED before the build: the failed entry
carried a zero cost vector and the run's metering did not count it.
Twin: a successful fetch is charged one call, as before."""

from tests.test_governed_acquisition_fetch import _node, _provider


def test_plant_a_failed_fetch_is_charged_one_call(tmp_path):
    def boom(n):
        raise RuntimeError("vendor 404")
    prov, _ = _provider(tmp_path, boom)
    node = _node()
    assert prov(node) is None
    (entry,) = prov.drain_pending(node)
    assert "FAILED" in entry.findings
    assert entry.cost_vector["data_fetch_cost"] == 1.0


def test_plant_a_failed_fetch_counts_against_todays_ceiling(tmp_path):
    calls = []

    def fail_then_ok(n):
        calls.append(n.instrument)
        if n.instrument == "A-USD":
            raise RuntimeError("vendor 404")
        return [("d", 1.0)]
    prov, _ = _provider(tmp_path, fail_then_ok, ceiling=1.0)
    assert prov(_node("A-USD")) is None          # failed, but charged
    assert prov(_node("B-USD")) is None          # refused: today's one call is spent
    assert calls == ["A-USD"]


def test_twin_a_successful_fetch_is_charged_one_call(tmp_path):
    prov, _ = _provider(tmp_path, lambda n: [("d", 1.0)])
    node = _node()
    assert prov(node) is not None
    (entry,) = prov.drain_pending(node)
    assert entry.cost_vector["data_fetch_cost"] == 1.0

"""F298 / CL-1288: the host clock's offset against NTP is measured, recorded and paged on.

RED plant: a host clock drifted beyond the live path's 1.0 s tolerance, on the record, must page P1
(before this build nothing measured it, and no rule could). GREEN twin: the same path with the clock
inside tolerance pages nothing. The rest pin what the mechanism does beyond the check: a falseticker is
outvoted, a thin reading never pages, a test never queries a real server, the drift rate and the hours to
tolerance reach the digest line, and `bound_at` answers an audit from the record.
"""
from __future__ import annotations

import struct

from adaptive_apex.alerts import rules
from adaptive_apex.health import host_clock as HCK

NOW = 1_800_000_000.0
EPOCH = 2208988800


def fake_transport(offsets, *, delay=0.02, stratum=2, li=0, fail=(), bad_origin=False):
    """A server whose clock is the host's plus `offsets[host]`; the exchange takes `delay` s, symmetric."""
    def send(host, packet, timeout_s):
        if host in fail:
            raise OSError("timed out")
        sec, frac = struct.unpack_from("!II", packet, 40)
        t0 = sec - EPOCH + frac / 2 ** 32
        srv = t0 + delay / 2 + offsets[host]
        out = bytearray(48)
        out[0] = (li << 6) | (4 << 3) | 4
        out[1] = stratum
        out[24:32] = packet[40:48] if not bad_origin else bytes(8)
        for off in (32, 40):
            struct.pack_into("!II", out, off, int(srv) + EPOCH, int((srv % 1) * 2 ** 32))
        return bytes(out)
    return send


class Clock:
    """The host clock: advances `delay` across each exchange (t0 then t3)."""
    def __init__(self, start, delay=0.02):
        self.t, self.delay, self.n = start, delay, 0

    def __call__(self):
        v = self.t + (self.delay if self.n % 2 else 0.0)
        self.n += 1
        return v


def _observe(root, at, offset, **kw):
    servers = HCK.SERVERS
    offs = kw.pop("offs", None) or {h: offset for h in servers}
    return HCK.observe(str(root), now=at, clock=Clock(at, delay=kw.get("delay", 0.02)), transport=fake_transport(offs, **kw), servers=servers)


def test_red_plant_host_clock_beyond_tolerance_pages_p1(tmp_path):
    row = _observe(tmp_path, NOW, 1.4)
    assert row["state"] == HCK.MEASURED and abs(row["offset_s"] - 1.4) < 1e-3
    cands, diags = rules.host_clock(str(tmp_path), now=NOW + 60)
    assert [c.tier for c in cands] == ["P1"]
    assert cands[0].key == "host_clock:P1" and cands[0].source == HCK.STORE_REL
    assert "1.400" in cands[0].lines[1] or "1.4" in cands[0].lines[1]


def test_green_twin_inside_tolerance_pages_nothing(tmp_path):
    _observe(tmp_path, NOW, 0.47)
    cands, diags = rules.host_clock(str(tmp_path), now=NOW + 60)
    assert cands == [] and diags == []


def test_the_rule_is_in_evaluate():
    import inspect
    assert "host_clock(root, now=now)" in inspect.getsource(rules.evaluate)


def test_loop_alerts_cycle_samples_the_host_clock():
    import inspect
    import scripts.loop_alerts as la
    src = inspect.getsource(la.cycle)
    assert "host_clock" in src and "_hck.observe(root, now=now)" in src


def test_negative_offset_beyond_tolerance_pages_too(tmp_path):
    _observe(tmp_path, NOW, -1.2)
    assert [c.tier for c in rules.host_clock(str(tmp_path), now=NOW)[0]] == ["P1"]


def test_one_falseticker_is_outvoted_not_averaged(tmp_path):
    offs = {h: 0.10 for h in HCK.SERVERS}
    offs[HCK.SERVERS[0]] = 30.0
    row = _observe(tmp_path, NOW, None, offs=offs)
    assert row["state"] == HCK.MEASURED and abs(row["offset_s"] - 0.10) < 1e-3
    assert rules.host_clock(str(tmp_path), now=NOW)[0] == []


def test_thin_reading_is_kept_and_never_pages(tmp_path):
    row = _observe(tmp_path, NOW, 5.0, fail=HCK.SERVERS[:2])
    assert row["state"] == HCK.THIN and row["n"] == 2
    assert [r.get("unused") for r in row["replies"][:2]] == ["no answer", "no answer"]
    cands, diags = rules.host_clock(str(tmp_path), now=NOW)
    assert cands == [] and any("no measured offset" in d for d in diags)


def test_no_answer_at_all_is_a_row_on_the_record(tmp_path):
    row = _observe(tmp_path, NOW, 0.0, fail=HCK.SERVERS)
    assert row["state"] == HCK.UNMEASURED and len(HCK.read(str(tmp_path))) == 1


def test_unsynchronised_or_slow_servers_do_not_vote(tmp_path):
    assert _observe(tmp_path, NOW, 0.1, li=3)["state"] == HCK.UNMEASURED
    assert _observe(tmp_path / "b", NOW, 0.1, stratum=0)["state"] == HCK.UNMEASURED
    assert _observe(tmp_path / "c", NOW, 0.1, delay=0.9)["state"] == HCK.UNMEASURED


def test_samples_at_most_hourly(tmp_path):
    assert _observe(tmp_path, NOW, 0.1) is not None
    assert _observe(tmp_path, NOW + HCK.SAMPLE_EVERY_S - 1, 0.1) is None
    assert _observe(tmp_path, NOW + HCK.SAMPLE_EVERY_S, 0.1) is not None


def test_a_test_never_queries_a_real_server(tmp_path):
    assert HCK.observe(str(tmp_path), now=NOW) is None
    assert HCK.read(str(tmp_path)) == []


def test_drift_rate_and_hours_to_tolerance_reach_the_digest_line(tmp_path):
    for i in range(6):                                  # 60 ms an hour, behind
        _observe(tmp_path, NOW + i * 3600, 0.20 + 0.06 * i)
    res = HCK.assess(HCK.read(str(tmp_path)), now=NOW + 5 * 3600)
    assert abs(res["rate_s_per_h"] - 0.06) < 1e-3
    assert abs(res["hours_to_tolerance"] - (1.0 - 0.50) / 0.06) < 0.2
    line = HCK.describe(res)
    assert "+60 ms/h" in line and "tolerance in" in line


def test_a_sync_starts_a_new_drift_segment(tmp_path):
    for i, o in enumerate((0.3, 0.36, 0.42, 0.01, 0.07)):
        _observe(tmp_path, NOW + i * 3600, o)
    res = HCK.assess(HCK.read(str(tmp_path)), now=NOW + 4 * 3600)
    assert abs(res["rate_s_per_h"] - 0.06) < 1e-3


def test_stale_reading_is_a_diagnostic_and_never_pages(tmp_path):
    _observe(tmp_path, NOW, 1.5)
    cands, diags = rules.host_clock(str(tmp_path), now=NOW + HCK.STALE_S + 1)
    assert cands == [] and any("stale" in d for d in diags)


def test_bound_at_answers_an_audit_from_the_record(tmp_path):
    for i, o in enumerate((0.2, 0.26, 0.32)):
        _observe(tmp_path, NOW + i * 3600, o)
    rows = HCK.read(str(tmp_path))
    b = HCK.bound_at(rows, NOW + 1.5 * 3600)
    assert b["bounded"] and abs(b["bound_s"] - (0.32 + 0.06)) < 2e-3
    assert not HCK.bound_at(rows, NOW - 10)["bounded"]
    assert not HCK.bound_at(rows, NOW + 3 * 3600)["bounded"]


def test_tolerance_is_the_live_paths_not_a_new_number():
    from adaptive_apex.runtime import venue_guard
    assert HCK.TOLERANCE_S == venue_guard.SKEW_TOLERANCE_S


def test_digest_carries_the_host_clock_line(tmp_path):
    import inspect
    src = inspect.getsource(rules)
    assert "_HCK.describe(_HCK.assess(" in src and "host clock: no offset record yet" in src


def test_a_newer_thin_reading_inside_tolerance_withholds_a_stale_page(tmp_path):
    """Gate trial 1's finding: a sync between a measured beyond-tolerance reading and a thin one must not page."""
    _observe(tmp_path, NOW, 1.6)
    _observe(tmp_path, NOW + HCK.SAMPLE_EVERY_S, 0.02, fail=HCK.SERVERS[:2])
    cands, diags = rules.host_clock(str(tmp_path), now=NOW + HCK.SAMPLE_EVERY_S)
    assert cands == [] and any("newer THIN reading" in d for d in diags)
    _observe(tmp_path, NOW + 2 * HCK.SAMPLE_EVERY_S, 1.7, fail=HCK.SERVERS[:2])     # thin and still beyond: pages
    assert [c.tier for c in rules.host_clock(str(tmp_path), now=NOW + 2 * HCK.SAMPLE_EVERY_S)[0]] == ["P1"]


def test_a_reply_that_does_not_echo_our_transmit_does_not_vote(tmp_path):
    row = _observe(tmp_path, NOW, 3.0, bad_origin=True)
    assert row["state"] == HCK.UNMEASURED
    assert all("originate" in r["unused"] for r in row["replies"])


def test_the_page_is_put_in_plain_words(tmp_path):
    from adaptive_apex.alerts import wording
    _observe(tmp_path, NOW, 1.4)
    c = rules.host_clock(str(tmp_path), now=NOW)[0][0]
    out = wording.plain(c)
    assert out[0].startswith("This computer's clock") and "w32tm /resync" in out[2]

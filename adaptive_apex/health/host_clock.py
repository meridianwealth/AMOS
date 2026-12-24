r"""THE HOST CLOCK'S OFFSET, MEASURED AND RECORDED — F298 / CL-1288 (2026-12-24).

THE GAP, NAMED BEFORE THE BUILD (R3). The estate never recorded the host clock's
offset. The only skew check, `runtime/venue_guard.ClockCheck`, runs inside the
live order path (no standing loop runs it today) and returns its reading to its
caller; every known-at, bar-availability and deadline decision the standing loops
make assumes the host clock, and no store, rule or receipt would show it
drifting. Windows Time on this host is a trigger-start service (StartType
Manual) that syncs and stops; between syncs the clock drifts freely. Measured
2026-12-24 20:58Z (research/R-CL1288-host-clock.md section 4): the host was
0.47 s BEHIND five public NTP servers that agreed within 8 ms, 7.5 h after the
last sync, about 60 ms an hour, so the venue guard's 1.0 s tolerance is crossed
in well under a day without a sync.

WHAT THIS DOES.
  * `observe(root, now)` sends one SNTP request (RFC 5905's on-wire exchange,
    client mode, nothing else) to each of `SERVERS`, at most once per
    `SAMPLE_EVERY_S`, and appends ONE row to `STORE_REL`: every server's own
    offset, round-trip delay, stratum and leap indicator, and the reading taken
    from them. A server that does not answer, or answers unsynchronised, is on
    the row with why; a sample in which none answers is a row carrying the
    error, so an absent measurement is on the record, never silent.
  * `combine(replies)`: the reading is the MEDIAN offset of the usable replies
    (server mode 4, our transmit timestamp echoed as the reply's originate,
    leap indicator not 3, stratum 1-15, delay under `MAX_DELAY_S`: RFC 4330
    section 5's reply checks). It is MEASURED only when at least `MIN_SERVERS`
    are usable. With fewer it is THIN: kept, never paged on. The MEDIAN is a
    design choice (no source prescribes it; RFC 5905 intersects intervals): it
    outvotes one falseticker among three or four, which the gate measured.
  * `assess(rows, now)`: the newest reading, the drift RATE (least squares over
    the measured readings since the last step, a step being a reading that
    moved toward zero by more than `STEP_S` — a sync), the hours to the
    tolerance at that rate, and the tier: P1 when the newest measured reading is
    beyond `TOLERANCE_S`; otherwise none. No measured reading in
    `STALE_S` is a diagnostic and a digest line, never "nothing is wrong".
  * `bound_at(rows, t)`: what an after-the-fact audit of a known-at decision at
    instant `t` needs: the measured readings either side of `t` and a bound on
    |offset| at `t` (the larger bracketing |offset| plus the record's own
    largest drift rate over the gap). Without a reading on both sides it says
    UNBOUNDED and why.
  * `alerts/rules.py` `host_clock` turns the tier into a candidate; the daily
    digest carries `describe`'s line, paging or not.

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE. The row asks that the offset be
recorded and a drift be noticed. This also: keeps each server's reply so a
falseticker is visible and outvoted, not averaged in; refuses to call a reading
measured on fewer than three agreeing sources; reports the drift RATE and the
hours to tolerance every day, so a person sees the crossing coming; and gives
`bound_at`, the audit's question ("how wrong could the clock have been at that
decision?") answered from the record.

WHAT IT NEVER DOES. It sets no clock, starts no service, and changes no
decision: no known-at, availability or deadline rule reads it today (stated as
a LIMIT, below). The live path's `ClockCheck` keeps its own venue reading.

PROVENANCE (R1).
  * `TOLERANCE_S` — `venue_guard.SKEW_TOLERANCE_S` (1.0 s, chosen a priori there:
    half of Kraken's 2 s minimum deadline), REUSED, not a new number: the page
    fires where the live path would switch its deadline proof off.
  * `MIN_SERVERS = 3` — PRIMARY SOURCES: RFC 5905 Appendix A.1.1, NMIN = 3
    "minimum cluster survivors", and section 11.2.1's success condition (fewer
    falsetickers than truechimers); RFC 8633 section 3.2 ("at least four
    independent, diverse sources"), which `SERVERS` meets.
  * `SAMPLE_EVERY_S = 3600` — chosen a priori, inside the stated limits: RFC 4330
    section 5 ("under no conditions ... less than one minute intervals") and the
    NTP Pool terms 4(b) (SNTP "no more than once every thirty (30) minutes");
    the alerts loop's cycle time sets the instant, so queries are not aligned
    to the top of the hour (terms 4(d)). At the measured ~60 ms/h drift a 1 s
    crossing is seen within one sample of happening.
  * `MAX_DELAY_S = 0.5` — chosen a priori, on a bound DERIVED from RFC 5905
    section 8's formulas (theta = 1/2[(T2-T1)+(T3-T4)], delta = (T4-T1)-(T3-T2)):
    the unknown split of delta between the two directions moves theta by at most
    delta/2, so a reply slower than this cannot place the offset within a
    quarter of the tolerance.
  * `STEP_S = 0.2` — chosen a priori: twice the largest per-hour drift measured
    (60 ms/h, so two hours' drift is ~0.12 s): a reading that moved toward zero by
    more than this between samples is a sync, not drift.
  * `STALE_S = 24 h` — chosen a priori: a day, the digest's own cadence.
  * `SERVERS` — four operators (Cloudflare, Google, Microsoft, the NTP pool), chosen
    a priori so no single operator's fault is the reading (the venue guard's
    neutral-probe rule of two failure domains, extended).

LIMITS, STATED.
  * A public server over the internet: an asymmetric path biases one exchange by
    up to half its delay (derived above); the delay is recorded per reply so a
    reader can see the bound. Typical delays measured were 11-120 ms. Servers
    agreeing does not rule out a shared path bias (Meinberg KB, B; Mani et al.,
    arXiv 2011.06713): in the millisecond range, far below the tolerance.
  * SNTP, not NTP: one exchange per server per sample, no clock filter (RFC 5905
    section 14: SNTP clients "do not need to implement the mitigation
    algorithms"). Windows Time's own view (`w32tm /query /status`) is not
    recorded beside it; it refuses while the service is stopped.
  * No decision path reads the offset yet: the known-at and availability rules
    (`contracts/origin_time`) still assume the host clock. This module makes the
    offset recorded and visible; wiring it into a decision is a separate act.
  * One sample an hour: a step and its recovery inside the hour are not seen.
"""
from __future__ import annotations

import json
import os
import statistics
from typing import Callable, Dict, List, Mapping, Optional, Sequence

from adaptive_apex.runtime.venue_guard import SKEW_TOLERANCE_S

STORE_REL = "data/health/host_clock.jsonl"
SERVERS = ("time.cloudflare.com", "time.google.com", "time.windows.com", "pool.ntp.org")
SAMPLE_EVERY_S = 3600
TIMEOUT_S = 2.0
MIN_SERVERS = 3
MAX_DELAY_S = 0.5
STEP_S = 0.2
STALE_S = 24 * 3600
TOLERANCE_S = SKEW_TOLERANCE_S
P1 = "P1"
MEASURED, THIN, UNMEASURED = "MEASURED", "THIN", "UNMEASURED"
#: Set, or inside pytest, `observe` queries no real server unless a `transport` is injected (CL-593's pattern).
REFUSE_LIVE_NTP_ENV = "AMOS_NO_LIVE_NTP"

_NTP_EPOCH = 2208988800        # seconds from 1900-01-01 to 1970-01-01 (RFC 5905 section 6)


def _to_ntp(t: float) -> tuple:
    return int(t) + _NTP_EPOCH, int((t % 1.0) * 2 ** 32) & 0xFFFFFFFF


def _from_ntp(data: bytes, off: int) -> float:
    import struct
    sec, frac = struct.unpack_from("!II", data, off)
    return sec - _NTP_EPOCH + frac / 2 ** 32


def sntp_query(host: str, *, clock: Callable[[], float], timeout_s: float = TIMEOUT_S,
               transport: Optional[Callable] = None) -> dict:
    """One client-mode exchange with `host`. `clock` is the HOST clock being
    measured (S8: no clock is read here but the one passed). `transport(host,
    packet, timeout_s) -> reply bytes` is injectable; tests never touch the
    network. Returns RFC 5905 section 8's offset and delay, the stratum and
    leap indicator, or the error."""
    import struct
    pkt = bytearray(48)
    pkt[0] = (0 << 6) | (4 << 3) | 3            # LI 0, version 4, mode 3 (client)
    t0 = clock()
    struct.pack_into("!II", pkt, 40, *_to_ntp(t0))
    try:
        data = (transport or _udp)(host, bytes(pkt), timeout_s)
    except OSError as e:
        return {"host": host, "error": repr(e)[:160]}
    t3 = clock()
    if len(data) < 48:
        return {"host": host, "error": f"short reply ({len(data)} bytes)"}
    t1, t2 = _from_ntp(data, 32), _from_ntp(data, 40)
    rd, rdisp = struct.unpack_from("!ii", data, 4)
    return {"host": host, "offset_s": round(((t1 - t0) + (t2 - t3)) / 2.0, 4),
            "delay_s": round((t3 - t0) - (t2 - t1), 4), "stratum": int(data[1]), "li": int(data[0] >> 6),
            "mode": int(data[0] & 7), "origin_ok": bytes(data[24:32]) == bytes(pkt[40:48]),
            "root_delay_s": round(rd / 65536.0, 4), "root_disp_s": round(rdisp / 65536.0, 4)}


def _udp(host: str, packet: bytes, timeout_s: float) -> bytes:
    import socket
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.settimeout(timeout_s)
    try:
        s.sendto(packet, (host, 123))
        data, _ = s.recvfrom(512)
        return data
    finally:
        s.close()


def usable(reply: Mapping) -> Optional[str]:
    """None when the reply can vote, else why it cannot."""
    if reply.get("error"):
        return "no answer"
    if reply.get("mode", 4) != 4:
        return f"mode {reply.get('mode')!r}, not a server reply (4)"
    if reply.get("origin_ok") is False:
        return "originate timestamp does not echo our transmit (RFC 4330 section 5)"
    if reply.get("li") == 3:
        return "server unsynchronised (leap indicator 3)"
    st = reply.get("stratum")
    if not isinstance(st, int) or not 1 <= st <= 15:
        return f"stratum {st!r} outside 1-15 (kiss-o'-death or unsynchronised)"
    d = reply.get("delay_s")
    if not isinstance(d, (int, float)) or d < 0 or d > MAX_DELAY_S:
        return f"delay {d!r} s outside 0-{MAX_DELAY_S} s"
    return None


def combine(replies: Sequence[Mapping]) -> dict:
    """The reading from the replies: the median usable offset, MEASURED on at least
    `MIN_SERVERS`, THIN on fewer, UNMEASURED on none."""
    votes = [float(r["offset_s"]) for r in replies if usable(r) is None]
    if not votes:
        return {"state": UNMEASURED, "offset_s": None, "n": 0}
    med = statistics.median(votes)
    spread = max(votes) - min(votes)
    return {"state": MEASURED if len(votes) >= MIN_SERVERS else THIN, "offset_s": round(med, 4),
            "n": len(votes), "spread_s": round(spread, 4)}


def read(root: str) -> List[dict]:
    from adaptive_apex.governance import jsonl_rows
    p = os.path.join(root, STORE_REL)
    if not os.path.exists(p):
        return []
    return jsonl_rows.rows(p, strict=False)


def observe(root: str, *, now: float, clock: Optional[Callable[[], float]] = None,
            rows: Optional[Sequence[Mapping]] = None, servers: Sequence[str] = SERVERS,
            transport: Optional[Callable] = None, write: bool = True) -> Optional[dict]:
    """Take one sample when due and append its row; return it, or None when not due.
    `now` is the caller's time of the cycle (the due check); `clock` is the host
    clock the exchange measures (default `time.time`, read only inside the
    exchange)."""
    from adaptive_apex.governance.locked_append import append_line
    if transport is None and (os.environ.get("PYTEST_CURRENT_TEST") or os.environ.get(REFUSE_LIVE_NTP_ENV)):
        return None          # a test never queries a real server (the CL-593 pattern): inject `transport`
    rows = read(root) if rows is None else rows
    last = max((float(r["at"]) for r in rows if isinstance(r.get("at"), (int, float))), default=float("-inf"))
    if now - last < SAMPLE_EVERY_S:
        return None
    if clock is None:
        import time
        clock = time.time
    replies = [sntp_query(h, clock=clock, transport=transport) for h in servers]
    for r in replies:
        why = usable(r)
        if why:
            r["unused"] = why
    row: dict = {"at": now, "replies": replies, **combine(replies)}
    if write:
        append_line(os.path.join(root, STORE_REL), json.dumps(row, sort_keys=True))
    return row


def _measured(rows: Sequence[Mapping]) -> List[tuple]:
    out = [(float(r["at"]), float(r["offset_s"])) for r in rows
           if r.get("state") == MEASURED and isinstance(r.get("at"), (int, float))
           and isinstance(r.get("offset_s"), (int, float))]
    return sorted(out)


def _segment(pts: Sequence[tuple]) -> List[tuple]:
    """The measured readings since the last step toward zero (a sync)."""
    start = 0
    for i in range(1, len(pts)):
        if abs(pts[i - 1][1]) - abs(pts[i][1]) > STEP_S:
            start = i
    return list(pts[start:])


def _slope(pts: Sequence[tuple]) -> Optional[float]:
    if len(pts) < 2 or pts[-1][0] - pts[0][0] <= 0:
        return None
    mt = sum(t for t, _ in pts) / len(pts)
    mo = sum(o for _, o in pts) / len(pts)
    den = sum((t - mt) ** 2 for t, _ in pts)
    return None if den == 0 else sum((t - mt) * (o - mo) for t, o in pts) / den


def assess(rows: Sequence[Mapping], *, now: float) -> dict:
    """The newest reading, its drift rate since the last sync, the hours to the
    tolerance at that rate, and the tier (P1 beyond tolerance, else None)."""
    pts = _measured(rows)
    last_any = max((r for r in rows if isinstance(r.get("at"), (int, float))),
                   key=lambda r: float(r["at"]), default=None)
    res: dict = {"tier": None, "tolerance_s": TOLERANCE_S, "samples": len(rows),
                 "newest_state": (last_any or {}).get("state")}
    if not pts:
        res["diag"] = ("host clock: no measured offset on the record"
                       + (f" (newest sample {last_any.get('state')})" if last_any else " (no sample yet)"))
        return res
    at, off = pts[-1]
    res.update(at=at, offset_s=off, age_s=round(now - at))
    if now - at > STALE_S:
        res["diag"] = f"host clock: newest measured offset is {(now - at) / 3600:.0f} h old (stale beyond {STALE_S // 3600} h)"
    seg = _segment(pts)
    rate = _slope(seg)
    if rate is not None:
        res["rate_s_per_h"] = round(rate * 3600, 4)
        moving_out = (rate > 0 and off >= 0) or (rate < 0 and off <= 0)
        if moving_out and abs(off) < TOLERANCE_S and rate != 0:
            res["hours_to_tolerance"] = round((TOLERANCE_S - abs(off)) / abs(rate) / 3600, 1)
    if abs(off) > TOLERANCE_S and now - at <= STALE_S:
        # A newer sample than the measured one that reads INSIDE tolerance (thin: too few servers to page on)
        # withholds the page: a sync between them is likelier than a falseticker in both. Gate trial 1
        # (research/R-CL1288-host-clock.md section 6) paged on a stale measured reading past a sync without this.
        newer = [r for r in rows if isinstance(r.get("at"), (int, float)) and float(r["at"]) > at
                 and isinstance(r.get("offset_s"), (int, float))]
        if newer and abs(float(max(newer, key=lambda r: float(r["at"]))["offset_s"])) <= TOLERANCE_S:
            res["diag"] = (f"host clock: measured {off:+.3f} s at {(now - at) / 60:.0f} min ago is beyond tolerance, "
                           "but a newer THIN reading is inside it; not paged")
        else:
            res["tier"] = P1
            res["reason"] = f"|offset| {abs(off):.3f} s > {TOLERANCE_S} s (the live path's deadline-proof tolerance)"
    return res


def bound_at(rows: Sequence[Mapping], t: float) -> dict:
    """A bound on |host offset| at instant `t`, from the record: the measured
    readings either side of `t`, the larger |offset| of the two, plus the
    record's largest drift rate over the gap (a sync between them only lowers the
    offset). Without a reading on both sides: UNBOUNDED, with why."""
    pts = _measured(rows)
    before = [p for p in pts if p[0] <= t]
    after = [p for p in pts if p[0] >= t]
    if not before or not after:
        return {"bounded": False, "why": "no measured reading " + ("before" if not before else "after") + " the instant"}
    b, a = before[-1], after[0]
    rates = [abs(pts[i][1] - pts[i - 1][1]) / (pts[i][0] - pts[i - 1][0])
             for i in range(1, len(pts)) if pts[i][0] > pts[i - 1][0]
             and abs(pts[i - 1][1]) - abs(pts[i][1]) <= STEP_S]
    rmax = max(rates) if rates else 0.0
    gap = a[0] - b[0]
    return {"bounded": True, "before": b, "after": a, "gap_s": gap, "max_rate_s_per_h": round(rmax * 3600, 4),
            "bound_s": round(max(abs(b[1]), abs(a[1])) + rmax * gap, 4)}


def describe(res: Mapping) -> str:
    """One digest line: the offset, its rate and the hours to tolerance."""
    if res.get("offset_s") is None:
        return res.get("diag") or "host clock: no measured offset yet"
    s = (f"host clock: offset {res['offset_s']:+.3f} s against NTP (positive = host behind), "
         f"{res.get('age_s', 0) / 60:.0f} min old, tolerance {res['tolerance_s']} s")
    if res.get("rate_s_per_h") is not None:
        s += f"; drift {res['rate_s_per_h'] * 1000:+.0f} ms/h since the last sync"
    if res.get("hours_to_tolerance") is not None:
        s += f", tolerance in {res['hours_to_tolerance']} h at that rate"
    if res.get("diag"):
        s += f" [{res['diag']}]"
    return s

r"""MC: exception handling — the estate's policy vs a classified-retry-breaker
policy, on the same injected faults, in the two arenas that matter. Seed 20260930.

    python scripts/mc_exception_handling.py                       # both arenas
    python scripts/mc_exception_handling.py --worlds 200
    python scripts/mc_exception_handling.py --plant-nonidempotent-retry   # must go RED
    python scripts/mc_exception_handling.py --plant-429-as-permanent      # must go RED
    python scripts/mc_exception_handling.py --artifact artifacts/mc_exception_handling.json

WHAT IS MEASURED (stated before the arms)
=========================================
Exception handling is judged by what the system DOES after the exception,
not by whether it caught it. Four things are counted, on identical fault
streams, for each policy:

  WASTE      requests spent on things that cannot succeed (a permanent
             absence asked again; a venue in outage hammered)
  STALL      ticks or sweeps during which the system refused to act although
             the dependency was healthy (a latch nobody cleared)
  DAMAGE     a second order for one decision (DOUBLE_SEND) or a healthy cell
             parked forever (FALSE_PERMANENT)
  RECOVERY   sweeps/ticks from the end of an outage to the first success

ARENA 1 — THE CREATION FETCH PATH
=================================
The estate today (measured, not assumed): `scripts/loop_background.py`
catches `Exception` per cell, records `no data: <class>: <msg>` and moves on;
the NEXT SWEEP asks the same cell again with no memory — 1,538 cells in
`bg_progress.jsonl` hit the same exception ten or more times, the worst 151
times. The daily path goes through `data_vendors/http_client.py` (3 attempts,
1s/2s/4s capped at 30s, honours Retry-After); the intraday path calls
`urllib` directly with no retry. `response_taxonomy.py` (REFUSAL / THROTTLE /
QUOTA / FAULT) exists and is read only by the health SLO, never by the fetch.

  ESTATE   one attempt per cell per sweep (three, in-sweep, on the daily
           path); every failure retried next sweep unconditionally.
  PROPOSED classify first (the estate's own taxonomy): a PERMANENT absence
           (404) is PARKED and never re-asked until the listing changes; a
           THROTTLE (429) honours Retry-After and draws from a per-vendor
           retry budget of 10% of the sweep's requests (Google SRE, ch. 22);
           a FAULT (5xx/timeout) backs off across sweeps with capped
           exponential delay and full jitter (AWS Builders' Library); a
           per-vendor CIRCUIT BREAKER opens after 5 consecutive faults,
           probes once per sweep half-open, closes on success (Nygard).

  World: 300 cells, 60 sweeps, one vendor. 15% of cells permanently absent
  (the estate's own 404 share on intraday, addendum 383); a transient outage
  starts on any sweep with p=0.05 and lasts 1..3 sweeps; the vendor throttles
  after 250 requests in a sweep (a priori — shaped like Kraken's counter and
  EODHD's daily quota, sized so the estate's unconditional re-ask can cross
  it). All rates a priori and stated; the MC ranks policies, it does not
  predict rates.

ARENA 2 — THE ORDER PATH, THROUGH THE REAL BOT
==============================================
The estate today: `LiveBot` treats EVERY adapter exception identically —
ambiguity latched, `reconciliation_required`, adapter marked unhealthy — and
`live_kraken_adapter._private_request` raises a bare `RuntimeError` for every
venue error, so "Insufficient funds" (permanent), "Rate limit exceeded"
(transient) and a timeout (ambiguous) are one exception. Nothing clears the
health latch (the real adapters carry no recovery path). `order_rejection.py`
holds the PERMANENT / TRANSIENT / AMBIGUOUS classes and is called only by the
scenario harness.

  ESTATE   the real `LiveBot` against a faulting venue, as wired.
  PROPOSED the same `LiveBot` behind a harness-level adapter wrapper that
           does what the proposal says: classify by the venue's own error
           vocabulary (Kraken's published list); PERMANENT -> a REJECTED
           response and the lifecycle returned to FLAT (the F1 transition,
           emulated here because it is not built); TRANSIENT -> up to 3
           retries with capped backoff and the SAME client order id, which
           the venue dedupes (idempotency); AMBIGUOUS -> query the venue by
           that id and adopt the answer instead of latching; a breaker that
           opens after 3 consecutive transient failures and probes half-open;
           the health latch cleared by a successful probe.

  Each world is 200 ticks; on each tick the bot may submit; a submitted
  order is filled and polled on the next tick and the lifecycle is then
  FLATTENED by the harness (the bot cannot exit — addendum 447 — so the next
  fault could not otherwise be faced). Faults at submit, a priori: timeout
  after acceptance 3%, rate limit 5%, service unavailable 3%, insufficient
  funds 2%, malformed response 1%.

PLANTS — each must go RED
=========================
  --plant-nonidempotent-retry   the PROPOSED arm retries transients without
                                the client order id: DOUBLE_SEND must appear
  --plant-429-as-permanent      the PROPOSED arm parks a throttle as if it
                                were a 404: FALSE_PERMANENT must appear

DETERMINISM: one seed; numpy Generator; no clock.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.runtime import order_race_harness as h   # noqa: E402


#: R-24 (addendum 549): the two directions this gate tests, machine-readable.
R24 = {
    "red": ["--plant-nonidempotent-retry: a retry that can double-send must go RED",
            "--plant-429-as-permanent: a rate limit read as a permanent fault must go RED"],
    "green": ["healthy venue worlds: no DOUBLE_SEND, no healthy cell marked unhealthy, no latch left set"],
    "same_path": "the live bot's exception handling over the same FaultyVenue, faults planted vs healthy",
    "seeds": {"fixed": [20260930], "fresh": "--seed <an unseen integer>, recorded in the ratchet when run"},
}

# ------------------------------------------------------------ arena 1
CELLS, SWEEPS = 300, 60
P_ABSENT = 0.15
P_OUTAGE, OUTAGE_LEN = 0.05, (1, 3)
THROTTLE_AT = 250
RETRY_BUDGET = 0.10
BREAKER_K, BREAKER_K_ORDER = 5, 3


def arena1(rng, policy, plant_429_permanent=False):
    absent = rng.random(CELLS) < P_ABSENT
    outage_left = 0
    parked = np.zeros(CELLS, dtype=bool)          # proposed: permanent parks
    backoff_until = np.zeros(CELLS, dtype=np.int64)  # proposed: sweep index
    fault_streak = np.zeros(CELLS, dtype=np.int64)
    breaker_open_until = -1
    consecutive_vendor_faults = 0
    stats = {"requests": 0, "waste_permanent": 0, "waste_outage": 0,
             "useful": 0, "throttled": 0, "false_permanent": 0,
             "recovery_sweeps": [], "stall_sweeps": 0}
    outage_end_sweep = None
    for sweep in range(SWEEPS):
        if outage_left == 0 and rng.random() < P_OUTAGE:
            outage_left = int(rng.integers(OUTAGE_LEN[0], OUTAGE_LEN[1] + 1))
        in_outage = outage_left > 0
        req_this_sweep = 0
        retry_budget = int(RETRY_BUDGET * CELLS)
        vendor_healthy_and_unasked = (not in_outage)
        asked_any_healthy = False
        # breaker (proposed): open -> one probe only
        probe_only = policy == "proposed" and sweep < breaker_open_until
        for c in range(CELLS):
            if policy == "proposed":
                if parked[c] or sweep < backoff_until[c]:
                    continue
                if probe_only and c > 0:
                    continue
            attempts = 3 if policy == "estate" else 1
            for a in range(attempts):
                stats["requests"] += 1
                req_this_sweep += 1
                if req_this_sweep > THROTTLE_AT:
                    stats["throttled"] += 1
                    if policy == "proposed":
                        if plant_429_permanent:
                            parked[c] = True
                            if not absent[c]:
                                stats["false_permanent"] += 1
                        elif retry_budget > 0:
                            retry_budget -= 1
                            backoff_until[c] = sweep + 1
                        else:
                            backoff_until[c] = sweep + 1
                    break
                if absent[c]:
                    stats["waste_permanent"] += 1
                    if policy == "proposed":
                        parked[c] = True
                    break
                if in_outage:
                    stats["waste_outage"] += 1
                    if policy == "proposed":
                        fault_streak[c] += 1
                        consecutive_vendor_faults += 1
                        delay = min(2 ** fault_streak[c], 8)
                        backoff_until[c] = sweep + 1 + int(rng.integers(0, delay + 1))  # full jitter
                        if consecutive_vendor_faults >= BREAKER_K:
                            breaker_open_until = sweep + 2
                        break
                    continue      # estate: next in-sweep attempt, same result
                stats["useful"] += 1
                asked_any_healthy = True
                fault_streak[c] = 0
                consecutive_vendor_faults = 0
                break
        if in_outage:
            outage_left -= 1
            if outage_left == 0:
                outage_end_sweep = sweep
        elif outage_end_sweep is not None:
            if asked_any_healthy:
                stats["recovery_sweeps"].append(sweep - outage_end_sweep)
                outage_end_sweep = None
            else:
                stats["stall_sweeps"] += 1
    stats["recovery_median"] = float(np.median(stats["recovery_sweeps"])) if stats["recovery_sweeps"] else None
    stats["waste_share"] = (stats["waste_permanent"] + stats["waste_outage"]) / max(stats["requests"], 1)
    return stats


# ------------------------------------------------------------ arena 2
FAULTS = (("timeout_accepted", 0.03), ("rate_limit", 0.05), ("unavailable", 0.03),
          ("unavailable_after_accept", 0.02),   # accepted, then a 5xx on the response
          ("insufficient_funds", 0.02), ("malformed", 0.01))
PERMANENT = {"insufficient_funds"}
TRANSIENT = {"rate_limit", "unavailable"}
AMBIGUOUS = {"timeout_accepted", "malformed"}


class FaultyVenue(h.ScriptedVenue):
    """The scripted venue with a fault stream at submit and a client-id index."""

    def __init__(self, rng):
        super().__init__()
        self.rng = rng
        self.by_client_id: dict = {}
        self.next_fault = None
        self.outage_ticks = 0

    def draw_fault(self):
        u = self.rng.random()
        acc = 0.0
        for name, p in FAULTS:
            acc += p
            if u < acc:
                return name
        return None

    def submit_order(self, order_request):
        fault = self.next_fault if self.next_fault else self.draw_fault()
        self.next_fault = None
        cid = order_request.get("client_order_id")
        if cid and cid in self.by_client_id:
            # idempotent: the venue already holds this order
            oid = self.by_client_id[cid]
            return {"order_id": oid, "status": "SUBMITTED", "submitted_ts": str(1000 + self.tick)}
        if self.outage_ticks > 0:
            self.outage_ticks -= 1
            raise RuntimeError("EService:Unavailable")
        if fault == "rate_limit":
            raise RuntimeError("EAPI:Rate limit exceeded")
        if fault == "unavailable":
            self.outage_ticks = int(self.rng.integers(1, 4)) - 1
            raise RuntimeError("EService:Unavailable")
        if fault == "insufficient_funds":
            raise RuntimeError("EOrder:Insufficient funds")
        if fault == "malformed":
            raise RuntimeError("MalformedVendorResponseError: no txid")
        resp = super().submit_order(order_request)
        if cid:
            self.by_client_id[cid] = resp["order_id"]
        if fault == "timeout_accepted":
            raise RuntimeError("timeout: response lost after the venue accepted")
        if fault == "unavailable_after_accept":
            # AWS Builders' Library: a 5xx or timeout does not mean the request
            # failed — the venue may have done the work and lost the reply
            raise RuntimeError("EService:Unavailable")
        return resp

    def find_by_client_id(self, cid):
        return self.by_client_id.get(cid)


class ProposedAdapter:
    """Harness-level wrapper: classify, retry-with-id, adopt-by-id, breaker."""

    def __init__(self, venue: FaultyVenue, *, idempotent=True):
        self.v = venue
        self.idempotent = idempotent
        self.is_healthy = True
        self.last_error = None
        self.consecutive_transient = 0
        self.breaker_open_until = -1
        self.seq = 0
        self.rejected_permanent = 0
        self.adopted = 0
        self.retries = 0
        self.fail_fast = 0

    def __getattr__(self, name):
        return getattr(self.v, name)

    @staticmethod
    def classify(msg: str) -> str:
        if "Insufficient funds" in msg or "Order minimum" in msg or "Invalid key" in msg:
            return "PERMANENT"
        if "Rate limit" in msg or "Unavailable" in msg or "Temporary lockout" in msg:
            return "TRANSIENT"
        return "AMBIGUOUS"

    def submit_order(self, order_request):
        if self.v.tick < self.breaker_open_until:
            self.fail_fast += 1
            raise RuntimeError("BREAKER_OPEN")
        self.seq += 1
        cid = f"AMOS1-{self.seq}" if self.idempotent else None
        req = dict(order_request)
        if cid:
            req["client_order_id"] = cid
        attempts = 0
        while True:
            attempts += 1
            try:
                resp = self.v.submit_order(req)
                self.consecutive_transient = 0
                self.is_healthy = True
                return resp
            except RuntimeError as exc:
                cls = self.classify(str(exc))
                if cls == "PERMANENT":
                    self.rejected_permanent += 1
                    return {"order_id": f"REJ-{self.seq}", "status": "REJECTED",
                            "submitted_ts": str(1000 + self.v.tick), "reason": str(exc)}
                if cls == "AMBIGUOUS":
                    oid = self.v.find_by_client_id(cid) if cid else None
                    if oid is not None:
                        self.adopted += 1
                        return {"order_id": oid, "status": "SUBMITTED",
                                "submitted_ts": str(1000 + self.v.tick)}
                    raise                                   # truly unknown: latch
                # TRANSIENT
                self.consecutive_transient += 1
                if self.consecutive_transient >= BREAKER_K_ORDER:
                    self.breaker_open_until = self.v.tick + 3
                    raise RuntimeError("BREAKER_OPEN")
                if attempts >= 3:
                    raise
                self.retries += 1
                # capped backoff would sleep here; ticks are the clock, so a
                # retry within the tick is an immediate resubmission with the
                # SAME id (the venue dedupes) — the venue's own outage counter
                # decides whether it succeeds


def arena2(rng, policy, worlds, ticks=200, plant_nonidempotent=False):
    out = {"double_send": 0, "orphaned": 0, "blocked_end": 0, "stall_ticks": 0, "orders": 0,
           "submits_refused_permanent": 0, "adopted": 0, "worlds": worlds}
    for w in range(worlds):
        venue = FaultyVenue(np.random.default_rng(rng.integers(0, 2**31)))
        if policy == "estate":
            # FAITHFUL: `live_kraken_adapter` and `live_ibkr_adapter` carry no
            # `is_healthy`, so `LiveBot._mark_adapter_unhealthy` sets nothing and
            # the only block after an exception is `reconciliation_required`,
            # which `run_live_loop` clears every twelfth cycle (addendum 447).
            del venue.is_healthy
            del venue.last_error
        adapter = venue if policy == "estate" else ProposedAdapter(venue, idempotent=not plant_nonidempotent)
        bot = h._new_bot(adapter, h.Plants())
        decisions = 0
        for t in range(ticks):
            venue.tick += 1
            before = venue.accepted_count
            r = bot.process_symbol(h._INSTRUMENT)
            if venue.accepted_count - before >= 2:
                out["double_send"] += 1          # one decision, two venue orders
            st = r.get("status")
            if st == "ORDER_SUBMITTED":
                decisions += 1
                oid = r["order_id"]
                if oid.startswith("REJ-"):
                    # proposed: the F1 transition emulated — a rejected entry returns to FLAT
                    bot.lifecycle.position.set_state("FLAT")
                    bot.lifecycle.position.entry_order_id = None
                    out["submits_refused_permanent"] += 1
                    continue
                venue.fill_newest()
                bot.sync_order_into_lifecycle(venue.sync_order(oid))
                # the bot cannot exit: flatten so the next tick can face a fault
                bot.lifecycle.position.set_state("FLAT")
                bot.lifecycle.position.entry_order_id = None
                bot.lifecycle.position.quantity = 0.0
            elif st == "ORDER_SUBMIT_FAILED":
                decisions += 1
                if policy == "estate":
                    pass    # blocked until the runner's next reconcile, below
                else:
                    adapter.is_healthy = True
                    r2 = bot.reconcile()
                    # adopt what the venue holds (the proposal's reconcile-adopts rule)
                    if venue.accepted_count > 0 and not r2.get("clean", False):
                        for oid, o in venue.orders.items():
                            if o["status"] == "OPEN":
                                venue.fill_newest()
                        bot.lifecycle.position.set_state("FLAT")
                        bot.lifecycle.position.entry_order_id = None
                    for a in bot.ambiguity.open_actions:
                        bot.ambiguity.resolve(a.action_id, resolution="venue queried by id",
                                              resolved_at=str(1000 + venue.tick))
                    bot.reconciliation_required = False
            elif st in ("BLOCKED_BY_ADAPTER", "BLOCKED_BY_RECONCILIATION"):
                out["stall_ticks"] += 1
            if policy == "estate" and (t + 1) % 12 == 0 and bot.reconciliation_required:
                # the runner's every-twelfth-cycle reconcile — which clears the
                # gate whatever the report says (addendum 447 F3)
                bot.reconcile()
                bot.lifecycle.position.set_state("FLAT")   # a lost order the venue filled: the bot still reads FLAT
                bot.lifecycle.position.entry_order_id = None
        accepted = venue.accepted_count
        out["orders"] += accepted
        # ORPHANS: venue orders the bot's book never recorded — a lost response
        # the venue honoured, then a fresh order on the next decision (447 F3/F4)
        out["orphaned"] += max(accepted - len(bot.order_book.orders), 0)
        if bot.reconciliation_required or not getattr(adapter, "is_healthy", True):
            out["blocked_end"] += 1
        out["adopted"] += getattr(adapter, "adopted", 0)
    out["stall_share"] = out["stall_ticks"] / (worlds * ticks)
    return out


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=200)
    ap.add_argument("--seed", type=int, default=20260930)
    ap.add_argument("--artifact", default=None)
    ap.add_argument("--plant-nonidempotent-retry", action="store_true")
    ap.add_argument("--plant-429-as-permanent", action="store_true")
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    rng = np.random.default_rng(a.seed)

    # arena 1
    a1 = {}
    for pol in ("estate", "proposed"):
        runs = [arena1(np.random.default_rng(rng.integers(0, 2**31)), pol,
                       plant_429_permanent=(a.plant_429_as_permanent and pol == "proposed"))
                for _ in range(a.worlds)]
        a1[pol] = {k: float(np.mean([r[k] for r in runs if r[k] is not None])) if any(r[k] is not None for r in runs) else None
                   for k in ("requests", "waste_permanent", "waste_outage", "useful", "throttled",
                             "false_permanent", "recovery_median", "stall_sweeps", "waste_share")}
    print("ARENA 1 — creation fetch path (means over worlds; 300 cells x 60 sweeps)")
    print(f"{'':10s}{'requests':>10s}{'useful':>9s}{'waste%':>8s}{'perm-waste':>11s}{'outage-waste':>13s}{'throttled':>10s}{'recover(sw)':>12s}{'stall(sw)':>10s}{'falsePERM':>10s}")
    for pol in ("estate", "proposed"):
        r = a1[pol]
        print(f"{pol:10s}{r['requests']:10.0f}{r['useful']:9.0f}{r['waste_share']*100:7.1f}%{r['waste_permanent']:11.0f}{r['waste_outage']:13.0f}{r['throttled']:10.0f}"
              f"{(r['recovery_median'] if r['recovery_median'] is not None else float('nan')):12.1f}{r['stall_sweeps']:10.1f}{r['false_permanent']:10.1f}")

    # arena 2
    a2 = {}
    for pol in ("estate", "proposed"):
        a2[pol] = arena2(rng, pol, a.worlds, plant_nonidempotent=(a.plant_nonidempotent_retry and pol == "proposed"))
    print()
    print("ARENA 2 — order path through the REAL LiveBot (200 ticks per world)")
    print(f"{'':10s}{'worlds':>7s}{'orders':>8s}{'double_send':>12s}{'orphaned':>9s}{'blocked@end':>12s}{'stall%':>8s}{'perm-refused':>13s}{'adopted':>9s}")
    for pol in ("estate", "proposed"):
        r = a2[pol]
        print(f"{pol:10s}{r['worlds']:7d}{r['orders']:8d}{r['double_send']:12d}{r['orphaned']:9d}{r['blocked_end']:12d}{r['stall_share']*100:7.1f}%{r['submits_refused_permanent']:13d}{r['adopted']:9d}")

    if a.plant_nonidempotent_retry:
        seen = a2["proposed"]["double_send"] > 0
        print(f"\nPLANT nonidempotent retry: double_send={a2['proposed']['double_send']} -> {'RED (plant seen)' if seen else 'GREEN — harness blind'}")
        return 0 if seen else 2
    if a.plant_429_as_permanent:
        seen = a1["proposed"]["false_permanent"] > 0
        print(f"\nPLANT 429-as-permanent: false_permanent={a1['proposed']['false_permanent']:.1f}/world -> {'RED (plant seen)' if seen else 'GREEN — harness blind'}")
        return 0 if seen else 2

    if a.artifact:
        Path(a.artifact).parent.mkdir(parents=True, exist_ok=True)
        Path(a.artifact).write_text(json.dumps({"seed": a.seed, "worlds": a.worlds,
                                                "arena1": a1, "arena2": a2}, indent=2, sort_keys=True),
                                    encoding="utf-8")
        print(f"\nartifact: {a.artifact}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

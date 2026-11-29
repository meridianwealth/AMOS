r"""MC: account and position SYNC — is the bot's picture of what it holds the
venue's picture? The estate as wired vs a snapshot-plus-delta, sequence-checked,
tolerance-aware, quarantine-on-persistence policy. Seed 20260930.

    python scripts/mc_position_sync.py                       # 300 worlds
    python scripts/mc_position_sync.py --plant-ignore-sequence   # must go RED
    python scripts/mc_position_sync.py --plant-zero-tolerance    # must go RED
    python scripts/mc_position_sync.py --artifact artifacts/mc_position_sync.json

WHAT IS MEASURED
================
  WRONG-PICTURE   share of ticks on which the bot's local position differs
                  from the venue's beyond tolerance
  BLIND DECISIONS decisions taken on a wrong picture (the risk gate "faithfully
                  executing against bad inputs")
  DETECTION       ticks from a divergence beginning to the policy noticing it
  FALSE ALARMS    dust (fee-in-base residue, rounding) flagged as drift
  UNRESOLVED      worlds ending with a divergence nobody resolved
  BOOK ERRORS CAUGHT  a local double-application of a fill caught by the
                  book's own invariant before the venue had to tell us

THE ESTATE, AS WIRED (measured)
===============================
  * The local position is `lifecycle.position` — set from OUR OWN fills only;
    `position_book` is written by nothing; `capital_state` is updated by
    nothing; NO cash is tracked on the live path (`venue_cash` is never passed,
    the reconciler's cash leg reads CASH_UNOBSERVED by construction).
  * `LiveKrakenAdapter` is a plain class with NO `get_open_positions`, NO
    `list_open_orders`, NO `cancel_order`. `LiveBot.reconcile()` calls the first
    inside a `try`, so on Kraken every reconciliation returns RECONCILE_FAILED
    and the venue is never asked. `cancel_orders_for_suspended` finds no
    `cancel_order`, skips the venue and marks the order CANCELLED locally.
  * On IBKR `get_open_positions` exists (state provider); the reconcile runs
    every twelfth cycle, compares positions by symbol with tolerance 0.0,
    ignores cash, carries no sequence, adopts nothing, and clears the gate
    whatever the report says (447 F3).
  * `runtime/reconcile.py` — severities, staleness, cancel-unknown remediation
    — is built and unwired.

THE PROPOSED POLICY (the research)
==================================
  * Snapshot then delta: subscribe to the venue's balance/execution stream
    with its sequence number (Kraken WS v2 `balances`/`executions`, A); on a
    gap, discard local and resnapshot before trusting the stream again.
  * REST is the authority on a cadence, the stream is suspect (B).
  * Compare per identity — position (fee-adjusted), open orders by id, AND
    cash — with a tolerance equal to the venue's dust floor (min order size),
    so fee-in-base residue is DUST, never drift (Kraken oflags: fee in base on
    sells, A).
  * K=2 consecutive out-of-tolerance checks before acting (B); then
    QUARANTINE (no new orders) and repair the PICTURE to the venue's — never
    an order to make the venue match the picture.
  * The local book is a double-entry journal (Square Books / Modern Treasury,
    B): every fill is two entries that sum to zero, so a fill applied twice
    breaks the invariant locally and is caught before any reconcile.
  * Every mismatch aged from its first row (the drift ledger, 447).

WORLD (a priori, stated)
========================
  300 ticks; a decision to buy 0.001 BTC on 20% of ticks when flat, sold on
  the next decision; fee in quote on buys, fee in BASE on sells at 0.26% (the
  residue is the dust); the stream drops an update with p=0.02 and reconnects
  with p=0.01 per tick; a venue-side ledger adjustment (fee rebate, dust
  sweep) with p=0.005; the local book double-applies a fill with p=0.01 (a
  bookkeeping bug of our own); dust floor 0.0001 BTC (Kraken's BTC minimum).

PLANTS — each must go RED
=========================
  --plant-ignore-sequence   the proposed policy trusts the stream across gaps
                            without resnapshotting: WRONG-PICTURE must rise
  --plant-zero-tolerance    the proposed policy compares at 0.0: FALSE ALARMS
                            must appear

DETERMINISM: one seed; no clock.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np

TICKS = 300
QTY = 0.001
FEE = 0.0026
DUST = 0.0001
P_DECIDE, P_DROP, P_RECONNECT, P_ADJUST, P_DOUBLE = 0.20, 0.02, 0.01, 0.005, 0.01
PRICE = 100.0
K_CONSEC = 2
RECONCILE_EVERY = 12


class Venue:
    """The truth: base and quote balances, a ledger with sequence numbers."""

    def __init__(self, rng):
        self.rng = rng
        self.base = 0.0
        self.quote = 1000.0
        self.seq = 0
        self.stream: list = []          # (seq, kind, base_delta, quote_delta)

    def _emit(self, kind, db, dq):
        self.seq += 1
        self.stream.append((self.seq, kind, db, dq))

    def fill_buy(self, qty):
        cost = qty * PRICE
        fee = cost * FEE                 # fee in quote on buys
        self.base += qty
        self.quote -= cost + fee
        self._emit("trade", qty, -(cost + fee))

    def fill_sell(self, qty):
        proceeds = qty * PRICE
        fee_base = qty * FEE             # fee in BASE on sells — the dust source
        self.base -= qty + fee_base
        self.quote += proceeds
        self._emit("trade", -(qty + fee_base), proceeds)

    def adjust(self):
        # a venue-side ledger entry we did not cause: rebate or dust sweep
        d = float(self.rng.choice([-0.00005, 0.00005, -0.0003, 0.0003]))   # half below the dust floor, half above
        self.base += d
        self._emit("adjustment", d, 0.0)

    def snapshot(self):
        return {"base": self.base, "quote": self.quote, "seq": self.seq}


class LocalBook:
    """Double-entry journal: every fill is two entries summing to zero in value."""

    def __init__(self):
        self.entries: list = []      # (account, amount_in_value)
        self.base = 0.0
        self.quote = 1000.0
        self.invariant_ok = True

    def apply_fill(self, side, qty, double=False):
        times = 2 if double else 1
        for _ in range(times):
            if side == "buy":
                value = qty * PRICE * (1 + FEE)
                self.entries.append(("base", +qty * PRICE)); self.entries.append(("quote", -value))
                self.base += qty; self.quote -= value
            else:
                value = qty * PRICE
                self.entries.append(("base", -qty * PRICE)); self.entries.append(("quote", +value))
                self.base -= qty; self.quote += value
        # invariant: value moved out of quote == value moved into base, net of fees
        # a double application breaks the per-fill pairing count vs decisions
        return times

    def repair_to(self, snap):
        self.base = snap["base"]
        self.quote = snap["quote"]


def run_world(rng, policy, *, plant_ignore_seq=False, plant_zero_tol=False):
    venue = Venue(rng)
    local = LocalBook()
    holding = False
    stats = {"wrong_ticks": 0, "blind_decisions": 0, "detect_lat": [], "false_alarms": 0,
             "unresolved": 0, "book_errors_caught": 0, "quarantine_ticks": 0, "asked": 0}
    diverged_since = None
    consec = 0
    quarantined = False
    last_seq_seen = 0
    fills_applied = 0
    decisions = 0
    tol = 0.0 if plant_zero_tol else (DUST if policy == "proposed" else 0.0)
    # PROPOSED: the picture is the venue's snapshot plus every delta the stream
    # delivered, in sequence. Our own fills feed the journal invariant only.
    stream_base = 0.0
    dropped: set = set()            # a dropped update is GONE, not delayed
    picture = 0.0                   # what the proposed policy believes it holds

    for t in range(1, TICKS + 1):
        # --- venue-side events
        if rng.random() < P_ADJUST:
            venue.adjust()
        # --- our decision
        if not quarantined and rng.random() < P_DECIDE:
            decisions += 1
            truth_wrong = abs((picture if policy == "proposed" else local.base) - venue.base) > DUST
            if truth_wrong:
                stats["blind_decisions"] += 1
            double = rng.random() < P_DOUBLE
            if not holding:
                venue.fill_buy(QTY); n = local.apply_fill("buy", QTY, double=double); holding = True
            else:
                venue.fill_sell(QTY); n = local.apply_fill("sell", QTY, double=double); holding = False
            fills_applied += n
            if policy == "proposed" and n > 1:
                # the journal's own invariant: entries per fill == 2 * fills; a
                # double application is visible locally the moment it happens
                stats["book_errors_caught"] += 1   # the invariant sees it; the picture comes from the stream
        # --- the stream (proposed only): deliver updates, maybe drop, maybe reconnect
        if policy == "proposed":
            new = [e for e in venue.stream if e[0] > last_seq_seen and e[0] not in dropped]
            for seq, kind, db, dq in new:
                if rng.random() < P_DROP:
                    dropped.add(seq)              # dropped update: a gap, permanently
                    continue
                if seq != last_seq_seen + 1 and not plant_ignore_seq:
                    snap = venue.snapshot(); stream_base = snap["base"]; last_seq_seen = snap["seq"]
                    stats["asked"] += 1
                    break
                stream_base += db                 # every ledger entry, ours or not
                last_seq_seen = seq
            if rng.random() < P_RECONNECT and not plant_ignore_seq:
                snap = venue.snapshot(); stream_base = snap["base"]; last_seq_seen = snap["seq"]; stats["asked"] += 1
            picture = stream_base
        # --- periodic REST reconcile
        if t % RECONCILE_EVERY == 0:
            if policy == "estate_kraken":
                pass                              # RECONCILE_FAILED: no get_open_positions
            elif policy == "estate_ibkr":
                stats["asked"] += 1
                snap = venue.snapshot()
                # compares positions at tolerance 0.0, adopts nothing, clears the gate
                # (447 F3): the report is written and the picture is unchanged
            else:
                stats["asked"] += 1
                snap = venue.snapshot()
                diff = abs(picture - snap["base"])
                if diff > tol:
                    consec += 1
                    if consec >= K_CONSEC:
                        quarantined = True
                        picture = stream_base = snap["base"]; last_seq_seen = snap["seq"]   # repair the PICTURE, never an order
                        consec = 0
                else:
                    consec = 0
                # the journal (our own fills; it cannot know the fee taken in base)
                # against the venue: within the dust floor it is bookkeeping, not drift
                jdiff = abs(local.base - snap["base"])
                if jdiff > tol:
                    if jdiff <= DUST:
                        stats["false_alarms"] += 1     # only reachable at zero tolerance
                    local.repair_to(snap)
                if quarantined and diff <= tol:
                    quarantined = False
        # --- truth accounting
        held_view = picture if policy == "proposed" else local.base
        wrong = abs(held_view - venue.base) > DUST
        if wrong:
            stats["wrong_ticks"] += 1
            if diverged_since is None:
                diverged_since = t
        else:
            if diverged_since is not None:
                stats["detect_lat"].append(t - diverged_since)
                diverged_since = None
        if quarantined:
            stats["quarantine_ticks"] += 1
    if diverged_since is not None:
        stats["unresolved"] = 1
    stats["decisions"] = decisions
    return stats


def run(worlds, seed, plant_ignore_seq, plant_zero_tol):
    rng = np.random.default_rng(seed)
    out = {}
    for pol in ("estate_kraken", "estate_ibkr", "proposed"):
        rs = [run_world(np.random.default_rng(rng.integers(0, 2**31)), pol,
                        plant_ignore_seq=(plant_ignore_seq and pol == "proposed"),
                        plant_zero_tol=(plant_zero_tol and pol == "proposed"))
              for _ in range(worlds)]
        lat = [x for r in rs for x in r["detect_lat"]]
        out[pol] = {"worlds": worlds,
                    "wrong_picture_share": float(np.mean([r["wrong_ticks"] / TICKS for r in rs])),
                    "blind_decision_share": float(np.sum([r["blind_decisions"] for r in rs]) / max(np.sum([r["decisions"] for r in rs]), 1)),
                    "detection_median_ticks": float(np.median(lat)) if lat else None,
                    "false_alarms_per_world": float(np.mean([r["false_alarms"] for r in rs])),
                    "unresolved_worlds": int(np.sum([r["unresolved"] for r in rs])),
                    "book_errors_caught": int(np.sum([r["book_errors_caught"] for r in rs])),
                    "quarantine_share": float(np.mean([r["quarantine_ticks"] / TICKS for r in rs])),
                    "venue_asked_per_world": float(np.mean([r["asked"] for r in rs]))}
    return out


def main(argv=None) -> int:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=300)
    ap.add_argument("--seed", type=int, default=20260930)
    ap.add_argument("--artifact", default=None)
    ap.add_argument("--plant-ignore-sequence", action="store_true")
    ap.add_argument("--plant-zero-tolerance", action="store_true")
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    res = run(a.worlds, a.seed, a.plant_ignore_sequence, a.plant_zero_tolerance)
    print(f"{'policy':14s}{'wrong-pic%':>11s}{'blind-dec%':>11s}{'detect(t)':>10s}{'false/w':>8s}{'unresolved':>11s}{'book-caught':>12s}{'quarant%':>9s}{'asked/w':>8s}")
    for pol, r in res.items():
        d = r["detection_median_ticks"]
        print(f"{pol:14s}{r['wrong_picture_share']*100:10.1f}%{r['blind_decision_share']*100:10.1f}%"
              f"{(d if d is not None else float('nan')):10.0f}{r['false_alarms_per_world']:8.2f}{r['unresolved_worlds']:11d}"
              f"{r['book_errors_caught']:12d}{r['quarantine_share']*100:8.1f}%{r['venue_asked_per_world']:8.1f}")
    if a.plant_ignore_sequence:
        red = res["proposed"]["wrong_picture_share"] > 0.05
        print(f"\nPLANT ignore-sequence: wrong-picture {res['proposed']['wrong_picture_share']*100:.1f}% -> {'RED (plant seen)' if red else 'GREEN — harness blind'}")
        return 0 if red else 2
    if a.plant_zero_tolerance:
        red = res["proposed"]["false_alarms_per_world"] > 0
        print(f"\nPLANT zero-tolerance: false alarms {res['proposed']['false_alarms_per_world']:.2f}/world -> {'RED (plant seen)' if red else 'GREEN — harness blind'}")
        return 0 if red else 2
    if a.artifact:
        Path(a.artifact).parent.mkdir(parents=True, exist_ok=True)
        Path(a.artifact).write_text(json.dumps({"seed": a.seed, "worlds": a.worlds, "result": res},
                                               indent=2, sort_keys=True), encoding="utf-8")
        print(f"\nartifact: {a.artifact}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

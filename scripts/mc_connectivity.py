r"""MC: data-feed, broker and internet connectivity — what the bot does when the
link, the venue or the feed fails, the estate as wired vs a quote-state /
probe / venue-held-protection policy, on the same outage streams. Seed 20260930.

    python scripts/mc_connectivity.py                        # 300 worlds
    python scripts/mc_connectivity.py --plant-no-deadman         # must go RED
    python scripts/mc_connectivity.py --plant-own-clock-staleness # must go RED
    python scripts/mc_connectivity.py --artifact artifacts/mc_connectivity.json

WHAT IS MEASURED
================
  UNPROTECTED   ticks holding a position with NO functioning stop (the client-
                side stop cannot fire without data and a link; a venue-held
                stop needs neither)
  STALE-ACTS    entries taken on a price older than the LIVE threshold
  UNATTENDED    resting orders filled at the venue while our link was down
  WASTED-SENDS  submits into a venue that is in maintenance / cancel_only
  RESUME        ticks from the link coming back to the first permitted decision
  MISCLASSIFIED (proposed only) outages attributed to the wrong side

THE ESTATE, AS WIRED (measured)
===============================
  * REST polling every 5 s; no WebSocket anywhere; adapter timeout 10 s.
  * `SourceHealth` (B3-2) IS fed by `LiveBot.process_symbol` — a fetch
    exception marks the source DOWN, a success marks it UP, and RECOVERING
    holds for 5 clean observations before trading. Kept in both arms.
  * `data_integrity` refuses STALENESS_DETECTED when the gap between event
    timestamps exceeds `stale_bar_multiplier` (2.0) x the median spacing seen.
    **But `live_kraken_adapter.get_latest_market_event` stamps the event with
    `time.time()` — OUR clock at fetch — so a FROZEN feed (the venue returning
    the same ticker) looks perfectly fresh: every poll is 5 s after the last.
    The gate can see a missing poll; it cannot see a frozen price.**
  * No venue-status read (Kraken `SystemStatus`: online / maintenance /
    cancel_only / post_only) — a submit into maintenance is just an exception.
  * No probe that tells OUR link from THEIR outage; no dead-man's switch
    (Kraken `cancel_all_orders_after`); no venue-held stop (447 OCO); no NTP
    check; `execution_probe.is_session_live` is used by the IBKR probe path
    only.
  * The live bot builds no exit (447). For this MC the estate's exit is
    modelled as the DESIGN — a client-side stop evaluated on each fresh price
    — which is the charitable reading; as wired there is no exit at all.

THE PROPOSED POLICY (the research)
==================================
  * Quote-state model on the price's OWN age (venue timestamp / unchanged
    ticker), not our fetch clock: LIVE <= 2 polls, DEGRADED <= 6, STALE beyond,
    DEAD when the fallback snapshot also fails (practitioner B; FIX session
    layer's heartbeat + TestRequest is the same shape, A).
  * Two-endpoint probe on any failure — the venue's status endpoint AND a
    neutral endpoint — to say OUR LINK or THEIR OUTAGE (SRE: remove the
    shared failure domain, B). Different answers, different actions.
  * Read the venue's system status each cycle; cancel_only / maintenance
    means no submits and no exceptions to latch on (Kraken status, A).
  * Dead-man's switch armed: the venue cancels our resting orders 60 s after
    our last heartbeat (Kraken cancel_all_orders_after, A) — nothing fills
    unattended while our link is down.
  * Venue-held stop on every open position (447's OCO split, A) —
    protection that survives our link, our process and our feed.
  * Degraded ladder: STALE -> hold, no new entries; DEAD -> no decisions,
    heartbeat stops, the venue's switch and stop do the protecting; recovery
    -> SourceHealth's stability hold, then reconcile (451), then resume.
  * Retries under 449's backoff and breaker (not re-modelled here).

WORLD (a priori, stated)
========================
  3,000 ticks of 5 s (~4 h). Hidden state: OK; OUR_LINK_DOWN (starts p=0.003
  per tick, lasts 1..60); VENUE_DOWN (p=0.001, 10..200; status reads
  maintenance, orders fail, data fails); FEED_FROZEN (p=0.002, 5..60; venue
  up, ticker unchanged); ORDERS_FAIL (p=0.001, 5..60; data fine, AddOrder
  raises). Price: a random walk, sigma 0.05% per tick. Entry signal p=0.02
  per tick when flat; a limit entry rests for up to 12 ticks; a stop 1% below
  entry; a target 2% above. All rates a priori; the MC ranks policies.

PLANTS — each must go RED
=========================
  --plant-no-deadman             proposed without the dead-man's switch:
                                 UNATTENDED fills must appear
  --plant-own-clock-staleness    proposed judges staleness on our fetch
                                 clock like the estate: STALE-ACTS must appear

DETERMINISM: one seed; no clock.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np

TICKS = 3000
P_LINK, P_VENUE, P_FREEZE, P_ORDERS = 0.003, 0.001, 0.002, 0.001
LINK_LEN, VENUE_LEN, FREEZE_LEN, ORDERS_LEN = (1, 60), (10, 200), (5, 60), (5, 60)
SIGMA = 0.0005
P_SIGNAL = 0.02
REST_TICKS = 12
STOP, TARGET = 0.01, 0.02
STABILITY_HOLD = 5
LIVE_MAX, DEGRADED_MAX = 2, 6
DEADMAN_TICKS = 12          # 60 s at 5 s polls


class World:
    def __init__(self, rng):
        self.rng = rng
        self.price = 100.0
        self.state = "OK"
        self.left = 0
        self.venue_price_seen = 100.0     # what the venue's ticker shows (freezes)
        self.last_change_tick = 0

    def step(self, t):
        self.price *= float(np.exp(self.rng.normal(0, SIGMA)))
        if self.left > 0:
            self.left -= 1
            if self.left == 0:
                self.state = "OK"
        else:
            u = self.rng.random()
            if u < P_LINK:
                self.state, self.left = "OUR_LINK_DOWN", int(self.rng.integers(*LINK_LEN))
            elif u < P_LINK + P_VENUE:
                self.state, self.left = "VENUE_DOWN", int(self.rng.integers(*VENUE_LEN))
            elif u < P_LINK + P_VENUE + P_FREEZE:
                self.state, self.left = "FEED_FROZEN", int(self.rng.integers(*FREEZE_LEN))
            elif u < P_LINK + P_VENUE + P_FREEZE + P_ORDERS:
                self.state, self.left = "ORDERS_FAIL", int(self.rng.integers(*ORDERS_LEN))
        if self.state != "FEED_FROZEN":
            self.venue_price_seen = self.price
            self.last_change_tick = t

    # --- what the bot can do
    def fetch(self):
        if self.state in ("OUR_LINK_DOWN", "VENUE_DOWN"):
            raise ConnectionError(self.state)
        return self.venue_price_seen

    def status(self):
        if self.state == "OUR_LINK_DOWN":
            raise ConnectionError("link")
        return "maintenance" if self.state == "VENUE_DOWN" else "online"

    def neutral_probe(self):
        return self.state != "OUR_LINK_DOWN"

    def can_submit(self):
        return self.state == "OK" or self.state == "FEED_FROZEN"


def run_world(rng, policy, *, plant_no_deadman=False, plant_own_clock=False):
    w = World(rng)
    stats = {"unprotected": 0, "stale_acts": 0, "unattended": 0, "wasted_sends": 0,
             "resume": [], "misclassified": 0, "entries": 0, "exits": 0, "held_ticks": 0}
    holding = False
    entry_px = None
    resting = None          # (tick_placed, limit_px)
    venue_stop = None       # proposed: a venue-held stop price
    heartbeat_last = 0
    src_down = False
    src_clean = STABILITY_HOLD
    link_down_since = None
    last_seen_price = None
    last_seen_tick = 0
    for t in range(1, TICKS + 1):
        w.step(t)
        # ---- venue-side mechanics that run whether or not we are connected
        if resting is not None:
            tp, lim = resting
            # dead-man's switch (proposed): venue cancels resting orders if no heartbeat
            if policy == "proposed" and not plant_no_deadman and t - heartbeat_last > DEADMAN_TICKS:
                resting = None
            elif w.price <= lim and w.state != "VENUE_DOWN":
                # filled at the venue
                holding, entry_px, resting = True, lim, None
                stats["entries"] += 1
                if w.state == "OUR_LINK_DOWN":
                    stats["unattended"] += 1
                if policy == "proposed":
                    venue_stop = lim * (1 - STOP)
            elif t - tp > REST_TICKS and w.state not in ("OUR_LINK_DOWN",):
                resting = None      # our own expiry needs a link to cancel
        if holding and venue_stop is not None and w.price <= venue_stop and w.state != "VENUE_DOWN":
            holding, entry_px, venue_stop = False, None, None
            stats["exits"] += 1
        # ---- our cycle
        fresh_price = None
        try:
            p = w.fetch()
            if policy == "estate":
                fresh_price = p           # stamped with OUR clock: always "fresh"
                age = 0
            else:
                age = t - w.last_change_tick if plant_own_clock is False else 0
                fresh_price = p if age <= LIVE_MAX else None
            if src_down:
                src_down = False; src_clean = 0
            src_clean = min(src_clean + 1, STABILITY_HOLD)
            heartbeat_last = t
            if link_down_since is not None:
                pass
        except ConnectionError:
            src_down = True; src_clean = 0
            if policy == "proposed":
                # two-endpoint probe: is it us or them?
                ours = not w.neutral_probe()
                truth_ours = w.state == "OUR_LINK_DOWN"
                if ours != truth_ours:
                    stats["misclassified"] += 1
            if link_down_since is None:
                link_down_since = t
        may_trade = src_clean >= STABILITY_HOLD and not src_down
        if link_down_since is not None and may_trade:
            stats["resume"].append(t - link_down_since)
            link_down_since = None
        # ---- exits (estate: client-side only; proposed: venue-held above)
        if holding and policy == "estate":
            if fresh_price is not None and (fresh_price <= entry_px * (1 - STOP) or fresh_price >= entry_px * (1 + TARGET)):
                holding, entry_px = False, None
                stats["exits"] += 1
        if holding and policy == "proposed" and fresh_price is not None and fresh_price >= entry_px * (1 + TARGET):
            holding, entry_px, venue_stop = False, None, None
            stats["exits"] += 1
        # ---- accounting: unprotected exposure
        if holding:
            stats["held_ticks"] += 1
            if policy == "estate":
                protected = fresh_price is not None and may_trade     # the client stop needs a live price and a link
            else:
                protected = venue_stop is not None                   # the venue holds it
            if not protected:
                stats["unprotected"] += 1
        # ---- entries
        if not holding and resting is None and may_trade and rng.random() < P_SIGNAL:
            price_for_decision = fresh_price
            if policy == "estate":
                price_for_decision = fresh_price      # never None when the fetch worked
                acted_stale = (t - w.last_change_tick) > LIVE_MAX
            else:
                # under the own-clock plant the age check was bypassed, so the
                # decision may be on a frozen price — count it as the estate's is counted
                acted_stale = plant_own_clock and (t - w.last_change_tick) > LIVE_MAX
                if fresh_price is None:
                    price_for_decision = None         # STALE/DEAD: hold, no entries
            if price_for_decision is not None:
                if policy == "proposed":
                    try:
                        st = w.status()
                    except ConnectionError:
                        st = "unknown"
                    if st != "online":
                        continue                      # no submit into maintenance / cancel_only
                if not w.can_submit():
                    stats["wasted_sends"] += 1
                    continue
                if acted_stale:
                    stats["stale_acts"] += 1
                resting = (t, price_for_decision * 0.999)
    stats["resume_median"] = float(np.median(stats["resume"])) if stats["resume"] else None
    return stats


def run(worlds, seed, plant_no_deadman, plant_own_clock):
    rng = np.random.default_rng(seed)
    out = {}
    for pol in ("estate", "proposed"):
        rs = [run_world(np.random.default_rng(rng.integers(0, 2**31)), pol,
                        plant_no_deadman=(plant_no_deadman and pol == "proposed"),
                        plant_own_clock=(plant_own_clock and pol == "proposed"))
              for _ in range(worlds)]
        held = max(sum(r["held_ticks"] for r in rs), 1)
        res = [x for r in rs for x in r["resume"]]
        out[pol] = {"worlds": worlds,
                    "unprotected_share_of_held": float(sum(r["unprotected"] for r in rs) / held),
                    "stale_acts_per_world": float(np.mean([r["stale_acts"] for r in rs])),
                    "unattended_fills_per_world": float(np.mean([r["unattended"] for r in rs])),
                    "wasted_sends_per_world": float(np.mean([r["wasted_sends"] for r in rs])),
                    "resume_median_ticks": float(np.median(res)) if res else None,
                    "misclassified_per_world": float(np.mean([r["misclassified"] for r in rs])),
                    "entries_per_world": float(np.mean([r["entries"] for r in rs])),
                    "exits_per_world": float(np.mean([r["exits"] for r in rs]))}
    return out


def main(argv=None) -> int:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=300)
    ap.add_argument("--seed", type=int, default=20260930)
    ap.add_argument("--artifact", default=None)
    ap.add_argument("--plant-no-deadman", action="store_true")
    ap.add_argument("--plant-own-clock-staleness", action="store_true")
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    res = run(a.worlds, a.seed, a.plant_no_deadman, a.plant_own_clock_staleness)
    print(f"{'policy':10s}{'unprotected%':>13s}{'stale-acts/w':>13s}{'unattended/w':>13s}{'wasted/w':>10s}{'resume(t)':>10s}{'misclass/w':>11s}{'entries/w':>10s}{'exits/w':>8s}")
    for pol, r in res.items():
        rm = r["resume_median_ticks"]
        print(f"{pol:10s}{r['unprotected_share_of_held']*100:12.1f}%{r['stale_acts_per_world']:13.2f}{r['unattended_fills_per_world']:13.2f}"
              f"{r['wasted_sends_per_world']:10.2f}{(rm if rm is not None else float('nan')):10.0f}{r['misclassified_per_world']:11.2f}{r['entries_per_world']:10.1f}{r['exits_per_world']:8.1f}")
    if a.plant_no_deadman:
        red = res["proposed"]["unattended_fills_per_world"] > 0
        print(f"\nPLANT no-deadman: unattended {res['proposed']['unattended_fills_per_world']:.2f}/world -> {'RED (plant seen)' if red else 'GREEN — harness blind'}")
        return 0 if red else 2
    if a.plant_own_clock_staleness:
        red = res["proposed"]["stale_acts_per_world"] > 0
        print(f"\nPLANT own-clock staleness: stale acts {res['proposed']['stale_acts_per_world']:.2f}/world -> {'RED (plant seen)' if red else 'GREEN — harness blind'}")
        return 0 if red else 2
    if a.artifact:
        Path(a.artifact).parent.mkdir(parents=True, exist_ok=True)
        Path(a.artifact).write_text(json.dumps({"seed": a.seed, "worlds": a.worlds, "result": res},
                                               indent=2, sort_keys=True), encoding="utf-8")
        print(f"\nartifact: {a.artifact}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

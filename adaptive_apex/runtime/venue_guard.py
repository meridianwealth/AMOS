"""What the bot does while the venue, the link or the clock is not normal (CL-73).

THE GAP, NAMED BEFORE THE BUILD (R3)
------------------------------------
No venue mode was read, so a submit into `maintenance` or `cancel_only` was an
exception that latched the bot (449). No probe said whether an outage was
OURS or THEIRS, so the response could not differ. Nothing at the venue
cancelled a resting order while we were dark — `cancel_all`, `dead man` and
`CancelAllOrdersAfter` returned nothing in the inventory (addendum 447). No
clock check existed anywhere (station 1: no NTP, skew or tolerance code in
the estate). What the system did in the gap's absence: sent orders blind
into a closed venue, and left resting orders to fill unattended.

WHAT THIS DECIDES (pure — the bot does the I/O)
-----------------------------------------------
* `mode_permits(status, order_type)` — Kraken's four modes, each with the
  venue's own client action (SystemStatus, grade A): online "All order types
  may be submitted"; maintenance "No new orders or cancellations"; cancel_only
  "Resting (open) orders can be cancelled but no new orders"; post_only "Only
  post-only limit orders"; and `limit_only` (WS status channel). An UNREADABLE
  status refuses — the venue's mode is unknown and so is what it will do.
* `ClockCheck` — our clock against the venue's `Time`. Beyond tolerance the
  deadline proof (`submit_resolution`) is switched off, never trusted.
* `DeadMan` — the venue cancels our resting orders if we stop heartbeating.
  Armed ONLY while an ENTRY rests, disarmed otherwise: Kraken's switch cancels
  "*all* client orders", and "all orders will be cancelled when the trading
  engine comes back from downtime" — so a switch left armed over a
  venue-held protective stop would REMOVE the stop at the worst moment. This
  bot builds no stop yet (447: exits are not built), so today every resting
  order is an entry; the rule is written so the stop build inherits it.
* `classify_outage(...)` — OURS (our link: the venue AND a neutral endpoint
  fail), THEIRS (the venue fails or reports a non-online mode while the
  neutral endpoint answers), ORDERS (public answers, private fails — 449's
  class, which a status read cannot see), or UNDETERMINED (no neutral
  endpoint configured — stated, not guessed).

PROVENANCE (R1)
---------------
* `DEADMAN_TIMEOUT_S = 60`, refreshed every cycle (the bot polls every 5 s,
  inside Kraken's "every 15 to 30 seconds") — Kraken's own recommendation,
  "providing a timeout of 60 seconds" (grade A);
* `SKEW_TOLERANCE_S = 1.0` — chosen a priori: half of Kraken's 2-second
  minimum deadline, so a deadline cannot be mis-read by more than its own
  floor. Not RTS 25's 1 ms (that bounds RECORDED time against UTC for MiFID
  firms; it is applied to the journal's resolution, not to this alarm);
* the dead-man counter-source (cancels ALL orders, fires after venue
  downtime) is from Kraken's own page — the reason for arm-only-on-entry.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

ONLINE = "online"
MAINTENANCE = "maintenance"
CANCEL_ONLY = "cancel_only"
POST_ONLY = "post_only"
LIMIT_ONLY = "limit_only"

DEADMAN_TIMEOUT_S = 60
SKEW_TOLERANCE_S = 1.0

OURS = "OURS"
THEIRS = "THEIRS"
ORDERS = "ORDERS"
UNDETERMINED = "UNDETERMINED"
NONE = "NONE"


def mode_permits(status: Optional[str], order_type: str = "MKT") -> tuple:
    """(permitted, reason). A market order is not post-only and not a limit."""
    s = str(status or "").lower()
    ot = str(order_type or "MKT").upper()
    if s == ONLINE:
        return True, "online: all order types may be submitted"
    if s in (MAINTENANCE, CANCEL_ONLY):
        return False, f"{s}: no new orders may be submitted"
    if s == POST_ONLY:
        return False, "post_only: only post-only limit orders"
    if s == LIMIT_ONLY:
        return (ot == "LIMIT"), "limit_only: limit orders only"
    return False, f"venue mode unreadable ({status!r}): what the venue will do is unknown"


@dataclass
class ClockCheck:
    """Our clock against the venue's. `verified` gates the deadline proof."""
    tolerance_s: float = SKEW_TOLERANCE_S
    last_skew_s: Optional[float] = None

    def observe(self, venue_time_s: Optional[float], local_time_s: Optional[float]) -> dict:
        if venue_time_s is None or local_time_s is None:
            self.last_skew_s = None
            return {"verified": False, "skew_s": None, "reason": "unmeasured"}
        self.last_skew_s = float(local_time_s) - float(venue_time_s)
        ok = abs(self.last_skew_s) <= self.tolerance_s
        return {"verified": ok, "skew_s": round(self.last_skew_s, 3),
                "reason": "within tolerance" if ok else
                f"|skew| {abs(self.last_skew_s):.3f}s > {self.tolerance_s}s"}

    @property
    def verified(self) -> bool:
        return self.last_skew_s is not None and abs(self.last_skew_s) <= self.tolerance_s


@dataclass
class DeadMan:
    """Arm while an entry rests; disarm when none does. Returns the timeout
    to send this cycle, or None when nothing needs sending."""
    timeout_s: int = DEADMAN_TIMEOUT_S
    armed: bool = False

    def plan(self, *, entry_resting: bool) -> Optional[int]:
        if entry_resting:
            return self.timeout_s          # (re)arm every cycle: the heartbeat
        if self.armed:
            return 0                       # disarm once, then stay quiet
        return None

    def sent(self, timeout_s: int) -> None:
        self.armed = timeout_s > 0


def classify_outage(*, public_ok: bool, private_ok: Optional[bool],
                    status: Optional[str], neutral_ok: Optional[bool]) -> str:
    if public_ok and str(status or "").lower() not in ("", ONLINE):
        return THEIRS
    if public_ok and private_ok is False:
        return ORDERS
    if public_ok:
        return NONE
    if neutral_ok is None:
        return UNDETERMINED
    return THEIRS if neutral_ok else OURS


# ---- F268 / CL-809 (d), CL-175, 2026-12-04: the neutral probe ---------------
#: Two anycast resolvers run by two different operators, outside both venues'
#: domains: chosen a priori (addendum 452's two-endpoint probe, "remove the
#: shared failure domain", B). ANY one answering is a working link: Kraken's API
#: is fronted by Cloudflare, so Cloudflare's 1.1.1.1 alone would share a failure
#: domain with the venue; Google's 8.8.8.8 does not.
NEUTRAL_HOSTS = (("1.1.1.1", 443), ("8.8.8.8", 443))
#: Chosen a priori: under the bot's 5 s poll, so one probe never costs a cycle.
NEUTRAL_TIMEOUT_S = 3.0


def tcp_neutral_probe(hosts=NEUTRAL_HOSTS, timeout_s: float = NEUTRAL_TIMEOUT_S,
                      connect=None):
    """A neutral endpoint probe for `classify_outage`: a callable returning True
    when ANY host accepts a TCP connection, else False. It opens and closes a
    connection and SENDS NOTHING. `connect` is injectable (tests never touch the
    network); the default is `socket.create_connection`. The entry points that
    run pass this to `LiveBot(neutral_probe=...)`; with none, the classifier
    answers UNDETERMINED, as before."""
    import socket
    dial = connect or socket.create_connection

    def probe() -> bool:
        for host, port in hosts:
            try:
                conn = dial((host, port), timeout_s)
            except OSError:
                continue
            try:
                conn.close()
            except Exception:  # noqa: BLE001 - closing is not the answer
                pass
            return True
        return False

    return probe


#: The one class with an action of its own: the venue says "all orders will be
#: cancelled when the trading engine comes back from downtime" (Kraken
#: SystemStatus, A), so after THEIRS our order picture is stale until a
#: reconcile agrees. OURS: the dead-man and the reconcile cadence already cover
#: it; ORDERS and UNDETERMINED are recorded only.
HOLDS_FOR_RECONCILE = frozenset({THEIRS})

"""The off-machine dead-man's switch (F20 / CL-1265, R-CL1265-1 RULED by Hussain, ledger addendum 1710).

THE GAP, NAMED BEFORE THE BUILD (R3). Every route that reports a dead notifier, a dead watcher or a dead
machine sits ON the machine: when the host stops, nothing anywhere pages. The one whole-machine outage on
record (2026-11-05, an unclean reboot, Kernel-Power 41) sent nothing
(research/R-CL1265-1-out-of-band-route-four-steps.md, sections 1 and 7).

WHAT THIS DOES. Each completed watcher cycle (every five minutes) pings an EXTERNAL receiver, but only
while the notifier's heartbeat is FRESH (the watcher's own bound, `ALERTS_HEARTBEAT_STALE_S`). The receiver
(healthchecks.io free tier, 30-minute grace, ruled 2026-12-11) pages Hussain when the pings stop. So one
silence covers four failures: the machine, its network, the watcher and the notifier. The receiver needs
to know nothing about the estate.

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE. The gate's plants asked for a page on four outages. This also
keeps the switch's own state (last attempt, last success, last failure, the reason a ping was withheld)
for the nightly to read, so a switch that cannot reach its receiver is named on the machine too.

THE PING CARRIES NOTHING. A bare GET to the check URL. The URL is a secret: whoever holds it can silence or
fake the switch. It is read from `.env` (`DEADMAN_PING_URL`) through `secret_env`, is never written to any
store or log, and is scrubbed from any exception text kept (S11).

UNCONFIGURED, NAMED. Until Hussain creates the account and puts the check URL in `.env` (his act), each
cycle records UNCONFIGURED and pings nothing. The nightly receipt reads SKIPPED "UNCONFIGURED", never GREEN.

LIMITS, STATED. The receiver's period and grace are set on the receiver by its account holder, not here.
A notifier death pages 60 minutes after it begins (25 minutes of fresh pings, then the 30-minute grace and a
5-minute period: measured in the note's run 2), and a machine death pages after 35. This module cannot
know whether the receiver actually paged anyone. Only the receiver's own record can show that.
"""
from __future__ import annotations

import datetime as _dt
import json
import os
from typing import Callable, Optional, Tuple

from .ledger import CheckReceipt

URL_KEY = "DEADMAN_PING_URL"
STATE_BASENAME = "deadman_state.json"
QUESTION_ID = "HC.deadman.ping"
#: the receiver's grace, as ruled (addendum 1710); the nightly reads a success older than this as late
GRACE_S = 30 * 60
TIMEOUT_S = 10.0

UNCONFIGURED, WITHHELD, PINGED, FAILED = "UNCONFIGURED", "WITHHELD", "PINGED", "FAILED"


def _url(root: str) -> Optional[str]:
    from adaptive_apex import secret_env
    env_path = os.path.join(root, ".env")
    try:
        val = secret_env.get(URL_KEY, path=env_path) if os.path.exists(env_path) else os.environ.get(URL_KEY)
    except Exception:
        return None
    return str(val).strip() if val and str(val).strip() else None


def _scrub(text: str, url: Optional[str]) -> str:
    return text.replace(url, "<url>") if url else text


def _default_get(url: str, timeout: float) -> int:
    import urllib.request
    with urllib.request.urlopen(url, timeout=timeout) as r:   # noqa: S310 (a fixed https check URL)
        return int(r.status)


def state_path(root: str) -> str:
    return os.path.join(root, "data", "health", STATE_BASENAME)


def read_state(root: str) -> dict:
    try:
        with open(state_path(root), encoding="utf-8") as fh:
            obj = json.load(fh)
        return obj if isinstance(obj, dict) else {}
    except (OSError, ValueError):
        return {}


def decide(root: str, now: float) -> Tuple[str, str]:
    """(PING or WITHHELD, why): ping only while the notifier is FRESH, so its death silences the switch."""
    from .watcher import notifier_reading
    state, _hb, why, age = notifier_reading(root, now)
    if state == "FRESH":
        return "PING", f"notifier heartbeat {age / 60.0:.1f} min old"
    return WITHHELD, f"notifier {state}" + (f": {why}" if why else "")


def cycle(root: str, now: float, *, get: Callable[[str, float], int] = _default_get) -> dict:
    """One attempt, called once per COMPLETED watcher cycle. Never raises. Writes only the state file
    (kill-safe, whole), never the URL. `now` is the edge's one clock read (S8)."""
    prev = read_state(root)
    at = _dt.datetime.fromtimestamp(now, _dt.timezone.utc).isoformat(timespec="seconds")
    url = _url(root)
    if url is None:
        outcome, why, status = UNCONFIGURED, f"{URL_KEY} absent from .env (Hussain's act: the receiver's check URL)", None
    else:
        action, why = decide(root, now)
        if action == WITHHELD:
            outcome, status = WITHHELD, None
        else:
            try:
                status = get(url, TIMEOUT_S)
                outcome = PINGED if 200 <= status < 300 else FAILED
                if outcome == FAILED:
                    why = f"receiver answered HTTP {status}"
            except Exception as exc:  # the switch never breaks the watcher's cycle
                outcome, status = FAILED, None
                why = _scrub(f"{type(exc).__name__}: {exc}", url)[:200]
    st = dict(prev)
    st.update({"last_attempt_epoch": now, "last_attempt_at": at, "last_outcome": outcome,
               "last_why": why, "last_status": status})
    if outcome == PINGED:
        st["last_success_epoch"], st["last_success_at"] = now, at
    elif outcome == FAILED:
        st["last_failure_epoch"], st["last_failure_at"] = now, at
        st["failures_since_success"] = int(prev.get("failures_since_success", 0)) + 1
    if outcome == PINGED:
        st["failures_since_success"] = 0
    try:
        from adaptive_apex.runtime.durable_replace import write_text
        os.makedirs(os.path.dirname(state_path(root)), exist_ok=True)
        write_text(state_path(root), json.dumps(st, indent=1, sort_keys=True) + "\n")
    except Exception:
        pass
    return st


def deadman_receipt(run_on: str, root: str, now, shadow: bool = False) -> CheckReceipt:
    """The nightly's reading of the switch. Never GREEN while unconfigured; AMBER when the last attempt
    failed or the last success is older than the grace; GREEN only on a recent successful ping."""
    from .watcher import _clock_value
    st = read_state(root)
    configured = _url(root) is not None
    t = _clock_value(now)
    if not configured:
        outcome, detail = "SKIPPED", ("UNCONFIGURED — no check URL in .env, so nothing pings off the machine "
                                      "and a dead host pages no one; Hussain's act: create the receiver "
                                      f"(healthchecks.io, 30-minute grace) and put its URL in .env as {URL_KEY}")
    elif not st:
        outcome, detail = "AMBER", "configured, but no watcher cycle has attempted a ping yet"
    elif st.get("last_outcome") == FAILED:
        outcome, detail = "AMBER", (f"the last ping FAILED at {st.get('last_attempt_at')} "
                                    f"({st.get('failures_since_success', 0)} since the last success, "
                                    f"{st.get('last_success_at') or 'never'}): {st.get('last_why')}")
    elif st.get("last_success_epoch") is None or t - float(st["last_success_epoch"]) > GRACE_S:
        outcome, detail = "AMBER", (f"no successful ping within the {GRACE_S // 60}-minute grace (last success "
                                    f"{st.get('last_success_at') or 'never'}; last attempt "
                                    f"{st.get('last_outcome')}: {st.get('last_why')})")
    else:
        age = (t - float(st["last_success_epoch"])) / 60.0
        outcome, detail = "GREEN", f"last successful ping {age:.1f} min ago ({st.get('last_success_at')})"
    if shadow and outcome == "AMBER":
        outcome, detail = "SKIPPED", ("SHADOW — not adopted by the detector gate, so not raised; it would "
                                      "read AMBER: " + detail)
    return CheckReceipt(run_on=run_on, checker="ALIVE", component_no=50,
                        component_label="Harness itself", question_id=QUESTION_ID,
                        outcome=outcome, seed=None,
                        inputs_note=f"data/health/{STATE_BASENAME}; the URL is never read into a receipt",
                        detail=detail)

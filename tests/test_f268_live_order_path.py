"""F268 / CL-809 — the two-way ratchet for the PROVISIONAL builds of R-CL809-1 (exit plan) and
R-CL809-3 (operator door), and the pinned finding on R-F23-1.

research/R-F268-live-order-path-four-steps.md (pre-registration 0bc6bfed, results 683db9e5).
Each planted fault must alarm; each healthy twin, on the same path, must stay quiet; the property
tests run on fixed seeds and one fresh seed (the run day's ordinal), per Hussain's addendum 1612.
"""
from __future__ import annotations

import math
import random
import re
from datetime import date
from pathlib import Path

import pytest

from adaptive_apex.runtime import exit_plan as ep
from adaptive_apex.runtime import operator_flatten as of

REPO = Path(__file__).resolve().parents[1]
SEEDS = [20261204, 20261205, date.today().toordinal()]


# ------------------------------------------------------------------ R-CL809-1: the exit plan

def _healthy_life(rng):
    """One position's life driven only through the planner: entry, stop, then stop fill or exit."""
    level = rng.uniform(1.0, 100.0)
    qty = rng.uniform(0.01, 2.0)
    events = [(ep.Action(ep.ENTRY, level=level), ep.NONE)]
    events += [(a, ep.NONE) for a in ep.plan_after_entry_fill(
        quantity=qty, stop_level=level, client_order_id=f"stop-{rng.random()}")]
    state = ep.RESTING
    armed = False
    for _ in range(rng.randint(1, 30)):
        t = ep.deadman_timeout(entry_resting=rng.random() < 0.5, stop_resting=state in ep._LIVE_STOP,
                               armed=armed)
        if t:
            events.append((ep.Action(ep.ARM_DEADMAN), state))
            armed = True
        elif t == 0:
            armed = False
    if rng.random() < 0.3:
        return events                                    # the stop filled: nothing more
    while True:
        acts = ep.plan_strategy_exit(stop_state=state, quantity=qty)
        events += [(a, state) for a in acts]
        if any(a.kind == ep.SELL for a in acts):
            return events
        state = {ep.RESTING: ep.CANCEL_SENT, ep.CANCEL_SENT: ep.CANCEL_CONFIRMED}[state]


@pytest.mark.parametrize("seed", SEEDS)
def test_twin_a_healthy_life_through_the_planner_reads_no_violation(seed):
    rng = random.Random(seed)
    for _ in range(500):
        assert ep.violations(_healthy_life(rng)) == []


@pytest.mark.parametrize("seed", SEEDS)
def test_plant_sell_over_a_resting_stop_alarms(seed):
    rng = random.Random(seed)
    for _ in range(200):
        life = _healthy_life(rng)
        state = rng.choice([ep.RESTING, ep.CANCEL_SENT])
        planted = life + [(ep.Action(ep.SELL, quantity=1.0), state)]
        assert ep.V_SELL_OVER_STOP in ep.violations(planted)


def test_plant_stop_sent_before_it_is_booked_alarms_and_its_twin_does_not():
    send, book = ep.Action(ep.SEND_STOP, "s1", 1.0, 5.0), ep.Action(ep.BOOK_STOP, "s1", 1.0, 5.0)
    assert ep.violations([(send, ep.NONE), (book, ep.NONE)]) == [ep.V_SENT_UNBOOKED]
    assert ep.violations([(book, ep.NONE), (send, ep.NONE)]) == []


def test_plant_deadman_armed_over_a_stop_alarms_and_the_planner_never_arms_it():
    assert ep.violations([(ep.Action(ep.ARM_DEADMAN), ep.RESTING)]) == [ep.V_DEADMAN_OVER_STOP]
    assert ep.violations([(ep.Action(ep.ARM_DEADMAN), ep.NONE)]) == []
    for entry in (True, False):
        assert ep.deadman_timeout(entry_resting=entry, stop_resting=True, armed=False) is None
        assert ep.deadman_timeout(entry_resting=entry, stop_resting=True, armed=True) == 0
    # with no stop it is venue_guard.DeadMan's own rule, unchanged
    assert ep.deadman_timeout(entry_resting=True, stop_resting=False, armed=False) == ep.DEADMAN_TIMEOUT_S


def test_plant_entry_without_a_stop_rule_alarms_and_is_refused():
    assert ep.violations([(ep.Action(ep.ENTRY, level=None), ep.NONE)]) == [ep.V_NO_STOP_RULE]
    assert ep.entry_permitted(None)[0] is False
    assert ep.entry_permitted(0.0)[0] is False
    with pytest.raises(ValueError):
        ep.plan_after_entry_fill(quantity=1.0, stop_level=None, client_order_id="x")


def test_exit_is_cancel_then_confirm_then_sell_one_step_at_a_time():
    assert [a.kind for a in ep.plan_strategy_exit(stop_state=ep.RESTING, quantity=1)] == [ep.CANCEL_STOP]
    assert ep.plan_strategy_exit(stop_state=ep.CANCEL_SENT, quantity=1) == []
    assert [a.kind for a in ep.plan_strategy_exit(stop_state=ep.CANCEL_CONFIRMED, quantity=1)] == [ep.SELL]
    assert ep.plan_strategy_exit(stop_state=ep.FILLED, quantity=1) == []


# ------------------------------------------------------------------ R-CL809-3: the operator door

def _venue(rng):
    return {f"SYM{i}": rng.uniform(0.01, 5.0) for i in range(rng.randint(1, 4))}


@pytest.mark.parametrize("seed", SEEDS)
def test_twin_every_admitted_door_plan_reads_no_violation(seed):
    rng = random.Random(seed)
    for _ in range(500):
        venue = _venue(rng)
        sym = rng.choice(list(venue))
        req = None if rng.random() < 0.5 else rng.uniform(0.0, venue[sym])
        plan = of.plan_operator_flatten(kill_engaged=True, operator="hussain", reason="blocked forever",
                                        symbol=sym, venue_positions=venue, requested_quantity=req)
        if plan.ok:
            assert [s.kind for s in plan.steps] == [of.JOURNAL, of.SELL]
            assert of.violations(plan.steps, venue_positions=venue, kill_engaged=True) == []


@pytest.mark.parametrize("seed", SEEDS)
def test_plant_sizing_from_the_picture_oversells_and_alarms(seed):
    rng = random.Random(seed)
    hits = 0
    for _ in range(500):
        venue = _venue(rng)
        sym = rng.choice(list(venue))
        picture = venue[sym] * rng.uniform(0.5, 1.5)          # the suspect picture (arm H's draw)
        planted = [of.Step(of.JOURNAL, sym, picture), of.Step(of.SELL, sym, picture)]
        v = of.violations(planted, venue_positions=venue, kill_engaged=True)
        assert (of.V_OVERSELL in v) == (picture > venue[sym])
        hits += of.V_OVERSELL in v
        # the door itself refuses the same request
        if picture > venue[sym]:
            assert of.R_OVER_VENUE in of.plan_operator_flatten(
                kill_engaged=True, operator="o", reason="r", symbol=sym, venue_positions=venue,
                requested_quantity=picture).refused
    assert hits > 0


def test_plants_unhalted_unjournaled_and_buy_each_alarm():
    venue = {"BTC": 1.0}
    assert of.V_NOT_HALTED in of.violations([of.Step(of.JOURNAL, "BTC", 1.0), of.Step(of.SELL, "BTC", 1.0)],
                                            venue_positions=venue, kill_engaged=False)
    assert of.violations([of.Step(of.SELL, "BTC", 1.0)], venue_positions=venue,
                         kill_engaged=True) == [of.V_UNJOURNALED]
    assert of.V_BUY in of.violations([of.Step(of.BUY, "BTC", 1.0)], venue_positions=venue, kill_engaged=True)


def test_the_door_refuses_without_halt_operator_reason_or_a_venue_position():
    p = of.plan_operator_flatten(kill_engaged=False, operator=" ", reason="", symbol="ETH",
                                 venue_positions={"BTC": 1.0})
    assert set(p.refused) >= {of.R_NOT_HALTED, of.R_NO_OPERATOR, of.R_NO_REASON, of.R_NO_VENUE_POSITION}
    assert p.steps == []


def test_a_hand_trade_at_the_website_is_named_unattributed_and_a_journaled_one_is_not():
    fills = [{"order_id": "A1", "qty": 1}, {"order_id": "UI-9", "qty": 2}]
    out = of.unattributed_fills(fills, journaled_order_ids=["A1"])
    assert [f["order_id"] for f in out] == ["UI-9"] and out[0]["attribution"] == "UNATTRIBUTED"


# ------------------------------------------------------------------ not enabled, not wired

def test_neither_planner_is_enabled_or_imported_by_any_order_path():
    assert ep.ENABLED_ON_LIVE_BOT is False and of.ENABLED_ON_LIVE_BOT is False
    # an IMPORT of either module; a mention in a comment or a surface record is not one
    pat = re.compile(r"^\s*(?:from|import)\s+[^\n]*\b(?:exit_plan|operator_flatten)\b", re.M)
    # F28 / CL-1085 (2026-12-22, A9): a READ-ONLY simulation gate that scores a planner must import it, and
    # is not an order path. Each one is DECLARED here by name with why, so the census fails closed: any
    # other file importing a planner, a new gate included, is still caught and must be declared or fixed.
    not_order_paths = {
        "mc_cl1085_wiring.py": "R-CL1085-1's gate (pre-registered 3caa8926): reads plan_strategy_exit's "
                               "sequence to score arm B; read-only over the caches, sends nothing",
    }
    # F28 / CL-1085 (2026-12-23, A9): R-CL1085-1 RULED (ledger addendum 1911, "okay accepted") WIRES the
    # planners into the live order path, behind one switch per sender that is OFF until Hussain turns it
    # on. The wired importers are DECLARED here by name, so the census still fails closed on any other.
    wired = {
        ("runtime", "live_bot.py"): "E3 wired into LiveBot behind config/live_stops.yaml (A3+A1)",
        ("runtime", "live_stops.py"): "the switch and the per-class stop the senders read",
        ("scripts", "operator_flatten.py"): "the H3 operator door, a separate command (E1)",
    }
    for p in list((REPO / "adaptive_apex").rglob("*.py")) + list((REPO / "scripts").glob("*.py")):
        if p.name in ("exit_plan.py", "operator_flatten.py") and p.parent.name == "runtime":
            continue
        if (p.parent.name, p.name) in wired:
            continue
        if p.parent.name == "scripts" and p.name in not_order_paths:
            # the declaration must stay true: the declared gate must not reach an order route
            body = p.read_text(encoding="utf-8", errors="replace")
            assert not re.search(r"\b(?:live_kraken_adapter|live_bot|run_live_loop|add_order|AddOrder)\b",
                                 body), p
            continue
        assert not pat.search(p.read_text(encoding="utf-8", errors="replace")), p


# ------------------------------------------------------------------ R-F23-1: the pinned finding

def test_finding_r_f23_1_stop_z_under_covers_on_skewed_shortfalls():
    """FINDING, not a fix (results 683db9e5 §6.2): stopping at the shipped STOP_Z the first time the
    half-width meets a limit set for n* = 60 reports a 95% interval that covers the mean well below
    0.95 on skewed shortfalls (gate: 0.90 at 1,000 looks). ~~The switch to the sequence width is
    Hussain's ruling on R-F23-1; this test should start FAILING, and be retired deliberately, when
    it is made.~~

    *Dated note 2026-12-04 (R-F23-1 RULED, Hussain: "switch condition accepted (d)"; F268, session
    A11):* the switch is made, and this test does NOT start failing, because it computes STOP_Z's
    stop itself and never calls the gate. It is kept as the pinned FINDING about STOP_Z, still true.
    That the gate no longer stops on STOP_Z is pinned by tests/test_r_f23_1_switch.py."""
    from adaptive_apex.testing.promotion_judge import STOP_Z
    rng = random.Random(20261204)
    s = 0.75
    mu, sd = math.exp(s * s / 2), math.sqrt((math.exp(s * s) - 1) * math.exp(s * s))
    limit = STOP_Z / math.sqrt(60)
    stopped = covered = 0
    for _ in range(3000):
        xs, n, tot, tot2 = [], 0, 0.0, 0.0
        while n < 400:
            x = (math.exp(s * rng.gauss(0, 1)) - mu) / sd
            n += 1
            tot += x
            tot2 += x * x
            if n >= 30:
                m = tot / n
                var = max((tot2 - n * m * m) / (n - 1), 0.0)
                if STOP_Z * math.sqrt(var / n) <= limit:
                    stopped += 1
                    covered += abs(m) <= 1.959963984540054 * math.sqrt(var / n)
                    break
    assert STOP_Z == pytest.approx(2.5758293035489004)
    assert stopped > 2000 and covered / stopped < 0.95

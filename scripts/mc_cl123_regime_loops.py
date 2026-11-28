"""CL-123's gate — the regime loops' lifecycle, planted five ways.

WHAT THIS MEASURES, AND WHY EACH PLANT EXISTS
=============================================
CL-123 is not one defect. Station 1 (2026-10-07) found that neither regime
loop had EVER been under the daemon manager, that the cross-asset loop's
input has no producer in the tree, and that nothing in the estate watched
either loop's store. So the fix is a registration PLUS two honesty changes,
and each half needs its own plant — a registration whose loop then runs on a
dead input silently is the false green the fault was logged against.

  P1  REGISTRATION    a loop absent from `daemon_manager.LOOPS` cannot appear
                      in `loop_alerts.daemon_liveness`, so `rules.daemons_down`
                      can never raise it. This is the whole alarm path.
  P2  RESTART         the sweep must not duplicate. The manager restarts a
                      loop on any change to code it imports, so an appending
                      sweep grows by 1,696 rows per restart for ever.
  P3  DEAD INPUT      a panel that has not advanced must be SAID. Silence is
                      indistinguishable from a healthy quiet loop.
  P4  NO SHADOWING    the stall row must not be keyed like a call, or it
                      replaces the real call for that bar and the forward
                      score silently loses it.
  P5  ONE ROW A CALL  between date rolls the label cannot move, so a row per
                      poll is the same answer restated 28,800 times a day —
                      and the row must carry the seed stitch's size.

THE RESEARCH THAT DECIDED THE DESIGN is `research/R-CL123-regime-loop-
lifecycle.md`. In short, on grade A primaries: Gray 1985 measured that retry
cures all but roughly one fault in 132, which is why registration under
`ensure` is the default; and Gray's own discriminator — a fault that survives
retry is solid — is why P3 exists, because the cross-asset loop ALREADY
failed on retry and restart will not cure it.

Usage:
    py -3.14 scripts/mc_cl123_regime_loops.py
    py -3.14 scripts/mc_cl123_regime_loops.py --recorded-on 2026-10-07 --write
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import random
import sys
from datetime import date

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)

OUT = REPO / "artifacts" / "mc_cl123_regime_loops.json"

#: R-24 (Hussain, 2026-10-03; ledger addendum 549). Every plant below has a
#: healthy twin that differs from it ONLY by being healthy on the same path.
R24 = {
    "red": [
        "P1 a liveness map built from a LOOPS table without the two regime "
        "loops: rules.daemons_down raises no candidate for a dead regime loop",
        "P2 the sweep written twice with no restart guard: the row count "
        "doubles",
        "P3 a non-advancing panel with no stall row: the log is silent and a "
        "dead input is indistinguishable from a quiet healthy loop",
        "P4 a stall row keyed with as_of_bar: score_recorded_calls loses the "
        "real call for that bar",
        "P5 a writer that ignores should_record: N polls of one unchanged "
        "call write N rows, and a row with no seed_gap_days hides a 43-day "
        "stitch",
        "P6 the stall condition as first written (the panel's newest bar is "
        "on the log): cannot fire on a real stall, because the sweep's last "
        "window ends one bar short of the panel by construction",
    ],
    "green": [
        "P1 the same path with both loops in LOOPS and the pid dead: a P0 "
        "daemon:regime candidate is raised; with the pid alive, none",
        "P2 the same two writes through recorded_bars: the second appends 0",
        "P3 the same non-advancing panel through panel_stall_row: the "
        "panel-stalled phase is on the record",
        "P4 the same stall row as the real panel_stall_row emits it (no "
        "as_of_bar): n_scored is unchanged",
        "P5 the same poll sequence through should_record: exactly one row "
        "per call, each carrying seed_last_bar and seed_gap_days",
        "P6 the same state through panel_has_stalled: fires on a real stall, "
        "and stays quiet on a cold start, on an advanced panel and on an "
        "empty sweep",
    ],
    "same_path": (
        "each plant and its twin run the SAME functions — "
        "adaptive_apex/alerts/rules.daemons_down for P1, "
        "cross_asset_loop.recorded_bars for P2, "
        "cross_asset_loop.panel_stall_row for P3, "
        "cross_asset_loop.score_recorded_calls for P4, "
        "regime_loop.should_record and regime_loop.seed_gap_days for P5, "
        "cross_asset_loop.panel_has_stalled for P6 — "
        "and differ only in whether the mechanism under test is applied"
    ),
    "seeds": {"fixed": [7, 11], "fresh": "the run day"},
}

HORIZON_FALLBACK = 5


# ─────────────────────────────────────────────────────── P1 registration ────
def p1_registration(rng) -> dict:
    """The alarm path, end to end, on the real rules module."""
    import scripts.daemon_manager as dm
    from adaptive_apex.alerts import rules

    registered = sorted(dm.LOOPS)
    both_in = {"regime", "cross_asset"} <= set(registered)

    def raised(alive: dict) -> list:
        cands, _ = rules.daemons_down(alive)
        return sorted(c.key for c in cands)

    # The PLANT: the table as HEAD had it — the alerts loop iterates LOOPS, so
    # a loop missing from it is simply absent from the map it builds.
    plant_map = {n: False for n in registered
                 if n not in ("alerts", "regime", "cross_asset")}
    plant = raised(plant_map)

    # The TWIN, same path: the two loops present and DEAD.
    twin_dead = dict(plant_map, regime=False, cross_asset=False)
    twin = raised(twin_dead)
    # and present and ALIVE — the quiet half.
    quiet = raised(dict(plant_map, regime=True, cross_asset=True))

    tiers = {}
    cands, _ = rules.daemons_down(twin_dead)
    for c in cands:
        tiers[c.key] = c.tier

    plant_red = ("daemon:regime" not in plant
                 and "daemon:cross_asset" not in plant)
    twin_green = ("daemon:regime" in twin and "daemon:cross_asset" in twin
                  and "daemon:regime" not in quiet
                  and "daemon:cross_asset" not in quiet)
    return {
        "plant_raises_nothing_for_the_regime_loops": plant_red,
        "twin_raises_both_and_stays_quiet_when_alive": twin_green,
        "both_registered_in_LOOPS": both_in,
        "registered": registered,
        "tier_of_daemon_regime": tiers.get("daemon:regime"),
        "verdict": "RED" if (plant_red and twin_green and both_in) else "GREEN",
    }


# ──────────────────────────────────────────────────────────── P2 restart ────
def p2_restart_duplication(rng, tmp: pathlib.Path) -> dict:
    """Two runs of the same sweep: guarded and unguarded, same writer."""
    import cross_asset_loop as L

    n = rng.randint(40, 120)
    sweep = [{"as_of_bar": f"2026-0{1 + i // 28}-{1 + i % 28:02d}",
              "declared_regime": "RISK_ON_TREND" if i % 3 else "RISK_OFF_TREND",
              "phase": "historical-sweep"}
             for i in range(n)]

    # PLANT: append with no guard, twice.
    plant_log = tmp / "plant.jsonl"
    for _ in range(2):
        with plant_log.open("a", encoding="utf-8") as fh:
            for rec in sweep:
                fh.write(json.dumps(rec) + "\n")
    plant_rows = sum(1 for _ in plant_log.open(encoding="utf-8"))

    # TWIN, same writer: the real recorded_bars() filters the second pass.
    twin_log = tmp / "twin.jsonl"
    appended = []
    for _ in range(2):
        already = L.recorded_bars(twin_log)
        wrote = 0
        with twin_log.open("a", encoding="utf-8") as fh:
            for rec in sweep:
                if rec["as_of_bar"] in already:
                    continue
                fh.write(json.dumps(rec) + "\n")
                wrote += 1
        appended.append(wrote)
    twin_rows = sum(1 for _ in twin_log.open(encoding="utf-8"))

    plant_red = plant_rows == 2 * n
    twin_green = twin_rows == n and appended == [n, 0]
    return {
        "sweep_bars": n,
        "plant_rows_after_two_runs": plant_rows,
        "twin_rows_after_two_runs": twin_rows,
        "twin_appended_per_run": appended,
        "plant_doubles": plant_red,
        "twin_is_idempotent": twin_green,
        "verdict": "RED" if (plant_red and twin_green) else "GREEN",
    }


# ───────────────────────────────────────────────────────── P3 dead input ────
def p3_dead_input_declared(rng) -> dict:
    """A panel that has not advanced: silent, versus on the record."""
    import cross_asset_loop as L

    newest = "2026-08-20"
    rows = rng.randint(5, 40)
    calls = [{"as_of_bar": newest, "declared_regime": "RISK_ON_TREND",
              "phase": "historical-sweep"}]

    # PLANT: the loop polls and emits nothing. The log carries only calls.
    plant_phases = {r.get("phase") for r in calls}

    # TWIN, same situation through the real row builder.
    stall = L.panel_stall_row(newest_bar=newest,
                              recorded_at="2026-10-07T00:00:00+00:00",
                              panel_rows=rows)
    twin_phases = {r.get("phase") for r in calls + [stall]}

    plant_red = L.PANEL_STALLED not in plant_phases
    twin_green = (L.PANEL_STALLED in twin_phases
                  and stall.get("panel_newest_bar") == newest
                  and "as_of_bar" not in stall
                  and bool(str(stall.get("note") or "").strip()))
    return {
        "plant_is_silent_about_the_dead_input": plant_red,
        "twin_declares_the_stall_with_its_bar_and_a_reason": twin_green,
        "stall_row_keys": sorted(stall),
        "verdict": "RED" if (plant_red and twin_green) else "GREEN",
    }


# ────────────────────────────────────────────────────────── P4 shadowing ────
def p4_stall_does_not_shadow(rng) -> dict:
    """The stall row must not be keyed like a call."""
    import cross_asset_loop as L
    from adaptive_apex.runtime import regime_exit as RX

    h = getattr(RX, "HORIZON_BARS", HORIZON_FALLBACK)
    rec = {"fragility": {"p_exit_within_5": rng.uniform(0.05, 0.9),
                         "basis": "MODEL"},
           "forecast_5": {"candidate": {"A": 0.8, "B": 0.2},
                          "climatology": {"A": 0.7, "B": 0.3}}}
    n = rng.randint(h + 6, h + 24)
    calls = [{"as_of_bar": f"2026-05-{i:02d}", "declared_regime":
              "A" if i % 4 else "B", **rec} for i in range(1, n + 1)]
    base = L.score_recorded_calls(calls)["n_scored"]
    shadowed_bar = calls[0]["as_of_bar"]

    # PLANT: a stall row keyed by a real call's bar — last row per bar wins,
    # and it carries no fragility, so that bar leaves the score.
    plant = L.score_recorded_calls(
        calls + [{"as_of_bar": shadowed_bar, "phase": L.PANEL_STALLED}]
    )["n_scored"]

    # TWIN, same scorer: the real stall row, which carries no as_of_bar.
    twin = L.score_recorded_calls(
        calls + [L.panel_stall_row(newest_bar=shadowed_bar,
                                   recorded_at="2026-10-07T00:00:00+00:00",
                                   panel_rows=n)]
    )["n_scored"]

    plant_red = plant < base
    twin_green = twin == base and base > 0
    return {
        "calls": n,
        "n_scored_baseline": base,
        "n_scored_with_a_bar_keyed_stall": plant,
        "n_scored_with_the_real_stall_row": twin,
        "plant_loses_a_scored_bar": plant_red,
        "twin_loses_nothing": twin_green,
        "verdict": "RED" if (plant_red and twin_green) else "GREEN",
    }


# ───────────────────────────────────────────────────── P5 one row a call ────
def p5_one_row_per_call(rng) -> dict:
    """The write rule and the stitch field, on the real functions."""
    import regime_loop as RL

    # A day of polling in which NOTHING changes: one call, many polls.
    polls = rng.randint(6, 60)
    plant_rows = polls                       # a row per poll, as HEAD wrote
    twin_rows = sum(
        1 for i in range(1, polls + 1)
        if RL.should_record(polls=i, changed=False, rolled=False))

    # And the rule must still admit a real change and a real bar roll.
    admits_change = RL.should_record(polls=9, changed=True, rolled=False)
    admits_roll = RL.should_record(polls=9, changed=False, rolled=True)

    # The stitch. MEASURED 2026-10-07: the cache's newest bars were
    # 2026-08-20 (BTC-USD, SPY, UUP) to 2026-08-25 (ETH-USD, XRP-USD).
    as_of = date(2026, 10, 7)
    gaps = {b: RL.seed_gap_days(b, as_of)
            for b in ("2026-08-20", "2026-08-25")}
    plant_row = {"instrument": "BTC-USD", "bar_source": "kraken-live"}
    twin_row = dict(plant_row, seed_last_bar="2026-08-25",
                    seed_gap_days=gaps["2026-08-25"])

    plant_red = (plant_rows > twin_rows
                 and "seed_gap_days" not in plant_row)
    twin_green = (twin_rows == 1 and admits_change and admits_roll
                  and twin_row["seed_gap_days"] == 43
                  and gaps["2026-08-20"] == 48)
    return {
        "polls_with_no_change": polls,
        "plant_rows": plant_rows,
        "twin_rows": twin_rows,
        "rule_admits_a_label_change": admits_change,
        "rule_admits_a_bar_roll": admits_roll,
        "seed_gap_days": gaps,
        "plant_restates_one_call_and_hides_the_stitch": plant_red,
        "twin_writes_one_row_carrying_the_stitch": twin_green,
        "verdict": "RED" if (plant_red and twin_green) else "GREEN",
    }


# ─────────────────────────────────────────────── P6 the TRIGGER, not the row ──
def p6_the_stall_trigger_can_fire(rng) -> dict:
    """**THE PLANT THE FIRST VERSION OF THIS GATE DID NOT HAVE**, and the
    reason it is here.

    P3 plants `panel_stall_row` — the row. The CONDITION that calls it was
    not planted, and it was wrong: it asked whether the panel's own newest
    bar was already on the log, which **can never be true**, because the
    sweep walks `range(cut + WINDOW, len(panel))` taking `panel[j - WINDOW:j]`
    and so its last window ends at `panel[len(panel) - 2]`. MEASURED on the
    live panel: 4,989 rows, panel max 2026-08-20, newest emittable call
    2026-08-19. The loop ran, the restart guard worked, and the stall row was
    never written. Found by RUNNING the real loop, not by reading it.

    So the plant here is the OLD condition, and it must fail to fire on the
    very state that is a stall.
    """
    import cross_asset_loop as L

    n_sweep = rng.randint(50, 400)
    # The live shape: every sweep bar already recorded, and the panel's own
    # newest bar one ahead of anything the sweep can emit.
    panel_max = "2026-08-20"
    newest_call = "2026-08-19"
    recorded = {newest_call}

    # PLANT — the condition as first written: panel max in the recorded bars.
    plant_fires = panel_max in recorded

    # TWIN, same state, the real condition.
    twin_fires = L.panel_has_stalled(sweep_len=n_sweep, already=len(recorded),
                                     written=0)

    # and it must NOT fire where there is no stall
    cold_start = L.panel_has_stalled(sweep_len=n_sweep, already=0, written=0)
    advanced = L.panel_has_stalled(sweep_len=n_sweep, already=len(recorded),
                                   written=rng.randint(1, 20))
    empty = L.panel_has_stalled(sweep_len=0, already=3, written=0)

    plant_red = plant_fires is False      # the defect: it cannot fire
    twin_green = (twin_fires is True and cold_start is False
                  and advanced is False and empty is False)
    return {
        "sweep_bars": n_sweep,
        "panel_newest_bar": panel_max,
        "newest_emittable_call_bar": newest_call,
        "old_condition_fires_on_a_real_stall": plant_fires,
        "real_condition_fires_on_a_real_stall": twin_fires,
        "quiet_on_a_cold_start": cold_start is False,
        "quiet_when_the_panel_advanced": advanced is False,
        "quiet_on_an_empty_sweep": empty is False,
        "plant_cannot_fire": plant_red,
        "twin_fires_only_on_a_stall": twin_green,
        "verdict": "RED" if (plant_red and twin_green) else "GREEN",
    }


PLANTS = (
    ("P1_registration_is_the_alarm_path", p1_registration),
    ("P2_restart_does_not_duplicate", p2_restart_duplication),
    ("P3_a_dead_input_is_declared", p3_dead_input_declared),
    ("P4_a_stall_does_not_shadow_a_call", p4_stall_does_not_shadow),
    ("P5_one_row_per_call_and_the_stitch", p5_one_row_per_call),
    ("P6_the_stall_TRIGGER_can_fire", p6_the_stall_trigger_can_fire),
)


def run_world(seed: int, tmp: pathlib.Path) -> dict:
    rng = random.Random(seed)
    out = {}
    for name, fn in PLANTS:
        d = tmp / f"{seed}_{name}"
        d.mkdir(parents=True, exist_ok=True)
        out[name] = fn(rng, d) if fn is p2_restart_duplication else fn(rng)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--recorded-on", required=False,
                    help="the run day, threaded in; the fresh seed is "
                         "derived from it so no clock is read in a decision")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)

    recorded_on = a.recorded_on or date.today().isoformat()
    fresh = int(recorded_on.replace("-", "")) % 100000
    seeds = list(R24["seeds"]["fixed"]) + [fresh]

    import tempfile
    worlds = {}
    with tempfile.TemporaryDirectory() as td:
        tmp = pathlib.Path(td)
        for s in seeds:
            worlds[str(s)] = run_world(s, tmp / str(s))

    ran = sum(len(w) for w in worlds.values())
    reds = [(s, n) for s, w in worlds.items() for n, r in w.items()
            if r["verdict"] == "RED"]
    stable = all(
        {n: r["verdict"] for n, r in worlds[str(seeds[0])].items()}
        == {n: r["verdict"] for n, r in w.items()} for w in worlds.values())

    all_red = len(reds) == ran and ran > 0
    verdict = ("RED — all %d plant runs alarmed (%d plants x %d seeds), "
               "every twin quiet, verdicts stable across seeds"
               % (ran, len(PLANTS), len(seeds))) if (all_red and stable) else (
        "GREEN — %d of %d plant runs alarmed%s; a plant that does not alarm "
        "is a mechanism that is not there"
        % (len(reds), ran, "" if stable else ", AND verdicts moved across "
                                            "seeds (non-deterministic gate)"))

    payload = {
        "gate": "mc_cl123_regime_loops",
        "fault": "CL-123",
        "recorded_on": recorded_on,
        "seeds": seeds,
        "plants_declared": len(PLANTS),
        "plant_runs": ran,
        "plant_runs_red": len(reds),
        "verdicts_stable_across_seeds": stable,
        "verdict": verdict,
        "worlds": worlds,
    }
    print(json.dumps(payload, indent=1, sort_keys=True))
    print("\n" + verdict)
    if a.write:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(json.dumps(payload, indent=1, sort_keys=True),
                       encoding="utf-8")
        print(f"written: {os.path.relpath(OUT, REPO)}")
    return 0 if (all_red and stable) else 1


if __name__ == "__main__":
    raise SystemExit(main())

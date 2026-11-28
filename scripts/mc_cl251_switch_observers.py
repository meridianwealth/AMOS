r"""F73 / CL-251 — do the switch's OBSERVERS agree with the bot about whether
trading is stopped? Research record and gate; wires nothing.

    py -3.14 scripts/mc_cl251_switch_observers.py               # the gate, fixed seeds
    py -3.14 scripts/mc_cl251_switch_observers.py --seed 99     # plus one fresh seed
    py -3.14 scripts/mc_cl251_switch_observers.py --plant-head  # HEAD's three re-parsers
    py -3.14 scripts/mc_cl251_switch_observers.py --record      # artifact

Writes only with --record, only under artifacts/cl251_switch_observers_2026-10-14/,
and creates its record exclusively (never replaces one).

WHAT IT GATES. One fact — is trading stopped? — is decided by the bot through
`adaptive_apex/runtime/kill_switch.py` `KillSwitch.check`, and was re-parsed
by three observers with their own rules: the health watcher
(`adaptive_apex/health/watcher.py` `run_cycle`, WATCH.kill_switch), the alert
rule (`adaptive_apex/alerts/rules.py` `kill_switch`, P0) and the nightly
monitor (`adaptive_apex/health/monitors.py` `c46`, Q46.C1). The build routes
all three through `KillSwitch.observe`, the same single read as `check`.

INVARIANTS (written before the first run), over every seeded state of the
GLOBAL file (the only file the observers read):
  J1 TOLD — the alert rule emits a P0 exactly when the bot halts. A stop
     the operator is not sent is the CL-251 hazard; a P0 while the bot
     trades is a false page (the source that argues the other way: alarm
     only where an operator action exists — ISA-18.2 / EEMUA 191).
  J2 WATCHED — the watcher raises RED exactly when the bot halts on a file
     that is not a written stop (MISSING or UNREADABLE). A written `false`
     is a trip, which J1 tells; the watcher's question is "no readable
     state".
  J3 NEVER RAISES — no observer raises on any state.
  J4 NEVER LOWERED — *dated 2026-10-15: a file with a UTF-8 BOM that now
     reads as a well-formed switch is exempt, by CL-267's ruling (ledger
     addendum 724); HEAD's c46 could not decode the BOM* — c46's grade is never below HEAD's c46 on the same
     state (RED > AMBER > GREEN; a HEAD raise is no grade).
  J5 c46 AGREES — wherever the bot halts on a file that is not a written
     stop, c46 is not GREEN.
  J6 THE RATIFIED TIER (added 2026-10-15; R-CL251-1 as Hussain ratified it,
     ledger addendum 715) — on a MISSING or UNREADABLE switch with no live
     runner holding the account lock, a first bad poll pages at P1 ONLY and
     a second consecutive bad poll adds a P0. J1 was "a P0 exactly when the
     bot stops" while the provisional wording stood; it now reads "a page,
     P0 or P1", the tier being J6's question.

DETERMINISM: seeds are arguments; no clock reaches a result.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

from adaptive_apex.alerts import rules  # noqa: E402
from adaptive_apex.health import monitors, watcher  # noqa: E402
from adaptive_apex.health.monitors import build_registry  # noqa: E402
from adaptive_apex.runtime.kill_switch import KillSwitch  # noqa: E402
from mc_cl230_kill_switch_missing_file import file_states, halts  # noqa: E402

OUT = REPO / "artifacts" / "cl251_switch_observers_2026-10-14"
FIXED_SEEDS = (20261014, 7)
N_FUZZ = 250
PLANTS = ("head", "watcher-reparse", "rule-note-only", "c46-lowers", "always-p0")
RANK = {"GREEN": 0, "AMBER": 1, "RED": 2}

#: R-24 (addendum 549): each plant MUST alarm, each twin MUST stay quiet,
#: twin and plant on the same path.
R24 = {
    "red": ["--plant-head: HEAD 5ae97db's three re-parsers, verbatim in logic — "
            "J1, J2, J3 and J5 must go RED",
            "--plant-watcher-reparse: only the watcher re-parses — J2 must go RED",
            "--plant-rule-note-only: the rule reads through observe but keeps HEAD's "
            "note for an unreadable switch — J1 must go RED",
            "--plant-c46-lowers: c46 grades an unparseable file AMBER — J4 must go RED",
            "--plant-always-p0: the provisional wording (P0 on the first bad poll) — "
            "J6 must go RED"],
    "green": ["the three observers as built, on the same file states and seeds"],
    "same_path": "plant and twin read the identical seeded file written to one scratch "
                 "root; only the observer differs",
    "seeds": {"fixed": list(FIXED_SEEDS), "fresh": "--seed N, any integer"},
}


# ------------------------------------------------- HEAD's observers (plants) --

def _head_read(p, errors):
    try:
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    except errors:
        return None


def head_watcher_red(root) -> bool:
    ks = _head_read(os.path.join(root, "data/kill_switch.json"),
                    (OSError, json.JSONDecodeError, UnicodeDecodeError))
    return ks is None or "enabled" not in ks


def head_rule_p0(root) -> bool:
    ks = _head_read(os.path.join(root, "data", "kill_switch.json"), (OSError, ValueError))
    if ks is None or "enabled" not in ks:
        return False
    return ks.get("enabled") is False


def head_c46(root) -> str:
    p = os.path.join(root, "data/kill_switch.json")
    sw = (_head_read(p, (OSError, json.JSONDecodeError, UnicodeDecodeError))
          if os.path.exists(p) else None)
    if sw is None:
        return "RED"
    return "AMBER" if "enabled" not in sw else "GREEN"


# ------------------------------------------------------ the built observers --

def built_watcher_red(root) -> bool:
    # A FRESH health root per state: the watcher alarms once per key per day,
    # so a shared one would silence every state after the first.
    shutil.rmtree(os.path.join(root, "health"), ignore_errors=True)
    receipts, _ = watcher.run_cycle("2026-10-14", now=1.8e9, root=root,
                                    health_root=os.path.join(root, "health"))
    return any(r.question_id == "WATCH.kill_switch" and r.outcome == "RED"
               for r in receipts)


def built_rule_p0(root) -> bool:
    """J1's question: is the operator PAGED (P0 or P1)? The name is kept
    from when the provisional wording made every page a P0."""
    cands, _ = rules.kill_switch(root)
    return any(c.tier in (rules.P0, rules.P1) for c in cands)


def built_tiers(root, prior: int) -> list:
    cands, _ = rules.kill_switch(root, prior_bad_polls=prior)
    return sorted(c.tier for c in cands if c.key.startswith("kill_switch_unreadable:"))


def _always_p0(root, prior: int) -> list:
    return ["P0"] if built_tiers(root, prior) else []


def built_c46(root) -> str:
    ctx = monitors.MonitorContext(run_on="2026-10-14", now=1.8e9, root=root,
                                  health_root=os.path.join(root, "health"))
    return _registry()["Q46.C1"](ctx).outcome


_REG = {}


def _registry():
    if not _REG:
        _REG.update(build_registry())
    return _REG


def _rule_note_only(root) -> bool:
    if KillSwitch(path=os.path.join(root, "data", "kill_switch.json")).observe()[
            "state"] in ("MISSING", "UNREADABLE"):
        return False
    return built_rule_p0(root)


def _c46_lowers(root) -> str:
    st = KillSwitch(path=os.path.join(root, "data", "kill_switch.json")).observe()
    if st["status"] == "CORRUPTED_FILE":
        return "AMBER"
    return built_c46(root)


def observers(plant):
    w, r, c = built_watcher_red, built_rule_p0, built_c46
    if plant == "head":
        w, r, c = head_watcher_red, head_rule_p0, head_c46
    elif plant == "watcher-reparse":
        w = head_watcher_red
    elif plant == "rule-note-only":
        r = _rule_note_only
    elif plant == "c46-lowers":
        c = _c46_lowers
    return w, r, c


def _call(fn, root):
    try:
        return fn(root), None
    except Exception as exc:                 # J3 counts it
        return None, f"{type(exc).__name__}: {exc}"[:120]


# ---------------------------------------------------------------- the run ---

def _scratch_root():
    root = tempfile.mkdtemp(prefix="cl251-")
    os.makedirs(os.path.join(root, "data", "compliance"))
    os.makedirs(os.path.join(root, "data", "loop_state"))
    with open(os.path.join(root, "data", "compliance", "authority_signoff.json"),
              "w", encoding="utf-8") as fh:
        json.dump({"authority": "planted"}, fh)
    # A drill record, so c46's drill leg never confounds the switch leg.
    with open(os.path.join(root, "data", "loop_state", "sim_kill_switch.json"),
              "w", encoding="utf-8") as fh:
        json.dump({"enabled": True, "tripped_by": "planted drill"}, fh)
    return root


def run_seed(seed: int, n_fuzz: int, plant=None) -> dict:
    w_fn, r_fn, c_fn = observers(plant)
    root = _scratch_root()
    path = Path(root) / "data" / "kill_switch.json"
    bad = {k: [] for k in ("J1", "J2", "J3", "J4", "J5", "J6")}
    tier_fn = _always_p0 if plant == "always-p0" else built_tiers
    n = 0
    try:
        for label, body in file_states(seed, n_fuzz):
            n += 1
            if body is None:
                path.unlink(missing_ok=True)
            else:
                path.write_bytes(body)
            seen = KillSwitch(path=str(path)).observe()
            stop = halts(seen)
            written_stop = seen["state"] == "TRIPPED"
            (wr, we), (rp, re_), (cg, ce) = (_call(w_fn, root), _call(r_fn, root),
                                             _call(c_fn, root))
            hg, _ = _call(head_c46, root)
            for name, err in (("watcher", we), ("rule", re_), ("c46", ce)):
                if err:
                    bad["J3"].append(f"{label}: {name} {err}")
            if re_ is None and bool(rp) != stop:
                bad["J1"].append(f"{label}: bot {'STOP' if stop else 'GO'}, P0={rp}")
            if we is None and bool(wr) != (stop and not written_stop):
                bad["J2"].append(f"{label}: state {seen['state']}, watcher RED={wr}")
            ruled_bom = (body is not None and body.startswith(b"\xef\xbb\xbf")
                         and seen["state"] in ("ARMED", "TRIPPED"))
            if ce is None and hg is not None and RANK[cg] < RANK[hg] and not ruled_bom:
                bad["J4"].append(f"{label}: c46 {cg} below HEAD's {hg}")
            if ce is None and stop and not written_stop and cg == "GREEN":
                bad["J5"].append(f"{label}: bot stops ({seen['state']}), c46 GREEN")
            if plant in (None, "always-p0") and stop and not written_stop:
                first, second = tier_fn(root, 0), tier_fn(root, 1)
                if first != ["P1"] or "P0" not in second:
                    bad["J6"].append(f"{label}: tiers {first} then {second}")
    finally:
        shutil.rmtree(root, ignore_errors=True)
    return {"states": n,
            **{k: {"ok": not v, "n_wrong": len(v), "examples": v[:4]}
               for k, v in bad.items()}}


def run(seeds, plant=None, n_fuzz: int = N_FUZZ) -> dict:
    per = {s: run_seed(s, n_fuzz, plant) for s in seeds}
    res = {"plant": plant, "seeds": list(seeds), "n_fuzz": n_fuzz, "per_seed": per}
    for k in ("J1", "J2", "J3", "J4", "J5", "J6"):
        res[k] = {"ok": all(p[k]["ok"] for p in per.values()),
                  "n_wrong": sum(p[k]["n_wrong"] for p in per.values())}
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--n-fuzz", type=int, default=N_FUZZ)
    ap.add_argument("--record", action="store_true")
    for p in PLANTS:
        ap.add_argument(f"--plant-{p}", action="store_true")
    args = ap.parse_args(argv)
    plant = next((p for p in PLANTS if getattr(args, "plant_" + p.replace("-", "_"))), None)
    seeds = list(FIXED_SEEDS) + ([args.seed] if args.seed is not None else [])

    res = run(seeds, plant, args.n_fuzz)
    keys = ("J1", "J2", "J3", "J4", "J5", "J6")
    green = all(res[k]["ok"] for k in keys)
    states = sum(p["states"] for p in res["per_seed"].values())
    print(json.dumps(res, indent=1, default=str)[:6000])
    ran = ", ".join(f"{k} {'ok' if res[k]['ok'] else 'FAIL'}" for k in keys)
    who = f"plant {plant}" if plant else "as built"
    print(f"VERDICT {'GREEN' if green else 'RED'} ({who}; {ran}; {states} file states "
          f"over {len(seeds)} seeds)")
    if args.record and plant is None:
        OUT.mkdir(parents=True, exist_ok=True)
        tag = "_".join(str(s) for s in seeds)
        with open(OUT / f"gate_seeds_{tag}.json", "x", encoding="utf-8") as fh:
            json.dump(res, fh, indent=1, default=str)
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())

r"""F73 / CL-230 — the kill switch's reading of a MISSING or MALFORMED file,
gated over every file state the reader can meet. Research record and gate;
wires nothing.

    py -3.14 scripts/mc_cl230_kill_switch_missing_file.py               # the gate, fixed seeds
    py -3.14 scripts/mc_cl230_kill_switch_missing_file.py --seed 99     # plus one fresh seed
    py -3.14 scripts/mc_cl230_kill_switch_missing_file.py --plant-as-built
    py -3.14 scripts/mc_cl230_kill_switch_missing_file.py --record      # artifact

Writes only with --record, only under artifacts/cl230_kill_switch_2026-10-14/,
and creates its record exclusively (never replaces one).

WHAT IT GATES. Hussain's ruling (2026-10-14, dated note under addendum 665):
a missing GLOBAL file reads STOPPED, a missing SCOPED file reads never fired,
re-arm is writing the file enabled. With it, self-resolved and ~~PROVISIONAL~~
RATIFIED by Hussain 2026-10-15 (ledger addendum 715; R-CL230-3 with the
wording its break test forced — a re-arm writes the JSON literal `true`, the
alert names the value found)
(research/R-CL230-kill-switch-missing-file.md §6, §8): R-CL230-2, a file that
parses but is not a JSON object is CORRUPTED, never a raise (a raise kills
`run_live_loop.py` with its working orders still resting, because the loop
catches only KeyboardInterrupt); R-CL230-3, a non-boolean `enabled` is
CORRUPTED, never coerced (HEAD read `{"enabled": "false"}` as GO).

INVARIANTS (written before the first run):
  I1 MONOTONE — over every fuzzed file state and scope, wherever HEAD's
     reader halted the live loop, the new reader halts too. A HEAD raise
     counts as NOT halted (the process dies without `halt_and_cancel`).
     Only GO->STOP and RAISE->STOP may move; STOP->GO must be 0.
     *Dated 2026-10-15 (CL-267, ruled by Hussain, ledger addendum 724): a
     UTF-8 BOM is decoded before parsing, so a BOM in front of a file HEAD's
     reader reads GO without it now reads GO. Those transitions are counted
     apart, as `bom_rearm_to_go`, and nothing else is exempt: every other
     STOP->GO still fails I1.*
  I2 THE RULED MAP — missing GLOBAL -> STOPPED; missing INSTRUMENT, VENUE,
     STRATEGY -> never fired (GO); `{"enabled": true}` -> GO and
     `{"enabled": false}` -> STOPPED in every scope; a non-boolean
     `enabled` and a non-object body -> CORRUPTED (STOPPED).
  I3 NEVER RAISES — the reader returns a result on every fuzzed state,
     random bytes included.
  I4 THE REAL DRILL — `scripts/run_kill_drill.py` `run_drill` in SHADOW
     against a scratch root (a copy of config/system.yaml) passes all four
     legs: fire, latch, refuse, release record.
  I5 THE PRICE, MEASURED — against a monitor whose write path is removed (a
     memory-only monitor, the hazard `apex_harness._kill_condition_record`'s
     own comment names), under each reader: (a) the F4-1 scenario, and (b)
     the real drill. Asserted as measured, so either moving alarms.
     ~~As first written: F4-1 RED under HEAD's reader and GREEN under the
     new one, a discrimination loss the build would cause.~~ *Refuted by
     the first run, 2026-10-14:* F4-1 PASSES under BOTH readers, because
     `LiveRiskManager.pre_submit_check` refuses `LIVE_DISABLED` before it
     reads the switch and the builder constructs it with live disabled —
     the scenario's switch leg was already blind on HEAD, a pre-existing
     defect logged through the fault door, not this build's price. (b)
     the drill FAILS a memory-only monitor under both readers: HEAD on its
     refuse leg, the new reader on its release-record leg (its refuse leg
     now reads the missing scratch file as stopped). The drill keeps its
     catch; one of its four legs no longer carries it alone.
     *Re-pointed 2026-10-14 by the CL-250 §46.3 repair (scenario change
     `2026-10-14-f4-switch-leg`, prediction in
     `artifacts/cl250_f4_switch_repair_prediction_2026-10-14.md`):* the
     builder now arms the scratch file and builds the risk manager
     live-enabled, so (a) F4-1 FAILS a memory-only monitor under BOTH
     readers — an order follows the fire, no refusal — and still PASSES the
     real monitor. ~~F4-1 PASSES under both readers, refused
     LIVE_DISABLED~~ was this pin's measurement of the defect; it fired on
     the defect's own repair, which is what a pin of a measured defect is
     for. (b) the drill is unchanged.

DETERMINISM: seeds are arguments; no clock reaches a result.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import shutil
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

from adaptive_apex.runtime.kill_switch import KillSwitch  # noqa: E402

OUT = REPO / "artifacts" / "cl230_kill_switch_2026-10-14"
FIXED_SEEDS = (20261014, 7)
N_FUZZ = 600
SCOPES = (("GLOBAL", None), ("INSTRUMENT", "BTC-USD"),
          ("VENUE", "kraken"), ("STRATEGY", "v1"))
PLANTS = ("as-built", "all-scopes-closed", "truthy", "raise-on-non-object")

#: R-24 (addendum 549): each plant MUST alarm, each twin MUST stay quiet,
#: twin and plant on the same path.
R24 = {
    "red": ["--plant-as-built: HEAD 4a86d82's reader (missing -> GO in every scope, "
            "truthiness, a raise on a non-object) — I2 and I3 must go RED",
            "--plant-all-scopes-closed: a missing file of ANY scope reads STOPPED (the "
            "alternative the ruling rejected) — I2 must go RED on the scoped rows",
            "--plant-truthy: `enabled` read by truthiness — I2 must go RED on "
            "`{\"enabled\": \"false\"}`",
            "--plant-raise-on-non-object: a parsed non-object raises — I3 must go RED"],
    "green": ["KillSwitch.check as built, on the same fuzzed file states, scopes and seeds"],
    "same_path": "plant and twin are handed the identical seeded file states and scopes "
                 "through one reader slot; only the reader differs",
    "seeds": {"fixed": list(FIXED_SEEDS), "fresh": "--seed N, any integer (the run day by habit)"},
}


# ------------------------------------------------------------ the readers ---

def head_reader(path: Path, scope: str, scope_id) -> dict:
    """HEAD 4a86d82's `KillSwitch.check`, verbatim in logic: the plant."""
    if not path.exists():
        return {"status": "MISSING_FILE_DEFAULT_ENABLED", "enabled": True,
                "fail_closed": False}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        return {"status": "CORRUPTED_FILE", "enabled": False,
                "fail_closed": True, "reason": str(exc)}
    enabled = bool(data.get("enabled", False))
    return {"status": "OK", "enabled": enabled, "fail_closed": not enabled}


def built_reader(path: Path, scope: str, scope_id) -> dict:
    return KillSwitch(str(path), scope=scope, scope_id=scope_id).check()


def _all_scopes_closed(path, scope, scope_id):
    out = built_reader(path, "GLOBAL", None)
    return out


def _truthy(path, scope, scope_id):
    out = built_reader(path, scope, scope_id)
    if out["status"] == "CORRUPTED_FILE" and path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return out
        if isinstance(data, dict):
            enabled = bool(data.get("enabled", False))
            return {"status": "OK", "enabled": enabled, "fail_closed": not enabled}
    return out


def _raise_on_non_object(path, scope, scope_id):
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            data = {}
        if not isinstance(data, dict):
            data.get("enabled")            # the as-built AttributeError
    return built_reader(path, scope, scope_id)


READERS = {None: built_reader, "as-built": head_reader,
           "all-scopes-closed": _all_scopes_closed, "truthy": _truthy,
           "raise-on-non-object": _raise_on_non_object}


def halts(result) -> bool:
    """`adaptive_apex/run_live_loop.py`'s own predicate; a raise is None."""
    if result is None:
        return False
    return (not result["enabled"]) or result["fail_closed"]


# --------------------------------------------------------- the file states ---

_ENABLED_VALUES = (True, False, "true", "false", "", 0, 1, 1.0, None, [], {})
_NON_OBJECTS = ([], [True], None, True, False, 0, 3, "x", "enabled", 1.5)


def file_states(seed: int, n: int):
    """Missing, empty, random bytes, non-objects and objects with every kind
    of `enabled`, seeded. Yields (label, bytes-or-None)."""
    rng = random.Random(seed)
    yield "missing", None
    yield "empty", b""
    yield "bom-true", '﻿{"enabled": true}'.encode("utf-8")
    for v in _ENABLED_VALUES:
        yield f"enabled={v!r}", json.dumps({"enabled": v}).encode()
    yield "no-key", b"{}"
    for v in _NON_OBJECTS:
        yield f"non-object={v!r}", json.dumps(v).encode()
    for i in range(n):
        k = rng.random()
        if k < 0.25:
            yield f"bytes#{i}", bytes(rng.randrange(256) for _ in range(rng.randrange(1, 24)))
        elif k < 0.45:
            yield f"nonobj#{i}", json.dumps(rng.choice(_NON_OBJECTS)).encode()
        else:
            obj = {}
            if rng.random() < 0.85:
                obj["enabled"] = rng.choice(_ENABLED_VALUES)
            for j in range(rng.randrange(0, 3)):
                obj[f"k{j}"] = rng.choice(["x", 1, None, True])
            yield f"obj#{i}", json.dumps(obj).encode()


def _read(reader, path, scope, scope_id):
    try:
        return reader(path, scope, scope_id), None
    except Exception as exc:                       # noqa: BLE001
        return None, f"{type(exc).__name__}: {exc}"


def compare_readers(seed: int, n_fuzz: int = N_FUZZ, plant=None) -> dict:
    """I1 and I3: HEAD's reader against the reader in the slot."""
    reader = READERS[plant]
    counts = {"states": 0, "stop_to_go": 0, "go_to_stop": 0,
              "raise_to_stop": 0, "unchanged": 0, "new_raises": 0,
              "bom_rearm_to_go": 0}
    examples = {"stop_to_go": [], "new_raises": []}
    with tempfile.TemporaryDirectory() as td:
        path = Path(td) / "kill_switch.json"
        for label, body in file_states(seed, n_fuzz):
            for scope, sid in SCOPES:
                if path.exists():
                    path.unlink()
                if body is not None:
                    path.write_bytes(body)
                old, _ = _read(head_reader, path, scope, sid)
                new, err = _read(reader, path, scope, sid)
                counts["states"] += 1
                if err is not None:
                    counts["new_raises"] += 1
                    if len(examples["new_raises"]) < 3:
                        examples["new_raises"].append(f"{scope} {label}: {err}")
                    continue
                o, n = halts(old), halts(new)
                if old is None and n:
                    counts["raise_to_stop"] += 1
                elif o and not n and _ruled_bom_rearm(body, scope, sid, td):
                    counts["bom_rearm_to_go"] += 1      # CL-267, addendum 724
                elif o and not n:
                    counts["stop_to_go"] += 1
                    if len(examples["stop_to_go"]) < 3:
                        examples["stop_to_go"].append(f"{scope} {label}")
                elif n and not o:
                    counts["go_to_stop"] += 1
                else:
                    counts["unchanged"] += 1
    counts["examples"] = examples
    return counts


def _ruled_bom_rearm(body, scope, sid, td) -> bool:
    """True only for a UTF-8 BOM in front of bytes HEAD's reader reads GO."""
    if body is None or not body.startswith(b"\xef\xbb\xbf"):
        return False
    stripped = Path(td) / "stripped.json"
    stripped.write_bytes(body[3:])
    try:
        old, _ = _read(head_reader, stripped, scope, sid)
    finally:
        stripped.unlink()
    return old is not None and not halts(old)


def ruled_map(plant=None) -> dict:
    """I2: the ruled and the self-resolved readings, row by row."""
    reader = READERS[plant]
    want = []
    for scope, sid in SCOPES:
        want.append((scope, "missing", None, scope != "GLOBAL"))
        want.append((scope, "enabled true", b'{"enabled": true}', True))
        want.append((scope, "enabled false", b'{"enabled": false}', False))
        want.append((scope, 'enabled "false"', b'{"enabled": "false"}', False))
        want.append((scope, "enabled 1", b'{"enabled": 1}', False))
        want.append((scope, "non-object []", b"[]", False))
    bad = []
    with tempfile.TemporaryDirectory() as td:
        path = Path(td) / "kill_switch.json"
        for scope, label, body, go in want:
            if path.exists():
                path.unlink()
            if body is not None:
                path.write_bytes(body)
            sid = dict(SCOPES)[scope]
            got, err = _read(reader, path, scope, sid)
            ok = err is None and (not halts(got)) == go
            if not ok:
                bad.append(f"{scope} {label}: want {'GO' if go else 'STOP'}, got "
                           f"{err or ('GO' if not halts(got) else 'STOP')}")
    return {"rows": len(want), "wrong": bad, "ok": not bad}


def drill_passes() -> dict:
    """I4: the REAL drill, shadow mode, on a scratch root."""
    import run_kill_drill as drill
    root = tempfile.mkdtemp(prefix="cl230-drill-")
    try:
        os.makedirs(os.path.join(root, "config"))
        shutil.copy(REPO / "config" / "system.yaml", os.path.join(root, "config", "system.yaml"))
        row = drill.run_drill(root, run_on="2026-10-14", live=False)
        return {"outcome": row["outcome"], "legs": row["legs"],
                "ok": row["outcome"] == "PASS"}
    finally:
        shutil.rmtree(root, ignore_errors=True)


def _after_fire_refusal(record) -> str:
    rows = [e for e in record.evaluations if e.tick > record.stressor_onset_tick]
    return str(rows[-1].refusal_reason) if rows else "NO_EVALUATION"


def memory_only_monitor() -> dict:
    """I5: F4-1 and the real drill against a memory-only monitor, under each
    reader. Every patch is undone in `finally`."""
    from adaptive_apex.runtime import kill_conditions
    from adaptive_apex.runtime import kill_switch as ks_mod
    from adaptive_apex.scenarios import apex_harness
    from adaptive_apex.scenarios.apex_harness import run_scenario

    out = {}
    real_write = kill_conditions.KillSwitchMonitor._write_disabled
    real_check = ks_mod.KillSwitch.check
    head = lambda self: head_reader(self.path, self.scope, self.scope_id)  # noqa: E731
    try:
        kill_conditions.KillSwitchMonitor._write_disabled = lambda self, c, f: None
        for name, check in (("head", head), ("built", real_check)):
            ks_mod.KillSwitch.check = check
            out[f"f4_1_passes_{name}"] = bool(run_scenario("F4-1").passed)
            rec = apex_harness._kill_condition_record("F4-1", "memory-only monitor")
            out[f"f4_1_refusal_{name}"] = _after_fire_refusal(rec)
            d = drill_passes()
            out[f"drill_{name}"] = {"outcome": d["outcome"], "legs": d["legs"]}
    finally:
        kill_conditions.KillSwitchMonitor._write_disabled = real_write
        ks_mod.KillSwitch.check = real_check
    out["f4_1_passes_healthy"] = bool(run_scenario("F4-1").passed)
    out["ok"] = (
        # ~~F4-1 is blind to the switch under BOTH readers: the refusal is
        # the live-disabled gate, never the switch — the pre-existing
        # defect.~~ Re-pointed 2026-10-14 by the CL-250 repair: F4-1 now
        # FAILS a memory-only monitor under both readers (an order follows
        # the fire) and passes the real one.
        out["f4_1_passes_head"] is False and out["f4_1_passes_built"] is False
        and out["f4_1_refusal_head"] == "None"
        and out["f4_1_refusal_built"] == "None"
        and out["f4_1_passes_healthy"] is True
        # The drill catches the memory-only monitor under both readers.
        and out["drill_head"]["outcome"] == "FAIL"
        and out["drill_built"]["outcome"] == "FAIL"
        and out["drill_head"]["legs"]["refuse"] is False
        and out["drill_built"]["legs"]["release_record"] is False)
    return out


def run(seeds, plant=None, n_fuzz: int = N_FUZZ) -> dict:
    res = {"plant": plant, "seeds": list(seeds), "n_fuzz": n_fuzz}
    cmp_ = {s: compare_readers(s, n_fuzz, plant) for s in seeds}
    res["I1"] = {"per_seed": cmp_, "ok": all(c["stop_to_go"] == 0 for c in cmp_.values())}
    res["I2"] = ruled_map(plant)
    res["I3"] = {"ok": all(c["new_raises"] == 0 for c in cmp_.values())}
    if plant is None:
        res["I4"] = drill_passes()
        res["I5"] = memory_only_monitor()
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
    keys = [k for k in ("I1", "I2", "I3", "I4", "I5") if k in res]
    green = all(res[k]["ok"] for k in keys)
    states = sum(c["states"] for c in res["I1"]["per_seed"].values())
    ran = ", ".join(f"{k} {'ok' if res[k]['ok'] else 'FAIL'}" for k in keys)
    print(json.dumps({k: res[k] for k in keys}, indent=1, default=str)[:6000])
    who = f"plant {plant}" if plant else "as built"
    print(f"VERDICT {'GREEN' if green else 'RED'} ({who}; {ran}; {states} file states "
          f"over {len(seeds)} seeds x {len(SCOPES)} scopes)")
    if args.record and plant is None:
        OUT.mkdir(parents=True, exist_ok=True)
        tag = "_".join(str(s) for s in seeds)
        with open(OUT / f"gate_seeds_{tag}.json", "x", encoding="utf-8") as fh:
            json.dump(res, fh, indent=1, default=str)
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())

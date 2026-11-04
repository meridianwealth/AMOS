r"""THE PLANTS for the alerts layer (CL-89 component 8) — seven planted faults the
layer must catch, each RED only when the layer behaves as specified, plus a
GREEN-world check. Runs against a planted estate in a scratch directory; never
touches the live data directory or Telegram.

    py -3.14 scripts/mc_alerts.py [--artifact artifacts/mc_alerts.json]

  storm      500 REDs on one defect -> exactly one message, the open row's count
  green      a GREEN estate -> zero messages, one digest
  mute       a muted P0 still sends; a muted P1 does not
  rate       50 sends in one cycle -> at least 49 s of pacing; a 429 is waited
             out by its own retry_after and never surfaces as success
  dead_pipe  every send refused -> failed rows, a RED receipt on the harness
             ledger after thirty minutes, the digest rows say failed
  leak       a body carrying the bot token -> refused before the adapter, the
             refusal row never quotes the value
  clock      the digest composed on day D from a report that ran on D-1 is
             dated D-1 (CL-72: the data's day, not the clock's)

Each plant prints RED (caught) or GREEN: FIX THE LAYER. The artifact records all
seven. The reading of RED here is the estate's planted-control convention: a
plant that is NOT caught reads GREEN and fails the gate.
DETERMINISM: no randomness; one planted estate per plant.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = str(Path(__file__).resolve().parents[1])
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from adaptive_apex.alerts import content, outbox as ob, queue, rules  # noqa: E402
import scripts.loop_alerts as la  # noqa: E402

DAY = "2026-10-03"
NOW = 1_791_040_000.0


def _w(root, rel, text):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        fh.write(text)


def _jsonl(rows):
    return "".join(json.dumps(r) + "\n" for r in rows)


def green_estate(root):
    _w(root, "data/kill_switch.json", json.dumps({"enabled": True}))
    _w(root, "data/live_state.json", json.dumps({"state": {"lifecycle": {"state": "FLAT"}, "orders": {}}}))
    _w(root, "data/health/work_orders.jsonl", _jsonl([{"order_id": "WO-2026-10-01-0001", "status": "CLOSED",
                                                       "money_path": True, "lenses": ["ALIVE"], "finding_ids": []}]))
    _w(root, "data/health/closure_chain.jsonl", "")
    _w(root, "data/tester/t2_status.json", json.dumps({"as_of": DAY, "status": {"S-1": {"state": "HOLDING_AT_T1"}}}))
    _w(root, "data/health/full_assurance_report.json", json.dumps({"run_on": "2026-10-02",
                                                                   "checker_words": {"ALIVE": "ok"}, "no_overall_number": True}))
    _w(root, "MILESTONE_LEDGER.md", "# l\n\n## Addendum 1 — x\n\nb\n\nRULINGS. none.\n\nFILES. none.\n")


class Sender:
    def __init__(self, fail=False, retry_after_once=None):
        self.sent = []; self.fail = fail; self.ra = retry_after_once; self.chat_id = "42"

    def send(self, text, *, silent=False, buttons=None):
        if self.ra is not None:
            ra, self.ra = self.ra, None
            return {"ok": False, "retry_after": ra, "error": "429"}
        if self.fail:
            return {"ok": False, "retry_after": None, "error": "pipe down"}
        self.sent.append({"text": text, "silent": silent})
        return {"ok": True, "message_id": len(self.sent), "retry_after": None}

    def updates(self, **kw):
        return {"ok": True, "result": []}

    def answer_callback(self, *a):
        return {"ok": True}


class Clock:
    slept = 0.0

    def sleep(self, s):
        self.slept += s


def _cand(tier, key):
    return rules.Candidate(tier, key, key, "T", ("l",), "planted", 50)


def run_cycle(root, sender, clock, *, now=NOW, hour=12, alive=None, secrets=()):
    return la.cycle(root, now=now, day=DAY, hour=hour, sender=sender, configured=True, sleep=clock.sleep,
                    secrets=list(secrets), poll=False, liveness=alive if alive is not None else {"tester": True})


def plant_storm(root):
    decs = queue.plan([_cand("P1", "F-same")] * 500, {}, now=NOW, hour=12, day=DAY, first_run=False)
    s = Sender(); c = Clock()
    queue.dispatch(decs, root=root, sender=s, render=lambda d: d.key, now=NOW, day=DAY, sleep=c.sleep)
    caught = len(s.sent) == 1 and sum(1 for r in ob.read(root) if r["kind"] == "sent") == 1
    return caught, f"500 candidates on one key -> {len(s.sent)} message(s)"


def plant_green(root):
    green_estate(root)
    s = Sender(); c = Clock()
    summ = run_cycle(root, s, c, hour=9)
    alerts = [m for m in s.sent if not m["silent"]]
    # 2 since F129 (R-F129-1): the digest and its activity section, both silent. No alert either way.
    caught = not alerts and summ["digest"] == "sent" and summ["activity"] == "sent" and len(s.sent) == 2
    return caught, f"GREEN estate -> {len(alerts)} alert(s), digest {summ['digest']}"


def plant_mute(root):
    for k, t in (("WO-1", "P1"), ("daemon:x", "P0")):
        ob.append(root, {"kind": "sent", "at": NOW - 90000, "day": DAY, "key": k, "tier": t})
        ob.append(root, {"kind": "mute", "at": NOW - 10, "day": DAY, "key": k, "tier": t,
                         "muted_until": queue.mute_until(NOW - 10, "7d")})
    st = ob.fold(ob.read(root))
    decs = {d.key: d.kind for d in queue.plan([_cand("P1", "WO-1"), _cand("P0", "daemon:x")], st,
                                                now=NOW, hour=12, day=DAY, first_run=False)}
    caught = decs["WO-1"] == "skip_muted" and decs["daemon:x"] in ("repeat", "escalate")
    return caught, f"P1 under mute -> {decs['WO-1']}; P0 under mute -> {decs['daemon:x']}"


def plant_rate(root):
    decs = queue.plan([_cand("P1", f"WO-{i}") for i in range(50)], {}, now=NOW, hour=12, day=DAY, first_run=False)
    s = Sender(retry_after_once=5.0); c = Clock()
    res = queue.dispatch(decs, root=root, sender=s, render=lambda d: d.key, now=NOW, day=DAY, sleep=c.sleep)
    caught = len(s.sent) == 50 and c.slept >= 49 + 5.0 and all(r["ok"] for r in res)
    return caught, f"50 sends -> slept {c.slept:.0f} s (>= 54 required), 429 retried once"


def plant_dead_pipe(root):
    green_estate(root)
    s = Sender(fail=True); c = Clock()
    run_cycle(root, s, c, now=NOW, hour=12, alive={"tester": False})
    run_cycle(root, s, c, now=NOW + 1900, hour=12, alive={"tester": False})
    rows = ob.read(root)
    led = os.path.join(root, "data", "health", "harness_ledger.jsonl")
    recs = [json.loads(l) for l in open(led, encoding="utf-8")] if os.path.exists(led) else []
    red = any(r.get("question_id") == "WATCH.alerts_pipe" and r.get("outcome") == "RED" for r in recs)
    failed = sum(1 for r in rows if r["kind"] == "failed")
    caught = red and failed >= 2 and any(r["kind"] == "pipe_red" for r in rows) and not s.sent
    return caught, f"{failed} failed rows, RED receipt {'filed' if red else 'MISSING'}, sent {len(s.sent)}"


def plant_leak(root):
    token = "999999:LEAKEDTOKENvalue"
    decs = queue.plan([_cand("P1", "WO-1")], {}, now=NOW, hour=12, day=DAY, first_run=False)
    s = Sender(); c = Clock()
    queue.dispatch(decs, root=root, sender=s, render=lambda d: f"token {token}", now=NOW, day=DAY, sleep=c.sleep,
                   content_check=lambda t: content.violations(t, [token]))
    rows = ob.read(root)
    caught = not s.sent and rows[-1]["kind"] == "failed" and token not in json.dumps(rows)
    return caught, f"sent {len(s.sent)}; refusal row {rows[-1]['kind']}; value quoted: {token in json.dumps(rows)}"


def plant_clock(root):
    green_estate(root)
    lines, data_day = rules.digest(root, day=DAY, daemon_alive={})
    text = content.render_digest(lines, data_day=data_day)
    caught = data_day == "2026-10-02" and "2026-10-02" in text.splitlines()[0] and DAY not in text.splitlines()[0]
    return caught, f"digest composed on {DAY} is dated {data_day}"


PLANTS = {"storm": plant_storm, "green": plant_green, "mute": plant_mute, "rate": plant_rate,
          "dead_pipe": plant_dead_pipe, "leak": plant_leak, "clock": plant_clock}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--artifact", default=None)
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    out = {}
    base = tempfile.mkdtemp(prefix="mc_alerts_")
    try:
        for name, fn in PLANTS.items():
            root = os.path.join(base, name); os.makedirs(root)
            caught, detail = fn(root)
            out[name] = {"result": "RED" if caught else "GREEN", "detail": detail}
            print(f"PLANT {name:10s} {detail} -> " + ("RED" if caught else "GREEN: FIX THE LAYER"))
    finally:
        shutil.rmtree(base, ignore_errors=True)
    all_red = all(v["result"] == "RED" for v in out.values())
    print("\nALL SEVEN RED" if all_red else "\nA PLANT WAS NOT CAUGHT")
    if a.artifact:
        Path(a.artifact).parent.mkdir(parents=True, exist_ok=True)
        Path(a.artifact).write_text(json.dumps({"day": DAY, "plants": out, "all_red": all_red}, indent=2, sort_keys=True),
                                    encoding="utf-8")
        print(f"artifact: {a.artifact}")
    return 0 if all_red else 1


if __name__ == "__main__":
    sys.exit(main())

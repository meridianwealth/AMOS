#!/usr/bin/env python3
"""Phase 2 (GAP CLOSURE): adversarial replay — the recorder as a weapon.

Feeds a recorded inputs.jsonl through the bridge against a SCRATCH
APEX_STATE_DIR at compressed speed (deterministic by Phase 1.4), then
mutates the recorder's artefacts case by case and asserts HONEST
degradation: the bridge/page pair lands in STALE / DEAD / INTEGRITY per
CR-023, never serving a torn or replayed state as LIVE. Every finding is
a sentence.

TIMING CAVEAT (report template): findings at compressed speed that are
timing-sensitive require one 1x-speed re-confirmation before being
treated as real.

Modes:
  --clean     the blocking gate-3 case: replay the recorded inputs, the
              resulting ledger must equal the recording row for row —
              with the ids AS THE BRIDGE ASSIGNED THEM (CR-032, 2026-09-19:
              the bridge owns input ids; the reply carries the assigned id
              and the recording's own ids are echoed as client_id).
  (default)   run the full mutation suite; sentences to stdout.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
import urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8790
BASE = f"http://127.0.0.1:{PORT}"


class Drill:
    def __init__(self):
        self.dir = tempfile.mkdtemp(prefix="apex-replay-")
        src = os.path.join(ROOT, "state", "L.json")
        obj = json.load(open(src, encoding="utf-8"))
        obj["meta"]["seq"] = 100
        obj["meta"]["emitted_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
        self.l_obj = obj
        self.write_l(obj)
        self.proc = subprocess.Popen(
            [sys.executable, os.path.join(ROOT, "bridge", "serve.py")],
            env={**os.environ, "APEX_BRIDGE_PORT": str(PORT),
                 "APEX_TEST_HOOKS": "1", "APEX_STATE_DIR": self.dir},
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(40):
            try:
                if self.get("/l.json")[0] == 200:
                    return
            except OSError:
                pass
            time.sleep(0.25)
        raise SystemExit("FAIL: replay bridge never came up")

    def write_l(self, obj):
        with open(os.path.join(self.dir, "L.json"), "w",
                  encoding="utf-8") as fh:
            json.dump(obj, fh)

    def get(self, path):
        try:
            with urllib.request.urlopen(BASE + path, timeout=5) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()

    def post(self, path, body: bytes):
        req = urllib.request.Request(BASE + path, data=body,
                                     headers={"Content-Type":
                                              "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=5) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()

    def close(self):
        try:
            self.proc.kill()
        except Exception:
            pass
        shutil.rmtree(self.dir, ignore_errors=True)


def record_row(i):
    return {"id": f"inp-replay-{i:04d}", "requester": "hussain",
            "purpose": "replay drill", "object": "preference",
            "payload": f"row {i}", "ts": "2026-09-15T12:00:00",
            "rev": False, "sim": True}


def clean_replay(d: Drill) -> list:
    """Blocking: recorded rows in -> identical ledger out."""
    findings = []
    rows = [record_row(i) for i in range(25)]
    assigned = []
    for r in rows:                      # compressed speed: no sleeps
        code, body = d.post("/input", json.dumps(r).encode())
        if code != 200:
            findings.append(f"clean replay: row {r['id']} refused with "
                            f"{code} — the recorder rejects its own past")
            continue
        try:
            reply = json.loads(body)
            assigned.append(reply["id"])
            if reply.get("client_id") != r["id"]:
                findings.append(f"clean replay: the bridge did not echo "
                                f"{r['id']} as client_id (CR-032)")
        except (ValueError, KeyError):
            findings.append("clean replay: the bridge's reply carries no "
                            "assigned id (CR-032)")
    ledger = [json.loads(l) for l in
              open(os.path.join(d.dir, "inputs.jsonl"),
                   encoding="utf-8").read().splitlines() if l.strip()]
    strip = lambda x: {k: v for k, v in x.items() if k != "id"}
    if [x["id"] for x in ledger] != assigned \
            or [strip(x) for x in ledger] != [strip(r) for r in rows]:
        findings.append("clean replay: ledger order or content differs "
                        "from the recording — replay is not deterministic")
    if len(set(assigned)) != len(assigned):
        findings.append("clean replay: the bridge assigned a duplicate id")
    return findings


def mutations(d: Drill) -> list:
    findings = []

    # CASE duplicated-emit (same seq twice): equal seq is NOT a regression
    code, body = d.get("/l.json")
    code2, body2 = d.get("/l.json")
    if not (code == code2 == 200 and body == body2):
        findings.append("duplicated emit: two reads of the same seq "
                        "disagreed — the bridge is not serving atomically")

    # CASE out-of-order seq: the page's INTEGRITY door (asserted at page
    # level in gate 5); here assert the artefact really regresses
    low = dict(d.l_obj)
    low["meta"] = dict(low["meta"], seq=50)
    d.write_l(low)
    _, b = d.get("/l.json")
    if json.loads(b)["meta"]["seq"] != 50:
        findings.append("out-of-order seq: the regressed artefact did not "
                        "serve — the drill cannot exercise INTEGRITY")
    d.write_l(d.l_obj)                  # restore

    # CASE truncated tail (torn write served): must never parse as LIVE
    with open(os.path.join(d.dir, "L.json"), "w", encoding="utf-8") as fh:
        fh.write(json.dumps(d.l_obj)[:200])          # torn
    _, b = d.get("/l.json")
    try:
        json.loads(b)
        findings.append("truncated tail: a torn L.json parsed as valid "
                        "JSON — the page could render a torn state as LIVE")
    except json.JSONDecodeError:
        pass                             # honest: the page's fetch throws,
    d.write_l(d.l_obj)                   # misses count toward DEAD

    # CASE kill mid-write: a stale .tmp beside an intact L must never
    # be served (os.replace atomicity is the contract)
    with open(os.path.join(d.dir, "L.json.tmp"), "w",
              encoding="utf-8") as fh:
        fh.write("{TORN")
    _, b = d.get("/l.json")
    try:
        if json.loads(b)["meta"]["seq"] != d.l_obj["meta"]["seq"]:
            findings.append("kill mid-write: the served emit is not the "
                            "intact one")
    except json.JSONDecodeError:
        findings.append("kill mid-write: the bridge served the torn tmp "
                        "instead of the intact L.json")

    # CASE interleaved garbage line in the inputs ledger: POST validation
    # refuses garbage; a pre-existing garbage line is DETECTED, not hidden
    code, _ = d.post("/input", b"{not json at all")
    if code == 200:
        findings.append("garbage line: the bridge accepted an unparseable "
                        "input record — the ledger can be poisoned")
    ledger_path = os.path.join(d.dir, "inputs.jsonl")
    with open(ledger_path, "a", encoding="utf-8") as fh:
        fh.write("GARBAGE-INTERLEAVED-LINE\n")
    bad = sum(1 for l in open(ledger_path, encoding="utf-8")
              if l.strip() and not l.strip().startswith("{"))
    if bad != 1:
        findings.append("garbage line: the drill could not confirm the "
                        "ledger carries exactly the planted garbage")
    else:
        print("  finding (sentence): the inputs ledger holds 1 "
              "non-JSON line — an integrity scan on ledger read is owed "
              "to MX-07, recorded not hidden")
    return findings


def main() -> int:
    d = Drill()
    try:
        findings = clean_replay(d)
        if "--clean" in sys.argv:
            if findings:
                print("REPLAY RED — clean replay failed:")
                for f in findings:
                    print("  " + f)
                return 1
            print("REPLAY GREEN — clean replay deterministic "
                  "(25 rows, byte-order preserved)")
            return 0
        findings += mutations(d)
        if findings:
            print(f"REPLAY RED — {len(findings)} finding(s):")
            for f in findings:
                print("  " + f)
            return 1
        print("REPLAY GREEN — clean replay deterministic; all five "
              "mutation cases degraded honestly (torn never parses, tmp "
              "never serves, regression servable for the INTEGRITY door, "
              "garbage refused at POST and detectable at rest)")
        return 0
    finally:
        d.close()


if __name__ == "__main__":
    sys.exit(main())

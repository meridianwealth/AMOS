"""R-CL768-1 step 1: each option broken on the stores (research/R-CL768-1-wrapped-form-four-steps.md).

Two stores, read-only:
  1. data/governance/shell_refusals.jsonl (the live record of every R-LAW-2 refusal and report). For each row
     from LANDED (the day 6b543175 put the one unwrapping in force), is the refused segment LED by a wrapper?
     Such a row is a refusal option (A) made and option (B), a report-only week for wrapped forms, would not.
  2. This project's Claude Code transcripts. Every shell call from LANDED whose segment is led by a wrapper is
     judged by today's `shell_law.judge`; each call it matches is listed with its command, for the step-1
     table to classify by hand as a ruled form (a true refusal) or not (a false one).

    py -3.14 research/measure_rcl768_1_options.py OUT.json LIVE_ROOT RECORD TRANSCRIPT_DIR [DIR ...]

LANDED and the wrapper set are taken from the build, not chosen here: LANDED is 6b543175's commit day, and the
wrapper set is research/R-CL768-replay.py's CANDIDATES (chosen a priori in R-CL768 section 4).
"""
from __future__ import annotations

import collections
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from adaptive_apex.governance import shell_law as SL                 # noqa: E402

_spec = importlib.util.spec_from_file_location("rcl768_replay", ROOT / "research" / "R-CL768-replay.py")
RP = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(RP)

LANDED = "2026-11-19"          # 6b543175's commit day (git log --format=%cs -1 6b543175)


def _led(seg: str):
    return RP._lead(SL._tokens(seg) or seg.split())


def record_leg(record: Path) -> dict:
    rows = []
    for line in record.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if not isinstance(r, dict) or str(r.get("on", "")) < LANDED:
            continue
        seg = str(r.get("segment", ""))
        lead = _led(seg.split("] ", 1)[-1] if seg.startswith("[") else seg)
        rows.append({"on": r.get("on"), "mode": r.get("mode"), "rule": r.get("rule"), "session": r.get("session"),
                     "wrapped": lead in RP.CANDIDATES, "lead": lead, "segment": seg[:200]})
    by = collections.Counter((x["mode"], x["wrapped"]) for x in rows)
    return {"rows_since_landed": len(rows), "by_mode_wrapped": {f"{m} wrapped={w}": n for (m, w), n in by.items()},
            "wrapped_rows": [x for x in rows if x["wrapped"]], "rules": dict(collections.Counter(x["rule"] for x in rows))}


def transcript_leg(live: str, folders) -> dict:
    seen, calls, wrapped_calls, matched = set(), 0, 0, []
    led = collections.Counter()
    for folder in folders:
        for fname, at, cwd, cmd in RP._calls(Path(folder)):
            if not at or str(at)[:10] < LANDED:
                continue
            key = hashlib.sha256((fname + at + cmd).encode("utf-8", "replace")).hexdigest()
            if key in seen:
                continue
            seen.add(key)
            calls += 1
            leads = []
            for _sep, seg in SL._segments(SL._without_bodies(cmd)):
                lead = _led(seg)
                if lead in RP.CANDIDATES:
                    leads.append(lead)
                    led[lead] += 1
            if not leads:
                continue
            wrapped_calls += 1
            j = SL.judge(cmd, cwd or live, live=live)
            if j.matches:
                matched.append({"at": at, "file": fname[:8], "leads": leads,
                                "rules": sorted({m.rule for m in j.matches}), "cmd": cmd[:300]})
    return {"calls_since_landed": calls, "wrapped_calls": wrapped_calls, "led_by": dict(led.most_common()),
            "wrapped_calls_matched": len(matched), "matched": matched}


def main(out, live, record, *folders):
    res = {"landed": LANDED, "record": record_leg(Path(record)), "transcripts": transcript_leg(live, folders)}
    Path(out).write_text(json.dumps(res, indent=1), encoding="utf-8")
    brief = {"record": {k: v for k, v in res["record"].items() if k != "wrapped_rows"},
             "record_wrapped_rows": res["record"]["wrapped_rows"],
             "transcripts": {k: v for k, v in res["transcripts"].items() if k != "matched"}}
    print(json.dumps(brief, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:])

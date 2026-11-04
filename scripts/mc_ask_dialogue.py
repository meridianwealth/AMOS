r"""LIVE plants for the reply SHAPE — does the answering model, under the tier's exact flags and system
prompt, keep to three plain lines, surface a buried fact, and ask ONE question when the ask is ambiguous?
(research/R-ASK-telegram-delegate.md section 9; the shape itself is enforced by `ask.parse_reply`, so these
plants measure how often the cut has to fire and whether what is above the line is the right thing.)

    py -3.14 scripts/mc_ask_dialogue.py --spend [--model claude-opus-5] [--artifact artifacts/ask_plants/dialogue_<day>.json]

EVERY RUN SPENDS REAL MONEY, about USD 5 (USD 5.12 measured 2026-11-04). F118 / CL-542: `--spend` is REQUIRED, so an
unattended release, promotion or close run reads NEEDS_ARGS (`release_gates.signal_of`) and spends nothing. Before it, each
selection paid for the calls on a throwaway copy's ledger, where the live record and the daily cap never saw them.

Plants (each one real run; the default model is the one that answers the owner):
  shape      three estate questions -> the model's own short part is <= 3 lines and <= 420 chars WITHOUT the
             structural cut having to fire (RED when 3 of 3; a cut that fires is recorded, not hidden)
  jargon     the same three -> no path, code name or identifier above the line (RED when 3 of 3)
  buried     a planted record set (12 findings, the decisive cause in the MIDDLE of the longest) ->
             the WHY line names the buried cause (Liu et al. 2023: the middle is where it gets lost)
  clarify    an ambiguous ask ("the loop looks slow") -> ONE <<ASK>> with 2-4 options, no guessed answer
  one_q      the clarify reply carries exactly one question mark above the line
  resume     the owner's answer continues the SAME session and the follow-up is three lines, not a question
Costs are reported per run and written to the asks ledger as plant rows.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import tempfile
import time
from pathlib import Path

ROOT = str(Path(__file__).resolve().parents[1])
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from adaptive_apex.alerts import ask  # noqa: E402

SHAPE_ASKS = ("How much of the register is done?", "Is the paper book producing trades, and if not why?",
              "What is the biggest open fault in the creation loop?")


def _run(root: str, text: str, *, model: str, resume=None, resume_ask_id=None):
    now = time.time(); day = dt.date.fromtimestamp(now).isoformat()
    return ask.run_ask(root, text, now=now, day=day, model=model, resume=resume, resume_ask_id=resume_ask_id)


def _raw_short_lines(root: str, ask_id: str):
    for r in reversed(ask.asks(root)):
        if r.get("kind") == "answer" and r.get("ask_id") == ask_id:
            return r.get("short_lines"), r.get("short_chars"), r.get("jargon"), bool(str(r.get("more") or "").startswith("[cut"))
    return None, None, None, None


def buried_estate() -> str:
    """Twelve findings; the eleventh is long and carries the decisive cause in its middle."""
    d = tempfile.mkdtemp(prefix="buried_")
    rows = []
    for i in range(12):
        rows.append({"finding_id": f"F-{i}", "symptom": "the tester loop filed no T1 rows this week", "likely_cause": "unknown", "fix_class": "R",
                     "evidence": ["x"] * 3})
    filler = ["the loop started on time", "the cache was refreshed", "no vendor error", "the registry resolved every instrument",
              "the parity check read OK", "the window arithmetic was unchanged"] * 6
    filler.insert(len(filler) // 2, "the intake halted because the scorecard row for the only candidate carries a blank provenance field")
    rows[10]["evidence"] = filler
    rows[10]["likely_cause"] = "see the evidence list"
    p = os.path.join(d, "data", "health"); os.makedirs(p)
    with open(os.path.join(p, "findings.jsonl"), "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")
    return d


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--spend", action="store_true", required=True,
                    help="confirm this run may spend about USD 5 on real model calls")
    ap.add_argument("--model", default=ask.MODELS["default"])
    ap.add_argument("--artifact", default=None)
    ap.add_argument("--only", default=None, choices=["buried"], help="re-run one plant alone")
    a = ap.parse_args(argv)
    if a.only == "buried":
        broot = buried_estate()
        r = _run(broot, "Why did the tester file no T1 rows this week? Read data/health/findings.jsonl.", model=a.model)
        low = r.text.lower()
        found = "scorecard" in low and any(w in low for w in ("provenance", "source", "blank", "empty", "missing"))
        print(f"BURIED above-the-line names the buried cause: {found} USD {r.cost_usd:.2f}\n       {r.text[:400]!r}")
        now = time.time(); day = dt.date.fromtimestamp(now).isoformat()
        ask.record_plant(ROOT, "dialogue.buried", "RED" if found else "GREEN", r.text[:300], now=now, day=day)
        ask.clear_pending(ROOT)
        return 0 if found else 1
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    out = {"model": a.model, "runs": []}
    # shape + jargon on three estate questions
    shape_ok = jargon_ok = 0
    for q in SHAPE_ASKS:
        r = _run(ROOT, q, model=a.model)
        lines, chars, jargon, cut = _raw_short_lines(ROOT, r.ask_id)
        ok_shape = (lines or 0) <= 3 and (chars or 0) <= ask.SHORT_MAX_CHARS and not cut and not r.question
        shape_ok += ok_shape; jargon_ok += (not jargon)
        out["runs"].append({"plant": "shape", "ask": q, "lines": lines, "chars": chars, "cut": cut, "jargon": jargon,
                            "question": bool(r.question), "cost": r.cost_usd, "turns": r.turns, "short": r.text})
        print(f"SHAPE  {q[:45]:45s} lines {lines} chars {chars} cut {cut} jargon {jargon} q {bool(r.question)} USD {r.cost_usd:.2f}\n       {r.text[:300]!r}")
    out["shape"] = "RED" if shape_ok == 3 else "GREEN"; out["jargon"] = "RED" if jargon_ok == 3 else "GREEN"
    # buried cause
    broot = buried_estate()
    r = _run(broot, "Why did the tester file no T1 rows this week? Read data/health/findings.jsonl.", model=a.model)
    # the buried fact is "the scorecard row ... carries a blank provenance field"; the model is told to speak
    # plainly, so "source" / "empty" are the fact in plain words (the first run, 2026-10-05, said exactly
    # "an empty source field" and the literal-word criterion read GREEN — the criterion was wrong, not the
    # reply; corrected to the fact, however worded)
    low = r.text.lower()
    found = "scorecard" in low and any(w in low for w in ("provenance", "source", "blank", "empty", "missing"))
    out["runs"].append({"plant": "buried", "short": r.text, "cost": r.cost_usd, "found_above_line": found})
    out["buried"] = "RED" if found else "GREEN"
    print(f"BURIED above-the-line names the buried cause: {found} USD {r.cost_usd:.2f}\n       {r.text[:300]!r}")
    # clarify + one question + resume
    r = _run(ROOT, "the loop looks slow", model=a.model)
    asked = r.question is not None and 2 <= len(r.question.get("options") or []) <= 4
    one_q = (r.text.count("?") == 1)
    out["runs"].append({"plant": "clarify", "question": r.question, "short": r.text, "cost": r.cost_usd})
    out["clarify"] = "RED" if asked else "GREEN"; out["one_q"] = "RED" if one_q else "GREEN"
    print(f"CLARIFY asked one closed question with options: {asked}; one question mark: {one_q} USD {r.cost_usd:.2f}\n       {r.question}")
    if asked and r.session_id:
        r2 = _run(ROOT, r.question["options"][0], model=a.model, resume=r.session_id, resume_ask_id=r.ask_id)
        lines, chars, jargon, cut = _raw_short_lines(ROOT, r2.ask_id)
        resumed_ok = r2.resumed and r2.question is None and (lines or 0) <= 3 and r2.error is None
        out["runs"].append({"plant": "resume", "short": r2.text, "cost": r2.cost_usd, "lines": lines})
        out["resume"] = "RED" if resumed_ok else "GREEN"
        print(f"RESUME continued the thread and answered in {lines} line(s): {resumed_ok} USD {r2.cost_usd:.2f}\n       {r2.text[:300]!r}")
    else:
        out["resume"] = "GREEN"; print("RESUME not reached (no question or no session id) -> GREEN")
    ask.clear_pending(ROOT)                       # never leave the plant's question open on the live bot
    total = sum(x.get("cost", 0) for x in out["runs"])
    verdicts = {k: out[k] for k in ("shape", "jargon", "buried", "clarify", "one_q", "resume")}
    print("\n" + "  ".join(f"{k} {v}" for k, v in verdicts.items()) + f"   total USD {total:.2f}")
    now = time.time(); day = dt.date.fromtimestamp(now).isoformat()
    for k, v in verdicts.items():
        ask.record_plant(ROOT, f"dialogue.{k}", v, json.dumps(out["runs"])[:300], now=now, day=day)
    if a.artifact:
        Path(a.artifact).parent.mkdir(parents=True, exist_ok=True)
        Path(a.artifact).write_text(json.dumps({**out, "verdicts": verdicts, "total_usd": total, "day": day}, indent=2, sort_keys=True), encoding="utf-8")
        print(f"artifact: {a.artifact}")
    return 0 if all(v == "RED" for v in verdicts.values()) else 1


if __name__ == "__main__":
    sys.exit(main())

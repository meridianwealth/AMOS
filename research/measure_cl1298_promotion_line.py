r"""CL-1298 step 1 measurement (F119, session A14, 2026-12-10): the shadow-exit line
"HC.release.promotion since 2026-10-30", each option broken on the live stores.

    py -3.14 research/measure_cl1298_promotion_line.py <live root> [--out PATH]

READ-ONLY on the live root. It reads `data/health/harness_ledger.jsonl`,
`data/governance/promotion_acts.jsonl`, `data/governance/release_acts.jsonl` and
`data/health/shadow_exit_answers.jsonl`, and writes nothing there. Its one output is
the JSON record named by --out (default: print). It reads no clock: the reading day is
the newest receipt's run day.

What it measures, M1-M7, is the note's step 1 (research/R-CL1298-promotion-shadow-line.md).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

Q = "HC.release.promotion"
_WOULD = re.compile(r"^SHADOW\b.{0,80}?it would read (AMBER|RED)\b(?:: (\d+) finding)?", re.S)


def _jsonl(p: Path):
    if not p.exists():
        return []
    out = []
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def measure(live: Path) -> dict:
    from adaptive_apex.health import shadow_exit as SX
    from adaptive_apex.health import detector_changes as DC
    from adaptive_apex.health import freeze_board as FB
    from adaptive_apex.health import receipt_findings as RF
    from adaptive_apex.health.ledger import CheckReceipt

    rows = SX.read_rows(str(live), [Q])
    rows = [r for r in rows if r.get("question_id") == Q]
    acts = _jsonl(live / "data" / "governance" / "promotion_acts.jsonl")
    rel = _jsonl(live / "data" / "governance" / "release_acts.jsonl")
    answers = SX.read_answers(str(live))
    today = max(str(r["run_on"])[:10] for r in rows)

    # M1: each night's would-word against the promotion chain's newest attempt before that night
    def act_day(a):
        return str(a.get("t") or a.get("at") or "")[:10]
    nights, agree, disagree = [], 0, []
    for r in sorted(rows, key=lambda r: r["run_on"]):
        day = str(r["run_on"])[:10]
        m = _WOULD.match(str(r.get("detail") or ""))
        word = m.group(1) if m else None
        nfind = int(m.group(2)) if m and m.group(2) else None
        prior = [a for a in acts if act_day(a) and act_day(a) <= day]
        newest = prior[-1].get("kind") if prior else None
        fails = word == "RED" and newest in ("promotion_fail", "promotion_lost")
        quiet = word is None and newest is None
        if fails or quiet:
            agree += 1
        else:
            disagree.append({"day": day, "would": word, "newest_act": newest})
        nights.append({"day": day, "outcome": r.get("outcome"), "would": word, "findings": nfind,
                       "newest_act_before": newest})
    kinds = {}
    for a in acts:
        kinds[a.get("kind")] = kinds.get(a.get("kind"), 0) + 1

    # M2: adopted releases and whether each was built unpromoted
    adopts = [{"t": str(a.get("t") or a.get("at") or "")[:19], "act": a.get("act") or a.get("kind"),
               "release": a.get("release") or a.get("name"),
               "unpromoted": bool(a.get("unpromoted")) or "unpromot" in json.dumps(a).lower(),
               "interim": "interim" in json.dumps(a).lower()} for a in rel]

    # M3: the alarm cost if adopted: every would-RED night re-graded RED -> distinct work-order ids
    ids = set()
    for r in rows:
        if _WOULD.match(str(r.get("detail") or "")):
            rec = CheckReceipt(run_on=str(r["run_on"])[:10], checker=r.get("checker") or "CORRECT",
                               component_no=r.get("component_no") or 50,
                               component_label=r.get("component_label") or "Harness itself",
                               question_id=Q, outcome="RED", detail=str(r.get("detail")),
                               finding_id=None, seed=r.get("seed"), inputs_note=r.get("inputs_note") or "")
            ids.add(RF.finding_id_for(rec))

    # M4: what an adopted RED would freeze (the harness component's loop)
    comp = rows[-1].get("component_no") or 50
    freeze_scope = FB.loop_of(comp)

    # M5: any OTHER question on the newest night already raising the promotion line, not in shadow
    hl = live / "data" / "health" / "harness_ledger.jsonl"
    dup = []
    with open(hl, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if today not in line or "promot" not in line.lower():
                continue
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if str(r.get("run_on"))[:10] != today or r.get("question_id") == Q:
                continue
            if r.get("outcome") in ("RED", "AMBER") and re.search(r"promotion|live-ready", str(r.get("detail"))):
                dup.append({"question": r.get("question_id"), "outcome": r.get("outcome"),
                            "detail": str(r.get("detail"))[:160]})

    # M6: the exit, as it stands, and as each answer would leave it (a planted answer, never written)
    reg = SX.REGISTERED_ON[Q]
    st = SX.state(rows, answers, today, {Q: reg})[Q]
    key = st.open[0][0] if st.open else None
    reg_change = next(c for c in DC.CHANGES if Q in c.questions)
    as_is = DC.gate(DC.by_exit(reg_change, SX.caught_by_question(answers)), DC.load_history(str(ROOT)))
    planted = {"question": Q, "key": key, "answer": "caught", "by": "PLANTED", "on": today,
               "raised_on": st.open[0][1] if st.open else None, "why": "measurement plant, never written"}
    if_caught = DC.gate(DC.by_exit(reg_change, SX.caught_by_question(answers + [planted])),
                        DC.load_history(str(ROOT)))
    false_row = dict(planted, answer="false")
    if_false = DC.gate(DC.by_exit(reg_change, SX.caught_by_question(answers + [false_row])),
                       DC.load_history(str(ROOT)))

    # M7: was the episode unseen? the registration day against the first attempt and first would-alarm
    first_attempt = act_day(acts[0]) if acts else None
    first_would = next((n["day"] for n in nights if n["would"]), None)

    # M8: who would READ an adopted RED. (a) the work-order inlet's rule on this receipt; (b) the authority
    # gate's skip; (c) the freeze board's scope; (d) adopted CAPABILITY-checker HC families reading RED or
    # AMBER on the reading day and whether any filed a finding or work order; (e) RED question ids a day
    # (the L-emitter's status word reads 'attention' on any RED)
    from adaptive_apex.health.order_freshness import mechanical_receipt_keeps
    probe = CheckReceipt(run_on=today, checker="CAPABILITY", component_no=comp, component_label="Harness itself",
                         question_id=Q, outcome="RED", seed=None, inputs_note="measurement probe", detail="probe")
    fams, reds = {}, {}
    with open(hl, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            day = str(r.get("run_on"))[:10]
            if day >= "2026-11-26" and r.get("outcome") == "RED":
                reds.setdefault(day, set()).add(r.get("question_id"))
            qid = str(r.get("question_id") or "")
            if day == today and r.get("checker") == "CAPABILITY" and qid.startswith("HC."):
                fam = ".".join(qid.split(".")[:3])
                shadow = str(r.get("detail") or "").startswith("SHADOW")
                f = fams.setdefault(fam, {"adopted_bad": False, "finding_ids": set()})
                if not shadow and r.get("outcome") in ("RED", "AMBER"):
                    f["adopted_bad"] = True
                if r.get("finding_id"):
                    f["finding_ids"].add(r["finding_id"])
    filed = (live / "data" / "health" / "findings.jsonl").read_text(encoding="utf-8", errors="replace")
    orders = (live / "data" / "health" / "work_orders.jsonl").read_text(encoding="utf-8", errors="replace")
    adopted_bad = {k: {"finding_ids": sorted(v["finding_ids"]),
                       "in_findings": k in filed, "in_work_orders": k in orders}
                   for k, v in fams.items() if v["adopted_bad"]}

    return {
        "reading_day": today, "receipts": len(rows), "answers_store_rows": len(answers),
        "M1": {"nights": nights, "agree": agree, "disagree": disagree, "promotion_kinds": kinds,
               "attempts": len(acts)},
        "M2": {"release_acts": adopts},
        "M3": {"work_order_ids_if_adopted": sorted(ids)},
        "M4": {"component": comp, "freeze_scope": freeze_scope},
        "M5": {"other_questions_raising_it_tonight": dup},
        "M6": {"raised_key": key, "raised_on": st.open[0][1] if st.open else None, "false_so_far": st.false,
               "adopted_as_is": as_is.adopted, "adopted_if_caught": if_caught.adopted,
               "adopted_if_false": if_false.adopted,
               "failing_checks_as_is": [str(x) for x in as_is.failed_checks]},
        "M7": {"registered_on": reg, "first_attempt": first_attempt, "first_would_alarm": first_would},
        "M8": {"inlet_keeps_an_adopted_red": mechanical_receipt_keeps(probe),
               "authority_gate_reads_capability": False,  # authority_gate.py: `if r.checker == "CAPABILITY" ... continue`
               "freeze_scope_of_component": FB.SCOPE_OF_LOOP.get(FB.loop_of(comp) or ""),
               "hc_capability_families_today": len(fams),
               "adopted_capability_families_reading_bad_today": adopted_bad,
               "red_question_ids_per_day": {d: len(v) for d, v in sorted(reds.items())}},
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("live")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    rec = measure(Path(a.live))
    text = json.dumps(rec, indent=1, sort_keys=True, default=str)
    if a.out:
        from adaptive_apex.governance import gate_report
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        print(gate_report.write_record(text + "\n", a.out))
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

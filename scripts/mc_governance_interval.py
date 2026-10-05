"""Monte Carlo gate for I52 HC-GOV-INTERVAL (research/R-I52-governance-interval.md).

Generates closure build orders and ledgers as TEXT, with a known truth per
provisional (waiting or settled), and runs the REAL reader
(`adaptive_apex/health/governance_interval.py`) over them beside two
alternatives:

  RULE      this build: a past-tense confirm settles only the id it GOVERNS
            (the nearest reference within 80 chars), in a sentence with no
            waiting word; RULINGS paragraphs read whole
  SENTENCE  the first form, refuted on the live ledger: any confirm word
            (noun included) anywhere in a sentence naming the id
  SITTING   the owner's queue as it stands: a provisional reaches it only from
            a ledger RULINGS line that says "raised"; the build order unread

Measured per reader: HIDDEN (truly waiting, read settled — the dangerous
direction), FALSE WAITING (settled, read waiting) and, for SITTING, the share
of waiting provisionals it carries at all.

**The honest limit:** the text forms are generated from the forms seen on the
live ledger (the waiting noun at R-18, "proposed for confirm" at R-24, the
incidental mention at 561, the wrapped paragraph at 506), so this leg cannot
find a form nobody has seen. The live replay is the independent leg.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.health import governance_interval as G  # noqa: E402

#: R-24 (addendum 549)
R24 = {
    "red": ["--plant-no-waiting-nouns: with no waiting-noun or incidental-mention forms SENTENCE hides as little as RULE -> RED (plant seen)",
            "--plant-all-raised: when every provisional line says 'raised' and the build order is empty the SITTING carries what RULE lists -> RED (plant seen)"],
    "green": ["the unplanted run: hidden, false-waiting and sitting coverage per reader; exit 0"],
    "same_path": "the same generated records under each reader",
    "seeds": {"fixed": [20261005], "fresh": "--seed <run day> on demand"},
}

OUT = os.path.join("artifacts", "mc_governance_interval.json")
#: a priori shares, shaped on the live record (25 provisionals, 1 confirmed form
#: per few, 2 waiting-noun traps in ~90 addenda)
P_CONFIRMED = 0.35
P_WAITNOUN = 0.4
P_INCIDENTAL = 0.3
P_LEDGER_MADE = 0.25


def world(rng, n, *, waiting_nouns=True, all_raised=False):
    truth = {}
    bo_rows, ledger = [], []
    addn = 600
    for k in range(1, n + 1):
        rid = f"R-{k}"
        if all_raised or rng.random() < P_LEDGER_MADE:
            addn += 1
            pid = f"ADD-{addn}"
            raised = "raised and " if (all_raised or rng.random() < 0.3) else ""
            body = f"RULINGS: one {raised}self-ruled — the bound for item {k}."
            # addendum 506's form. The first form of the all-raised plant MISSED
            # (the sitting carried 0.71, not ~1) because of THIS line: "none
            # raised. Self-ruled ..." fails the sitting's "starts with none"
            # filter — its second blind spot, beside the unread build order.
            # The plant therefore removes it too.
            if not all_raised and rng.random() < 0.3:
                body =f"RULINGS: none raised. Self-ruled under the delegation, standing\nuntil confirm — the bound for item {k}."
            ledger.append((addn, body))
        else:
            pid = rid
            bo_rows.append(f"| {rid} | decision {k} | resolution | basis |")
        truth[pid] = "waiting"
        ref = f"addendum {addn}" if pid.startswith("ADD") else rid
        if rng.random() < P_CONFIRMED:
            truth[pid] = "settled"
            addn += 1
            ledger.append((addn, f"Dated note: {ref} confirmed by Hussain in session. RULINGS: none."))
        else:
            if waiting_nouns and rng.random() < P_WAITNOUN:
                addn += 1
                form = rng.choice([f"standing until his confirm — **{ref}: the rule**",
                                   f"the formulation proposed for confirm under {ref}"])
                ledger.append((addn, f"Note. {form}. RULINGS: none."))
            if waiting_nouns and rng.random() < P_INCIDENTAL:
                addn += 1
                ledger.append((addn, f"RULING R-{900 + k} RESOLVED (Hussain, 2026-10-04): steps under {ref}. RULINGS: none."))
    bo = "**Opened 2026-10-02.**\n\n## 6. Rulings\n\n| # | D | R | B |\n|---|---|---|---|\n" + "\n".join(bo_rows) + "\n"
    led = "".join(f"## Addendum {a} — head (2026-10-03)\n\n{b}\n\n" for a, b in sorted(ledger))
    return bo, led, truth


def sentence_rule(ledger_text, pid):
    """The first form: any confirm word, noun included, in a sentence naming it."""
    if pid.startswith("ADD"):
        n = pid.split("-")[1]
        hit = lambda s: re.search(rf"\baddendum {n}\b", s, re.I)
    else:
        hit = lambda s: pid in G._ids_in(s)
    for s in re.split(r"(?<=[.;])\s+|\n", ledger_text):
        if hit(s) and re.search(r"\b(confirm\w*|ratif\w+|RESOLVED)\b", s, re.I) \
                and not re.search(r"\b(await\w*|pending|still)\b", s, re.I):
            return True
    return False


def sitting_carries(ledger_text, pid):
    if not pid.startswith("ADD"):
        return False
    n = int(pid.split("-")[1])
    body = dict(G._addenda(ledger_text)).get(n, "")
    m = re.search(r"^RULINGS[.:]\s*(.*)$", body, re.M)
    return bool(m and re.search(r"\braised\b", m.group(1), re.I)
                and not re.match(r"\s*\W*(none|no ruling|nothing)\b", m.group(1), re.I))


def run(seed, worlds, n, **kw):
    rng = random.Random(seed)
    agg = {"RULE": [0, 0, 0, 0], "SENTENCE": [0, 0, 0, 0]}   # hidden, waiting, false_waiting, settled
    carried = waiting_total = 0
    for _ in range(worlds):
        bo, led, truth = world(rng, n, **kw)
        a = G.assess("2026-10-05", build_order_text=bo, ledger_text=led, queue_items=[], tickets=[])
        listed = {r["id"] for r in a["waiting"]}
        for pid, t in truth.items():
            rule_settled = pid not in listed
            sent_settled = sentence_rule(led, pid)
            for name, said in (("RULE", rule_settled), ("SENTENCE", sent_settled)):
                if t == "waiting":
                    agg[name][1] += 1
                    agg[name][0] += said
                else:
                    agg[name][3] += 1
                    agg[name][2] += (not said)
            if t == "waiting":
                waiting_total += 1
                carried += sitting_carries(led, pid)
    res = {k: {"hidden": round(v[0] / max(v[1], 1), 3), "false_waiting": round(v[2] / max(v[3], 1), 3)}
           for k, v in agg.items()}
    res["SITTING"] = {"carries_waiting": round(carried / max(waiting_total, 1), 3)}
    res["RULE"]["lists_waiting"] = round(1 - res["RULE"]["hidden"], 3)
    return res


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261005)
    ap.add_argument("--worlds", type=int, default=300)
    ap.add_argument("--plant-no-waiting-nouns", action="store_true")
    ap.add_argument("--plant-all-raised", action="store_true")
    args = ap.parse_args()
    kw = {}
    if args.plant_no_waiting_nouns:
        kw["waiting_nouns"] = False
    if args.plant_all_raised:
        kw["all_raised"] = True
    res = run(args.seed, args.worlds, 25, **kw)
    print(f"seed {args.seed}; {args.worlds} records x 25 provisionals")
    for k, v in res.items():
        print(f"  {k:9} " + "  ".join(f"{a} {b}" for a, b in v.items()))
    red = False
    if args.plant_no_waiting_nouns:
        red = res["SENTENCE"]["hidden"] <= res["RULE"]["hidden"] + 0.01
        print("PLANT " + ("RED (plant seen): without the trap forms the sentence rule hides nothing more" if red else "MISSED"))
    if args.plant_all_raised:
        red = res["SITTING"]["carries_waiting"] >= res["RULE"]["lists_waiting"] - 0.05
        print("PLANT " + ("RED (plant seen): when every line says raised the sitting carries them" if red else "MISSED"))
    path = os.path.join(REPO, OUT)
    prev = []
    if os.path.exists(path):
        try:
            prev = json.load(open(path, encoding="utf-8"))
            prev = prev if isinstance(prev, list) else [prev]
        except (OSError, ValueError):
            prev = []
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(prev + [{"seed": args.seed, "worlds": args.worlds, "plants": kw, "results": res}], fh, indent=1)
    return 1 if red else 0


if __name__ == "__main__":
    raise SystemExit(main())

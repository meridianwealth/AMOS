"""CL-1043 gate (F272 / CL-1043, session A15): does the close refuse exactly the builds that rest on a self-resolved
ruling reading without a note READY at the close, whatever the row's Needs-a-ruling cell says?

Runs on the SHIPPED path: the addendum's RULINGS text is generated, and `provisional_build.self_resolved_ids` and
`provisional_build.readiness_owed` read it, as `handoff_check.provisional_readiness` does at the close. Each plant
replaces one decision with the rule it names, on the same worlds.

    py -3.14 scripts/mc_cl1043_four_step_enforcement.py

Prints to stdout only; writes nothing.
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from adaptive_apex.governance import provisional_build as PB  # noqa: E402

# Every figure here is chosen a priori (no data is fitted): world shares picked so each kind of world occurs in
# roughly a tenth or more of the draws; a plant is RED when it is wrong on at least 5% of the worlds (the CL-989
# gate's bar for a plant, reused).
R24 = {"N": 600, "SEEDS": (1043, 20261203),
       "P_OWED_CELL": 0.3, "P_SELF": 0.6, "P_RULED": 0.3, "P_READY_AT_CLAIM": 0.7, "P_DECAY": 0.2,
       "P_CITED": 0.85, "P_PROV_CLAIM": 0.5,
       "BARS": {"C1": 1.0, "C2": 0.05, "C3": 0.05, "C4": 0.05},
       "red": ["P1 CELL-KEYED: readiness checked only where the cell asks him (OWED), at the claim; must fail C2",
               "P2 ONCE-AT-CLAIM: readiness read at the claim only, never at the close; must fail C3",
               "P3 ANY-MENTION: every R-CLn-k id named demands a note, his rulings too; must fail C4"],
       "green": ["the shipped reading agrees with planted truth on every world (C1 = 1.0)"],
       "same_path": "plants and the shipped reading score the SAME worlds (one rng per seed)",
       "seeds": {"fixed": [1043], "fresh": [20261203]}}
NOTE = "research/R-CL{n}-planted.md"


def world(rng: random.Random, i: int) -> dict:
    self_ids = [f"R-CL{i}-1"] if rng.random() < R24["P_SELF"] else []
    ruled_ids = [f"R-CL{i}-9"] if rng.random() < R24["P_RULED"] else []
    note = NOTE.format(n=i)
    ready_claim = rng.random() < R24["P_READY_AT_CLAIM"]
    ready_close = ready_claim and not (rng.random() < R24["P_DECAY"])
    cited = rng.random() < R24["P_CITED"]
    prov_claim = bool(self_ids) and rng.random() < R24["P_PROV_CLAIM"]
    parts = [f"{x} PROVISIONAL, self-resolved, to amos-assistant" for x in self_ids]
    parts += [f"{x} RULED by Hussain in addendum 1542" for x in ruled_ids]
    text = (f"## Addendum {9000 + i} — F9-X (2026-12-03)\n\nbuilt."
            + (f" Note {note}." if cited else "") + "\n\nRULINGS: " + ("; ".join(parts) or "none yet") + ".\n\nFILES. x\n")
    note_text = " ".join(self_ids + ruled_ids) + " step 1"
    # truth: refused at the close iff a self-resolved id has no READY carrier NOW (cited in the addendum or the
    # hand-off, or recorded on the provisional claim row: both are on the record), or a provisional claim note is
    # NOT READY now; a ruling he gave owes nothing
    shown = cited or prov_claim
    bad = bool(self_ids) and (not shown or not ready_close) or (prov_claim and not ready_close)
    return dict(text=text, note=note, note_text=note_text, cited=cited, owed_cell=rng.random() < R24["P_OWED_CELL"],
                ready_claim=ready_claim, ready_close=ready_close, prov_claim=prov_claim, self_ids=self_ids,
                ruled_ids=ruled_ids, bad=bad)


def shipped(w: dict) -> bool:
    """True = the close refuses."""
    ids = PB.self_resolved_ids(w["text"])
    notes = [w["note"]] if w["cited"] else []
    claimed = [w["note"]] if w["prov_claim"] else []
    ok, _ = PB.readiness_owed(ids, notes, claimed, text_of=lambda n: w["note_text"] if n == w["note"] else None,
                              ready=lambda n: (w["ready_close"], [] if w["ready_close"] else ["C1"]))
    return not ok


def p1_cell_keyed(w: dict) -> bool:
    return w["owed_cell"] and bool(w["self_ids"]) and not w["ready_claim"]


def p2_once_at_claim(w: dict) -> bool:
    shown = w["cited"] or w["prov_claim"]
    return bool(w["self_ids"]) and (not shown or not w["ready_claim"]) or (w["prov_claim"] and not w["ready_claim"])


def p3_any_mention(w: dict) -> bool:
    ids = w["self_ids"] + w["ruled_ids"]
    shown = w["cited"] or w["prov_claim"]
    return bool(ids) and (not shown or not w["ready_close"]) or (w["prov_claim"] and not w["ready_close"])


def score(seed: int) -> dict:
    rng = random.Random(seed)
    ws = [world(rng, i) for i in range(R24["N"])]
    n = len(ws)
    c1 = sum(shipped(w) == w["bad"] for w in ws) / n
    c2 = sum(p1_cell_keyed(w) != w["bad"] for w in ws) / n
    c3 = sum(p2_once_at_claim(w) != w["bad"] for w in ws) / n
    c4 = sum(p3_any_mention(w) != w["bad"] for w in ws) / n
    b = R24["BARS"]
    ok = c1 >= b["C1"] and c2 >= b["C2"] and c3 >= b["C3"] and c4 >= b["C4"]
    return dict(seed=seed, C1=round(c1, 4), C2=round(c2, 4), C3=round(c3, 4), C4=round(c4, 4),
                share_bad=round(sum(w["bad"] for w in ws) / n, 4), ok=ok)


def main() -> int:
    res = [score(s) for s in R24["SEEDS"]]
    for r in res:
        print(r)
    green = all(r["ok"] for r in res)
    print("GATE", "GREEN" if green else "RED")
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())

"""F285 / CL-1224 gate (R-CL1224-1, PROVISIONAL): the daily standing-incidents message names every
unresolved P1, by family and by key, inside Telegram's limit, and changes no send.

Each world builds outbox rows for 5-200 unresolved P1 keys (families from the live mix, ages 0-90 d,
acknowledged at the live share, `unobserved` today at 0.1), folds them with the SHIPPED
`outbox.fold`, and runs 14 daily polls: `queue.plan` decides the per-key sends with the list on and
off, and the SHIPPED renderer (`rules.standing_lines`, `content.render_standing`) writes the
message. Keys resolve and arrive each day. No live store is read or written.
Pre-registered in research/R-F285-alert-incident-lifecycle.md, section 6 (commit 9f415341).

    py -3.14 scripts/mc_cl1224_standing_list.py --fresh 20261225 [--out PATH]
    add --plant-none (no list: O1) or --plant-oldest (O6: oldest-first keys, tail without ages)
"""
from __future__ import annotations

import argparse
import json
import pathlib
import random
import re
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.alerts import content, outbox as ob, queue, rules   # noqa: E402
from adaptive_apex.alerts.rules import Candidate, P1                    # noqa: E402

R24 = {
    "red": ["--plant-none: no list (the status quo O1); MUST breach G1 and G5",
            "--plant-oldest: O6, oldest-first key lines and a tail 'family xN' without ages; MUST breach G3"],
    "green": [
        "G1 every family holding an unresolved P1 key on a day is NAMED on that day's message: breaches == 0",
        "G2 every message <= 4,096 characters (content.MAX_LEN) with no truncation mark: breaches == 0",
        "G3 every family line carries count, unacknowledged count and oldest age in days; every key line "
        "carries days open and days since last sent: breaches == 0",
        "G4 queue.plan's per-key decisions are identical with the list on and off: breaches == 0",
        "G5 no unresolved P1 key goes a day without appearing, named or in its family's line: breaches == 0",
        "G6 every named key held unobserved carries 'source not read': breaches == 0"],
    "reported_not_gated": ["keys named per world", "families per world", "message length"],
    "same_path": "outbox.fold, queue.plan, rules.standing_lines, content.render_standing",
    "seeds": {"fixed": [1224], "fresh": "the run day"},
    "replicates": {"worlds_per_seed": 300, "keys_per_world": [5, 200], "days": 14},
    "pooling": "counts pooled over one seed's worlds; each must be 0 at EACH seed",
}

D = 86400.0
T0 = 1798000000.0                        # 2026-12-23, a priori
#: the live outbox's unresolved-P1 family mix (research/data/R-F285/break_o6.out section 4), a priori weights
FAMILIES = [("clear_refused", 56), ("WO-2026", 6), ("t2", 10), ("input", 6), ("ibkr", 5),
            ("shared_file", 3), ("backup", 2), ("clear_submit", 8), ("stale", 4), ("cost", 4)]
ACK_P = 27 / 104
UNOBS_P = 0.1


def _key(rnd: random.Random, fam: str, i: int) -> str:
    body = "".join(rnd.choice("abcdefghijklmnopqrstuvwxyz0123456789-T") for _ in range(rnd.randint(10, 70)))
    return f"{fam}:{body}:{i}" if not fam.startswith("WO-") else f"{fam}-{body}-{i}"


def _family(key: str) -> str:
    return rules.standing_family(key)


def _rows_for(key: str, first: float, now: float, acked: bool) -> list:
    rows = [{"kind": "sent", "at": first, "day": "d", "key": key, "tier": P1}]
    if now - first >= D:
        rows.append({"kind": "repeat", "at": first + D, "day": "d", "key": key, "tier": P1})
    if acked:
        rows.append({"kind": "ack", "at": min(now, first + 3600), "day": "d", "key": key, "tier": P1})
    return rows


def _oldest(states, now):                 # the --plant-oldest renderer (O6), the gate's own
    op = sorted((s for s in states.values() if s.sends and s.resolved_at is None), key=lambda s: s.first_at)
    lines, used, rest = [], 0, []
    for s in op:
        ln = f"{s.key} - open {(now - s.first_at) / D:.1f} d, last sent {(now - s.last_sent_at) / D:.1f} d ago"
        if used + len(ln) < 3500:
            lines.append(ln); used += len(ln) + 1
        else:
            rest.append(s)
    fams = {}
    for s in rest:
        fams[_family(s.key)] = fams.get(_family(s.key), 0) + 1
    if rest:
        lines.append("and %d more: " % len(rest) + ", ".join(f"{k} x{v}" for k, v in fams.items()))
    return lines


FAM_LINE = re.compile(r"^family (?P<f>\S+): (?P<n>\d+) open \((?P<u>\d+) unacknowledged\), oldest (?P<o>[\d.]+) d")
KEY_LINE = re.compile(r"open [\d.]+ d.*last sent [\d.]+ d ago")


def world(rnd: random.Random, plant: str) -> dict:
    n = rnd.randint(*R24["replicates"]["keys_per_world"])
    fams = [f for f, _ in FAMILIES]; w = [x for _, x in FAMILIES]
    rows, meta, i = [], {}, 0
    for _ in range(n):
        k = _key(rnd, rnd.choices(fams, w)[0], i); i += 1
        first = T0 - rnd.uniform(0, 90) * D
        acked = rnd.random() < ACK_P
        rows += _rows_for(k, first, T0, acked)
        meta[k] = first
    br = {g: 0 for g in ("G1", "G2", "G3", "G4", "G5", "G6")}
    lens, named_n = [], []
    for day in range(R24["replicates"]["days"]):
        now = T0 + day * D + 8 * 3600
        open_keys = [k for k in meta if not any(r["key"] == k and r["kind"] == "resolved" for r in rows)]
        for k in rnd.sample(open_keys, min(len(open_keys), rnd.randint(0, 3))):
            rows.append({"kind": "resolved", "at": now - 60, "day": "d", "key": k, "tier": P1})
        for _ in range(rnd.randint(0, 3)):
            k = _key(rnd, rnd.choices(fams, w)[0], i); i += 1
            rows.append({"kind": "sent", "at": now - 120, "day": "d", "key": k, "tier": P1}); meta[k] = now - 120
        states = ob.fold(rows)
        unres = {k: s for k, s in states.items() if s.sends and s.resolved_at is None}
        unobs = {k for k in unres if rnd.random() < UNOBS_P}
        reach = (lambda key, _u=unobs: "plant source down" if key in _u else None)
        cands = [Candidate(P1, k, k, "T", ("x",), "f", 50) for k in unres if k not in unobs]
        a = queue.plan(cands, states, now=now, hour=8, day="d", first_run=False, unobserved=reach)
        if plant == "none":
            lines = []
        elif plant == "oldest":
            lines = _oldest(states, now)
        else:
            lines = rules.standing_lines(states, now=now, unobserved=reach)
        b = queue.plan(cands, states, now=now, hour=8, day="d", first_run=False, unobserved=reach)
        if [(d.kind, d.key, d.count, d.silent) for d in a] != [(d.kind, d.key, d.count, d.silent) for d in b]:
            br["G4"] += 1
        text = content.render_standing(lines, data_day="d") if lines else ""
        lens.append(len(text))
        if len(text) > content.MAX_LEN or content.TRUNCATION_MARK.strip() in text:
            br["G2"] += 1
        fam_lines = {}
        for ln in lines:
            m = FAM_LINE.match(ln)
            if m:
                fam_lines[m.group("f")] = m
        named = {k for k in unres if any(k in ln for ln in lines)}
        named_n.append(len(named))
        for f in {_family(k) for k in unres}:
            if f not in fam_lines:
                br["G1"] += 1
        for f, m in fam_lines.items():
            ks = [k for k in unres if _family(k) == f]
            want_o = max((now - unres[k].first_at) / D for k in ks) if ks else 0
            if int(m.group("n")) != len(ks) or abs(float(m.group("o")) - want_o) > 0.11 \
                    or int(m.group("u")) != sum(1 for k in ks if unres[k].acked_at is None):
                br["G3"] += 1
        if plant == "oldest" and any(ln.startswith("and ") for ln in lines):
            br["G3"] += 1                 # a tail 'family xN' carries no age
        for ln in lines:
            if not FAM_LINE.match(ln) and not ln.startswith("standing") and not ln.startswith("and ") \
                    and not KEY_LINE.search(ln):
                br["G3"] += 1
        for k in unres:
            if k not in named and _family(k) not in fam_lines:
                br["G5"] += 1
            if k in named and k in unobs and not any(k in ln and "source not read" in ln for ln in lines):
                br["G6"] += 1
    return {"breaches": br, "max_len": max(lens), "named_mean": sum(named_n) / len(named_n),
            "families": len({_family(k) for k in meta})}


def run(seed: int, worlds: int, plant: str) -> dict:
    rnd = random.Random(seed)
    tot = {g: 0 for g in ("G1", "G2", "G3", "G4", "G5", "G6")}
    lens, named = [], []
    for _ in range(worlds):
        w = world(rnd, plant)
        for g, v in w["breaches"].items():
            tot[g] += v
        lens.append(w["max_len"]); named.append(w["named_mean"])
    return {"seed": seed, "worlds": worlds, "breaches": tot, "green": all(v == 0 for v in tot.values()),
            "reported": {"max_message_len": max(lens), "keys_named_mean": sum(named) / len(named)}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh", required=True)
    ap.add_argument("--out")
    ap.add_argument("--worlds", type=int, default=R24["replicates"]["worlds_per_seed"])
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--plant-none", action="store_true")
    g.add_argument("--plant-oldest", action="store_true")
    a = ap.parse_args()
    plant = "none" if a.plant_none else ("oldest" if a.plant_oldest else "")
    res = {"R24": R24, "plant": plant or None,
           "runs": [run(s, a.worlds, plant) for s in (R24["seeds"]["fixed"][0], int(a.fresh))]}
    res["verdict"] = "GREEN" if all(r["green"] for r in res["runs"]) else "RED"
    text = json.dumps(res, indent=1, sort_keys=True)
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        write_record(text + "\n", a.out)
    print(json.dumps({"verdict": res["verdict"], "plant": res["plant"],
                      "breaches": [r["breaches"] for r in res["runs"]]}, sort_keys=True))
    return 0 if res["verdict"] == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())

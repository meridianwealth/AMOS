"""Break test — the TWO-LOG REGISTER proposed for the fault-to-fix loop
(research/R-F2F-fault-to-fix-loop.md; session 2026-10-05). NOTHING here is
the production design; this is the harness that attacks the proposal before
anything is built.

THE PROPOSAL. The checker appends events (opened / closed / reopened) to its
own log; the fixing agent appends events (taken / proved / recorded) to its
own log; nobody edits the register table, which is RENDERED by folding both
logs. Each side has authority over its own verbs only: the agent cannot
close, the checker cannot prove.

ATTACKS (each run against the naive form AND the hardened form, same draws):
  A1 concurrent appends   N processes append M events each to one file, and
                          separately to their own files: torn / merged lines?
  A2 read mid-append      a reader folds while writers write: does a torn last
                          line crash the render or corrupt a row?
  A3 id collision         both sides mint row ids by "max + 1" at once (the
                          addendum-number race, addenda 535/564): duplicates?
                          vs ids keyed on the defect (content key).
  A4 order dependence     the same events folded in every interleaving of the
                          two logs: does the rendered state depend on order?
                          naive last-write-wins vs the causal fold.
  A5 authority            the agent writes `closed` for its own row: does the
                          render honour it?
  A6 stale proof          the checker REOPENS while the agent is mid-fix; the
                          agent then writes `proved` against the OLD instance:
                          does the render close the new instance on it?
Exit 1 if any HARDENED attack fails (the design is not safe as proposed);
the naive failures are the expected RED side.
"""
from __future__ import annotations

import itertools
import json
import multiprocessing as mp
import os
import random
import sys
import tempfile
import time
from pathlib import Path

# F118: a bare run has `scripts/` on the path, not the repo root, and `main`'s record write imports the package
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

#: R-24 (addendum 549)
R24 = {
    "red": ["each attack against the NAIVE form must show its failure (torn line, collision, order "
            "dependence, an agent self-close honoured, a stale proof closing a reopened row)"],
    "green": ["each attack against the HARDENED form must show none; exit 0 only then"],
    "same_path": "the same writers, draws and interleavings against both forms",
    "seeds": {"fixed": [20261005], "fresh": "--seed <run day> on demand"},
}


# ---------------------------------------------------------------- A1 / A2

def _writer(path, who, n, pad):
    with open(path, "a", encoding="utf-8") as fh:
        for i in range(n):
            fh.write(json.dumps({"who": who, "i": i, "pad": "x" * pad}) + "\n")
            fh.flush()


def _writer_locked(path, who, n, pad):
    # I53 (2026-10-05): the same rows through the estate's locked append
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from adaptive_apex.governance.locked_append import append_line
    for i in range(n):
        append_line(path, json.dumps({"who": who, "i": i, "pad": "x" * pad}))


def _writer_unbuffered_parts(path, who, n, pad):
    # the NAIVE form: a row written in two write() calls (as a careless
    # serialiser or a large row past the buffer does)
    for i in range(n):
        line = json.dumps({"who": who, "i": i, "pad": "x" * pad}) + "\n"
        with open(path, "a", encoding="utf-8") as fh:
            half = len(line) // 2
            fh.write(line[:half]); fh.flush()
            fh.write(line[half:]); fh.flush()


def count_bad(path):
    bad = good = 0
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                json.loads(line); good += 1
            except ValueError:
                bad += 1
    return good, bad


def a1(tmp, procs=4, n=400, pad=600):
    out = {}
    for form, target in (("naive_shared_split_writes", _writer_unbuffered_parts),
                         ("hardened_shared_single_write", _writer),
                         ("locked_shared", _writer_locked),):
        p = os.path.join(tmp, f"a1_{form}.jsonl")
        ws = [mp.Process(target=target, args=(p, k, n, pad)) for k in range(procs)]
        [w.start() for w in ws]; [w.join() for w in ws]
        out[form] = count_bad(p)
    # own files per side: nothing shared
    ps = []
    for k in range(procs):
        p = os.path.join(tmp, f"a1_own_{k}.jsonl")
        ps.append(mp.Process(target=_writer, args=(p, k, n, pad)))
    [w.start() for w in ps]; [w.join() for w in ps]
    g = b = 0
    for k in range(procs):
        gg, bb = count_bad(os.path.join(tmp, f"a1_own_{k}.jsonl")); g += gg; b += bb
    out["hardened_own_files"] = (g, b)
    return out


def fold_naive(path):
    rows = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            rows.append(json.loads(line))       # raises on a torn line
    return len(rows)


def fold_hardened(path):
    rows, torn_tail, torn_mid = [], 0, 0
    with open(path, encoding="utf-8", errors="replace") as fh:
        lines = fh.readlines()
    for k, line in enumerate(lines):
        if not line.endswith("\n"):
            torn_tail += 1                      # an append in flight: skip, read next time
            continue
        try:
            rows.append(json.loads(line))
        except ValueError:
            torn_mid += 1                       # a real defect: K10, the checker names it
    return len(rows), torn_tail, torn_mid


def a2(tmp, n=3000, pad=900):
    p = os.path.join(tmp, "a2.jsonl")
    open(p, "w").close()
    w = mp.Process(target=_writer, args=(p, 0, n, pad)); w.start()
    naive_crash = hard_reads = tails = mids = 0
    reads = 0
    while w.is_alive():
        reads += 1
        try:
            fold_naive(p)
        except ValueError:
            naive_crash += 1
        _, t, m = fold_hardened(p); hard_reads += 1; tails += t; mids += m
    w.join()
    return {"reads": reads, "naive_render_crashed": naive_crash,
            "hardened_skipped_tail": tails, "hardened_torn_mid": mids}


# ---------------------------------------------------------------- A3

def _mint(path, lock_path, who, n, keyed, seed):
    rng = random.Random(seed)
    for i in range(n):
        if keyed:
            rid = f"R-{who}-{rng.getrandbits(48):012x}"   # content/side-keyed; a real key is the defect's
        else:
            mx = 0
            if os.path.exists(path):
                with open(path, encoding="utf-8") as fh:
                    for line in fh:
                        try:
                            mx = max(mx, json.loads(line)["id"])
                        except (ValueError, KeyError):
                            pass
            time.sleep(0.0005)                      # the read-then-write window
            rid = mx + 1
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"id": rid, "who": who}) + "\n")


def a3(tmp, n=150, seed=1):
    out = {}
    for form, keyed in (("naive_max_plus_one", False), ("hardened_keyed", True)):
        p = os.path.join(tmp, f"a3_{form}.jsonl")
        ws = [mp.Process(target=_mint, args=(p, None, who, n, keyed, seed + k))
              for k, who in enumerate(("checker", "agent"))]
        [w.start() for w in ws]; [w.join() for w in ws]
        ids, corrupt = [], 0
        for l in open(p, encoding="utf-8", errors="replace"):
            if not l.strip():
                continue
            try:
                ids.append(json.loads(l)["id"])
            except (ValueError, KeyError):
                corrupt += 1
        out[form] = {"minted": len(ids), "duplicates": len(ids) - len(set(ids)),
                     "corrupt_lines": corrupt}
    return out


# ---------------------------------------------------------------- A4 / A5 / A6: the fold

CHECKER_VERBS = {"opened", "closed", "reopened"}
AGENT_VERBS = {"taken", "proved", "recorded"}


def fold_lww(events):
    """Naive: last event wins, any side, any verb."""
    state = {}
    for e in events:
        state[e["row"]] = e["verb"]
    return state


def fold_causal(events):
    """Hardened: each side's verbs only from that side; instances numbered by
    the checker (opened = 1, each reopen +1); a proof counts only for the
    instance it names; CLOSED only by the checker AND only after a proof for
    the CURRENT instance. Order between the two logs does not matter because
    nothing compares timestamps across logs — only instance numbers."""
    rows = {}
    for e in events:
        r = rows.setdefault(e["row"], {"instance": 0, "checker_closed": set(), "proved": set(),
                                       "taken": set(), "violations": []})
        v, who = e["verb"], e["who"]
        if who == "checker" and v in CHECKER_VERBS:
            if v in ("opened", "reopened"):
                r["instance"] = max(r["instance"], e["inst"])
            elif v == "closed":
                r["checker_closed"].add(e["inst"])
        elif who == "agent" and v in AGENT_VERBS:
            (r["proved"] if v == "proved" else r["taken"]).add(e["inst"])
        else:
            r["violations"].append(f"{who} may not write {v}")
    out = {}
    for row, r in rows.items():
        cur = r["instance"]
        if cur in r["checker_closed"] and cur in r["proved"]:
            out[row] = "CLOSED"
        elif cur in r["checker_closed"]:
            out[row] = "CLOSED_WITHOUT_PROOF"      # a finding: quiet with no fix on record
        elif cur in r["proved"]:
            out[row] = "PROVED_AWAITING_CHECKER"
        elif cur in r["taken"]:
            out[row] = "TAKEN"
        else:
            out[row] = "OPEN"
        if r["violations"]:
            out[row] += " +VIOLATION"
    return out


def scenarios():
    c = lambda row, verb, inst: {"row": row, "who": "checker", "verb": verb, "inst": inst}
    a = lambda row, verb, inst: {"row": row, "who": "agent", "verb": verb, "inst": inst}
    return {
        "normal": ([c("r1", "opened", 1), c("r1", "closed", 1)],
                   [a("r1", "taken", 1), a("r1", "proved", 1)]),
        "agent_self_close": ([c("r2", "opened", 1)],
                             [a("r2", "taken", 1), {"row": "r2", "who": "agent", "verb": "closed", "inst": 1}]),
        "stale_proof": ([c("r3", "opened", 1), c("r3", "reopened", 2), c("r3", "closed", 2)],
                        [a("r3", "taken", 1), a("r3", "proved", 1)]),
        "reopen_after_close": ([c("r4", "opened", 1), c("r4", "closed", 1), c("r4", "reopened", 2)],
                               [a("r4", "taken", 1), a("r4", "proved", 1)]),
    }


def interleavings(x, y):
    n = len(x) + len(y)
    for pos in itertools.combinations(range(n), len(x)):
        out, i, j = [], 0, 0
        for k in range(n):
            if k in pos:
                out.append(x[i]); i += 1
            else:
                out.append(y[j]); j += 1
        yield out


def a4_a5_a6():
    res = {}
    for name, (chk, agt) in scenarios().items():
        lww = {json.dumps(fold_lww(seq), sort_keys=True) for seq in interleavings(chk, agt)}
        cau = {json.dumps(fold_causal(seq), sort_keys=True) for seq in interleavings(chk, agt)}
        res[name] = {"naive_distinct_outcomes": len(lww), "naive_outcomes": sorted(lww),
                     "hardened_distinct_outcomes": len(cau), "hardened_outcome": sorted(cau)}
    return res


def main() -> int:
    seed = 20261005
    for a in sys.argv[1:]:
        if a.startswith("--seed="):
            seed = int(a.split("=", 1)[1])
    tmp = tempfile.mkdtemp(prefix="two_log_")
    r1 = a1(tmp); r2 = a2(tmp); r3 = a3(tmp, seed=seed); r4 = a4_a5_a6()
    print("A1 concurrent appends (good, bad lines):", r1)
    print("A2 read mid-append:", r2)
    print("A3 id minting:", r3)
    for k, v in r4.items():
        print(f"A4-6 {k:20} naive outcomes {v['naive_distinct_outcomes']}  hardened outcomes "
              f"{v['hardened_distinct_outcomes']} -> {v['hardened_outcome']}")
    fails = []
    expected = 4 * 400
    if r1["hardened_own_files"] != (expected, 0):
        fails.append("A1 own-file appends tore or lost lines")
    if r1["locked_shared"] != (expected, 0):
        fails.append(f"A1 LOCKED shared appends tore or lost lines: {r1['locked_shared']}")
    # the bare shared single write is the measured exposure (CL-100), reported not failed
    if r2["hardened_torn_mid"]:
        fails.append("A2 hardened render saw a torn line mid-file")
    if r3["hardened_keyed"]["duplicates"]:
        fails.append("A3 keyed ids collided")
    want = {"normal": "CLOSED", "agent_self_close": "TAKEN +VIOLATION",   # the self-close is ignored and flagged; the row stays where the agent had it
            "stale_proof": "CLOSED_WITHOUT_PROOF", "reopen_after_close": "OPEN"}
    for k, v in r4.items():
        if v["hardened_distinct_outcomes"] != 1:
            fails.append(f"{k}: hardened fold is order-dependent")
        got = json.loads(v["hardened_outcome"][0])
        if list(got.values())[0] != want[k]:
            fails.append(f"{k}: hardened fold reads {got} not {want[k]}")
    from adaptive_apex.governance import gate_report  # F66 / CL-205: a re-run never replaces the record
    gate_report.write_record(json.dumps({"seed": seed, "a1": r1, "a2": r2, "a3": r3, "a4_a6": r4,
                                         "fails": fails}, indent=1, default=str),
                             os.path.abspath(os.path.join("artifacts", "mc_two_log_register.json")))
    print("HARDENED:", "ALL HELD" if not fails else fails)
    return 1 if fails else 0


if __name__ == "__main__":
    mp.freeze_support()
    raise SystemExit(main())

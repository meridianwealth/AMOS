"""Analysis gate for the batch close of R-CL946 cycle 4 (F257 / CL-946): would a close read at a promotion night
(W3n nightly, W3w weekly) cost far fewer gate-hours than a close per cluster (W0), reach a verdict soon, and leave
most clusters with nothing to attribute?

Pre-registered in research/R-CL946-close-queue-backlog.md section 28 (commit a0211088), before this file existed.

JOBS: the FIRST `submitted` row per cluster with t in [2026-11-09, 2026-11-30). NIGHTS: `gate_verdicts.jsonl` rows
with source `release_gate`, grouped by `on`; a night's commit is its most common commit, each gate's verdict its
newest row on that commit; FULL = at least 300 gates; available at on + 1 day 00:00Z (an upper bound).
FOLD: first-parent live-line commits within 14 days up to the submit, ancestors of `at_head`, with Commit-Session
equal to the job's session and the cluster's F-number as a whole word in the subject. SELECTED: release_gates.select
over the fold's paths with THIS tree's gate index, kept to gates in the verdict night's record.
BASE: the latest full night before the verdict night whose commit is not a descendant of the earliest fold commit.
VERDICT: W3n the earliest full night on or after the submit date holding the fold; W3w the last full night of W3n's
verdict week (else the next week's last full night that holds it). B: selected gates non-GREEN at the verdict night
and GREEN or absent at the base night. CLEAN: B empty. A window (gate, base commit, verdict commit) costs
(ceil(log2(n+1)) + 2) runs at the gate's median GREEN seconds (900 s if none), n the window's commits selecting the
gate; n = 0 costs 0; each window once, in the week of its verdict night.
W0 from the record: latency submit -> first finished CLOSED/NOT_CLOSED (censored at 2026-11-30T00:00Z); G-hours the
`close` + `attribution` rows by the week of `on`.

RULE: recommend W3n iff (a) its M1 <= 25% of W0's in each week, (b) pooled M2 <= 2.0 days, (c) pooled M3 >= 50%.
W3w instead iff (a), pooled M2 <= 7.0 days and pooled M3 >= W3n's + 10 points. Else no recommendation.

PLANTS P1-P7 run first through the same replay(); one wrong outcome stops the gate (exit 3).

Run: py -3.14 scripts/mc_cl946_batch_close.py [--plants-only] [--json]
Reads the live records and git; writes nothing.
"""
from __future__ import annotations

import argparse
import collections
import datetime as _dt
import hashlib
import json
import math
import re
import statistics
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

R24 = {
    "red": [
        "P1 a selected gate GREEN at base and RED at the verdict night is in B (not clean).",
        "P2 a gate that turns RED but is not selected by the job's paths is not in B.",
        "P3 a gate absent at base and RED at the verdict night is in B.",
        "P4 a job whose fold no full night holds is CENSORED.",
        "P5 W3w's verdict night is the last full night of W3n's verdict week, never earlier.",
        "P6 a window with n = 0 costs 0; n = 3 costs 4 runs; two jobs sharing a window cost it once.",
        "P7 a job with no fold commit is NO-FOLD and enters no share.",
    ],
    "green": ["P1's twin: RED at both nights, so not in B (clean)."],
    "same_path": "Plants and the scored run both go through replay().",
    "seeds": {"fixed": [], "fresh": "none: the replay is deterministic"},
}

START, END = "2026-11-09", "2026-11-30"
WEEKS = [("2026-11-09", "2026-11-16"), ("2026-11-16", "2026-11-23"), ("2026-11-23", "2026-11-30")]
FULL = 300
FOLD_DAYS = 14
CENSOR = _dt.datetime(2026, 11, 30)


def _t(s: str) -> _dt.datetime:
    return _dt.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ")


def _day(s: str) -> _dt.date:
    return _dt.date.fromisoformat(s)


def week_of(on: str):
    for a, b in WEEKS:
        if a <= on < b:
            return a
    return None


def window_cost_s(n: int, median_s: float) -> float:
    return 0.0 if n == 0 else (math.ceil(math.log2(n + 1)) + 2) * median_s


# ------------------------------------------------------------------ the replay (pure: every input injected)
def verdict_night(job, full, holds, design):
    """full: [night] sorted by on. holds(night, job) -> bool."""
    sub = job["t"][:10]
    first = next((n for n in full if n["on"] >= sub and holds(n, job)), None)
    if first is None or design == "W3n":
        return first
    wk = _day(first["on"]).isocalendar()[:2]
    by_week = collections.OrderedDict()
    for n in full:
        by_week.setdefault(_day(n["on"]).isocalendar()[:2], []).append(n)
    later = [k for k in by_week if k >= wk][:2]          # the verdict week, then only the next week (section 28)
    for k in later:
        last = by_week[k][-1]
        if holds(last, job):
            return last
    return None


def replay(jobs, nights, *, holds, before_fold, window_selectors, median_s, design):
    """jobs: [{id, cluster, t, fold: [sha old->new], selected: set}]; nights: [{on, commit, verdict}].
    holds(night, job): the night's commit holds every fold commit. before_fold(night, job): the night's commit is
    NOT a descendant of the earliest fold commit. window_selectors(base_commit, verdict_commit, gate) -> [sha]."""
    full = sorted((n for n in nights if len(n["verdict"]) >= FULL), key=lambda n: n["on"])
    out, windows = [], {}
    for job in jobs:
        rec = {"id": job["id"], "cluster": job["cluster"]}
        if not job["fold"]:
            rec["status"] = "NO-FOLD"
            out.append(rec)
            continue
        v = verdict_night(job, full, holds, design)
        if v is None:
            rec["status"] = "CENSORED"
            rec["latency_d"] = (CENSOR - _t(job["t"])).total_seconds() / 86400
            out.append(rec)
            continue
        base = None
        for n in full:
            if n["on"] < v["on"] and before_fold(n, job):
                base = n
        if base is None:
            rec["status"] = "NO-BASE"
            out.append(rec)
            continue
        avail = _dt.datetime.combine(_day(v["on"]) + _dt.timedelta(days=1), _dt.time())
        rec["latency_d"] = (avail - _t(job["t"])).total_seconds() / 86400
        rec["verdict_on"], rec["base_on"] = v["on"], base["on"]
        sel = [g for g in sorted(job["selected"]) if g in v["verdict"]]
        B = [g for g in sel if v["verdict"][g] != "GREEN" and base["verdict"].get(g, "ABSENT") in ("GREEN", "ABSENT")]
        rec["B"] = B
        rec["status"] = "CLEAN" if not B else "BLOCKED"
        sole = 0
        for g in B:
            key = (g, base["commit"], v["commit"])
            if key not in windows:
                shas = window_selectors(base["commit"], v["commit"], g)
                windows[key] = {"gate": g, "n": len(shas), "shas": set(shas), "week": week_of(v["on"]),
                                "cost_s": window_cost_s(len(shas), median_s.get(g, 900.0)), "jobs": 0}
            windows[key]["jobs"] += 1
            w = windows[key]
            if w["shas"] and w["shas"] <= set(job["fold"]):
                sole += 1
        rec["sole"] = sole
        out.append(rec)
    return out, windows


def summarise(out, windows):
    st = collections.Counter(r["status"] for r in out)
    judged = st["CLEAN"] + st["BLOCKED"]
    lat = [r["latency_d"] for r in out if "latency_d" in r]
    pairs = sum(len(r.get("B", [])) for r in out)
    m1 = {a: 0.0 for a, _ in WEEKS}
    for w in windows.values():
        if w["week"]:
            m1[w["week"]] += w["cost_s"] / 3600.0
    return {"status": dict(st),
            "M1_gate_h": {k: round(v, 1) for k, v in m1.items()},
            "M2_median_latency_d": round(statistics.median(lat), 2) if lat else None,
            "censored_share": round(st["CENSORED"] / len(lat), 3) if lat else None,
            "M3_clean_share": round(st["CLEAN"] / judged, 3) if judged else None,
            "M4_jobs_per_window_median": statistics.median([w["jobs"] for w in windows.values()]) if windows else 0,
            "M4_windows": len(windows),
            "M4_sole_selector_share": round(sum(r.get("sole", 0) for r in out) / pairs, 3) if pairs else None,
            "M4_window_n_median": statistics.median([w["n"] for w in windows.values()]) if windows else 0}


# ------------------------------------------------------------------ plants
def plants() -> list:
    G, R = "GREEN", "RED"
    filler = {f"scripts/mc_fill{i}.py": G for i in range(FULL)}

    def night(on, commit, **v):
        d = dict(filler)
        d.update({k.replace("_", "/", 1) + ".py": x for k, x in v.items()})
        return {"on": on, "commit": commit, "verdict": d}
    # commits c0 < c1 < c2 < c3 on one line; the fold of job J is [c1]
    order = {"c0": 0, "c1": 1, "c2": 2, "c3": 3}
    holds = lambda n, j: order[n["commit"]] >= order[j["fold"][-1]]            # noqa: E731
    before = lambda n, j: order[n["commit"]] < order[j["fold"][0]]             # noqa: E731
    sel_map = {"scripts/mc_a.py": ["c1"], "scripts/mc_b.py": ["c1", "c2", "c3"], "scripts/mc_z.py": []}
    sels = lambda b, v, g: sel_map.get(g, ["c1"])                               # noqa: E731
    res = []

    def run(jobs, nights, design="W3n", med=None):
        return replay(jobs, nights, holds=holds, before_fold=before, window_selectors=sels,
                      median_s=med or {}, design=design)
    job = {"id": "J", "cluster": "F1-X", "t": "2026-11-17T10:00:00Z", "fold": ["c1"],
           "selected": {"scripts/mc_a.py"}}
    n0 = night("2026-11-16", "c0", scripts_mc_a=G)
    n1 = night("2026-11-17", "c1", scripts_mc_a=R)
    o, _ = run([job], [n0, n1])
    res.append(("P1 GREEN->RED selected is in B", o[0]["status"] == "BLOCKED" and o[0]["B"] == ["scripts/mc_a.py"]))
    o, _ = run([job], [night("2026-11-16", "c0", scripts_mc_a=R), n1])
    res.append(("P1 twin RED->RED is clean", o[0]["status"] == "CLEAN"))
    o, _ = run([dict(job, selected={"scripts/mc_q.py"})], [night("2026-11-16", "c0", scripts_mc_a=G), n1])
    res.append(("P2 unselected red not in B", o[0]["status"] == "CLEAN"))
    o, _ = run([job], [night("2026-11-16", "c0"), n1])
    res.append(("P3 absent at base blocks", o[0]["status"] == "BLOCKED"))
    o, _ = run([dict(job, fold=["c3"])], [n0, n1])
    res.append(("P4 fold held by no night is CENSORED", o[0]["status"] == "CENSORED"))
    # P5: W3n's night 11-17 (Tue, week 47); W3w's is the last full night of that week, 11-22, holding the fold
    n5 = night("2026-11-22", "c2", scripts_mc_a=R)
    on_n = run([job], [n0, n1, n5])[0][0]["verdict_on"]
    on_w = run([job], [n0, n1, n5], design="W3w")[0][0]["verdict_on"]
    res.append(("P5 W3w at the week's last full night", on_n == "2026-11-17" and on_w == "2026-11-22"))
    # P6 costs
    med = {"scripts/mc_a.py": 100.0, "scripts/mc_b.py": 100.0}
    jz = dict(job, selected={"scripts/mc_z.py"})
    _, wz = run([jz], [night("2026-11-16", "c0", scripts_mc_z=G), night("2026-11-17", "c1", scripts_mc_z=R)], med=med)
    jb = dict(job, selected={"scripts/mc_b.py"})
    jb2 = dict(jb, id="J2")
    nb0, nb1 = night("2026-11-16", "c0", scripts_mc_b=G), night("2026-11-17", "c3", scripts_mc_b=R)
    _, wb = run([jb, jb2], [nb0, nb1], med=med)
    ok6 = (sum(w["cost_s"] for w in wz.values()) == 0.0 and len(wb) == 1
           and list(wb.values())[0]["cost_s"] == 400.0 and list(wb.values())[0]["jobs"] == 2)
    res.append(("P6 n=0 free, n=3 four runs, shared once", ok6))
    o, _ = run([dict(job, fold=[])], [n0, n1])
    s = summarise(o, {})
    res.append(("P7 NO-FOLD enters no share", o[0]["status"] == "NO-FOLD" and s["M3_clean_share"] is None))
    return res


# ------------------------------------------------------------------ the record
def _live_root() -> Path:
    from adaptive_apex.governance.live_root import live_root
    return Path(live_root())


def _digest(p: Path):
    b = p.read_bytes()
    return len(b), hashlib.sha256(b).hexdigest()[:16]


class Git:
    def __init__(self, root: Path):
        self.root, self._anc, self._win = root, {}, {}

    def run(self, *a) -> subprocess.CompletedProcess:
        return subprocess.run(["git", *a], cwd=str(self.root), capture_output=True, text=True,
                              encoding="utf-8", errors="replace")

    def is_anc(self, a: str, b: str) -> bool:
        k = (a, b)
        if k not in self._anc:
            self._anc[k] = self.run("merge-base", "--is-ancestor", a, b).returncode == 0
        return self._anc[k]

    def log(self, *rng):
        raw = self.run("log", "--first-parent", "--name-only",
                       "--format=@@%H\t%ct\t%s\t%(trailers:key=Commit-Session,valueonly,separator=%x2C)",
                       *rng).stdout
        out = []
        for block in raw.split("@@")[1:]:
            lines = block.strip("\n").split("\n")
            sha, ct, subj, sess = (lines[0].split("\t") + ["", "", ""])[:4]
            out.append({"sha": sha, "ct": int(ct or 0), "subj": subj, "sess": sess.strip(),
                        "paths": [p for p in lines[1:] if p.strip()]})
        return out


def load(live: Path):
    from adaptive_apex.governance import release_gates as RG
    from adaptive_apex.governance.close_queue import RECORD_REL
    qp, gp = live / RECORD_REL, live / "data/governance/gate_verdicts.jsonl"
    meta = {"close_queue": _digest(qp), "gate_verdicts": _digest(gp)}
    q = [json.loads(x) for x in open(qp, encoding="utf-8")]
    g = [json.loads(x) for x in open(gp, encoding="utf-8")]
    git = Git(live)
    index = RG.gate_index(REPO)
    selc = {}

    def selected(c):
        if c["sha"] not in selc:
            selc[c["sha"]] = set(RG.select(c["paths"], index)["gates"])
        return selc[c["sha"]]
    # nights
    by_on = collections.defaultdict(list)
    med = collections.defaultdict(list)
    w0_h = {a: 0.0 for a, _ in WEEKS}
    for r in g:
        if r.get("verdict") == "GREEN" and r.get("seconds"):
            med[r["gate"]].append(float(r["seconds"]))
        if r.get("source") == "release_gate" and (r.get("on") or "") < END:
            by_on[r["on"]].append(r)
        w = week_of(r.get("on") or "")
        if w and r.get("source") in ("close", "attribution"):
            w0_h[w] += float(r.get("seconds") or 0) / 3600.0
    median_s = {k: statistics.median(v) for k, v in med.items()}
    nights = []
    for on, rs in sorted(by_on.items()):
        commit = collections.Counter(r["commit"] for r in rs).most_common(1)[0][0]
        v = {}
        for r in rs:
            if r["commit"] == commit:
                v[r["gate"]] = r.get("verdict")
        nights.append({"on": on, "commit": commit, "verdict": v})
    # jobs
    first = {}
    for r in q:
        if r["event"] == "submitted" and START <= r["t"][:10] < END and r["cluster"] not in first:
            first[r["cluster"]] = r
    fin = {}
    for r in q:
        if r["event"] == "finished" and r.get("outcome") in ("CLOSED", "NOT_CLOSED"):
            fin.setdefault(r["id"], r)
    line = git.log("--since=2026-10-20T00:00:00Z", "--until=2026-11-30T00:00:00Z", "HEAD")
    jobs, w0 = [], []
    for cl, s in sorted(first.items(), key=lambda kv: kv[1]["t"]):
        m = re.match(r"(F\d+)", cl)
        t = _t(s["t"])
        lo = (t - _dt.timedelta(days=FOLD_DAYS)).timestamp()
        word = re.compile(rf"\b{m.group(1)}\b") if m else None
        cands = [c for c in line if c["sess"] == s["session"] and lo <= c["ct"] <= t.timestamp()
                 and word is not None and word.search(c["subj"])]
        fold = [c for c in cands if git.is_anc(c["sha"], s["at_head"])]
        fold.sort(key=lambda c: c["ct"])
        sel = set().union(*[selected(c) for c in fold]) if fold else set()
        jobs.append({"id": s["id"], "cluster": cl, "t": s["t"], "fold": [c["sha"] for c in fold], "selected": sel})
        f = fin.get(s["id"])
        lat = ((_t(f["t"]) - t) if f else (CENSOR - t)).total_seconds() / 86400
        w0.append({"lat": lat, "censored": f is None, "closed": bool(f and f["outcome"] == "CLOSED")})
    order_cache = {}

    def holds(n, j):
        return git.is_anc(j["fold"][-1], n["commit"])

    def before_fold(n, j):
        return not git.is_anc(j["fold"][0], n["commit"])

    def window_selectors(b, v, gate):
        k = (b, v)
        if k not in order_cache:
            order_cache[k] = git.log(f"{b}..{v}")
        return [c["sha"] for c in order_cache[k] if gate in selected(c)]
    return meta, jobs, nights, median_s, w0, w0_h, holds, before_fold, window_selectors


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--plants-only", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    pl = plants()
    for name, ok in pl:
        print(("  ok   " if ok else "  FAIL ") + name)
    if not all(ok for _, ok in pl):
        print("PLANTS FAILED: the gate's figures are not read")
        return 3
    print(f"plants: {len(pl)} of {len(pl)} as registered")
    if args.plants_only:
        return 0
    meta, jobs, nights, median_s, w0, w0_h, holds, before_fold, sels = load(_live_root())
    res = {"meta": meta, "jobs": len(jobs), "full_nights": sum(1 for n in nights if len(n["verdict"]) >= FULL)}
    lat0 = [x["lat"] for x in w0]
    res["W0"] = {"M1_gate_h": {k: round(v, 1) for k, v in w0_h.items()},
                 "M2_median_latency_d": round(statistics.median(lat0), 2),
                 "censored_share": round(sum(x["censored"] for x in w0) / len(w0), 3),
                 "closed_share": round(sum(x["closed"] for x in w0) / len(w0), 3)}
    for d in ("W3n", "W3w"):
        out, win = replay(jobs, nights, holds=holds, before_fold=before_fold, window_selectors=sels,
                          median_s=median_s, design=d)
        res[d] = summarise(out, win)
    a = all(res["W3n"]["M1_gate_h"][k] <= 0.25 * res["W0"]["M1_gate_h"][k] for k, _ in WEEKS)
    b = (res["W3n"]["M2_median_latency_d"] or 1e9) <= 2.0
    c = (res["W3n"]["M3_clean_share"] or 0) >= 0.50
    aw = all(res["W3w"]["M1_gate_h"][k] <= 0.25 * res["W0"]["M1_gate_h"][k] for k, _ in WEEKS)
    bw = (res["W3w"]["M2_median_latency_d"] or 1e9) <= 7.0
    cw = (res["W3w"]["M3_clean_share"] or 0) >= (res["W3n"]["M3_clean_share"] or 0) + 0.10
    res["clauses"] = {"W3n": {"a": a, "b": b, "c": c}, "W3w": {"a": aw, "b": bw, "c+10": cw}}
    res["verdict"] = ("RECOMMEND W3w" if (aw and bw and cw) else "RECOMMEND W3n" if (a and b and c)
                      else "NO RECOMMENDATION")
    if args.json:
        print(json.dumps(res, indent=1, default=str))
    else:
        for k, v in res.items():
            print(k, v)
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Gate for F149 / CL-616: the robust SZZ. Pre-registered in research/R-CL616-robust-szz.md section 7 (a53d93e8).

Planted repositories, one per seed, with 12 cases of each failure kind; the as-built `role_cases.szz` and the
robust `role_cases.szz_robust` read every case, and their AUTOMATIC attributions are scored against the planted
introducer. Then both read the real cases of the reviewer's record, against the hand-checks and the four ids
Hussain spot-checked.

  S1 robust precision >= 0.95 pooled, Wilson 95% lower >= 0.90, on both seeds
  S2 robust precision exceeds the as-built's by more than 4 standard errors of the difference
  S3 per kind with one true introducer: robust correct automatic >= as-built correct automatic - 1
  S4 TWO_AUTHOR: no robust automatic attribution
  S5 real: CL-403 never attributed to edd65fbd; CL-589, CL-590, CL-617 agree or abstain; every disagreement
     with a hand-check listed
  S6 per rule and kind, true introducers excluded; any outside DEFER_AND_ADD fails

Run: py -3.14 scripts/mc_cl616_robust_szz.py [--seed N] [--per-kind N] [--no-real]
Exit 0 when every clause holds. Writes artifacts/cl616_robust_szz/mc_<seed>.json (and real_<seed>.json).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                  # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import role_cases as RC           # noqa: E402
from adaptive_apex.governance.git_env import scratch_env, scrubbed   # noqa: E402

R24 = {
    "red": [
        "BULK: the as-built filter drops the true introducer (it reads NONE or a wrong single)",
        "DEFER: a commit naming the fault as deferred is attributed",
        "LATE: a partial fix after the fault was logged is attributed",
        "COSMETIC: a comment or quote re-touch is attributed in place of the author",
        "MOVE: the commit that moved the function is attributed",
        "TWO_AUTHOR: one of two writers is attributed automatically",
        "NEAR_MISS: a quote swap that changes the string is walked past as cosmetic",
    ],
    "green": [
        "CLEAN and NAMED: the planted introducer is attributed",
        "BULK: the case reads BULK_BLOCKED with the true introducer on top, never a silent second choice",
        "DEFER, DEFER_AND_ADD, LATE, COSMETIC, MOVE: walked back to the planted introducer",
        "NEAR_MISS: the quote swap stays the introducer",
        "TWO_AUTHOR: HAND_CHECK, no automatic attribution",
    ],
}
KINDS = ("CLEAN", "BULK", "DEFER", "DEFER_AND_ADD", "COSMETIC", "NEAR_MISS", "MOVE", "LATE", "NAMED", "TWO_AUTHOR")
SPOT = {"CL-589": "110bc400", "CL-590": "dff146e4", "CL-617": "b282d31b"}      # held, Hussain 2026-11-12
SPOT_FAILED = {"CL-403": "edd65fbd"}                                          # failed, Hussain 2026-11-12


class World:
    """A scratch repository with a controlled clock: one commit an hour."""

    def __init__(self, root: Path):
        self.root = root
        root.mkdir(parents=True, exist_ok=True)
        self.t = 1_700_000_000
        self.env = scratch_env(root)
        self._run(["init", "-q", "-b", "main"])

    def _run(self, args, dated=False):
        """Every git call in the planted repository takes its env from git_env.scratch_env (the census, CL-358);
        `dated` stamps the world's own clock as the author and committer dates."""
        dates = {"GIT_AUTHOR_DATE": self.iso(), "GIT_COMMITTER_DATE": self.iso()} if dated else {}
        r = subprocess.run(["git", "-c", "user.name=sim", "-c", "user.email=sim@x", "-c", "core.autocrlf=false",
                            *args], cwd=self.root, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", env=scratch_env(self.root, **dates))
        return r.returncode, r.stdout

    def git(self, args):
        return self._run(list(args))

    def iso(self):
        return f"@{self.t} +0000"

    def stamp(self):
        from datetime import datetime, timezone
        return datetime.fromtimestamp(self.t, timezone.utc).isoformat()

    def commit(self, msg, files):
        self.t += 3600
        for p, body in files.items():
            fp = self.root / p
            if body is None:
                fp.unlink()
            else:
                fp.parent.mkdir(parents=True, exist_ok=True)
                fp.write_text(body, encoding="utf-8", newline="\n")
        self._run(["add", "-A"])
        rc, _ = self._run(["commit", "-q", "-m", msg], dated=True)
        assert rc == 0, msg
        return self._run(["rev-parse", "HEAD"])[1].strip()

    def log_now(self):
        self.t += 1800
        return self.stamp()


def body(i, line, extra=()):
    """A planted function long enough that git's copy detection can follow it when it moves: `blame -C` needs a
    moved block of at least 40 alphanumeric characters (git's documented default), which any real function
    exceeds and a three-line toy does not."""
    return "\n".join([f"def compute_settlement_amount_{i}(amount):",
                      f"    adjusted_amount_value = amount + {i}",
                      "    rounding_reference_value = adjusted_amount_value * 100",
                      "    x = rounding_reference_value // 100", line, *extra, "    return y", ""])


def plant(w: World, kind: str, i: int, rng: random.Random) -> dict:
    """One planted case: returns cl, fix, loci, logged_at, row_text and truth (None for no single introducer)."""
    f, cl = f"f{i}.py", f"CL-{9000 + i}"
    k = rng.randint(3, 9)
    w.commit(f"setup {i}", {f: body(i, "    y = x * 2" if kind != "NEAR_MISS" else f"    y = len('say \"{i}\"')")})
    row, loci, fix_files = "", [f], None
    if kind in ("CLEAN", "BULK", "DEFER", "DEFER_AND_ADD", "LATE", "MOVE"):
        files = {f: body(i, f"    y = x * {k} + {i}")}
        if kind == "BULK":
            files.update({f"bulk/b{i}_{j}.txt": f"{i}-{j}\n" for j in range(20)})
        truth = w.commit(f"feature {i}", files)
        if kind == "MOVE":
            g = f"g{i}.py"
            w.commit(f"move fn_{i} to its own module", {f: "", g: body(i, f"    y = x * {k} + {i}")})
            loci = [g]
        logged = w.log_now()
        if kind in ("DEFER", "DEFER_AND_ADD"):
            extra = ("    y = y - 1",) if kind == "DEFER_AND_ADD" else ()
            w.commit(f"keep the scaling as it is, pending {cl}", {f: body(i, f"    y = (x * {k}) + {i}", extra)})
        if kind == "LATE":
            w.commit(f"partial fix {i}", {f: body(i, f"    y = x * {k} + {i} - 1")})
        fix_files = {loci[0]: body(i, "    y = x * 2")}
    elif kind == "COSMETIC":
        truth = w.commit(f"feature {i}", {f: body(i, f"    y = len('{i}x') * x")})
        w.commit(f"tidy {i}", {f: body(i, f"    y = len(\"{i}x\") * x  # tidy")})
        logged = w.log_now()
        fix_files = {f: body(i, "    y = x * 2")}
    elif kind == "NEAR_MISS":
        truth = w.commit(f"change message {i}", {f: body(i, f"    y = len(\"say '{i}'\")")})
        logged = w.log_now()
        fix_files = {f: body(i, f"    y = len('say \"{i}\"')")}
    elif kind in ("NAMED", "TWO_AUTHOR"):
        a1 = w.commit(f"part one {i}", {f: body(i, f"    y = x * {k}")})
        w.commit(f"part two {i}", {f: body(i, f"    y = x * {k}", (f"    y = y + {i}",))})
        logged = w.log_now()
        truth = a1 if kind == "NAMED" else None
        if kind == "NAMED":
            row = f"introduced by {a1[:8]} (named in the row)"
        fix_files = {f: body(i, "    y = x * 2")}
    else:                                                       # pragma: no cover
        raise ValueError(kind)
    fix = w.commit(f"fix {cl}", fix_files)
    return {"cl": cl, "kind": kind, "fix": fix, "loci": loci, "logged_at": logged, "row_text": row,
            "truth": truth}


def score(cases, read):
    """(automatic attributions, correct ones) per kind for one method."""
    out = {}
    for c in cases:
        got = read(c)
        a = out.setdefault(c["kind"], {"auto": 0, "correct": 0, "n": 0})
        a["n"] += 1
        if got:
            a["auto"] += 1
            a["correct"] += int(c["truth"] is not None and got == c["truth"])
    return out


def simulate(seed: int, per_kind: int):
    rng = random.Random(seed)
    tmp = Path(tempfile.mkdtemp(prefix="szz_sim_"))
    try:
        w = World(tmp / "r")
        order = [k for k in KINDS for _ in range(per_kind)]
        rng.shuffle(order)
        cases = [plant(w, kind, i, rng) for i, kind in enumerate(order)]

        def as_built(c):
            parent = w.git(["rev-parse", c["fix"] + "^"])[1].strip()
            hc = RC.HistoryCase(cl=c["cl"], klass="K00", fix_commit=c["fix"], parent=parent,
                                where_module=c["loci"][0], loci=tuple(c["loci"]), pack="")
            r = RC.szz(hc, w.git)
            return r.candidates[0][0] if r.status == "SINGLE" else None

        robust_cache = {}

        def robust(c):
            r = RC.szz_robust(c["cl"], c["fix"], c["loci"], w.git, logged_at=c["logged_at"], row_text=c["row_text"], version=1)
            robust_cache[c["cl"]] = r
            return r.attributed

        s0, s1 = score(cases, as_built), score(cases, robust)
        excl = {}
        statuses = {}
        for c in cases:
            r = robust_cache[c["cl"]]
            statuses.setdefault(c["kind"], {}).setdefault(r.status, 0)
            statuses[c["kind"]][r.status] += 1
            if c["truth"] and any(e["sha"] == c["truth"] for e in r.excluded):
                excl[c["kind"]] = excl.get(c["kind"], 0) + 1
            if c["kind"] == "BULK" and not (r.status == "BULK_BLOCKED" and r.candidates
                                            and r.candidates[0]["sha"] == c["truth"]):
                excl["BULK_not_blocked_on_truth"] = excl.get("BULK_not_blocked_on_truth", 0) + 1
        return s0, s1, excl, statuses
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _pooled(s, kinds):
    auto = sum(s[k]["auto"] for k in kinds)
    corr = sum(s[k]["correct"] for k in kinds)
    return corr, auto


def real(per_case_out=None, version=1):
    """Both methods over the reviewer's real cases, against the hand-checks and the spot-check."""
    rec = json.loads((REPO / "artifacts" / "cl616_role_replays" / "reviewer_szz_cases_2026-11-11.json")
                     .read_text(encoding="utf-8"))
    from adaptive_apex.governance.vault_path import vault_root
    vault = str(vault_root())

    def git(a):
        r = subprocess.run(["git", *a], cwd=str(REPO), capture_output=True, text=True, encoding="utf-8",
                           errors="replace", env=scrubbed())
        return r.returncode, r.stdout
    reg = subprocess.run(["git", "-C", vault, "show", "HEAD:05-build/open-items.md"], capture_output=True,
                         text=True, encoding="utf-8", errors="replace", env=scrubbed()).stdout
    rows, wheres = {}, {}
    for line in reg.splitlines():
        m = RC._ROW.match(line)
        if m:
            cells = [c.strip() for c in line.strip().strip("|").split(" | ")]
            rows[m.group(1)] = " | ".join(cells[1:-1])          # the row without its id and Status cell
            wheres[m.group(1)] = tuple(RC._MODULE.findall(cells[2])) if len(cells) > 2 else ()
    out = []
    for c in rec["szz"]:
        if c["status"] == "NO_REMOVAL":
            continue
        r = subprocess.run(["git", "-C", vault, "log", "--reverse", "--format=%cI", "-S", f"| **{c['cl']}** |",
                            "--", "05-build/open-items.md"], capture_output=True, text=True, env=scrubbed())
        logged = (r.stdout.split() or [None])[0]
        rc, files = git(["show", "--name-only", "--format=", c["fix_commit"]])
        loci = [f for f in files.split() if f.endswith(".py") and not f.startswith("tests/")
                and f not in RC.BOOKKEEPING]
        rb = RC.szz_robust(c["cl"], c["fix_commit"], loci, git, logged_at=logged, row_text=rows.get(c["cl"], ""),
                           where=wheres.get(c["cl"], ()), version=version)
        hand = rec["hand_checks"].get(c["cl"])
        out.append({"cl": c["cl"], "fix_commit": c["fix_commit"], "logged_at": logged, "as_built": c["status"],
                    "as_built_top": (c["candidates"][0][0] if c["candidates"] else None),
                    "hand": (hand or {}).get("introducer") if hand is not None else "UNCHECKED",
                    "robust": rb.as_dict()})
    return out


def wilson_lower(k, n):
    return RC.wilson_lower(k, n) if n else 0.0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=6161)
    ap.add_argument("--per-kind", type=int, default=12)
    ap.add_argument("--no-real", action="store_true")
    a = ap.parse_args(argv)
    s0, s1, excl, statuses = simulate(a.seed, a.per_kind)
    single = [k for k in KINDS if k != "TWO_AUTHOR"]
    c1, n1 = _pooled(s1, KINDS)
    c0, n0 = _pooled(s0, KINDS)
    p1, p0 = (c1 / n1 if n1 else 0.0), (c0 / n0 if n0 else 0.0)
    lo1 = wilson_lower(c1, n1)
    se = math.sqrt((p1 * (1 - p1) / n1 if n1 else 0) + (p0 * (1 - p0) / n0 if n0 else 0)) or 1e-9
    res = {
        "S1": {"holds": p1 >= 0.95 and lo1 >= 0.90, "precision": round(p1, 4), "lower": round(lo1, 4),
               "correct": c1, "auto": n1},
        "S2": {"holds": (p1 - p0) > 4 * se, "robust": round(p1, 4), "as_built": round(p0, 4),
               "as_built_correct": c0, "as_built_auto": n0, "diff_over_se": round((p1 - p0) / se, 2)},
        "S3": {"holds": all(s1[k]["correct"] >= s0[k]["correct"] - 1 for k in single),
               "by_kind": {k: {"as_built": s0[k], "robust": s1[k]} for k in KINDS}},
        "S4": {"holds": s1["TWO_AUTHOR"]["auto"] == 0, "two_author_auto": s1["TWO_AUTHOR"]["auto"]},
        "S6": {"holds": all(v == 0 for k, v in excl.items() if k != "DEFER_AND_ADD"), "truth_excluded": excl,
               "robust_status_by_kind": statuses},
    }
    if not a.no_real:
        rr = real()
        by = {x["cl"]: x for x in rr}
        bad403 = (by.get("CL-403", {}).get("robust", {}).get("attributed") or "").startswith(SPOT_FAILED["CL-403"])
        spot_ok = all((by[cl]["robust"]["attributed"] or "").startswith(sha) or not by[cl]["robust"]["attributed"]
                       for cl, sha in SPOT.items() if cl in by)
        dis = []
        for x in rr:
            h, rb = x["hand"], x["robust"]
            if h in ("UNCHECKED",):
                continue
            att = rb["attributed"] or (rb["candidates"][0]["sha"] if rb["status"] in ("BULK_BLOCKED", "HAND_CHECK")
                                       and rb["candidates"] else None)
            if (h or None) != (att[:8] if att else None) and not (h and att and att.startswith(h)):
                dis.append({"cl": x["cl"], "hand": h, "robust_status": rb["status"],
                            "robust_top": att[:10] if att else None,
                            "excluded": [(e["sha"][:10], e["reason"]) for e in rb["excluded"]]})
        res["S5"] = {"holds": (not bad403) and spot_ok, "cl403_to_edd65fbd": bad403, "spot_three_ok": spot_ok,
                     "spot": {cl: by[cl]["robust"]["status"] + " " + str((by[cl]["robust"]["attributed"] or "")[:10])
                              for cl in list(SPOT) + list(SPOT_FAILED) if cl in by},
                     "hand_disagreements": dis, "n_real": len(rr),
                     "robust_status": dict(sorted({s: sum(1 for x in rr if x["robust"]["status"] == s)
                                                   for s in {x["robust"]["status"] for x in rr}}.items()))}
    ok = all(v["holds"] for v in res.values())
    for k in sorted(res):
        v = dict(res[k])
        holds = v.pop("holds")
        print(f"{k}: {'HOLDS' if holds else 'FAILS'}  {json.dumps(v, default=str)[:1500]}")
    if not os.environ.get("PYTEST_CURRENT_TEST"):
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps({"R24": R24, "seed": a.seed, "per_kind": a.per_kind, **res}, indent=1, default=str),
                     REPO / "artifacts" / "cl616_robust_szz" / f"mc_{a.seed}.json")
        if not a.no_real:
            write_record(json.dumps(rr, indent=1, default=str),
                         REPO / "artifacts" / "cl616_robust_szz" / f"real_{a.seed}.json")
    print("every clause HOLDS" if ok else "a clause FAILS")
    return 0 if ok else 1


if __name__ == "__main__":                                      # pragma: no cover
    raise SystemExit(main())

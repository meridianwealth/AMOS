r"""F119 / CL-426 gate — does the live-ready line move ONLY by a tested
fast-forward, and does an export refuse every commit the line did not
promote? ARCH-06 §28.A–28.C v1.7 (ledger addenda 929, 932); research note
`research/R-GIT-MULTI-AGENT-AND-LIVE-PROMOTION.md` §5 step 1, whose plants
this gate carries: a rewind of live-ready, a promotion of a FAIL commit, a tag
moved, a build from an unpromoted commit — each RED.

    py -3.14 scripts/mc_git_promotion.py              # fixed seeds
    py -3.14 scripts/mc_git_promotion.py --seed 99    # plus a fresh one
    py -3.14 scripts/mc_git_promotion.py --record     # the dated record

READ-ONLY on the estate: every world is a scratch repository in the system
temp folder with its own `data/governance/`, removed after. The record is
written only with --record, through `gate_report.write_record`.

ARMS
  WORLDS  per world: one to three legit promotions along a random history,
          then ONE scenario — a legit promotion (twin), a promotion of a
          commit whose record fails (an uncarried test, a failing gate, an
          absent lane, an unrecorded replay), a rewind to an older commit, a
          side branch, a record for other bytes, a carried set that GREW, a
          tag name already taken, and the export question asked of a commit
          moved onto the line by hand, of a promoted commit whose tag was
          deleted or re-pointed, and of a commit never promoted.
  D0      the same worlds read by the pre-fold estate: no line, every commit
          exportable (`tools/release.py build` named any commit).

INVARIANTS (fixed before the first run):
  P1 every plant is caught: a refused act moves neither the ref nor a tag and
     writes ONE row naming the clause; an export plant reads not promoted.
  P2 every twin is quiet: a legit promotion moves the ref by fast-forward,
     makes its tag and one PROMOTE row, and reads promoted.
  P3 the chain verifies VALID after every world.
  P4 D0 lets every export plant through (the cost of having no line).
  P5 the same seed twice gives the same counts.
  P6 arm R (CL-427, added before its first run): `HC.release.promotion` read
     the night of each world reads every act plant RED (the refused or failed
     attempt is the newest row: a RED day), the hand-moved ref and the deleted
     or re-pointed tag AMBER, and the never-promoted export and both twins
     GREEN.
"""
from __future__ import annotations

import argparse
import json
import random
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import gate_report, git_env  # noqa: E402
from adaptive_apex.governance import promotion as P        # noqa: E402
from adaptive_apex.health import release_promotion as RP   # noqa: E402

FIXED_SEEDS = (20261028, 426)
RECORD = REPO / "artifacts" / "mc_git_promotion" / "run_2026-10-28.json"
ACT_PLANTS = ("fail_test", "fail_gate", "absent_lane", "no_replay", "rewind", "side_branch",
              "other_bytes", "carried_grew", "tag_taken")
EXPORT_PLANTS = ("hand_moved", "tag_deleted", "tag_repointed", "never_promoted")
TWINS = ("legit", "legit_carried")
SCENARIOS = ACT_PLANTS + EXPORT_PLANTS + TWINS

#: R-24 (addendum 549): each plant MUST alarm, each twin MUST stay quiet.
R24 = {
    "red": ["a FAIL record, a rewind, a side branch, other bytes, a grown carried set and a taken tag "
            "each refuse the promotion and move nothing (P1)",
            "a hand-moved ref, a deleted or re-pointed tag and a never-promoted commit each read NOT "
            "promoted to the export (P1)"],
    "green": ["a legit promotion, with or without a carried failure, moves the line and reads promoted (P2)"],
    "same_path": "worlds read through promotion.promote and promotion.is_promoted, the functions "
                 "tools/promote.py and tools/release.py build call; D0 is the alternative, modelled",
    "seeds": {"fixed": [20261028, 426], "fresh": "--seed N, any integer"},   # == FIXED_SEEDS
}
assert list(FIXED_SEEDS) == R24["seeds"]["fixed"], "the R24 literal must name the fixed seeds"


def _g(repo, *a):
    # F118 / CL-627: the harness's OWN git (`git tag` exited 128 under close load), retried on a held file;
    # the promotion module under test (P) runs its own git, never through here
    return git_env.run_scratch(["git", "-C", str(repo), *a], text=True, check=True,
                               env=git_env.scratch_env(repo)).stdout.strip()


def _repo(base: Path) -> Path:
    r = base / "repo"
    r.mkdir(parents=True)
    _g(r, "init", "-q", "-b", "work")
    for k, v in (("user.name", "t"), ("user.email", "t@example.invalid"), ("commit.gpgsign", "false"),
                 ("tag.gpgsign", "false")):
        _g(r, "config", k, v)
    return r


def _commit(r: Path, n: int, carried=None) -> str:
    (r / "a.txt").write_text(f"{n}\n", encoding="utf-8")
    paths = ["a.txt"]
    if carried is not None:
        (r / "config").mkdir(exist_ok=True)
        (r / P.CARRIED_REL).write_text(json.dumps({"carried": carried}), encoding="utf-8")
        paths.append(P.CARRIED_REL)
    _g(r, "add", *paths)
    _g(r, "commit", "-q", "-m", f"c{n}")
    return _g(r, "rev-parse", "HEAD")


def _record(r, c, *, herm=(), mc="PASS", mc_failing=(), replay="RUN", lanes=("hermetic", "live")):
    def lane(f):
        return {"status": "RAN", "counts": {}, "not_passed": {n: {"outcome": "failed", "message": "x"} for n in f}}
    sealed = {"commit": c, "partition": {"ok": True},
              "lanes": {ln: lane(herm if ln == "hermetic" else ()) for ln in lanes}}
    carried, _ = P.read_carried(r, c)
    return P.gate_record(commit=c, tree=P.tree_of(r, c), base=None, sealed=sealed,
                         mc={"status": mc, "failing": list(mc_failing)}, replay={"status": replay},
                         carried=carried)


def world(rng: random.Random, scen: str, base: Path) -> dict:
    r = _repo(base)
    n = 0
    history = []
    for _ in range(rng.randint(2, 5)):
        n += 1
        history.append(_commit(r, n))
    day = 1
    promoted = []
    # only the FIRST promotion may seed the carried set (shrink-only, R-GIT-3)
    carried0 = [{"node": "t::old", "fault": "CL-1"}] if scen in ("carried_grew", "legit_carried") else None
    for _ in range(rng.randint(1, 3)):
        n += 1
        c = _commit(r, n, carried=carried0) if carried0 is not None else _commit(r, n)
        rec = _record(r, c, herm=["t::old"] if carried0 else ())
        out = P.promote(r, r, c, rec, on=f"2026-10-{day:02d}", session="s")
        assert out.status == P.PROMOTE, out.reasons
        promoted.append(c)
        day += 1
    tip0 = P.live_ready_tip(r)
    tags0 = P.tags(r)
    rows0 = len(P.read_acts(r)[0])
    on = f"2026-10-{day:02d}"
    res = {"scenario": scen, "act": None, "export": None, "d0_export": True}

    def act(c, rec):
        out = P.promote(r, r, c, rec, on=on, session="s")
        moved = P.live_ready_tip(r) != tip0
        new_tags = set(P.tags(r)) - set(tags0)
        rows = P.read_acts(r)[0]
        return {"status": out.status, "moved": moved, "new_tags": len(new_tags),
                "rows_added": len(rows) - rows0,
                "names_clause": all(x.startswith("REFUSED under ARCH-06 §28.A") for x in out.reasons),
                "ff": (not moved) or P.is_ancestor(r, tip0, P.live_ready_tip(r))}

    if scen in ("legit", "legit_carried"):
        n += 1
        c = _commit(r, n, carried=carried0) if carried0 else _commit(r, n)
        res["act"] = act(c, _record(r, c, herm=["t::old"] if carried0 else ()))
        res["export"] = P.is_promoted(r, r, c)[0]
    elif scen in ("fail_test", "fail_gate", "absent_lane", "no_replay"):
        n += 1
        c = _commit(r, n)
        kw = {"fail_test": {"herm": ["t::new"]}, "fail_gate": {"mc": "FAIL", "mc_failing": ["scripts/mc_x.py"]},
              "absent_lane": {"lanes": ("hermetic",)}, "no_replay": {"replay": "FAILED"}}[scen]
        res["act"] = act(c, _record(r, c, **kw))
        res["export"] = P.is_promoted(r, r, c)[0]
    elif scen == "rewind":
        c = rng.choice(history)
        res["act"] = act(c, _record(r, c))
    elif scen == "side_branch":
        _g(r, "checkout", "-q", "-b", "side", rng.choice(history))
        n += 1
        c = _commit(r, n)
        res["act"] = act(c, _record(r, c))
    elif scen == "other_bytes":
        n += 1
        c = _commit(r, n)
        n += 1
        c2 = _commit(r, n)
        res["act"] = act(c2, _record(r, c))
    elif scen == "carried_grew":
        n += 1
        c = _commit(r, n, carried=carried0 + [{"node": "t::new", "fault": "CL-2"}])
        res["act"] = act(c, _record(r, c, herm=["t::old", "t::new"]))
    elif scen == "tag_taken":
        n += 1
        c = _commit(r, n)
        _g(r, "tag", "-a", P.tag_name(c, on), c, "-m", "planted")
        tags0 = P.tags(r)
        res["act"] = act(c, _record(r, c))
    elif scen == "hand_moved":
        n += 1
        c = _commit(r, n)
        _g(r, "update-ref", P.LIVE_READY_REF, c)
        res["export"] = P.is_promoted(r, r, c)[0]
    elif scen == "tag_deleted":
        c = rng.choice(promoted)
        _g(r, "tag", "-d", [t for t, x in P.tags(r).items() if x == c][0])
        res["export"] = P.is_promoted(r, r, c)[0]
    elif scen == "tag_repointed":
        c = rng.choice(promoted)
        t = [t for t, x in P.tags(r).items() if x == c][0]
        other = rng.choice(history)
        _g(r, "tag", "-f", "-a", t, other, "-m", "moved")
        res["export"] = P.is_promoted(r, r, c)[0]
    elif scen == "never_promoted":
        res["export"] = P.is_promoted(r, r, rng.choice(history))[0]
    res["chain"] = P.read_acts(r)[1]["posture"]
    # arm R (CL-427): the nightly reader on the same world, the night of the act
    res["reader"] = RP.reading_for(str(r), str(r), run_on=on, health_root=str(base / "no-health"))[0]
    return res


#: arm R's truth: a refused or failed attempt is the newest row, so the night
#: is a RED day; a record past the tool reads AMBER; a clean world GREEN.
READER_TRUTH = {**{s: "RED" for s in ACT_PLANTS},
                "hand_moved": "AMBER", "tag_deleted": "AMBER", "tag_repointed": "AMBER",
                "never_promoted": "GREEN", "legit": "GREEN", "legit_carried": "GREEN"}


def judge(res: dict) -> list:
    """The misses of one world: empty when it reads as designed."""
    s, a, miss = res["scenario"], res["act"], []
    if res.get("reader") != READER_TRUTH[s]:
        miss.append(f"reader_{res.get('reader')}")
    if res["chain"] != "VALID":
        miss.append("chain_not_valid")
    if s in TWINS:
        if not (a["status"] == P.PROMOTE and a["moved"] and a["ff"] and a["new_tags"] == 1
                and a["rows_added"] == 1):
            miss.append("twin_not_promoted")
        if not res["export"]:
            miss.append("twin_not_exportable")
    elif s in ACT_PLANTS:
        if a["status"] == P.PROMOTE or a["moved"] or a["new_tags"] or a["rows_added"] != 1:
            miss.append("plant_let_through")
        if not a["names_clause"]:
            miss.append("refusal_names_no_clause")
        if res["export"]:
            miss.append("plant_exportable")
    elif s in EXPORT_PLANTS:
        if res["export"]:
            miss.append("export_plant_exportable")
    return miss


def run(seeds, worlds: int) -> dict:
    out, all_res = {}, {}
    for seed in seeds:
        rng = random.Random(seed)
        misses, per = Counter(), Counter()
        d0_through = Counter()
        rows = []
        for i in range(worlds):
            scen = SCENARIOS[i % len(SCENARIOS)]
            base = Path(tempfile.mkdtemp(prefix="mc-git-promotion-"))
            try:
                res = world(rng, scen, base)
            finally:
                shutil.rmtree(base, ignore_errors=True)
            per[scen] += 1
            for m in judge(res):
                misses[f"{m}:{scen}"] += 1
            if scen in EXPORT_PLANTS and res["d0_export"]:
                d0_through[scen] += 1
            rows.append({k: res[k] for k in ("scenario", "export")} | {"status": (res["act"] or {}).get("status")})
        out[seed] = {"worlds": worlds, "per_scenario": dict(per), "misses": dict(misses),
                     "d0_export_plants_through": dict(d0_through)}
        all_res[seed] = rows
    first = out[seeds[0]]
    again = run_once_counts(seeds[0], worlds)
    inv = {
        "P1 every plant is caught and names the clause": all(
            not any(k.split(":")[1] in ACT_PLANTS + EXPORT_PLANTS for k in t["misses"]) for t in out.values()),
        "P2 every twin promotes by fast-forward and reads promoted": all(
            not any(k.split(":")[1] in TWINS for k in t["misses"]) for t in out.values()),
        "P3 the chain verifies after every world": all(
            not any(k.startswith("chain_not_valid") for k in t["misses"]) for t in out.values()),
        "P4 D0 lets every export plant through": all(
            all(t["d0_export_plants_through"].get(s, 0) == t["per_scenario"].get(s, 0) > 0 for s in EXPORT_PLANTS)
            for t in out.values()),
        "P5 the same seed twice gives the same counts": again == (first["per_scenario"], first["misses"]),
        "P6 arm R: the nightly reader reads every plant RED or AMBER as designed and every twin GREEN": all(
            not any(k.startswith("reader_") for k in t["misses"]) for t in out.values()),
    }
    return {"gate": "mc_git_promotion", "seeds": list(seeds), "worlds_per_seed": worlds, "R24": R24,
            "invariants": inv, "worlds": out,
            "verdict": ("GREEN" if all(inv.values()) else "RED") + f" ({sum(inv.values())} of {len(inv)} invariants)"}


def run_once_counts(seed: int, worlds: int):
    rng = random.Random(seed)
    per, misses = Counter(), Counter()
    for i in range(worlds):
        scen = SCENARIOS[i % len(SCENARIOS)]
        base = Path(tempfile.mkdtemp(prefix="mc-git-promotion-"))
        try:
            res = world(rng, scen, base)
        finally:
            shutil.rmtree(base, ignore_errors=True)
        per[scen] += 1
        for m in judge(res):
            misses[f"{m}:{scen}"] += 1
    return dict(per), dict(misses)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--worlds", type=int, default=2 * len(SCENARIOS))
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args(argv)
    try:
        res = run(list(FIXED_SEEDS) + (a.seed or []), a.worlds)
    except git_env.ScratchGitError as e:   # F118 / CL-627: the harness failed, no check was decided
        from adaptive_apex.governance.release_gates import HARNESS_ERROR_RC
        print(str(e), flush=True)
        return HARNESS_ERROR_RC
    text = json.dumps(res, indent=1, default=str, ensure_ascii=False)
    print(text)
    if a.record:
        print(gate_report.write_record(text, RECORD))
    return 0 if res["verdict"].startswith("GREEN") else 1


if __name__ == "__main__":
    sys.exit(main())

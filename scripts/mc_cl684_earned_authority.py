"""MONTE CARLO gate for earned authority (F168 / CL-684, R-CL684-1).

    py -3.14 scripts/mc_cl684_earned_authority.py              # seeds 7, 11 and 684
    py -3.14 scripts/mc_cl684_earned_authority.py --seed N     # plus a fresh seed

THE POLICY SIMULATED, on the SHIPPED path (`governance/earned_authority`: `standing` decides eligibility,
`route` routes each later item, `audit_drawn` draws the audit, `graduated_standing` returns the class):
a class of decisions in which he truly redirects engineering's recommendation with probability p. Every
item reaches him until the class reads ELIGIBLE; then (worst case) he graduates it at once, and each later
item is routed: drawn for the audit -> asked (a redirect lands on the record and RETURNS the class);
not drawn -> engineering acts and reports after (an item he would have redirected is a LEAK).

p in {0, 0.02, 0.05, 0.10}: 0 is a class he never redirects; the measured whole-record redirect share is
4 of 111 = 0.036 (2026-11-17, `decisions_from_vault`). Answers he gives in a form the reader cannot class
(measured 18 of 111 = 0.16) are modelled as READ by a person before the bar is judged: the shipped reader
holds such a class at NEEDS_READING until then, which is the slower and safer side.

PLANTS (each must read RED):
  bar-20     the rejected alternative's count (the note's own error before the ruling): graduates a
             redirecting class more often than the ruled 30.
  no-audit   every item of a graduated class is acted on: a degraded class is never seen again, so its
             leaks grow with the horizon instead of being bounded.
  unread-as-accept   an answer the reader cannot class is counted an accept, and half of his redirects are
             phrased that way (a letter for a non-recommended option): a redirecting class graduates.

DECISION RULE (pre-registered, every seed):
  1. wrong graduation (p >= 0.05 graduates within the horizon) under SHIPPED <= the bar-20 plant's at every
     p > 0, and <= WRONG_MAX at p = 0.10;
  2. mean leaks before return under SHIPPED <= LEAK_MAX at every p > 0 (theory: (1-1/5)p / ((1/5)p) = 4,
     independent of p), and the no-audit plant's mean leaks >= 3x SHIPPED at p >= 0.05 (RED);
  3. the unread-as-accept plant's wrong graduation at p = 0.10 >= 2x SHIPPED (RED);
  4. a p = 0 class graduates under SHIPPED in >= 95% of worlds (the route is not a dead letter).

AMENDED AFTER THE FIRST RUN, 2026-11-17, and the first run is kept (research/R-CL684-earned-authority.md,
simulation leg): clause 2's "no-audit >= 3x SHIPPED at p >= 0.05" read RED at p = 0.05 on three of four seeds
(no-audit 9.1-10.2 against shipped 2.8-3.7, i.e. 2.6-2.9x). The cause is this gate's own horizon: a plant
that never returns the class leaks p x POST = 10 items at p = 0.05 and can reach no more, so the ratio is a
property of POST, not of the policy. What separates the plant from the shipped policy is that it NEVER
returns the class and its leaks grow with the horizon. Clause 2's plant leg now reads: at p >= 0.05 the
no-audit plant returns the class in 0% of graduated worlds AND its mean leaks reach >= 0.8 x p x POST; and
at p = 0.10 it still leaks >= 3x SHIPPED. The SHIPPED legs (the build's own) are unchanged.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import earned_authority as EA  # noqa: E402

ARTIFACT = REPO / "artifacts" / "mc_cl684_earned_authority.json"
SEEDS = (7, 11, 684)
PS = (0.0, 0.02, 0.05, 0.10)
WORLDS = 400
PRE = 120            # rulings available before graduation (about a quarter of the estate's ruled pace), a priori
POST = 200           # later items of a graduated class, a priori
#: Chosen a priori: the leak bound is the theory's 4 with one item of slack.
LEAK_MAX = 5.0
#: Chosen a priori: at most one redirecting (p = 0.10) class in ten graduates.
WRONG_MAX = 0.10
GOOD_MIN = 0.95
TEXT = "a fixture reader tidy"
UNREAD_SHARE = 18 / 111      # measured 2026-11-17 on the live register

#: R-24 (Hussain, 2026-10-03; ledger addendum 549).
R24 = {
    "red": [
        "bar-20: the rejected alternative's count graduates a redirecting class more often than 30",
        "no-audit: a graduated class is never asked again, so a degraded one leaks without bound",
        "unread-as-accept: an unclassable answer counted as an accept lets a redirecting class graduate",
    ],
    "green": "bar 30, zero changes, unread held until read, 1-in-5 audit, first change returns the class",
    "decision": "adopt iff wrong graduation <= bar-20 at every p>0 and <= WRONG_MAX at p=0.10; leaks <= LEAK_MAX; "
                "no-audit leaks >= 3x; unread-as-accept wrong >= 2x at p=0.10; a p=0 class graduates >= 95%",
}


def _spec(bar: int, one_in: int) -> EA.Spec:
    return EA.Spec(min_rulings=bar, changes_allowed=0, never=EA.RULED_NEVER, audit_one_in=one_in, salt="R-CL684-1",
                   graduated=(EA.Graduated(id="sim", halt_class=None, pattern="fixture reader", since="2000-01-02",
                                           ruled="sim"),))


def _words(rng, redirect: bool, unread_as_accept: bool) -> str:
    if redirect:
        return "a" if (unread_as_accept and rng.random() < 0.5) else "switch to option b"
    return "a" if rng.random() < UNREAD_SHARE and unread_as_accept else "yes"


def world(rng, p: float, policy: str, wid: int) -> dict:
    bar = 20 if policy == "bar-20" else 30
    one_in = 10 ** 9 if policy == "no-audit" else 5      # an audit that never draws
    spec = _spec(bar, one_in)
    uaa = policy == "unread-as-accept"
    pre = []
    graduated_at = None
    for i in range(PRE):
        red = rng.random() < p
        w = _words(rng, red, uaa)
        if uaa and w == "a":
            w = "yes"                                    # the plant: counted as an accept
        pre.append(EA.Decision(id=f"P{wid}-{i}", text=TEXT, his_words=w, day="2000-01-01"))
        st = next(s for s in EA.standing(pre, spec) if s.klass == EA.NONE_CLASS)
        if st.verdict == EA.ELIGIBLE:
            graduated_at = i + 1
            break
        if st.verdict == EA.NOT_ELIGIBLE:
            break
    if graduated_at is None:
        return {"graduated": False, "leaks": 0, "returned": False}
    post, leaks, returned = [], 0, False
    for j in range(POST):
        iid = f"W{wid}-{j}"
        how, _why = EA.route(iid, TEXT, one_way=False, spec=spec, decisions=post)
        red = rng.random() < p
        if how == "ask":
            if EA.graduated_standing(spec.graduated[0], post, spec).verdict == EA.RETURNED:
                returned = True
                break
            post.append(EA.Decision(id=iid, text=TEXT, his_words="switch to option b" if red else "yes",
                                    day="2000-01-03"))
        elif red:
            leaks += 1
    return {"graduated": True, "leaks": leaks, "returned": returned}


def run(seeds):
    res = {}
    for seed in seeds:
        res[seed] = {}
        for policy in ("shipped", "bar-20", "no-audit", "unread-as-accept"):
            res[seed][policy] = {}
            for k, p in enumerate(PS):
                rng = random.Random(seed * 100003 + k * 101 + len(policy))
                ws = [world(rng, p, policy, w) for w in range(WORLDS)]
                g = [w for w in ws if w["graduated"]]
                res[seed][policy][str(p)] = {
                    "graduated": len(g) / WORLDS,
                    "mean_leaks": (sum(w["leaks"] for w in g) / len(g)) if g else 0.0,
                    "returned": (sum(w["returned"] for w in g) / len(g)) if g else 0.0}
    return res


def verdict(res):
    fails = []
    for seed, r in res.items():
        s, b20, na, ua = r["shipped"], r["bar-20"], r["no-audit"], r["unread-as-accept"]
        for p in PS[1:]:
            k = str(p)
            if s[k]["graduated"] > b20[k]["graduated"]:
                fails.append(f"seed {seed} p {p}: shipped graduates {s[k]['graduated']:.3f} > bar-20 {b20[k]['graduated']:.3f}")
            if s[k]["mean_leaks"] > LEAK_MAX:
                fails.append(f"seed {seed} p {p}: shipped leaks {s[k]['mean_leaks']:.2f} > {LEAK_MAX}")
            if p >= 0.05 and (na[k]["returned"] > 0 or na[k]["mean_leaks"] < 0.8 * p * POST):
                fails.append(f"seed {seed} p {p}: no-audit plant NOT RED (returned {na[k]['returned']:.3f}, "
                             f"leaks {na[k]['mean_leaks']:.2f})")
            if p >= 0.10 and na[k]["mean_leaks"] < 3 * max(s[k]["mean_leaks"], 0.5):
                fails.append(f"seed {seed} p {p}: no-audit plant leaks NOT 3x ({na[k]['mean_leaks']:.2f})")
        if s["0.1"]["graduated"] > WRONG_MAX:
            fails.append(f"seed {seed}: shipped graduates a p=0.10 class {s['0.1']['graduated']:.3f}")
        if ua["0.1"]["graduated"] < 2 * max(s["0.1"]["graduated"], 0.01):
            fails.append(f"seed {seed}: unread-as-accept plant NOT RED ({ua['0.1']['graduated']:.3f})")
        if s["0.0"]["graduated"] < GOOD_MIN:
            fails.append(f"seed {seed}: a p=0 class graduates only {s['0.0']['graduated']:.3f}")
    return ("GREEN" if not fails else "RED"), fails


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append", default=[])
    a = ap.parse_args(argv)
    seeds = list(SEEDS) + a.seed
    res = run(seeds)
    v, fails = verdict(res)
    rec = {"gate": "mc_cl684_earned_authority", "seeds": seeds, "ps": list(PS), "worlds": WORLDS, "pre": PRE,
           "post": POST, "leak_max": LEAK_MAX, "wrong_max": WRONG_MAX, "unread_share": UNREAD_SHARE,
           "results": {str(k): v_ for k, v_ in res.items()}, "fails": fails, "verdict": v, "R24": R24}
    from adaptive_apex.governance import gate_report
    gate_report.write_record(json.dumps(rec, indent=1, default=str) + "\n", ARTIFACT)
    for seed, r in res.items():
        for policy, x in r.items():
            print(seed, policy, {p: {k: round(q, 3) for k, q in y.items()} for p, y in x.items()})
    for f in fails:
        print("FAIL", f)
    print(f"VERDICT {v}")
    return 0 if v == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())

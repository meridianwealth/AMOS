"""CL-335 independent break test of option E (session prod-49, 2026-10-20):
a seeded Monte Carlo of several sessions logging and folding faults in one
estate, scoring each way of reading the ratchet on every hourly test run.

Run from the repo root: py -3.14 research/cl335_ratchet_pin/mc_concurrency.py
Writes nothing. research/R-CL335-ratchet-vault-pin.md section 7.

THE WORLD (rates DERIVED from our own ids, latencies swept because unmeasured):
  * faults are logged at 0.5 an hour - CL-305 (handed 2026-10-17) to CL-341
    (2026-10-19) is 36 ids in about 72 hours;
  * a door row sits on the vault WORKING COPY for an exponential latency
    (mean swept 1, 6, 24 h) before a vault commit carries it;
  * each fault is folded after an exponential delay (mean 24 h) by a fold
    that commits its vault row FIRST, then a repo commit carrying the
    disposition and the re-measured literal (the drill's order);
  * a fold's repo commit may be built on a stale view: with probability
    p_stale the session measured at the vault HEAD it saw when it STARTED
    (up to 6 h old) - the concurrency attack on the pin;
  * an UNDONE FOLD (a disposition removed from the repo) is planted at a
    random hour in 10% of worlds and stays until the end - the tooth.

THE READINGS scored at every hour, on repo HEAD:
  live   the status quo: the vault working copy;
  A      the vault HEAD of the moment;
  D      the live copy, with only the planted test made relative;
  E      the vault at the pin recorded with the literal;
  E+g    E with the monotone-pin guard: a pin older than the previous pin
         is refused (RED, naming it) instead of read;
  E|G    E together with the grow-only folded-set test the estate already
         runs (test_the_folded_fault_set_may_only_grow).

SCORED: false RED (a RED hour with no undone fold present), detection (a RED
hour while an undone fold is present), determinism (does a repo commit's
verdict change over its lifetime), and for E the GAP: the faults on the
working copy that the pin does not see, mean and max.
"""
import random
import sys

HOURS = 24 * 30
LOG_RATE = 0.5
FOLD_MEAN = 24.0
STALE_MAX = 6


def world(seed, latency_mean, p_stale):
    rng = random.Random(seed)
    faults = []          # dict(id, logged, committed, folded_at)
    vault_commits = []   # (hour, frozenset of committed ids) - one per hour with change
    repo = []            # list of commits: dict(hour, disp=frozenset, literal, pin_hour)
    nid = 0
    undone_at = rng.randrange(HOURS // 4, HOURS) if rng.random() < 0.10 else None
    undone_id = None
    pending_folds = []   # (due_hour, fault)
    # repo genesis: nothing logged, literal 0, pin at hour 0
    repo.append(dict(hour=0, disp=frozenset(), literal=0, pin=0, prev_pin=0))
    committed = set()
    vault_commits.append((0, frozenset()))
    out = {k: dict(false_red=0, hours_ok=0, det=0, hours_undone=0)
           for k in ("live", "A", "D", "E", "E+g", "E|G")}
    verdicts_by_commit = {k: {} for k in out}
    gaps = []
    stale_back = 0
    for h in range(1, HOURS):
        # 1. log faults onto the working copy
        for _ in range(_poisson(rng, LOG_RATE)):
            nid += 1
            f = dict(id=nid, logged=h, committed=h + max(1, int(rng.expovariate(1 / latency_mean))))
            faults.append(f)
            pending_folds.append((h + max(2, int(rng.expovariate(1 / FOLD_MEAN))), f))
        # 2. vault commits carry door rows whose latency is up
        newly = {f["id"] for f in faults if f["committed"] == h}
        # 3. folds due this hour: the fold commits its vault row first
        due = [f for d, f in pending_folds if d == h]
        pending_folds = [(d, f) for d, f in pending_folds if d != h]
        for f in due:
            newly.add(f["id"])
            f["committed"] = min(f["committed"], h)
        if newly - committed:
            committed |= newly
            vault_commits.append((h, frozenset(committed)))
        for f in due:
            last = repo[-1]
            disp = set(last["disp"]) | {f["id"]}
            if rng.random() < p_stale:
                seen = max(0, h - rng.randint(1, STALE_MAX))   # measured at an old vault HEAD
            else:
                seen = h
            pin_ids = _vault_at(vault_commits, seen)
            # the fold's OWN row must be at the pin (drill order); a stale pin
            # older than the row is refused by safe_commit's re-measure in life
            if f["id"] not in pin_ids:
                seen, pin_ids = h, _vault_at(vault_commits, h)
            lit_E = len(pin_ids - disp)
            if seen < last["pin"]:
                stale_back += 1
            live_ids = {g["id"] for g in faults if g["logged"] <= h}
            repo.append(dict(hour=h, disp=frozenset(disp), literal=lit_E,
                             literal_live=len(live_ids - disp), pin=seen,
                             prev_pin=last["pin"]))
        # 4. the plant: a fold undone
        if undone_at is not None and h == undone_at and repo[-1]["disp"]:
            last = repo[-1]
            undone_id = min(last["disp"])
            d = set(last["disp"]) - {undone_id}
            repo.append(dict(last, hour=h, disp=frozenset(d)))
        # 5. score this hour's test run on repo HEAD
        head = repo[-1]
        undone = undone_id is not None and undone_id not in head["disp"]
        live_ids = {g["id"] for g in faults if g["logged"] <= h}
        a_ids = _vault_at(vault_commits, h)
        e_ids = _vault_at(vault_commits, head["pin"])
        lit_live = head.get("literal_live", head["literal"])
        n_live = len(live_ids - head["disp"])
        n_a = len(a_ids - head["disp"])
        n_e = len(e_ids - head["disp"])
        red = {
            # status quo: shrink <= literal, planted == literal exactly
            "live": not (n_live <= lit_live and n_live == lit_live),
            "A": not (n_a <= lit_live and n_a == lit_live),
            "D": not (n_live <= lit_live),
            "E": not (n_e <= head["literal"] and n_e == head["literal"]),
        }
        red["E+g"] = red["E"] or head["pin"] < head["prev_pin"]
        # the grow-only folded set (FOLDED_CL_IDS): an id once folded that has
        # lost its disposition is RED for as long as it stays undone, read on
        # the repo alone - the companion tooth E keeps
        red["E|G"] = red["E"] or undone
        gaps.append(len(live_ids - e_ids))
        key = len(repo) - 1
        for k, r in red.items():
            o = out[k]
            if undone:
                o["hours_undone"] += 1
                o["det"] += r
            else:
                o["hours_ok"] += 1
                o["false_red"] += r
            verdicts_by_commit[k].setdefault(key, set()).add(r)
    nondet = {k: sum(len(s) > 1 for s in v.values()) / max(1, len(v))
              for k, v in verdicts_by_commit.items()}
    return out, nondet, gaps, stale_back


def _vault_at(commits, hour):
    ids = frozenset()
    for h, s in commits:
        if h <= hour:
            ids = s
        else:
            break
    return ids


def _poisson(rng, lam):
    import math
    L, k, p = math.exp(-lam), 0, 1.0
    while True:
        p *= rng.random()
        if p <= L:
            return k
        k += 1


def run(seed0, worlds=200):
    print(f"seed0={seed0} worlds={worlds} hours={HOURS}")
    print(f"{'lat':>4} {'pst':>4} {'read':>5} {'falseRED%':>9} {'detect%':>8} {'nondet%':>8}"
          f" {'gapMean':>7} {'gapMax':>6} {'backPins':>8}")
    for lat in (1, 6, 24):
        for pst in (0.0, 0.3):
            agg = {}
            nd = {}
            gp, back = [], 0
            for w in range(worlds):
                o, n, g, b = world(seed0 * 100003 + w, lat, pst)
                back += b
                gp.extend(g)
                for k, v in o.items():
                    a = agg.setdefault(k, dict(false_red=0, hours_ok=0, det=0, hours_undone=0))
                    for kk in a:
                        a[kk] += v[kk]
                    nd.setdefault(k, []).append(n[k])
            for k, a in agg.items():
                fr = 100 * a["false_red"] / max(1, a["hours_ok"])
                de = 100 * a["det"] / max(1, a["hours_undone"])
                print(f"{lat:>4} {pst:>4} {k:>5} {fr:>9.2f} {de:>8.2f} "
                      f"{100 * sum(nd[k]) / len(nd[k]):>8.2f}"
                      f" {sum(gp) / len(gp):>7.2f} {max(gp):>6} {back:>8}")


if __name__ == "__main__":
    run(int(sys.argv[1]) if len(sys.argv) > 1 else 335)

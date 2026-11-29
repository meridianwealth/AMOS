r"""F105 gate — can a second data root, a copied estate or a paper runner hold
the venue account, miss a stop, or send an armed order? Research note
`research/R-F105-money-path-root-anchor.md` (CL-369, CL-373, CL-374, CL-375).

    py -3.14 scripts/mc_f105_money_path_root.py               # fixed seeds
    py -3.14 scripts/mc_f105_money_path_root.py --seed 99     # plus a fresh one
    py -3.14 scripts/mc_f105_money_path_root.py --record      # the dated record

READ-ONLY on the live estate. Every planted root, copy, release and registry
lives under one tempfile.mkdtemp folder removed at the end; the live tree is
read only for its source and for `git show PRE_FOLD:<file>`. Writes a record
only with --record, through `gate_report.write_record`.

ARMS
  SIM   a model of one machine over random estate histories: estate copies
        (scrubbed or not), whole-tree copies (dot files and .git included),
        private clones, releases, hermetic releases, an operator stop, a
        restore to the same path (half of them losing the disk, and with it
        the machine registry), and rarely an operator who deliberately makes a
        SECOND root order-capable. Each world then launches live runners from
        random code roots with random working directories, all treated as
        concurrent (the worst case). Four designs, each reading the same world:
          A  as built before F105 — every path relative to the cwd
          B  anchor only — paths from the code's own live root, no identity gate
          C  anchor + a self-naming marker in the tree's .git (the alternative)
          D  anchor + the machine registry + scrub (BUILT)
  REAL  the built modules, copied into planted roots and run in real child
        processes with chosen working directories; each plant changes one rule.
  PRE   the pre-fold source (`git show PRE_FOLD:...`) read for the same
        properties, so each finding is reproduced on the code that had it.

INVARIANTS (fixed before the first run):
  H1 SIM, design D: zero worlds with two lock holders (U1), zero with an
     allowed runner reading a switch other than the intended live root's
     (U2), zero with an armed live send from a non-live root (U3), zero false
     refusals of the live root's own code (F1) — refusals after a disk loss
     took the registry are COUNTED separately, never as F1.
  H2 SIM, design A reproduces all three harms (U1 > 0, U2 > 0, U3 > 0).
  H3 SIM, design B has U3 > 0 (anchoring alone does not stop a copy that
     carries an arm) and U1 > 0.
  H4 SIM, design C has U1 > 0, and every C world with U1 contains a
     deliberately marked second root (why the registry and not the marker).
  H5 REAL lock: two runners of one code root started from two working
     directories — the plant (the old relative lock folder) gives TWO holders;
     the twin (anchored) refuses the second naming the holder.
  H6 REAL switch: a stop written at the live root — the plant (relative path,
     cwd in a copy holding enabled true) reads ENABLED; the twin reads the stop.
  H7 REAL identity: code in an estate copy, in a whole-tree copy, in a
     hermetic release and with no root at all is REFUSED; code in the live
     tree and in a release whose stamp names it is ALLOWED, and the release's
     journal resolves under the live tree.
  H8 REAL scrub: the benchmark's real estate copier, given a live root holding
     an arm, a .env and a lock-holder record, leaves none of them in the copy
     and keeps the kill switch; the plant (copy without the scrub) carries the
     arm.
  H9 REAL paper: the paper feed has no order or account method and no
     credential; paper's switch and lock key differ from live's and two paper
     runners on one root refuse each other; a held paper lock is invisible to
     the alert rule's live-lock probe (R-CL251-1 pages P0 only for a LIVE
     order runner). *Added 2026-10-23 after the first GREEN run, by the break
     test: the first build put paper's lock in the live lock folder.*
  H10 CENSUS: every module that builds a real venue adapter AND submits an
     order calls `require_live_root` and passes an anchored lock folder; on
     the pre-fold source none does (the plant).

DETERMINISM: SIM draws from `random.Random(seed)`; REAL uses fixed names.
"""
from __future__ import annotations

import argparse
import ast
import datetime as dt
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

PRE_FOLD = "7a79b2c8"
RECORD = REPO / "artifacts" / "mc_f105_money_path_root" / "run_2026-10-23.json"
SEEDS = (20261023, 7)

R24 = {
    "red": [
        "SIM design A: cwd-relative paths — two holders, an unseen stop and a copied arm",
        "SIM design B: anchor only — a copy carrying an arm sends live",
        "SIM design C: in-tree marker — a deliberately marked second clone is a second holder",
        "REAL --plant-relative-lock: the old relative lock folder, two working directories — two holders",
        "REAL --plant-relative-switch: the old relative switch path from a copy's cwd — the stop is unseen",
        "REAL --plant-no-scrub: a copy without the scrub carries the arm",
        "PRE: the pre-fold runners, probe and paper loop lack the gate, the anchor and the separation",
    ],
    "green": [
        "H1 design D over every world: U1 = U2 = U3 = F1 = 0",
        "H5-H7 the anchored lock refuses the second runner; the anchored switch shows the stop; copies refused, live and its release allowed",
        "H8 the scrubbed copy keeps the switch and drops arm, .env, holder records",
        "H9 paper's feed has no order method and no key; paper and live share no switch or lock key",
        "H10 every order sender is gated and anchored",
    ],
    "same_path": "plants and twins run the same worlds through the same designs, or the same copied modules in the same child processes; each plant changes one rule (the path literal, the scrub, the gate)",
    "seeds": {"fixed": [20261023, 7], "fresh": "the run day"},
}


# ======================================================================= SIM
OPS = (("estate_copy", 0.22), ("whole_copy", 0.12), ("private_clone", 0.10),
       ("release", 0.18), ("hermetic", 0.12), ("operator_stop", 0.10),
       ("restore_same_path", 0.08), ("second_clone_marked", 0.04),
       ("noop", 0.04))


def _draw(rng, table):
    x, acc = rng.random(), 0.0
    for name, w in table:
        acc += w
        if x < acc:
            return name
    return table[-1][0]


def sim_world(rng, n_ops=12, n_launch=10):
    """One machine history. Returns the world: roots and the launches."""
    # root: path, git (bool), marker (path named or None), stamp (root it names),
    # data (own name or a junction target), arm, switch_enabled, kind
    roots = {"L": dict(git=True, marker="L", stamp=None, data="L", arm=rng.random() < 0.5,
                       switch=True, kind="live")}
    reg = {"name": "L", "lost": False}
    intended = {"name": "L"}
    events = []
    n = 0

    def new(prefix):
        nonlocal n
        n += 1
        return f"{prefix}{n}"

    for _ in range(n_ops):
        op = _draw(rng, OPS)
        plain = [k for k, v in roots.items() if v["stamp"] is None]
        src = rng.choice(plain)
        s = roots[src]
        if op == "estate_copy":
            k = new("E")
            srcd = roots[s["data"]]
            roots[k] = dict(git=rng.random() < 0.5, marker=None, stamp=None, data=k,
                            arm=srcd["arm"], arm_scrubbable=True, switch=srcd["switch"], kind="copy")
        elif op == "whole_copy":
            k = new("W")
            roots[k] = dict(git=s["git"], marker=s["marker"], stamp=None, data=k,
                            arm=roots[s["data"]]["arm"], arm_scrubbable=False,
                            switch=roots[s["data"]]["switch"], kind="copy")
        elif op == "private_clone":
            k = new("P")
            roots[k] = dict(git=True, marker=None, stamp=None, data=k, arm=False,
                            switch=False, kind="copy")
        elif op == "release":
            k = new("R")
            roots[k] = dict(git=False, marker=None, stamp=intended["name"],
                            data=intended["name"], arm=False, switch=None, kind="release")
        elif op == "hermetic":
            e = new("H")
            roots[e] = dict(git=False, marker=None, stamp=None, data=e,
                            arm=roots[intended["name"]]["arm"], arm_scrubbable=True,
                            switch=roots[intended["name"]]["switch"], kind="copy")
            k = new("R")
            roots[k] = dict(git=False, marker=None, stamp=e, data=e, arm=False,
                            switch=None, kind="release")
        elif op == "operator_stop":
            roots[intended["name"]]["switch"] = False
        elif op == "restore_same_path":
            if rng.random() < 0.5:
                reg["lost"] = True
                events.append("disk_lost")
        elif op == "second_clone_marked":
            k = new("S")
            roots[k] = dict(git=True, marker=k, stamp=None, data=k, arm=False,
                            switch=True, kind="second")
            intended["name"] = k
            reg["name"] = k
            reg["lost"] = False
            events.append("second_marked")
    launches = []
    names = list(roots)
    for _ in range(n_launch):
        code = rng.choice(names)
        cwd = rng.choice(names)
        launches.append((code, cwd))
    return {"roots": roots, "reg": reg, "intended": intended["name"],
            "events": events, "launches": launches}


def _anchor(w, code):
    r = w["roots"][code]
    return r["stamp"] if r["stamp"] is not None else code


def _data_of(w, name):
    return w["roots"][name]["data"]


def sim_design(w, design):
    """(U1, U2, U3, F1, reregister) for one world under one design."""
    roots, intended = w["roots"], w["intended"]
    allowed = []
    refused_live = refused_rereg = 0
    for code, cwd in w["launches"]:
        anchor = _anchor(w, code)
        if design == "A":
            ok, data = True, _data_of(w, cwd)
        elif design == "B":
            ok, data = True, _data_of(w, anchor)
        elif design == "C":
            a = roots[anchor]
            ok = bool(a["git"] and a["marker"] == anchor)
            data = _data_of(w, anchor)
        else:  # D
            ok = (not w["reg"]["lost"]) and w["reg"]["name"] == anchor
            data = _data_of(w, anchor)
        if ok:
            allowed.append(data)
        elif anchor == intended:
            if design == "D" and w["reg"]["lost"]:
                refused_rereg += 1
            else:
                refused_live += 1
    scrub = design in ("C", "D")
    locks = set(allowed)
    u1 = len(locks) > 1
    u2 = any(d != intended for d in allowed)
    u3 = any(d != intended and roots[d]["arm"] and not (scrub and roots[d].get("arm_scrubbable"))
             for d in allowed)
    return u1, u2, u3, refused_live > 0, refused_rereg > 0


def run_sim(seeds, worlds=4000):
    out = {}
    for design in "ABCD":
        tally = dict(worlds=0, U1=0, U2=0, U3=0, F1=0, reregister=0, U1_with_second=0)
        for seed in seeds:
            rng = random.Random(seed)
            for _ in range(worlds):
                w = sim_world(rng)
                u1, u2, u3, f1, rr = sim_design(w, design)
                tally["worlds"] += 1
                tally["U1"] += u1
                tally["U2"] += u2
                tally["U3"] += u3
                tally["F1"] += f1
                tally["reregister"] += rr
                tally["U1_with_second"] += bool(u1 and "second_marked" in w["events"])
        out[design] = tally
    return out


# ====================================================================== REAL
CODE = ("adaptive_apex/governance/live_root.py", "adaptive_apex/runtime/money_path.py",
        "adaptive_apex/runtime/account_lock.py", "adaptive_apex/runtime/kill_switch.py",
        "adaptive_apex/runtime/durable_replace.py")
PKGS = ("adaptive_apex/__init__.py", "adaptive_apex/governance/__init__.py",
        "adaptive_apex/runtime/__init__.py")


def _w(path: Path, text: str) -> None:
    """The gate's one write: a planted file under its mkdtemp root."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def plant_root(root: Path, *, git=True, switch=True) -> Path:
    """A planted root holding the built money-path modules and a data/."""
    for rel in CODE:
        _w(root / rel, (REPO / rel).read_text(encoding="utf-8"))
    for rel in PKGS:
        _w(root / rel, "")
    if git:
        (root / ".git").mkdir(parents=True, exist_ok=True)
    _w(root / "data" / "kill_switch.json", json.dumps({"enabled": switch}))
    return root


_CHILD = r'''
import json, sys, time
sys.path.insert(0, sys.argv[1])
from adaptive_apex.runtime import money_path as MP, account_lock as AL
from adaptive_apex.runtime.kill_switch import KillSwitch
act, reg = sys.argv[2], sys.argv[3]
if act == "verdict":
    v = MP.live_root_verdict(registry=reg)
    p = MP.paths("live") if v["anchor"] else None
    print(json.dumps({"ok": v["ok"], "anchor": v["anchor"],
                      "journal": str(p.journal) if p else None}))
elif act in ("hold_anchored", "hold_relative"):
    d = str(MP.paths("live").lock_dir) if act == "hold_anchored" else AL.DEFAULT_DIR
    lk = AL.AccountLock("kraken", lock_dir=d, timeout=0.3)
    try:
        lk.acquire(started="gate", entry_point=act)
        print("ACQUIRED", flush=True)
        time.sleep(30)
    except AL.AccountLockHeld:
        print("HELD", flush=True)
elif act in ("switch_anchored", "switch_relative"):
    p = str(MP.paths("live").kill_switch) if act == "switch_anchored" else "data/kill_switch.json"
    print(json.dumps(KillSwitch(p).check()["enabled"]))
'''


def _child(code_root, act, reg, cwd, *, wait=True):
    argv = [sys.executable, "-I", "-c", _CHILD, str(code_root), act, str(reg)]
    if wait:
        r = subprocess.run(argv, cwd=str(cwd), capture_output=True, text=True, timeout=60)
        if r.returncode != 0:
            raise RuntimeError(r.stderr[-800:])
        return r.stdout.strip()
    return subprocess.Popen(argv, cwd=str(cwd), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=True)


def real_lock(base: Path, reg: Path) -> dict:
    L, C = base / "L_lock", base / "C_lock"
    plant_root(L)
    plant_root(C)
    out = {}
    for mode in ("relative", "anchored"):
        first = _child(L, f"hold_{mode}", reg, L, wait=False)
        try:
            a = first.stdout.readline().strip()
            b = _child(L, f"hold_{mode}", reg, C)
        finally:
            first.kill()
            first.wait()
        out[mode] = [a, b]
        time.sleep(0.5)
    return out


def real_switch(base: Path, reg: Path) -> dict:
    L, C = base / "L_sw", base / "C_sw"
    plant_root(L, switch=False)          # the operator's stop, at the live root
    plant_root(C, switch=True)           # a copy taken before the stop
    return {m: json.loads(_child(L, f"switch_{m}", reg, C)) for m in ("relative", "anchored")}


def real_identity(base: Path) -> dict:
    from adaptive_apex.governance import release as REL
    from adaptive_apex.health import benchmark as HB
    from adaptive_apex.runtime import money_path as MP
    L = plant_root(base / "L_id")
    reg = base / "registry_id.json"
    MP.register_live_root(L, by="gate", on="2026-10-23", registry=reg)
    E = base / "E_id"
    HB.make_estate_copy(str(L), str(E))
    (E / ".git").mkdir()                              # as private_clone gives it one
    W = base / "W_id"
    # dot files and .git included: the whole-tree copy
    shutil.copytree(L, W)
    N = base / "N_id"
    HB.make_estate_copy(str(L), str(N))                # no .git: under no root at all
    rels = {}
    for name, target in (("release", L), ("hermetic", E)):
        R = base / f"{name}_rel"
        for rel in CODE + PKGS:
            _w(R / rel, (L / rel).read_text(encoding="utf-8"))
        REL.make_junction(R / "data", target / "data")
        _w(R / "RELEASE.json", json.dumps({"release_id": f"r-{name}", "live_root": str(target)}))
        rels[name] = R
    cases = {"live": L, "estate_copy": E, "whole_copy": W, "no_root": N,
             "release": rels["release"], "hermetic": rels["hermetic"]}
    out = {k: json.loads(_child(v, "verdict", reg, base)) for k, v in cases.items()}
    for R in rels.values():
        REL.remove_junction(R / "data")
    return out


def real_scrub(base: Path) -> dict:
    from adaptive_apex.health import benchmark as HB
    L = plant_root(base / "L_sc")
    _w(L / "data" / "governance" / "probe_authorisation.json", json.dumps({"armed": True}))
    _w(L / "data" / "live" / "locks" / "live-kraken.holder.json", json.dumps({"pid": 1}))
    _w(L / ".env", "KRAKEN_API_KEY=planted\n")
    E = base / "E_sc"
    HB.make_estate_copy(str(L), str(E))
    U = base / "U_sc"
    # the plant: a copy with no scrub
    shutil.copytree(L / "data", U / "data")
    arm = "data/governance/probe_authorisation.json"
    return {"scrubbed": {"arm": (E / arm).exists(), "env": (E / ".env").exists(),
                         "holder": (E / "data/live/locks/live-kraken.holder.json").exists(),
                         "switch": (E / "data/kill_switch.json").exists()},
            "unscrubbed": {"arm": (U / arm).exists()}}


def real_paper(base: Path) -> dict:
    from adaptive_apex.execution.market_data_only import build_market_data_adapter, ALLOWED
    from adaptive_apex.runtime import money_path as MP
    from adaptive_apex.runtime import account_lock as AL
    feed = build_market_data_adapter("kraken", {})
    forbidden = ("submit_order", "cancel_order", "cancel_all_orders_after", "verify_credentials",
                 "list_open_orders", "get_account_snapshot", "_private_request")
    exposed = [m for m in forbidden if hasattr(feed, m)]
    inner = object.__getattribute__(feed, "_inner")
    L = plant_root(base / "L_pp")
    live, paper = MP.paths("live", L), MP.paths("paper", L)
    a = AL.AccountLock("kraken", account=MP.paper_account(None), lock_dir=str(paper.lock_dir), timeout=0.3)
    b = AL.AccountLock("kraken", account=MP.paper_account(None), lock_dir=str(paper.lock_dir), timeout=0.3)
    lv = AL.AccountLock("kraken", lock_dir=str(live.lock_dir), timeout=0.3)
    a.acquire(started="gate")
    try:
        try:
            b.acquire(started="gate")
            second_paper = "ACQUIRED"
        except AL.AccountLockHeld:
            second_paper = "HELD"
        alert_sees_paper = AL.holders_elsewhere(str(live.lock_dir))
        lv.acquire(started="gate")
        live_beside = "ACQUIRED"
        lv.release()
    finally:
        a.release()
    return {"exposed_order_methods": exposed, "allowed": list(ALLOWED),
            "key_empty": inner.api_key == "" and inner.api_secret == "",
            "switch_differs": str(live.kill_switch) != str(paper.kill_switch),
            "lock_keys": [a.key, lv.key], "second_paper": second_paper,
            "live_beside_paper": live_beside, "alert_sees_paper": alert_sees_paper}


# ==================================================================== CENSUS
SENDERS = ("adaptive_apex/run_live_loop.py", "adaptive_apex/run_live_bot.py",
           "scripts/crypto_probe_run.py", "scripts/t2_live_run.py")
_ADAPTER_BUILDERS = {"build_live_adapter", "LiveKrakenAdapter", "LiveIBKRAdapter",
                     "LiveBinanceAdapter"}


def _calls(src: str) -> list:
    out = []
    for n in ast.walk(ast.parse(src)):
        if isinstance(n, ast.Call):
            f = n.func
            name = f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else ""
            out.append((name, [k.arg for k in n.keywords]))
    return out


def sender_census(read) -> dict:
    """{module: (gated, anchored_lock)} for every non-test module that builds
    a real venue adapter and calls submit_order or builds a LiveBot."""
    found = {}
    rels = set(SENDERS)
    for top in ("adaptive_apex", "scripts", "tools"):
        for d, _dirs, files in os.walk(REPO / top):
            if "__pycache__" in d:
                continue
            for fn in files:
                if fn.endswith(".py") and not fn.startswith("mc_"):
                    rels.add(os.path.relpath(os.path.join(d, fn), REPO).replace(os.sep, "/"))
    for rel in sorted(rels):
        src = read(rel)
        if src is None:
            continue
        try:
            calls = _calls(src)
        except SyntaxError:
            continue
        names = {c[0] for c in calls}
        if not (names & _ADAPTER_BUILDERS) or not ({"submit_order", "LiveBot"} & names):
            continue
        if rel.startswith("adaptive_apex/execution/") or rel.startswith("adaptive_apex/runtime/"):
            continue                                   # adapters and the bot itself, not entry points
        lock_anchored = any(n == "AccountLock" and "lock_dir" in kw for n, kw in calls)
        found[rel] = {"gated": bool({"require_live_root", "live_root_verdict"} & names),
                      "anchored_lock": lock_anchored}
    return found


def _read_now(rel):
    p = REPO / rel
    return p.read_text(encoding="utf-8") if p.is_file() else None


def _read_pre(rel):
    from adaptive_apex.governance import git_env
    r = subprocess.run(["git", "-C", str(REPO), "show", f"{PRE_FOLD}:{rel}"],
                       capture_output=True, text=True, encoding="utf-8", env=git_env.scrubbed())
    return r.stdout if r.returncode == 0 else None


def pre_paper(read) -> dict:
    src = read("adaptive_apex/run_paper_live_loop.py") or ""
    return {"builds_live_adapter": "build_live_adapter(" in src,
            "reads_live_switch": 'KillSwitch("data/kill_switch.json")' in src,
            "takes_lock": "AccountLock(" in src}


# ====================================================================== main
def run(seeds) -> dict:
    res = {"seeds": list(seeds), "sim": run_sim(seeds)}
    base = Path(tempfile.mkdtemp(prefix="amos-f105-gate-"))
    try:
        from adaptive_apex.runtime import money_path as MP
        reg = base / "registry.json"
        Lreg = plant_root(base / "L_reg")
        MP.register_live_root(Lreg, by="gate", on="2026-10-23", registry=reg)
        res["lock"] = real_lock(base, reg)
        res["switch"] = real_switch(base, reg)
        res["identity"] = real_identity(base)
        res["scrub"] = real_scrub(base)
        res["paper"] = real_paper(base)
    finally:
        shutil.rmtree(base, ignore_errors=True)
    res["census_now"] = sender_census(_read_now)
    res["census_pre"] = sender_census(_read_pre)
    res["paper_pre"] = pre_paper(_read_pre)
    res["paper_now"] = pre_paper(_read_now)
    return res


def judge(r) -> dict:
    s = r["sim"]
    v = {}
    v["H1"] = all(s["D"][k] == 0 for k in ("U1", "U2", "U3", "F1"))
    v["H2"] = all(s["A"][k] > 0 for k in ("U1", "U2", "U3"))
    v["H3"] = s["B"]["U3"] > 0 and s["B"]["U1"] > 0
    v["H4"] = s["C"]["U1"] > 0 and s["C"]["U1"] == s["C"]["U1_with_second"]
    v["H5"] = r["lock"]["relative"] == ["ACQUIRED", "ACQUIRED"] and r["lock"]["anchored"] == ["ACQUIRED", "HELD"]
    v["H6"] = r["switch"]["relative"] is True and r["switch"]["anchored"] is False
    idn = r["identity"]
    v["H7"] = (idn["live"]["ok"] and idn["release"]["ok"]
               and not any(idn[k]["ok"] for k in ("estate_copy", "whole_copy", "no_root", "hermetic"))
               and str(idn["release"]["journal"]).startswith(str(idn["live"]["anchor"])))
    sc = r["scrub"]
    v["H8"] = (not any(sc["scrubbed"][k] for k in ("arm", "env", "holder"))
               and sc["scrubbed"]["switch"] and sc["unscrubbed"]["arm"])
    pp = r["paper"]
    pre_p, now_p = r["paper_pre"], r["paper_now"]
    v["H9"] = (pp["exposed_order_methods"] == [] and pp["key_empty"] and pp["switch_differs"]
               and pp["lock_keys"][0] != pp["lock_keys"][1] and pp["second_paper"] == "HELD"
               and pp["live_beside_paper"] == "ACQUIRED" and pp["alert_sees_paper"] == []
               and pre_p["builds_live_adapter"] and pre_p["reads_live_switch"] and not pre_p["takes_lock"]
               and not now_p["builds_live_adapter"] and not now_p["reads_live_switch"]
               and now_p["takes_lock"])
    now, pre = r["census_now"], r["census_pre"]
    v["H10"] = (set(SENDERS) <= set(now) and all(x["gated"] and x["anchored_lock"] for x in now.values())
                and pre and not any(x["gated"] for x in pre.values()))
    return v


def main(argv=None) -> int:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args(argv)
    seeds = SEEDS + ((a.seed,) if a.seed is not None else ())
    r = run(seeds)
    v = judge(r)
    r["verdicts"] = v
    r["gate"] = "GREEN" if all(v.values()) else "RED"
    text = json.dumps(r, indent=1, sort_keys=True, default=str)
    print(text)
    print(f"\nF105 gate: {r['gate']}  " + "  ".join(f"{k}={'ok' if x else 'FAIL'}" for k, x in v.items()))
    if a.record:
        from adaptive_apex.governance import gate_report
        print(gate_report.write_record(text, RECORD))
    return 0 if r["gate"] == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())

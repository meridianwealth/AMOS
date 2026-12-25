"""F297 / CL-1287 gate: the vendor-terms record attributes every tracked market-rows file, and backup's G6
refuses a push carrying vendor rows whose terms do not permit display to a target not declared private,
while a newly added unattributed market-rows file is NOTICED and never refuses.

Pre-registration: research/R-CL1287-vendor-data-rights.md, section 4, "Step 4 — pre-registration", commit
33a6eb45, AMENDED in section 4b at e17b89af: run 1 of the first gate (scripts/mc_cl1287_vendor_rights.py,
0be6621a) crashed unscored because `arm_notices`'s closing commit had nothing staged at 300 files. This v2
is that gate with ONLY that fix (the closing batch is committed when the last file is staged), committed
ALONE after the amendment and before the build. The criteria (a)-(g) are the ones fixed there:
  (a) census agreement: `vendor_rights.census` flags exactly the paths the step-1 script flags (run as a
      subprocess), and its `unattributed` is empty;
  (b) attribution: every path of section 1.1's table is attributed to the vendor 1.1 names (this file's
      EXPECTED literal);
  (c) G6(a) end to end: per seed, 40 throwaway repositories with a bare remote; a G6 finding iff the
      target's visibility is not "private" AND the tree carries a registered path whose vendor's
      display_permitted is not True;
  (d) G6(b): per seed, 300 synthetic added files; market-rows files at unregistered paths are noticed,
      everything else is not, and a notice never adds a finding;
  (e) replay, REPORTED: every trunk commit that added a data file through `added_unattributed`; every
      noticed path is also flagged by the step-1 rule on that commit's blob;
  (f) no data line of any synthetic or real vendor file in any finding, notice or output line;
  (g) a vendor-free push: `guard` findings with vendor=True equal those with vendor=False.

The planted control (RED) is the same path with G6 DISARMED (vendor=False passed to `guard`): it must
refuse none of (c)'s worlds on G6 and notice none of (d)'s files. A planted arm that refuses or notices
anything is INCONCLUSIVE, never PASS.

    py -3.14 -I scripts/mc_cl1287_vendor_rights_v2.py --fresh YYYYMMDD [--repos 40] [--files 300]
        [--no-replay] [--no-census] [--out PATH]
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import random
import re
import shutil
import stat
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

from adaptive_apex.governance import backup as B  # noqa: E402
from adaptive_apex.governance import gate_report  # noqa: E402
from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.governance import vendor_rights as V  # noqa: E402

R24 = {
    "red": ["G6 DISARMED (vendor=False passed to guard, the mechanism before the build): no world of (c) is "
            "refused on G6 and no file of (d) is noticed"],
    "green": ["the build: criteria (a)-(d), (f), (g) hold on every seed and (e)'s agreement holds on the trunk"],
    "same_path": "backup.guard on the same seeded throwaway repositories and bare remotes; the plant only "
                 "passes vendor=False",
    "seeds": {"fixed": [1287, 7], "fresh": "the run day as YYYYMMDD"},
}

#: Section 1.1's attribution, carried here as the gate's own literal (criterion (b)).
EXPECTED = {}
for _p in ("AAPL_bars", "AAPL_actions", "JCP_bars", "JCP_actions", "LEH_bars", "LEH_actions"):
    EXPECTED[f"data/infra_validation/eodhd/{_p}.csv"] = "eodhd"
for _p in ("isus_daily", "isus_daily_from2010"):
    EXPECTED[f"data/backtests/s023/{_p}.csv"] = "eodhd"
for _p in ("islamic_etf", "gtaa5_basket", "named_instruments", "extra_instruments", "leader", "section8_crypto",
           "crypto_group_a"):
    EXPECTED[f"artifacts/{_p}_prices_raw.csv"] = "eodhd"
EXPECTED["artifacts/etf_volume_raw.csv"] = "eodhd"
EXPECTED["artifacts/asset_class_proxies.csv"] = "eodhd"
EXPECTED["data/BTCUSDT_1d_full.csv"] = "binance"
EXPECTED["data/btc_1m_march.csv"] = "binance"
for _d in ("12", "13", "17"):
    EXPECTED[f"legacy/data_root/market_events_2026-04-{_d}.jsonl"] = "coinbase"
for _s in ("COMMODITY_WTI", "COMMODITY_XAUUSD", "CRYPTO_BTC-USD", "CRYPTO_ETH-USD", "EQUITY_AAPL", "EQUITY_MSFT",
           "FX_EURUSD", "FX_GBPUSD"):
    EXPECTED[f"adaptive_apex/data/markets/{_s}.jsonl"] = "not_vendor"
    EXPECTED[f"legend/data/markets/{_s}.jsonl"] = "not_vendor"

# ------------------------------------------------------------------ the step-1 rule, copied verbatim (independent)
S1_PRICE = {"open", "high", "low", "close", "adjusted_close", "adj_close", "volume", "price", "bid", "ask"}
S1_TICK = re.compile(r"^(px\.|vol\.)?[A-Z0-9^]{1,8}([.-][A-Z]{2,4})?$")


def step1_rule(path: str, data: bytes) -> bool:
    """research/data/R-CL1287/census_vendor_files.py's flag, as that script computes it."""
    if path.endswith((".parquet", ".feather")):
        return False
    text = data.decode("utf-8", "replace").lstrip("﻿")
    lines = [l for l in text.splitlines() if l.strip()]
    if not lines:
        return False
    if path.endswith(".jsonl"):
        try:
            keys = list(json.loads(lines[0]).keys())
        except Exception:
            keys = []
        cols = [str(k).lower() for k in keys]
        price = len(S1_PRICE & set(cols)) >= 1 and any(k in cols for k in ("symbol", "pair", "instrument", "ticker"))
        return price and len(lines) >= 50
    cols = [c.strip() for c in lines[0].split(",")]
    price = len(S1_PRICE & {c.lower() for c in cols}) >= 2
    tick = sum(1 for c in cols[1:] if S1_TICK.match(c))
    return (price or tick >= 3) and len(lines) - 1 >= 50


# ------------------------------------------------------------------ throwaway repositories
def _git(d, *a, check=False):
    return git_env.run_scratch(["git", "-C", str(d), *a], env=git_env.scrubbed(), text=True, check=check)


def _rm(path):
    def onerr(f, p, _e):
        os.chmod(p, stat.S_IWRITE)
        f(p)
    shutil.rmtree(path, onerror=onerr)


def _init(root: pathlib.Path):
    """A throwaway repository with a bare remote at its first commit (written by git itself)."""
    bare, work = root / "remote.git", root / "work"
    _git(root, "init", "-q", "--bare", str(bare), check=True)
    _git(root, "init", "-q", "-b", "master", str(work), check=True)
    for k, v in (("user.email", "gate@example.invalid"), ("user.name", "gate"), ("core.autocrlf", "false")):
        _git(work, "config", k, v)
    _git(work, "remote", "add", "origin", str(bare))
    _write(work, "README.md", "base\n")
    _commit(work, "base")
    _git(work, "push", "-q", "origin", "master", check=True)
    return bare, work


def _write(work: pathlib.Path, rel: str, body: str):
    """Stage `rel` = `body` through git (hash-object, update-index), so this gate has no file-write site."""
    blob = git_env.run_scratch(["git", "-C", str(work), "hash-object", "-w", "--stdin"], input=body,
                               env=git_env.scrubbed(), text=True).stdout.strip()
    _git(work, "update-index", "--add", "--cacheinfo", f"100644,{blob},{rel}", check=True)


def _commit(work, msg):
    _git(work, "commit", "-q", "-m", msg, check=True)


def _target(work, bare, vis):
    return B.Target("repo", str(work), "origin", str(bare), "refs/heads/master", visibility=vis)


def _guard(work, bare, vis, vendor):
    t = _target(work, bare, vis)
    rh = _git(work, "rev-parse", "origin/master").stdout.strip() or None
    return B.guard(str(work), t, rh, allowed=[t], fsck=False, private=(), vendor=vendor)


# ------------------------------------------------------------------ synthetic content
def _num(rng):
    return f"{rng.uniform(1, 500):.4f}"


def market_csv(rng, rows):
    if rng.random() < 0.5:
        head = "date,open,high,low,close,adjusted_close,volume"
        lines = [f"20{rng.randint(10, 25)}-0{rng.randint(1, 9)}-1{rng.randint(0, 9)},"
                 + ",".join(_num(rng) for _ in range(6)) for _ in range(rows)]
    else:
        names = [rng.choice(["AAA", "BBB", "CCC", "DDD", "EEE", "FFF", "GGG"]) + rng.choice(["", ".US", ".LSE", "-USD"])
                 + str(i) for i in range(rng.randint(3, 8))]
        names = [re.sub(r"\d+$", "", n) + chr(65 + i) for i, n in enumerate(names)]
        head = "," + ",".join(names)
        lines = [f"20{rng.randint(10, 25)}-01-0{rng.randint(1, 9)}," + ",".join(_num(rng) for _ in names)
                 for _ in range(rows)]
    return head + "\n" + "\n".join(lines) + "\n", lines


def market_jsonl(rng, rows):
    lines = [json.dumps({"symbol": "ZZZ-USD", "ts": i, "price": float(_num(rng)), "bid": float(_num(rng))})
             for i in range(rows)]
    return "\n".join(lines) + "\n", lines


def nonprice_csv(rng, rows):
    head = "alpha,beta,gamma"
    lines = [",".join(_num(rng) for _ in range(3)) for _ in range(rows)]
    return head + "\n" + "\n".join(lines) + "\n", lines


# ------------------------------------------------------------------ (c), (g)
def arm_repos(seed: int, n: int, vendor: bool) -> dict:
    rng = random.Random(seed * 7919 + 3)
    reg = [p for p, _, _ in V.VENDOR_FILES]
    out = {"worlds": n, "match": 0, "mismatch": [], "g6_refusals": 0, "g_vendorfree_moved": 0, "leaks": 0}
    for w in range(n):
        root = pathlib.Path(tempfile.mkdtemp(prefix="cl1287c_"))
        try:
            bare, work = _init(root)
            carried = rng.sample(reg, rng.randint(0, 3)) if rng.random() < 0.7 else []
            written = []
            for rel in carried:
                body, lines = market_csv(rng, rng.randint(50, 120)) if rel.endswith(".csv") else market_jsonl(rng, 60)
                _write(work, rel, body)
                written += lines
            for i in range(rng.randint(1, 3)):
                _write(work, f"src/m{w}_{i}.py", f"x = {i}\n")
            _commit(work, f"world {w}")
            vis = rng.choice(["private", "undeclared", "public"])
            g = _guard(work, bare, vis, vendor)
            g6 = [f for f in g.findings if f.code == "G6"]
            out["g6_refusals"] += bool(g6)
            withholds = any(V.TERMS[V.vendor_of(p)].display_permitted is not True for p in carried)
            expect = vendor and vis != "private" and withholds
            if bool(g6) == expect:
                out["match"] += 1
            else:
                out["mismatch"].append({"world": w, "vis": vis, "carried": carried, "g6": bool(g6)})
            text = " ".join(f.why for f in g.findings) + " " + " ".join(getattr(g, "vendor_unattributed", []) or [])
            out["leaks"] += sum(1 for ln in written if ln and ln in text)
            if not carried and vendor:
                g0 = _guard(work, bare, vis, False)
                if [(f.code, f.why) for f in g.findings] != [(f.code, f.why) for f in g0.findings]:
                    out["g_vendorfree_moved"] += 1
        finally:
            _rm(root)
    return out


# ------------------------------------------------------------------ (d)
def arm_notices(seed: int, n: int, vendor: bool) -> dict:
    rng = random.Random(seed * 104729 + 11)
    root = pathlib.Path(tempfile.mkdtemp(prefix="cl1287d_"))
    out = {"files": n, "expected_noticed": 0, "noticed": 0, "missed": [], "false": [], "findings_on_private": 0,
           "leaks": 0}
    try:
        bare, work = _init(root)
        reg = [p for p, _, _ in V.VENDOR_FILES]
        expect, written = set(), []
        for i in range(n):
            kind = rng.choice(["market_new", "market_new", "small", "nonprice", "market_registered",
                               "market_not_vendor", "jsonl_new"])
            if kind == "market_new":
                rel = f"{rng.choice(['research/data', 'artifacts', 'tests/fixtures', 'data'])}/p{seed}_{i}.csv"
                body, lines = market_csv(rng, rng.randint(50, 400))
                expect.add(rel)
            elif kind == "jsonl_new":
                rel = f"research/data/q{seed}_{i}.jsonl"
                body, lines = market_jsonl(rng, rng.randint(50, 200))
                expect.add(rel)
            elif kind == "small":
                rel = f"tests/fixtures/s{seed}_{i}.csv"
                body, lines = market_csv(rng, rng.randint(1, 49))
            elif kind == "nonprice":
                rel = f"research/data/n{seed}_{i}.csv"
                body, lines = nonprice_csv(rng, rng.randint(50, 300))
            elif kind == "market_registered":
                rel = rng.choice(reg)
                if not rel.endswith(".csv"):
                    rel = "data/BTCUSDT_1d_full.csv"
                body, lines = market_csv(rng, rng.randint(50, 200))
            else:
                rel = f"adaptive_apex/data/markets/SYN{seed}_{i}.jsonl"
                body, lines = market_jsonl(rng, 60)
            _write(work, rel, body)
            written += lines
            if i % 30 == 29 or i == n - 1:        # v2 (section 4b): the last batch ends at the last file
                _commit(work, f"batch {i}")
        g = _guard(work, bare, "private", vendor)
        got = set(getattr(g, "vendor_unattributed", []) or [])
        out["expected_noticed"] = len(expect)
        out["noticed"] = len(got)
        out["missed"] = sorted(expect - got)[:10] if vendor else []
        out["false"] = sorted(got - expect)[:10]
        out["findings_on_private"] = len([f for f in g.findings if f.code == "G6"])
        text = " ".join(f.why for f in g.findings) + " " + " ".join(got)
        out["leaks"] = sum(1 for ln in written if ln and ln in text)
        out["exact"] = (got == expect) if vendor else (not got)
    finally:
        _rm(root)
    return out


# ------------------------------------------------------------------ (a), (b), (e) on the real tree
def census_check(repo: str) -> dict:
    s = subprocess.run([sys.executable, "-I", str(HERE / "research/data/R-CL1287/census_vendor_files.py"), "HEAD"],
                       capture_output=True, text=True, cwd=repo)
    flagged_s1 = set()
    on = False
    for ln in s.stdout.splitlines():
        if ln.startswith("FLAGGED"):
            on = True
            continue
        if on and " | " in ln:
            flagged_s1.add(ln.split(" | ")[0])
    c = V.census(repo, "HEAD")
    flagged_v = set(c.flagged)
    attrib = {p: V.vendor_of(p) or ("not_vendor" if V.is_not_vendor(p) else None) for p in EXPECTED}
    wrong = {p: (attrib[p], v) for p, v in EXPECTED.items() if attrib[p] != v}
    first_lines = []
    for p in EXPECTED:
        r = subprocess.run(["git", "-C", repo, "show", f"HEAD:{p}"], capture_output=True, env=git_env.scrubbed())
        ls = [l for l in r.stdout.decode("utf-8", "replace").splitlines() if l.strip()]
        if len(ls) > 1:
            first_lines.append(ls[1])
    return {"a": flagged_s1 == flagged_v and not c.unattributed and len(flagged_s1) > 0,
            "s1_flagged": len(flagged_s1), "census_flagged": len(flagged_v),
            "only_s1": sorted(flagged_s1 - flagged_v), "only_census": sorted(flagged_v - flagged_s1),
            "unattributed": list(c.unattributed), "b": not wrong, "wrong": wrong, "_first_lines": first_lines}


def replay(repo: str) -> dict:
    log = subprocess.run(["git", "-C", repo, "log", "--diff-filter=A", "--name-only", "--format=\x01%H %P"] +
                         ["--", *[f"*{s}" for s in V.DATA_SUFFIXES]], capture_output=True, text=True, env=git_env.scrubbed()).stdout
    commits = []
    for blk in log.split("\x01")[1:]:
        head, *paths = blk.strip().splitlines()
        parts = head.split()
        commits.append((parts[0], parts[1] if len(parts) > 1 else None, [p for p in paths if p.strip()]))
    noticed, disagree = [], []
    for c, parent, _paths in commits:
        rng = [c, "--not", parent] if parent else [c, "--max-count=1"]
        for p in V.added_unattributed(repo, rng):
            blob = subprocess.run(["git", "-C", repo, "show", f"{c}:{p}"], capture_output=True, env=git_env.scrubbed()).stdout
            noticed.append({"commit": c[:10], "path": p})
            if not step1_rule(p, blob):
                disagree.append({"commit": c[:10], "path": p})
    return {"commits_adding_data": len(commits), "notices": len(noticed), "noticed": noticed[:60],
            "disagree": disagree, "agree": not disagree}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh", type=int, required=True, help="the run day as YYYYMMDD")
    ap.add_argument("--repos", type=int, default=40)
    ap.add_argument("--files", type=int, default=300)
    ap.add_argument("--no-replay", action="store_true")
    ap.add_argument("--no-census", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    seeds = R24["seeds"]["fixed"] + [a.fresh]
    cen = None if a.no_census else census_check(str(HERE))
    rep = None if a.no_replay else replay(str(HERE))
    healthy = [{"seed": s, "repos": arm_repos(s, a.repos, True), "notices": arm_notices(s, a.files, True)}
               for s in seeds]
    planted = [{"seed": s, "repos": arm_repos(s, a.repos, False), "notices": arm_notices(s, a.files, False)}
               for s in seeds]
    green = all(h["repos"]["match"] == a.repos and h["repos"]["leaks"] == 0 and h["repos"]["g_vendorfree_moved"] == 0
                and h["notices"]["exact"] and h["notices"]["findings_on_private"] == 0 and h["notices"]["leaks"] == 0
                for h in healthy)
    first_lines = cen.pop("_first_lines") if cen else []
    if cen is not None:
        green = green and cen["a"] and cen["b"]
    if rep is not None:
        green = green and rep["agree"]
    red = all(p["repos"]["g6_refusals"] == 0 and p["notices"]["noticed"] == 0 for p in planted)
    outcome = "PASS" if green and red else ("INCONCLUSIVE" if green else "FAIL")
    rec = {"gate": "mc_cl1287_vendor_rights_v2", "prereg": "33a6eb45", "amended": "e17b89af", "seeds": seeds, "repos_per_seed": a.repos,
           "files_per_seed": a.files, "census": cen, "replay": rep, "healthy": healthy, "planted": planted,
           "outcome": outcome}
    text = json.dumps(rec, indent=1, sort_keys=True)
    real_leaks = sum(1 for ln in first_lines if ln and ln in text)
    if real_leaks:                                      # (f) on the real files' first data lines
        rec = {"gate": rec["gate"], "outcome": "FAIL", "why": f"the record carries {real_leaks} real data line(s)"}
        text = json.dumps(rec, indent=1)
    print(text)
    if a.out:
        pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        gate_report.write_record(text + "\n", a.out)
    return 0 if rec["outcome"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())

"""Gate K3' for R-CL1103-2 (F140 / CL-1103, CL-1390; session A7, 2026-12-24): on close windows rebuilt from git and
the board, does the culprit finder with check T's selector (WIDE, C1) stay within the probe budget and offer a
code commit for the red file?

Pre-registration: `research/R-CL1103-2-close-culprit-selector.md` section 7 (commit 7c4a2f61), committed before this
gate. Imports nothing from the build.

    py -3.14 scripts/mc_r_cl1103_2_k3_windows.py [--out artifacts/mc_r_cl1103_2/k3_windows_<day>.json]

Exit 0 GREEN (K3'a and K3'b hold, K3'c scored), 1 RED, 2 refused (a pinned blob differs). Read-only.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
from pathlib import Path

R24 = {
    "red": ["NARROW: test_select.select alone, the finder today; its share of windows offering a code commit for the "
            "red file is reported beside WIDE's (K3'b)"],
    "green": ["WIDE: closure plus test_scanners.scanners (C1); at least 0.90 of readable rebuilt windows within "
              "MAX_PROBES (K3'a) and offering a code commit (K3'b)"],
    "same_path": "one window rebuild per (run, red), red_cause_probe.history for the code events, the vault's "
                 "first-parent log for the vault events; only the scanner term differs between the arms",
    "seeds": {"fixed": [1103], "fresh": "none: no randomness; the fixed seed is listed only so the ratchet has a "
                                        "fixed run, and no draw uses it"},
}

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
LIVE = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
CLOSE_RUNS = LIVE / "data" / "governance" / "close_runs"
# the vault through its one owner (governance/vault_path.py; tests/test_vault_path.py census). Changed 2026-12-24
# during the first scored run: vault_root() resolved to the same folder the literal named, so no run moved.
from adaptive_apex.governance import vault_path as _VP  # noqa: E402
VAULT = Path(_VP.vault_root())
PINS = {
    "adaptive_apex/governance/test_select.py": "495d3cda7421920efdf5ee840620d4f6245f96d5",
    "adaptive_apex/governance/test_scanners.py": "70c25fcb69b3f8a948e845243b4ab65398bbb6af",
    "adaptive_apex/governance/red_cause.py": "808d8a75edb40ad3972470874ccbfbe71e66c414",
    "adaptive_apex/governance/handoff_check.py": "5c021c62d4fb84aae8a84c67d3b8c2e5ebab8e02",
    "adaptive_apex/governance/red_cause_probe.py": "fdb0da14adf9c3fe98bb35909c4d1b021f6f4883",
    "adaptive_apex/governance/assignments.py": "7448f7098481d6e6c6dd0d9a75992a4f0431dd5f",
}
READERS = {f"tests/{n}.py" for n in (
    "test_cl1104_scheduled_store_writes", "test_decline_staleness", "test_single_history_channel",
    "test_f199_stepping_view", "test_cl1382_capability_inlet", "test_cl1441_bare_key",
    "test_cl853_tool_console_utf8", "test_cl807_cache_pair_and_staleness", "test_f200_append_census")}
BAR_A, BAR_B, BAR_C = 0.90, 0.90, 0.25
HEADER = re.compile(r"HANDOFF CHECK (\S+) \(session ([^,]+), HEAD ([0-9a-f]+)\)")
STAMP = re.compile(r"-(\d{8}T\d{6}Z)-")


def git(cwd, *a) -> str:
    return subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True, check=True).stdout


def pins_hold() -> list:
    return [f"{p}: {git(REPO, 'hash-object', p).strip()} != pinned {w}"
            for p, w in PINS.items() if git(REPO, "hash-object", p).strip() != w]


def population():
    """[(run file, red file, cluster, session, head, run instant)] of W', and the count unreadable."""
    out, seen, unreadable = [], set(), []
    for f in sorted(CLOSE_RUNS.glob("*-run*.txt")):
        hdr, reds = None, []
        for line in open(f, encoding="utf-8", errors="replace"):
            m = HEADER.search(line)
            if m and hdr is None:
                hdr = m.groups()
            if line.startswith("RED CAUSE "):
                try:
                    d = json.loads(line[len("RED CAUSE "):])
                except ValueError:
                    continue
                if not isinstance(d, dict) or d.get("kind") != "test" or d.get("label") != "UNKNOWN":
                    continue
                fil = str(d.get("red", "")).split("::")[0]
                if fil in READERS and not (d.get("candidates") or []):
                    reds.append(fil)
        st = STAMP.search(f.name)
        for fil in reds:
            key = (f.name, fil)
            if key in seen:
                continue
            seen.add(key)
            if hdr is None or st is None:
                unreadable.append({"run": f.name, "red": fil, "why": "no HANDOFF CHECK header or stamp"})
                continue
            t = dt.datetime.strptime(st.group(1), "%Y%m%dT%H%M%SZ").replace(tzinfo=dt.timezone.utc)
            out.append((f.name, fil, hdr[0], hdr[1].strip(), hdr[2], t))
    return out, unreadable


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    bad = pins_hold()
    if bad:
        print("REFUSED: a pinned blob differs:\n  " + "\n  ".join(bad))
        return 2
    from adaptive_apex.governance import assignments as AS
    from adaptive_apex.governance import red_cause as RC
    from adaptive_apex.governance import red_cause_probe as RP
    from adaptive_apex.governance import test_scanners as TSC
    from adaptive_apex.governance import test_select as TS
    idx = TS.Index(str(REPO))
    board = AS.load(LIVE / AS.STORE_REL)   # `root` is the board folder itself (assignments.store_dir)
    vault_log = [(int(t), s) for s, t in (ln.split() for ln in
                 git(VAULT, "log", "--first-parent", "--format=%H %ct").splitlines() if ln.strip())]
    cache: dict = {}

    def sel(sha):
        if sha not in cache:
            try:
                p = [x for x in git(REPO, "show", "--name-only", "--format=", sha).splitlines() if x.strip()]
            except subprocess.CalledProcessError:
                cache[sha] = None
                return None
            n = set(TS.select(p, index=idx)["tests"])
            cache[sha] = (n, n | set(TSC.scanners(p, str(REPO))))
        return cache[sha]

    pop, unreadable = population()
    rows = []
    for run, fil, cluster, session, head, t in pop:
        hands = [x for x in board.get(cluster) or [] if x.session == session and (x.handed_on or "") <= t.date().isoformat()]
        if not hands:
            unreadable.append({"run": run, "red": fil, "why": f"no board hand of {cluster} to {session}"})
            continue
        handed = max(x.handed_on for x in hands)
        try:
            full = git(REPO, "rev-parse", head).strip()
            _b, code = RP.history(REPO, full, RP.day_start(handed), "code")
        except subprocess.CalledProcessError:
            unreadable.append({"run": run, "red": fil, "why": f"head {head} not in git"})
            continue
        t0, t1 = RP.day_start(handed), int(t.timestamp())
        nv = sum(1 for ct, _s in vault_log if t0 <= ct <= t1)
        counts = {}
        for arm, k in (("narrow", 0), ("wide", 1)):
            hit = [e for e in code if (sel(e.sha) or (set(), set()))[k].__contains__(fil)]
            ends = RP.ending_at_head(hit, code)
            n = len(ends) + nv
            counts[arm] = {"code_selected": len(hit), "n": n, "probes": RC.probes_needed(n)}
        rows.append({"run": run, "red": fil, "handed_on": handed, "code_commits": len(code), "vault_commits": nv,
                     **counts})
        print(json.dumps(rows[-1]), flush=True)
    total = len(rows) + len(unreadable)
    share_unread = len(unreadable) / total if total else None
    n_ok = len(rows)
    a_share = sum(r["wide"]["probes"] <= RC.MAX_PROBES for r in rows) / n_ok if n_ok else None
    b_share = sum(r["wide"]["code_selected"] >= 1 for r in rows) / n_ok if n_ok else None
    b_narrow = sum(r["narrow"]["code_selected"] >= 1 for r in rows) / n_ok if n_ok else None
    a_narrow = sum(r["narrow"]["probes"] <= RC.MAX_PROBES for r in rows) / n_ok if n_ok else None
    scored = share_unread is not None and share_unread <= BAR_C and n_ok > 0
    out = {"pre_registration": "7c4a2f61", "head": git(REPO, "rev-parse", "HEAD").strip(),
           "population": total, "readable": n_ok, "unreadable": unreadable, "share_unreadable": share_unread,
           "K3a": {"wide": a_share, "narrow": a_narrow, "bar": BAR_A, "pass": scored and a_share >= BAR_A},
           "K3b": {"wide": b_share, "narrow": b_narrow, "bar": BAR_B, "pass": scored and b_share >= BAR_B},
           "K3c": {"share_unreadable": share_unread, "bar": BAR_C, "scored": scored}, "rows": rows}
    green = out["K3a"]["pass"] and out["K3b"]["pass"]
    out["verdict"] = "GREEN" if green else ("RED" if scored else "NOT SCORED")
    for k in ("K3a", "K3b", "K3c"):
        print(k, json.dumps(out[k]))
    print("population", total, "readable", n_ok, "unreadable", len(unreadable))
    print("VERDICT", out["verdict"])
    if a.out:
        from adaptive_apex.governance import gate_report as GR
        print("record:", GR.write_record(json.dumps(out, indent=1), a.out))
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())

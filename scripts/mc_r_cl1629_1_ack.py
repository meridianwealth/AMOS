"""R-CL1629-1 gate (F280 / CL-1629, session A2, 2026-12-23): may G4 acknowledge the three private-id hits?
Pre-registration: research/R-CL1629-1-acknowledge-private-id-hits.md section 6 (commit 6d155da6).

Over each target's REAL outgoing range (remote head by ls-remote .. local ref, as scripts/run_backup.py reads
it), the G4 hits are collected once with `backup.scan_range` and judged by arms a0, a, b, c, d. Read-only:
nothing is pushed, nothing in the guard is changed. The private value is held in memory and never printed or
recorded; the record carries sha256 prefixes and counts only (S11).

    py -3.14 scripts/mc_r_cl1629_1_ack.py [--fresh YYYYMMDD] [--out PATH]
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import random
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)

from adaptive_apex.governance import backup as B                 # noqa: E402
from adaptive_apex.governance.gate_report import write_record    # noqa: E402
from adaptive_apex.governance.live_root import live_root         # noqa: E402

R24 = {
    "red": ["(b) each candidate entry perturbed alone (line+1, path, commit, value sha): its hit must stay"],
    "green": ["(a) the three entries, private_id admitted: 0 hits left, exactly three acknowledged"],
    "same_path": "backup.scan_range, backup.acknowledged_by, backup.validate_acknowledged, backup._range_findings",
    "seeds": {"fixed": [1629], "fresh": "the run day as YYYYMMDD"},
}

CANDIDATES = (
    ("repo", "04a8a99a8d0592f026da4541f0a209ff235bd1a3",
     "research/data/R-FOLDREAD/vault_open_items_blob_over_3f107e248.md", 132),
    ("repo", "04a8a99a8d0592f026da4541f0a209ff235bd1a3",
     "research/data/R-FOLDREAD/vault_open_items_blob_over_3f107e248.md", 702),
    ("vault", "e16543a64f7118c3cb8b1239b4f7d93fc0705b1e", "05-build/open-items.md", 702),
)
OTHER_COMMIT = "0" * 40
WRONG_SHA = "f" * 64


def _validate_admitting_private_id(entries):
    """`validate_acknowledged` with `private_id` admitted: the proposed change, applied to a COPY of the kind
    set here only (the guard is not edited)."""
    kinds = set(B.SECRET_RULES) | {"env_file", "private_id"}
    for a in entries:
        if not re.fullmatch(r"[0-9a-f]{40}", a.commit or ""):
            raise B.BackupMisuse("commit must be 40-hex")
        if a.value_sha256 != "" if a.kind == "private_id" else not re.fullmatch(r"[0-9a-f]{64}", a.value_sha256 or ""):
            raise B.BackupMisuse("value_sha256 must be a sha256 (\"\" for a private_id entry, CL-1638)")
        if a.kind not in kinds:
            raise B.BackupMisuse(f"unknown kind {a.kind!r}")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", a.ruled or "") or not a.ruling.strip() or not a.reason.strip():
            raise B.BackupMisuse("ruled/ruling/reason required")


def _entry(commit, path, line, sha):
    return B.Acknowledged(commit, path, line, "private_id", sha, "2026-12-23", "R-CL1629-1 (candidate, unruled)",
                          "gate candidate: the line adds a value the remote head already carries")


def _left(hits, entries):
    return [h for h in hits if B.acknowledged_by(h, entries) is None]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh", default=None)
    ap.add_argument("--out", default=os.path.join(ROOT, "artifacts", "R-CL1629-1", "gate_2026-12-23.json"))
    a = ap.parse_args(argv)

    spec = importlib.util.spec_from_file_location("rb", os.path.join(ROOT, "scripts", "run_backup.py"))
    rb = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rb)
    live = str(live_root(ROOT))
    from adaptive_apex.governance.vault_path import vault_root   # CL-1629: never a hand-spelled vault path
    vault = str(vault_root())
    private = B.private_values(live)
    sha = {""} if private else set()   # CL-1638: a private_id hit and its entry carry no digest

    hits, ranges = {}, {}
    for t in rb.targets(live, vault):
        rh, err = B.remote_head(t.path, t.remote, t.ref, ssh=None)
        lh = B._git(t.path, "rev-parse", t.ref).stdout.strip()
        rng = [f"{rh}..{lh}"] if rh else [lh]
        ranges[t.name] = {"remote_head": (rh or "")[:12], "local_head": lh[:12], "err": err,
                          "outgoing": int(B._git(t.path, "rev-list", "--count", *rng).stdout.strip() or 0)}
        hits[t.name] = [h for h in B.scan_range(t.path, rng, private) if h.kind.startswith("private_id")]

    value_sha = next(iter(sha)) if len(sha) == 1 else None
    entries = [_entry(c, p, ln, WRONG_SHA if value_sha is None else value_sha) for _n, c, p, ln in CANDIDATES]
    rec = {"r24": R24, "prereg": "6d155da6", "armed": len(private), "ranges": ranges,
           "hits": {n: [{"commit": h.commit[:12], "path": h.path, "line": h.line, "kind": h.kind} for h in hs] for n, hs in hits.items()}}

    # a0: as written, through the guard's own validation
    try:
        B.validate_acknowledged(entries)
        rec["a0_as_written"] = "validated (no refusal)"
    except B.BackupMisuse as e:
        rec["a0_as_written"] = f"BackupMisuse: {e}"

    # a: the restated recommendation
    _validate_admitting_private_id(entries)
    left = {n: _left(hs, entries) for n, hs in hits.items()}
    acked = sorted((h.commit, h.path, h.line, h.kind) for hs in hits.values() for h in hs
                   if B.acknowledged_by(h, entries) is not None)
    want = sorted((c, p, ln, "private_id") for _n, c, p, ln in CANDIDATES)
    rec["a"] = {"left": {n: len(v) for n, v in left.items()}, "acknowledged": len(acked),
                "pass": all(len(v) == 0 for v in left.values()) and acked == want}

    # b: red plants, each entry perturbed alone
    rng = random.Random(int(a.fresh) if a.fresh else 1629)
    plants = []
    for i, (n, c, p, ln) in enumerate(CANDIDATES):
        for how, e in (("line+1", _entry(c, p, ln + 1, value_sha)), ("path", _entry(c, p + ".x", ln, value_sha)),
                       ("commit", _entry(OTHER_COMMIT, p, ln, value_sha)), ("sha", _entry(c, p, ln, WRONG_SHA))):
            others = [x for j, x in enumerate(entries) if j != i] + [e]
            target_hit = [h for h in hits[n] if (h.commit, h.path, h.line) == (c, p, ln)]
            stays = bool(target_hit) and all(B.acknowledged_by(h, others) is None for h in target_hit)
            plants.append({"entry": i, "how": how, "hit_stays": stays})
    rng.shuffle(plants)
    rec["b"] = {"plants": len(plants), "red": sum(p["hit_stays"] for p in plants),
                "pass": len(plants) == 12 and all(p["hit_stays"] for p in plants)}

    # c: disarmed control
    rec["c"] = {"left": {n: len(hs) for n, hs in hits.items()},
                "pass": len(hits.get("repo", [])) == 2 and len(hits.get("vault", [])) == 1}

    text = json.dumps(rec, indent=1, default=str) + "\n"
    rec["d"] = {"pass": not any(v in text for v in private)}
    rec["verdict"] = "PASS" if all(rec[k]["pass"] for k in ("a", "b", "c", "d")) else "FAIL"
    text = json.dumps(rec, indent=1, default=str) + "\n"
    if any(v in text for v in private):
        print("LEAK: the value would be recorded; nothing written")
        return 2
    write_record(text, a.out)
    print(json.dumps({k: rec[k] for k in ("a0_as_written", "a", "b", "c", "d", "verdict")}, indent=1))
    return 0 if rec["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())

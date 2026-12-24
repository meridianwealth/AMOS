"""R-CL1638-1 gate (F280 / CL-1638, session A2, 2026-12-24): does the BUILT no-digest form for a private-value
finding do what the recommendation says, and can the gate see the plain-sha256 form it replaced?
Pre-registration: research/R-CL1638-1-private-digest-form.md section 4 (commit ce1cf2f8).

Arms (a) C as built, (b) red plants, (c) HMAC rotation cost (recorded, not scored), (d) leak. Read-only:
nothing in the guard is changed and nothing is pushed. The live private values are held in memory only, to
scan the acknowledged commits and to count them on a line; the record carries counts, never a value, a digest
or a prefix of one (S11). The synthetic id is drawn from the seed and has the live value's SHAPE only.

    py -3.14 scripts/mc_r_cl1638_1_form.py [--fresh YYYYMMDD] [--out PATH]
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import os
import random
import re
import subprocess
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)

from adaptive_apex.governance import backup as B                 # noqa: E402
from adaptive_apex.governance.gate_report import write_record    # noqa: E402
from adaptive_apex.governance.live_root import live_root         # noqa: E402

R24 = {
    "red": ["(b1) the plain sha256 of a synthetic id is searched over its 10^6 block: it must be RECOVERED",
            "(b2) a private-kind entry carrying a 64-hex digest: validate_acknowledged must refuse",
            "(b3) a shape-rule (assignment) entry carrying \"\": validate_acknowledged must refuse"],
    "green": ["(a) the built entries carry \"\", validate; a synthetic private hit carries \"\"; each entry "
              "acknowledges exactly its own commit's hits on its (path, line) and no perturbation does; one armed "
              "value per acknowledged line"],
    "same_path": "backup.ACKNOWLEDGED, backup.validate_acknowledged, backup.scan_patch_hits, backup.scan_range, "
                 "backup.acknowledged_by, backup.private_values",
    "seeds": {"fixed": [1638], "fresh": "the run day as YYYYMMDD"},
}
OTHER_COMMIT = "0" * 40
BLOCK = 10 ** 6


def _repo_for(entry, live, vault):
    return vault if entry.path.startswith("05-build/") else live


def _line(repo, commit, path, n):
    raw = subprocess.run(["git", "-C", repo, "show", f"{commit}:{path}"], capture_output=True).stdout
    lines = raw.decode("utf-8", "replace").split("\n")
    return lines[n - 1] if n and 0 < n <= len(lines) else ""


def run(fresh: int, live: str, vault: str, private) -> dict:
    rng = random.Random(fresh)
    entries = [e for e in B.ACKNOWLEDGED if e.kind in B.PRIVATE_KINDS]
    rec = {"seed": fresh, "armed": len(private), "private_entries": len(entries)}

    # (a1) the built entries carry "" and the whole list validates
    try:
        B.validate_acknowledged(B.ACKNOWLEDGED)
        valid = True
    except B.BackupMisuse:
        valid = False
    a1 = valid and len(entries) > 0 and all(e.value_sha256 == "" for e in entries)

    # (a2) a synthetic private hit carries no digest
    synth = "U%08d" % rng.randrange(10 ** 8)
    patch = (B._COMMIT_MARK + "a" * 40 + "\n+++ b/x.md\n@@ -0,0 +1,1 @@\n+account " + synth + "\n")
    shits = [h for h in B.scan_patch_hits(patch, [synth]) if h.kind == B.PRIVATE_ID_KIND]
    a2 = len(shits) == 1 and shits[0].value_sha256 == "" and shits[0].line == 1

    # (a3) exactness on the real history, each acknowledged commit scanned alone
    rows, a3 = [], bool(private) and bool(entries)
    for e in entries:
        repo = _repo_for(e, live, vault)
        hits = [h for h in B.scan_range(repo, [e.commit + "^!"], private) if h.kind == e.kind]
        own = [h for h in hits if (h.path, h.line) == (e.path, e.line)]
        others = [h for h in hits if (h.path, h.line) != (e.path, e.line)]
        own_ok = bool(own) and all(B.acknowledged_by(h, [e]) is e for h in own)
        not_others = all(B.acknowledged_by(h, [e]) is None for h in others)
        perturbed = {
            "line+1": e._replace(line=e.line + 1),
            "path": e._replace(path=e.path + ".x"),
            "commit": e._replace(commit=OTHER_COMMIT),
        }
        pert_ok = {k: all(B.acknowledged_by(h, [p]) is None for h in hits) for k, p in perturbed.items()}
        # (a4) the residue: how many armed values stand on the acknowledged line
        count = sum(1 for v in private if v in _line(repo, e.commit, e.path, e.line))
        rows.append({"commit": e.commit[:12], "path": e.path, "line": e.line, "hits_in_commit": len(hits),
                     "own_hits": len(own), "own_acknowledged": own_ok, "others_unacknowledged": not_others,
                     "perturbations_acknowledge_none": pert_ok, "armed_values_on_line": count})
        a3 = a3 and own_ok and not_others and all(pert_ok.values())
    a4 = bool(rows) and all(r["armed_values_on_line"] == 1 for r in rows)
    rec["a"] = {"a1_entries_empty_and_valid": a1, "a2_synthetic_hit_empty": a2, "a3_exact": a3,
                "a4_one_value_per_line": a4, "rows": rows, "pass": a1 and a2 and a3 and a4}

    # (b1) the D form: plain sha256 of the synthetic id, searched over the 10^6 block that holds it
    base = int(synth[1:]) // BLOCK * BLOCK
    target = hashlib.sha256(synth.encode()).digest()
    t0 = time.perf_counter()
    found = None
    for i in range(base, base + BLOCK):
        c = ("U%08d" % i).encode()
        if hashlib.sha256(c).digest() == target:
            found = c.decode()
            break
    secs = time.perf_counter() - t0
    b1 = found == synth
    # (b2) a private-kind entry WITH a digest must be refused
    try:
        B.validate_acknowledged([entries[0]._replace(value_sha256=hashlib.sha256(synth.encode()).hexdigest())])
        b2 = False
    except (B.BackupMisuse, IndexError):
        b2 = bool(entries)
    # (b3) a shape-rule entry WITHOUT a digest must be refused
    shape = [e for e in B.ACKNOWLEDGED if e.kind not in B.PRIVATE_KINDS]
    try:
        B.validate_acknowledged([shape[0]._replace(value_sha256="")])
        b3 = False
    except (B.BackupMisuse, IndexError):
        b3 = bool(shape)
    rec["b"] = {"b1_sha256_recovered": b1, "b1_search_seconds_until_found": round(secs, 3),
                "b1_full_space_1core_s_extrapolated": round(secs / max(1, (int(synth[1:]) - base + 1)) * 1e8, 1),
                "b2_digest_on_private_entry_refused": b2, "b3_empty_on_shape_entry_refused": b3,
                "pass": b1 and b2 and b3}

    # (c) A's rotation cost: entries keyed under k1, matched under k2 (recorded only)
    k1, k2 = rng.randbytes(32), rng.randbytes(32)
    keyed = {(e.commit, e.path, e.line): hmac.new(k1, synth.encode(), hashlib.sha256).hexdigest() for e in entries}
    after = sum(1 for e in entries if hmac.new(k2, synth.encode(), hashlib.sha256).hexdigest()
                == keyed[(e.commit, e.path, e.line)])
    rec["c"] = {"entries_keyed": len(keyed), "matched_after_rotation": after}
    return rec


def _leaks(text: str, private) -> bool:
    if any(v in text for v in private):
        return True
    for v in private:
        h = hashlib.sha256(v.encode("utf-8")).hexdigest()
        if any(h[i:i + 8] in text for i in range(0, 57)):
            return True
    return False


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh", default=None)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    fresh = int(a.fresh) if a.fresh else 1638
    out = a.out or os.path.join(ROOT, "artifacts", "R-CL1638-1", f"gate_{a.fresh or 'fixed1638'}.json")

    live = str(live_root(ROOT))
    from adaptive_apex.governance.vault_path import vault_root   # never a hand-spelled vault path
    vault = str(vault_root())
    private = B.private_values(live)

    rec = {"r24": R24, "prereg": "ce1cf2f8"}
    rec.update(run(fresh, live, vault, private))
    text = json.dumps(rec, indent=1, default=str) + "\n"
    rec["d"] = {"pass": not _leaks(text, private)}
    rec["verdict"] = "PASS" if all(rec[k]["pass"] for k in ("a", "b", "d")) else "FAIL"
    text = json.dumps(rec, indent=1, default=str) + "\n"
    if _leaks(text, private):
        print("LEAK: a value or a digest prefix would be recorded; nothing written")
        return 2
    write_record(text, out)
    print(text)
    return 0 if rec["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())

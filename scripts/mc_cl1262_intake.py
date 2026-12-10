"""R-CL1262-1's gate (F27 / CL-1262, CL-1228): the door's shared-locus screen and
the external-findings intake reader, with their plants.

    py -3.14 scripts/mc_cl1262_intake.py --seed <fresh> [--vault <open-items.md>]

Pre-registered at 3b6a7ed5 (research/R-CL1262-external-intake-four-steps.md section 4),
committed alone after it. It CARRIES the two mechanisms (`loci`, `shared`,
`intake_status`), so the build can move them unchanged into the library.

THE QUESTIONS. (1) Does a draft that cites a (file, line) locus, a long code
quote or an external finding id that an OPEN row already cites get asked for a
stated relation per such row, and does the relation land in the row? (2) Does
an intake list's disposition read WRONG when it names a row that does not
exist or was withdrawn, PENDING when only a bare (unqualified) id is cited, and
OK when the named row exists? Plus two pre-registered descriptive readings on
the register: the leave-one-out fire rate over OPEN rows, and which known
duplicate pairs the screen flags.

Reads the register IN MEMORY; plants edit drafts and lists in memory; nothing
is written. No clock: `on` is a parameter. Seeded only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import re
import sys
from typing import Dict, List, Mapping, Optional, Sequence, Set, Tuple

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)


R24 = {"plants": ["P-DUP-LINE", "P-DUP-QUOTE", "P-DUP-SOURCE", "P-ROW-ABSENT", "P-ROW-WITHDRAWN",
                  "P-BARE-ONLY", "P-SOURCE-UNKNOWN"],
       "twin": "T-RELATED",
       "red": ["P-DUP-LINE: a draft citing a (file, line) an OPEN row cites, with no relation, must be asked for one naming that row",
               "P-DUP-QUOTE: a draft citing a 25+ character code quote an OPEN row cites, with no relation, must be asked naming that row",
               "P-DUP-SOURCE: a draft citing a qualified external finding id an OPEN row cites, with no relation, must be asked naming that row",
               "P-ROW-ABSENT: an intake disposition naming a row the register does not hold must read WRONG",
               "P-ROW-WITHDRAWN: an intake disposition naming a withdrawn id must read WRONG",
               "P-BARE-ONLY: a finding whose bare id alone appears in the register must read PENDING, never CITED",
               "P-SOURCE-UNKNOWN: a draft citing a qualified id no intake list holds must be refused naming it"],
       "green": ["T-RELATED: the same drafts with a relation of >= 20 characters per shared row must pass, and each relation must read back from the composed row",
                 "T-FRESH: a draft whose loci no OPEN row cites must pass silent",
                 "T-QUAL: a disposition naming an existing row that cites the qualified id must read OK and CITED",
                 "HEAD: the CL-1228 pair (CL-1180, CL-1188 at loop_bars.py:207) must be flagged by leave-one-out"],
       "same_path": "every arm goes through the same shared() and intake_status() over the same in-memory register, differing only in the planted draft or list",
       "seeds": {"fixed": [1262, 20261210], "fresh": "passed as --seed, distinct from 1262 and 20261210 (pre-registered at 3b6a7ed5)"}}

FIXED_SEEDS = (1262, 20261210)
#: chosen a priori (section 4): a relation shorter than the door's existing not_joined minimum is not a reason
MIN_RELATION = 20
#: chosen a priori (section 4.4): a leg asking for relations on more than half of all drafts stops being read
QUOTE_LEG_MAX_FIRE = 0.5

# ------------------------------------------------------------------ mechanism
# 2026-12-10, after the results at 7739a5df: the build moved the mechanism unchanged into the library
# (adaptive_apex/governance/row_relations.py, adaptive_apex/governance/external_intake.py), and it is imported
# here; the plants are unchanged. The gate no longer imports the door (HC-39d): the withdrawn ids now live in
# adaptive_apex/governance/fault_ids.py.
from adaptive_apex.governance.row_relations import (  # noqa: E402
    MAX_SPAN, MIN_RELATION, QUAL_ID, QUOTE_MIN, _span, is_open, leave_one_out, loci, parse_rows,
    relation_problems, relation_text, row_text, shared)
from adaptive_apex.governance import external_intake as _EI  # noqa: E402


def intake_status(lists, rows, withdrawn, on):
    return _EI.intake_status(lists, rows, on=on, withdrawn=withdrawn)


# ------------------------------------------------------------------ arms
def _draft(locus: str) -> str:
    return f"**[PLANT]** planted by the R-CL1262 gate; Where `scripts/planted_gate_x.py` {locus}"


def run_seed(rows: Mapping[int, Sequence[str]], seed: int, withdrawn: Set[int]) -> dict:
    rng = random.Random(seed)
    res: Dict[str, object] = {}
    open_rows = [n for n, c in rows.items() if is_open(c)]
    with_line = [n for n in open_rows if any(k == "line" for k, _ in loci(row_text(rows[n])))]
    with_quote = [n for n in open_rows if any(k == "quote" for k, _ in loci(row_text(rows[n])))]
    n_l = rng.choice(sorted(with_line))
    key_l = sorted(v for k, v in loci(row_text(rows[n_l])) if k == "line")[0]
    fname, lo, hi = _span(key_l)
    d_line = _draft(f"`scripts/{fname}` (planted, line {rng.randint(lo, hi)})")
    n_q = rng.choice(sorted(with_quote))
    key_q = sorted(v for k, v in loci(row_text(rows[n_q])) if k == "quote")[0]
    d_quote = _draft(f"`{key_q}`")
    # a qualified source id planted into a copy of an OPEN row
    rows_s = dict(rows)
    n_s = rng.choice(sorted(open_rows))
    qid = f"R99-EXT-2026-12-10:K{rng.randrange(10, 99)}"
    c = list(rows_s[n_s]); c[4] = c[4] + f" External source `{qid}`."; rows_s[n_s] = c
    d_source = _draft(f"source `{qid}`")
    for name, d, rws, want in (("P-DUP-LINE", d_line, rows, n_l), ("P-DUP-QUOTE", d_quote, rows, n_q),
                               ("P-DUP-SOURCE", d_source, rows_s, n_s)):
        hits = shared(d, rws)
        res[name] = f"CL-{want}" in relation_problems(hits, {})
        rel = {cl: "planted relation: a different mechanism at one site" for cl in hits}
        back = relation_text(hits, rel)
        res[f"T-RELATED/{name}"] = (not relation_problems(hits, rel)) and all(cl in back for cl in hits)
    fresh = _draft(f"`scripts/planted_gate_{seed}.py:{rng.randrange(10**5, 10**6)}`")
    res["T-FRESH"] = shared(fresh, rows) == {}
    # intake arms
    existing = rng.choice(sorted(open_rows))
    absent = max(rows) + rng.randrange(1000, 9000)
    wd = sorted(withdrawn)[rng.randrange(len(withdrawn))]
    rows_q = dict(rows)
    cq = list(rows_q[existing]); cq[4] = cq[4] + " External source `R98-EXT-2026-11-30:K10`."
    rows_q[existing] = cq
    lists = [{"report": "R98-EXT-2026-11-30", "findings": [
        {"id": "K10", "disposition": f"ROW CL-{existing}"},
        {"id": "L02", "disposition": f"ROW CL-{absent}"},
        {"id": "B02", "disposition": f"COVERED CL-{wd}"},
        {"id": "I09", "disposition": "PENDING"}]}]
    # P-BARE-ONLY: the bare id I09 is planted into a row, unqualified
    cb = list(rows_q[existing]); cb[3] = cb[3] + " (see I09)"; rows_q[existing] = cb
    st = {r["id"].split(":")[1]: r for r in intake_status(lists, rows_q, withdrawn, "2026-12-10")}
    res["P-ROW-ABSENT"] = st["L02"]["state"] == "WRONG"
    res["P-ROW-WITHDRAWN"] = st["B02"]["state"] == "WRONG"
    res["P-BARE-ONLY"] = st["I09"]["state"] == "PENDING" and not st["I09"]["cited"]
    res["T-QUAL"] = st["K10"]["state"] == "OK" and st["K10"]["cited"]
    known = {f"{lst['report']}:{f['id']}" for lst in lists for f in lst["findings"]}
    unk = [q for k, q in loci(_draft("source `R97-EXT-2026-12-01:H02`")) if k == "source" and q not in known]
    res["P-SOURCE-UNKNOWN"] = unk == ["R97-EXT-2026-12-01:H02"]
    res["picks"] = {"line": f"CL-{n_l} {key_l}", "quote": f"CL-{n_q}", "source": f"CL-{n_s}",
                    "existing": f"CL-{existing}", "absent": f"CL-{absent}", "withdrawn": f"CL-{wd}"}
    return res


KNOWN_PAIRS = [(1180, 1188), (1118, 1260), (1343, 1361), (1338, 716), (1338, 1168), (1356, 1226)]


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--vault", default=None)
    a = ap.parse_args(argv)
    if a.seed in FIXED_SEEDS:
        print("the fresh seed must differ from the fixed seeds"); return 2
    if a.vault:
        path = a.vault
    else:
        from adaptive_apex.governance.vault_path import vault_root
        path = str(vault_root() / "05-build" / "open-items.md")
    raw = open(path, "rb").read()
    rows = parse_rows(raw.decode("utf-8"))
    from adaptive_apex.governance.fault_ids import WITHDRAWN_FAULT_IDS  # not the door (HC-39d)
    withdrawn = {int(k) for k in WITHDRAWN_FAULT_IDS}
    arms = {s: run_seed(rows, s, withdrawn) for s in (*FIXED_SEEDS, a.seed)}
    rate_l, fired_l = leave_one_out(rows, quotes=False)
    rate_q, fired_q = leave_one_out(rows, quotes=True)
    pairs = []
    for x, y in KNOWN_PAIRS:
        both_open = is_open(rows.get(x, [])) and is_open(rows.get(y, []))
        flagged = f"CL-{y}" in fired_q.get(f"CL-{x}", []) or f"CL-{x}" in fired_q.get(f"CL-{y}", [])
        pairs.append({"pair": f"CL-{x}/CL-{y}", "both_open": both_open, "flagged": flagged})
    head_ok = f"CL-1188" in fired_l.get("CL-1180", [])
    plants_red = all(all(v for k, v in r.items() if k.startswith("P-")) for r in arms.values())
    twins_green = all(all(v for k, v in r.items() if k.startswith("T-")) for r in arms.values())
    verdict = {
        "D3_locus_screen": "ADOPT" if plants_red and twins_green and head_ok else "DO NOT ADOPT",
        "quote_leg": "ADOPT" if rate_q <= QUOTE_LEG_MAX_FIRE else "DROP (lines and sources only)",
        "O4_intake": "ADOPT" if all(r["P-ROW-ABSENT"] and r["P-ROW-WITHDRAWN"] and r["P-BARE-ONLY"]
                                    and r["T-QUAL"] and r["P-SOURCE-UNKNOWN"] for r in arms.values())
                     else "DO NOT ADOPT"}
    print(json.dumps({"gate": "mc_cl1262_intake", "R24": R24,
                      "register": {"path": path, "sha256": hashlib.sha256(raw).hexdigest()[:16],
                                   "rows": len(rows), "open": sum(is_open(c) for c in rows.values())},
                      "arms": {str(k): v for k, v in arms.items()},
                      "leave_one_out": {"lines_and_sources": round(rate_l, 4), "with_quotes": round(rate_q, 4),
                                        "fired_lines": len(fired_l), "fired_quotes": len(fired_q)},
                      "known_pairs": pairs, "head_cl1228_pair_flagged": head_ok,
                      "verdict": verdict}, indent=1, sort_keys=True))
    return 0 if verdict["D3_locus_screen"] == "ADOPT" and verdict["O4_intake"] == "ADOPT" else 1


if __name__ == "__main__":
    sys.exit(main())

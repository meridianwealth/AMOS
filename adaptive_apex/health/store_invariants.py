"""I20 HC-TWO-OWNER — do the stores still say the same thing about the same
thing?

THE GAP, NAMED BEFORE THE BUILD (R3). Each store is checked alone. Nothing
compares two stores that hold the same fact, so the benchmark's second
reading (ledger addendum 502) planted a registry and its frozen copy that
disagreed on a strategy's family, ids in one store that matched nothing in
the store they join to, units that entered a stage and never came out, a
count field that no longer equalled its list, and a position marked held with
no holding price — and the nightly said nothing about any of them. Those are
four fault classes (two owners disagree, a join-key orphan, a conservation
gap, a record that does not replay) and the logged originals are CL-06,
CL-07, CL-17, CL-30, CL-82 and CL-87.

WHAT THIS DOES. It LEARNS relations from the stores and names one when it
breaks. The grammar is deliberately small — four forms, each with a floor:

  subset   every value of an id field in store A is also in store B's field
           of the same name (30 values or more in A)
  agree    two stores in which an id is unique on every row hold the same
           value of a same-named field for every id they share
  implies  whenever a true/false field is true another field is filled, and
           it is sometimes empty when the first is false (30 true rows)
  count    a `..._count` field of a snapshot store equals the length of
           exactly one of its lists
  divides  a true/false field and a number with the same name stem, where
           one boundary separates every true row from every false row
           (30 rows each side); checked in every store that carries the
           pair, since one loop writes them all

The fifth form was added on 2026-10-02 (ledger addendum 509) and its first
version FAILED its holdout: a boundary learned as the two sides' extremes is
narrower than the rule that produced it, and fourteen later rows fell into
the sample's gap. A break is therefore a row BEYOND the other side's extreme
— a true row where a false row has been, or the reverse — and on that form
the holdout was clean.

Nothing here names a store or a field. A relation is ESTABLISHED once it has
held on six nights running (the provisional floor the estate already rules,
reused); until then it is a candidate and breaks silently. An established
relation is never dropped because it broke: a fault must not teach the check
that it is normal. It is removed only by a recorded act.

WHY A LEARNED LAYER, AND WHAT WAS DONE BEFORE TRUSTING IT. Inferring
invariants from observed data is Ernst et al.'s Daikon (IEEE TSE 2001 —
grade A, widely replicated). The known objection is precision: a learner with
a large grammar reports many relations that are true by accident
(Polikarpova, Ciupa and Meyer, ISSTA 2009, found roughly a third of inferred
contracts irrelevant or wrong — grade A, and it argues the other way). The
answer taken here is the one both suggest: a small grammar, a support floor,
and a holdout. The holdout was run before this was built — the relations were
learned on the stores as committed on 2026-09-17 (34 of them) and checked on
the stores of 2026-10-02: none had broken. That is 34 relations over sixteen
nights with no false break; by the rule of three the per-relation-night rate
is under 0.6% at 95%. Small N, stated: one estate, one period.

WHAT IT DOES NOT DO. Two snapshot stores that carry each other's version are not compared. The
checker's own stores are not read. A relation between stores that did not
exist six nights ago cannot be judged yet, and the receipt counts those.

New rule: AMBER only (build-order ruling R-12, self-resolved 2026-10-02).
"""

from __future__ import annotations

import json
import os
import re
from typing import Dict, List, Optional, Tuple

from .checkers.alive import PROVISIONAL_FLOOR
from .ledger import CheckReceipt
from .loop_stages import census_excludes, census_walks  # CL-414: the one exclusion
from .row_integrity import row_stores

STATE_BASENAME = "store_invariants.json"
QUESTION_ID = "HC.store.relations"
SUPPORT_FLOOR = 30                 #: the estate's 30-row floor (R-1), reused
ESTABLISH_AFTER = PROVISIONAL_FLOOR
#: A store larger than this is not held in memory for `agree`; a registry
#: with an id unique on every row is small by nature.
AGREE_MAX_ROWS = 5000
_DATED = re.compile(r"\d{4}-\d{2}-\d{2}")


def _is_id(key: str) -> bool:
    return key == "id" or key.endswith("_id")


def _stores(root: str) -> List[str]:
    return [s for s in row_stores(root) if not s.startswith("data/health/")]


def _snapshot_stores(root: str) -> List[str]:
    data = os.path.join(root, "data")
    out = []
    if not os.path.isdir(data):
        return out
    for folder in sorted(os.listdir(data)):
        base = os.path.join(data, folder)
        if (not census_walks(folder) or folder == "health"
                or not os.path.isdir(base)):
            continue
        for name in sorted(os.listdir(base)):
            if (name.endswith(".json") and not _DATED.search(name)
                    and not census_excludes(f"data/{folder}/{name}")):
                out.append(f"data/{folder}/{name}")
    return out


def profile(root: str) -> Dict[str, dict]:
    """One pass per store: its id fields, its true/false fields, and its rows
    when it is small enough to compare field by field."""
    out: Dict[str, dict] = {}
    for rel in _stores(root):
        ids: Dict[str, set] = {}
        carried: Dict[str, int] = {}
        pairs: Dict[tuple, dict] = {}
        flags: Dict[str, dict] = {}
        keys: set = set()
        rows: Optional[list] = []
        n = 0
        try:
            fh = open(os.path.join(root, rel), "rb")
        except OSError:
            continue
        with fh:
            for raw in fh:
                try:
                    row = json.loads(raw)
                except ValueError:
                    continue
                if not isinstance(row, dict):
                    continue
                n += 1
                keys.update(row)
                if rows is not None:
                    rows.append(row)
                    if n > AGREE_MAX_ROWS:
                        rows = None
                for k, v in row.items():
                    if isinstance(v, bool):
                        for num, nv in row.items():
                            if (num != k and _stem(num) == _stem(k)
                                    and isinstance(nv, (int, float))
                                    and not isinstance(nv, bool)):
                                side = pairs.setdefault((k, num), {True: [], False: []})
                                side[v].append(nv)
                    if (_is_id(k) and isinstance(v, (str, int))
                            and not isinstance(v, bool)):
                        ids.setdefault(k, set()).add(v)
                        carried[k] = carried.get(k, 0) + 1
                    elif isinstance(v, bool):
                        f = flags.setdefault(k, {"on": 0, "off": 0,
                                                 "empty_on": {}, "empty_off": {}})
                        side = "on" if v else "off"
                        f[side] += 1
                        bucket = f["empty_" + side]
                        for u in keys:
                            if u != k and row.get(u) is None:
                                bucket[u] = bucket.get(u, 0) + 1
        out[rel] = {"n": n, "ids": ids, "carried": carried, "flags": flags,
                    "keys": keys, "rows": rows, "pairs": pairs}
    return out


def _stem(name: str) -> str:
    return name.split("_")[0]


def _unique(p: dict, key: str) -> bool:
    return (key in p["ids"] and p["carried"].get(key) == p["n"]
            and len(p["ids"][key]) == p["n"])


def relations_that_hold(root: str, prof: Optional[dict] = None) -> List[dict]:
    """Every relation of the four forms that holds on the stores as they are."""
    prof = prof if prof is not None else profile(root)
    out: List[dict] = []
    stores = sorted(prof)
    for a in stores:
        for field, vals in prof[a]["ids"].items():
            if prof[a]["carried"][field] < SUPPORT_FLOOR:
                continue
            for b in stores:
                if b != a and vals <= prof[b]["ids"].get(field, set()):
                    out.append({"kind": "subset", "a": a, "b": b, "field": field})
    for i, a in enumerate(stores):
        for b in stores[i + 1:]:
            pa, pb = prof[a], prof[b]
            if pa["rows"] is None or pb["rows"] is None:
                continue
            for key in sorted(set(pa["ids"]) & set(pb["ids"])):
                if not (_unique(pa, key) and _unique(pb, key)):
                    continue
                ra = {r[key]: r for r in pa["rows"]}
                rb = {r[key]: r for r in pb["rows"]}
                shared = set(ra) & set(rb)
                if not shared:
                    continue
                fields = set.intersection(
                    *(set(ra[x]) & set(rb[x]) for x in shared)) - {key}
                for field in sorted(fields):
                    if all(ra[x][field] == rb[x][field] for x in shared):
                        out.append({"kind": "agree", "a": a, "b": b,
                                    "key": key, "field": field})
    for a in stores:
        for flag, f in prof[a]["flags"].items():
            if f["on"] < SUPPORT_FLOOR or f["off"] == 0:
                continue
            for then in sorted(prof[a]["keys"] - {flag}):
                if f["empty_on"].get(then, 0) == 0 and f["empty_off"].get(then, 0) > 0:
                    out.append({"kind": "implies", "a": a, "when": flag,
                                "then": then})
    for a in stores:
        for (flag, num), side in prof[a]["pairs"].items():
            on, off = side[True], side[False]
            if len(on) < SUPPORT_FLOOR or len(off) < SUPPORT_FLOOR:
                continue
            if max(on) < min(off):
                out.append({"kind": "divides", "a": a, "flag": flag,
                            "number": num, "true_is": "low",
                            "edge_true": max(on), "edge_false": min(off)})
            elif min(on) > max(off):
                out.append({"kind": "divides", "a": a, "flag": flag,
                            "number": num, "true_is": "high",
                            "edge_true": min(on), "edge_false": max(off)})
    for rel in _snapshot_stores(root):
        doc = _load(root, rel)
        if not isinstance(doc, dict):
            continue
        sizes = {k: len(v) for k, v in doc.items() if isinstance(v, (list, dict))}
        for k, v in doc.items():
            if k.endswith("_count") and isinstance(v, int) and not isinstance(v, bool):
                match = [name for name, n in sizes.items() if n == v]
                if len(match) == 1:
                    out.append({"kind": "count", "a": rel, "field": k,
                                "of": match[0]})
    return out


def _load(root: str, rel: str):
    try:
        with open(os.path.join(root, rel), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def _key(rel: dict) -> str:
    return json.dumps(rel, sort_keys=True)


def broken(relation: dict, root: str, prof: dict) -> Optional[str]:
    """Why an established relation no longer holds, or None while it does.
    A store that is gone is a break of every relation that names it."""
    kind = relation["kind"]
    if kind == "count":
        doc = _load(root, relation["a"])
        if not isinstance(doc, dict):
            return f"{relation['a']} can no longer be read"
        got, of = doc.get(relation["field"]), doc.get(relation["of"])
        if isinstance(of, (list, dict)) and got != len(of):
            return (f"{relation['a']}: `{relation['field']}` is {got} and "
                    f"`{relation['of']}` holds {len(of)}")
        return None
    if kind == "divides":
        bad = []
        for rel, p in prof.items():
            side = p["pairs"].get((relation["flag"], relation["number"]))
            if not side:
                continue
            low = relation["true_is"] == "low"
            n = (sum(1 for v in side[True] if (v >= relation["edge_false"] if low
                                                else v <= relation["edge_false"]))
                 + sum(1 for v in side[False] if (v <= relation["edge_true"] if low
                                                   else v >= relation["edge_true"])))
            if n:
                bad.append(f"{rel}: {n} row(s)")
        if bad:
            return (f"`{relation['flag']}` no longer follows `{relation['number']}` "
                    f"across the boundary learned in {relation['a']}: "
                    + "; ".join(bad[:3]))
        return None
    a = prof.get(relation["a"])
    if a is None:
        return f"{relation['a']} is gone"
    if kind == "implies":
        f = a["flags"].get(relation["when"])
        n = f["empty_on"].get(relation["then"], 0) if f else 0
        if n:
            return (f"{relation['a']}: {n} row(s) have `{relation['when']}` "
                    f"true and no `{relation['then']}`")
        return None
    b = prof.get(relation["b"])
    if b is None:
        return f"{relation['b']} is gone"
    if kind == "subset":
        field = relation["field"]
        miss = a["ids"].get(field, set()) - b["ids"].get(field, set())
        if miss:
            eg = ", ".join(sorted(map(str, miss))[:2])
            return (f"{relation['a']}: {len(miss)} `{field}` value(s) are not "
                    f"in {relation['b']} (e.g. {eg})")
        return None
    if a["rows"] is None or b["rows"] is None:
        return None
    key, field = relation["key"], relation["field"]
    ra = {r.get(key): r for r in a["rows"]}
    rb = {r.get(key): r for r in b["rows"]}
    bad = sorted(str(x) for x in set(ra) & set(rb)
                 if ra[x].get(field) != rb[x].get(field))
    if bad:
        return (f"{relation['a']} and {relation['b']} no longer agree on "
                f"`{field}` for {len(bad)} {key}(s) (e.g. {', '.join(bad[:2])})")
    return None


def _state(health_root: str) -> dict:
    p = os.path.join(health_root, STATE_BASENAME)
    if not os.path.exists(p):
        return {"established": {}, "candidates": {}}
    try:
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {"established": {}, "candidates": {}}


def _save(health_root: str, state: dict) -> None:
    os.makedirs(health_root, exist_ok=True)
    tmp = os.path.join(health_root, STATE_BASENAME + ".tmp")
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(state, fh, indent=1, sort_keys=True)
    os.replace(tmp, os.path.join(health_root, STATE_BASENAME))


def establish(run_on: str, relations: List[dict], basis: str,
              health_root: str) -> int:
    """A recorded act: put relations on the record with the evidence for
    them. Returns how many were new."""
    state = _state(health_root)
    new = 0
    for rel in relations:
        k = _key(rel)
        if k not in state["established"]:
            state["established"][k] = {"on": run_on, "basis": basis}
            state["candidates"].pop(k, None)
            new += 1
    _save(health_root, state)
    return new


def store_relations_receipt(run_on: str, root: str = ".",
                            health_root: Optional[str] = None,
                            read_only: bool = False
                            ) -> Tuple[CheckReceipt, List[str]]:
    health_root = health_root or os.path.join(root, "data", "health")
    state = _state(health_root)
    prof = profile(root)
    holding = {_key(r) for r in relations_that_hold(root, prof)}

    breaks: List[str] = []
    for k in sorted(state["established"]):
        why = broken(json.loads(k), root, prof)
        if why:
            breaks.append(why)

    # Candidates: one night nearer for what held, back to nothing for what
    # did not. Six nights running and it is established.
    cands = {}
    for k in holding:
        if k in state["established"]:
            continue
        c = state["candidates"].get(k, {"nights": 0, "last": None})
        if c["last"] != run_on:
            c = {"nights": c["nights"] + 1, "last": run_on}
        cands[k] = c
    promoted = [k for k, c in cands.items() if c["nights"] >= ESTABLISH_AFTER]
    new_state = {"established": dict(state["established"]),
                 "candidates": {k: c for k, c in cands.items()
                                if k not in promoted}}
    for k in promoted:
        new_state["established"][k] = {
            "on": run_on, "basis": f"held on {ESTABLISH_AFTER} nights running"}
    if not read_only and new_state != state:
        _save(health_root, new_state)

    n_est, n_cand = len(state["established"]), len(new_state["candidates"])
    if breaks:
        more = f" (+{len(breaks) - 6} more)" if len(breaks) > 6 else ""
        outcome, detail = "AMBER", (
            f"{len(breaks)} of {n_est} established relation(s) between stores "
            "no longer hold: " + "; ".join(breaks[:6]) + more)
    elif n_est == 0:
        outcome, detail = "SKIPPED", (
            f"UNMEASURED — no relation is established yet; {n_cand} are being "
            f"watched toward {ESTABLISH_AFTER} nights")
    else:
        outcome, detail = "GREEN", (
            f"all {n_est} established relations between stores hold; "
            f"{n_cand} more are being watched toward {ESTABLISH_AFTER} nights")
    return CheckReceipt(
        run_on=run_on, checker="GROUNDED", component_no=50,
        component_label="Harness itself", question_id=QUESTION_ID,
        outcome=outcome, seed=None,
        inputs_note=f"{len(prof)} row stores; subset, agree, implies, count, divides",
        detail=detail), breaks

"""F288 / CL-1233, CL-1325 gate: does the config validator refuse every malformed mutation of the
shipped config and pass every healthy one? (session A7, 2026-12-24)

Runs the SHIPPED `config_schema.validate` over random mutations of the SHIPPED `config/system.yaml`,
and the SHIPPED `RuntimePipeline` on a sample of them.

  py -3.14 scripts/mc_f288_config_schema.py --fresh YYYYMMDD --out artifacts/R-F288/gate.json
  add --plant-coercing or --plant-tolerant to run that RED plant

Pre-registered in research/R-F288-config-schema.md section 9; the R24 literal governs.
"""
from __future__ import annotations

import argparse
import copy
import json
import pathlib
import random
import string
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import yaml                                                        # noqa: E402

from adaptive_apex.config import load_yaml                         # noqa: E402
from adaptive_apex.runtime import config_schema as CS              # noqa: E402

R24 = {
    "red": [
        "--plant-coercing: the type check is truthiness-permissive (every value is of every kind, "
        "the getter's bool() behaviour); MUST breach G1 on the WRONG_TYPE mutations",
        "--plant-tolerant: an undeclared key is ignored (the pre-F288 loader); MUST breach G1 on "
        "the TYPO and ADDED mutations"],
    "green": [
        "G1 every RED-class mutation (TYPO: one declared leaf's key renamed by one character "
        "insert, delete or substitution, never onto a declared sibling; WRONG_TYPE: one leaf "
        "replaced by a value of another kind, including the strings 'false'/'true' for a bool; "
        "INERT: one INERT leaf set to another value of its own kind; ADDED: one undeclared key "
        "added to a random declared block) is refused, and a violation names the mutated path "
        "with the expected kind: refusal rate == 1.0 in every class",
        "G2 every HEALTHY mutation (a READ or DOCUMENTARY leaf set to another value of its own "
        "kind; a random declared leaf deleted; the file re-serialised unchanged) validates with "
        "no violation: false-refusal rate == 0.0 in every class",
        "G3 RuntimePipeline construction agrees with validate on every sampled mutation: it "
        "raises ConfigInvalid exactly when validate is non-empty"],
    "reported_not_gated": ["the count of each violation kind; mutations skipped as collisions"],
    "same_path": "config_schema.validate over config/system.yaml; RuntimePipeline(config_path)",
    "seeds": {"fixed": [288], "fresh": "the run day"},
    "replicates": {"per_class": 400, "pipeline_sample": 40},
}


def _leaves(node, prefix=""):
    for k, v in node.items():
        p = f"{prefix}.{k}" if prefix else k
        if isinstance(v, dict) and p not in _DECLARED:
            yield from _leaves(v, p)
        else:
            yield p


_DECLARED = {l.path: l for l in CS.SYSTEM_SCHEMA}
_BLOCKS = sorted({l.path.rsplit(".", 1)[0] for l in CS.SYSTEM_SCHEMA if "." in l.path})


def _parent(cfg, path):
    node = cfg
    for part in path.split(".")[:-1]:
        node = node[part]
    return node, path.split(".")[-1]


def _other_of_kind(rng, kind, old):
    for _ in range(50):
        v = {"bool": lambda: not old,
             "int": lambda: rng.randint(0, 500),
             "number": lambda: round(rng.uniform(0.001, 500.0), 3),
             "str": lambda: "".join(rng.choice(string.ascii_lowercase) for _ in range(8)),
             "list[str]": lambda: [rng.choice(["a", "b", "close_d"]) for _ in range(rng.randint(0, 3))],
             "mapping[str,str]": lambda: {"X": str(rng.randint(1, 10 ** 8))}}[kind]()
        if v != old:
            return v
    raise RuntimeError(kind)


_WRONG = {"bool": ["false", "true", 0, 1, None], "int": ["65", 6.5, True, None],
          "number": ["25.0", True, float("nan"), None, [1.0]], "str": [1, True, ["x"], None],
          "list[str]": ["a", [1], {"a": "b"}, None], "mapping[str,str]": [["x"], {"X": 1}, "x", None]}


def _typo(rng, leaf):
    i = rng.randrange(len(leaf) + 1)
    op = rng.choice(("ins", "del", "sub"))
    c = rng.choice(string.ascii_lowercase + "_")
    if op == "ins":
        return leaf[:i] + c + leaf[i:]
    if op == "del" and len(leaf) > 1:
        i = min(i, len(leaf) - 1)
        return leaf[:i] + leaf[i + 1:]
    i = min(i, len(leaf) - 1)
    return leaf[:i] + c + leaf[i + 1:]


def mutate(rng, base, cls):
    """(cfg, expected_kind or None, path) — None for a healthy mutation; or None if skipped."""
    cfg = copy.deepcopy(base)
    present = [p for p in _leaves(cfg) if p in _DECLARED]
    if cls == "TYPO":
        p = rng.choice(present)
        node, leaf = _parent(cfg, p)
        new = _typo(rng, leaf)
        prefix = p.rsplit(".", 1)[0] + "." if "." in p else ""
        if new == leaf or new in node or (prefix + new) in _DECLARED or (prefix + new).rstrip(".") in _BLOCKS:
            return None
        node[new] = node.pop(leaf)
        return cfg, "UNKNOWN_KEY", prefix + new
    if cls == "WRONG_TYPE":
        p = rng.choice(present)
        lf = _DECLARED[p]
        choices = [w for w in _WRONG[lf.kind] if not (w is None and lf.nullable)]
        node, leaf = _parent(cfg, p)
        node[leaf] = rng.choice(choices)
        return cfg, "WRONG_TYPE", p
    if cls == "INERT":
        p = rng.choice([q for q in present if _DECLARED[q].status == CS.INERT])
        node, leaf = _parent(cfg, p)
        node[leaf] = _other_of_kind(rng, _DECLARED[p].kind, node[leaf])
        return cfg, "INERT_VALUE", p
    if cls == "ADDED":
        blk = rng.choice([b for b in _BLOCKS if b in _present_blocks(cfg)
                          and _DECLARED.get(b) is None])
        node = cfg
        for part in blk.split("."):
            node = node[part]
        key = "x_" + "".join(rng.choice(string.ascii_lowercase) for _ in range(6))
        node[key] = rng.choice([True, 1, "v", 2.5])
        return cfg, "UNKNOWN_KEY", f"{blk}.{key}"
    if cls == "H_VALUE":
        p = rng.choice([q for q in present if _DECLARED[q].status != CS.INERT])
        node, leaf = _parent(cfg, p)
        node[leaf] = _other_of_kind(rng, _DECLARED[p].kind, node[leaf])
        return cfg, None, p
    if cls == "H_DELETE":
        p = rng.choice(present)
        node, leaf = _parent(cfg, p)
        del node[leaf]
        return cfg, None, p
    if cls == "H_SAME":
        return yaml.safe_load(yaml.safe_dump(cfg)), None, "<file>"
    raise ValueError(cls)


def _present_blocks(cfg):
    out = set()

    def walk(n, pre):
        for k, v in n.items():
            p = f"{pre}.{k}" if pre else k
            if isinstance(v, dict) and p not in _DECLARED:
                out.add(p)
                walk(v, p)
    walk(cfg, "")
    return out


RED_CLASSES = ("TYPO", "WRONG_TYPE", "INERT", "ADDED")
GREEN_CLASSES = ("H_VALUE", "H_DELETE", "H_SAME")


def run(seed, reps, sample, plant=None):
    if plant == "coercing":
        CS._kind_ok = lambda kind, v: True
    elif plant == "tolerant":
        orig = CS.validate

        def tolerant(cfg, schema=CS.SYSTEM_SCHEMA):
            return tuple(v for v in orig(cfg, schema) if v.kind != "UNKNOWN_KEY")
        CS.validate = tolerant
    rng = random.Random(seed)
    base = load_yaml("config/system.yaml")
    out, kinds, skipped, piped = {}, {}, 0, []
    for cls in RED_CLASSES + GREEN_CLASSES:
        hit, n = 0, 0
        while n < reps:
            m = mutate(rng, base, cls)
            if m is None:
                skipped += 1
                continue
            cfg, want, path = m
            n += 1
            vs = CS.validate(cfg)
            for v in vs:
                kinds[v.kind] = kinds.get(v.kind, 0) + 1
            if want is None:
                hit += not vs
            else:
                hit += (want, path) in {(v.kind, v.path) for v in vs}
            if len(piped) < sample * 7 and rng.random() < sample / reps:
                piped.append((cfg, bool(vs)))
        out[cls] = {"n": n, "ok": hit, "rate": hit / n}
    g3_bad = 0
    from adaptive_apex.runtime.pipeline import RuntimePipeline
    with tempfile.TemporaryDirectory() as td:
        for i, (cfg, invalid) in enumerate(piped):
            p = pathlib.Path(td) / f"c{i}.yaml"
            p.write_text(yaml.safe_dump(cfg), encoding="utf-8")
            try:
                RuntimePipeline(config_path=str(p))
                raised = False
            except CS.ConfigInvalid:
                raised = True
            except Exception:
                raised = None      # a later owner refused (e.g. a deleted required key)
            if raised is not None and raised != invalid:
                g3_bad += 1
            if raised is None and invalid:
                g3_bad += 1        # validate said invalid, the pipeline failed elsewhere first
    g1 = all(out[c]["rate"] == 1.0 for c in RED_CLASSES)
    g2 = all(out[c]["rate"] == 1.0 for c in GREEN_CLASSES)
    g3 = g3_bad == 0
    return {"seed": seed, "plant": plant, "classes": out, "violation_kinds": kinds,
            "skipped_collisions": skipped, "pipeline_sampled": len(piped), "g3_disagreements": g3_bad,
            "G1": g1, "G2": g2, "G3": g3, "green": g1 and g2 and g3}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh", required=True)
    ap.add_argument("--out")
    ap.add_argument("--plant-coercing", action="store_true")
    ap.add_argument("--plant-tolerant", action="store_true")
    a = ap.parse_args()
    plant = "coercing" if a.plant_coercing else "tolerant" if a.plant_tolerant else None
    reps, sample = R24["replicates"]["per_class"], R24["replicates"]["pipeline_sample"]
    res = {"R24": R24, "runs": [run(s, reps, sample, plant) for s in (288, int(a.fresh))]}
    res["green"] = all(r["green"] for r in res["runs"])
    text = json.dumps(res, indent=1, default=str)
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(text + "\n", a.out)
    for r in res["runs"]:
        print(r["seed"], r["plant"], {c: round(v["rate"], 4) for c, v in r["classes"].items()},
              "G1", r["G1"], "G2", r["G2"], "G3", r["G3"], f"(pipeline n={r['pipeline_sampled']})")
    print("GREEN" if res["green"] else "NOT GREEN")


if __name__ == "__main__":
    main()

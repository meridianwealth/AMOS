"""F203 / CL-790..795, step 1 of the four steps: break each option alone, on our stores.

Read-only. Run from the repo root:  py -3.14 research/measure_f203_step1.py [--vault PATH]
Prints the measurements research/R-F203-arch-ratifications.md section 11 cites.
Nothing is written anywhere.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

# ARCH-06 S28 [AMENDED v1.3] D5, transcribed from the vault text (S28 lines 28-34):
# "Environment | Maximum authority": LOCAL, DEVELOPMENT, TEST, REPLAY A1; SHADOW, PAPER A2;
# MICRO_LIVE A3; CONTROLLED A4; RECOVERY A0.
D5_ENV_MAX = {"LOCAL": "A1", "DEVELOPMENT": "A1", "TEST": "A1", "REPLAY": "A1",
              "SHADOW": "A2", "PAPER": "A2", "MICRO_LIVE": "A3", "CONTROLLED": "A4",
              "RECOVERY": "A0"}
RANK = ["A0", "A1", "A2", "A3", "A4", "A5"]


def env_ceiling() -> dict:
    from adaptive_apex.governance import authority as au
    m = au.AuthorityModel(gate_evidence={})
    cells, above = [], []
    reach_now, reach_d5 = {}, {}
    for stage, rule in sorted(au.STAGE_RULES.items()):
        for env in sorted(rule.environments, key=lambda e: e.value):
            r = m.resolve(au.AuthorityRequest(program_stage=stage, environment=env,
                                              authority_requested=au.AuthorityClass.A0))
            code = r.max_authority.value
            d5 = min(code, D5_ENV_MAX[env.value], key=RANK.index)
            cells.append((stage, env.value, code, d5))
            if RANK.index(code) > RANK.index(d5):
                above.append(f"stage {stage}/{env.value}: code {code}, D5 {d5}")
            reach_now[stage] = max(reach_now.get(stage, "A0"), code, key=RANK.index)
            reach_d5[stage] = max(reach_d5.get(stage, "A0"), d5, key=RANK.index)
    return {"cells": len(cells), "code_above_d5": above, "n_above": len(above),
            "max_reachable_per_stage_code": reach_now, "max_reachable_per_stage_d5": reach_d5,
            "stage_own_ceiling": {s: r.max_authority.value for s, r in au.STAGE_RULES.items()}}


def order_only_scenarios() -> dict:
    from adaptive_apex.scenarios import apex_harness_m11 as h
    out = {}
    for sid in ("A1-3", "A5-3", "B3-1", "J1-1", "G2-4", "G4-3"):
        c = h.classify(sid)
        ev = c.evidence
        out[sid] = {"kind": c.kind, "route": ev.route.value,
                    "defect_case": getattr(ev, "defect_case", None),
                    "unblocked_by": getattr(ev, "unblocked_by", None)}
    from adaptive_apex.runtime import universe_applicability as u
    statuses = Counter(u.status_for(e.scenario_id).value for e in u.REGISTER)
    return {"classify": out, "universe_register": {"entries": len(u.REGISTER), **statuses}}


_TOK_BARE = re.compile(r"(?<![A-Za-z0-9_-])([DEG])([0-9])(?![0-9]|-[0-9])")
_TOK_SCEN = re.compile(r"(?<![A-Za-z0-9_-])([A-K][0-9])-([0-9]+)(?![0-9])")


def namespace(vault: Path) -> dict:
    """Bare D/E/G codes (no member suffix) and scenario ids, by where they are written."""
    def scan(paths):
        bare, scen, files_scen = Counter(), Counter(), 0
        for p in paths:
            try:
                t = p.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            b = Counter(m.group(1) + m.group(2) for m in _TOK_BARE.finditer(t))
            s = [m.group(0) for m in _TOK_SCEN.finditer(t)]
            bare.update(b)
            scen.update(x.split("-")[0] for x in s)
            files_scen += bool(s)
        return bare, scen, files_scen
    code = [p for d in ("adaptive_apex", "scripts", "tools", "tests") for p in (ROOT / d).rglob("*.py")]
    arch = list((vault / "01-architecture").glob("*.md"))
    scen_dir = list((vault / "02-scenarios").glob("*.md"))
    cb, cs, cf = scan(code)
    ab, _, _ = scan(arch)
    _, ss, _ = scan(scen_dir)
    fams = sorted(ss)
    colliding = sorted(f for f in fams if f[0] in "DEG" and f in set(ab) | set(cb))
    return {"scenario_families_in_vault": fams,
            "families_whose_code_is_also_a_bare_design_code": colliding,
            "bare_D_E_G_in_architecture": dict(sorted(ab.items())),
            "bare_D_E_G_in_code": dict(sorted(cb.items())),
            "py_files_carrying_scenario_ids": cf, "py_files_scanned": len(code)}


def scope_axis() -> dict:
    import subprocess
    def grep(pat, *paths):
        r = subprocess.run(["git", "grep", "-n", "-E", pat, "--", *paths], cwd=ROOT,
                           capture_output=True, text=True)
        return [ln for ln in r.stdout.splitlines() if ln]
    ks = grep(r"KillSwitchScope\.(VENUE|INSTRUMENT|STRATEGY)|Scope\.(VENUE|INSTRUMENT|STRATEGY)",
              "adaptive_apex", "scripts")
    prod = [ln for ln in ks if "/scenarios/" not in ln and "scripts/mc_" not in ln
            and "kill_switch.py" not in ln]
    import yaml
    cfg = yaml.safe_load((ROOT / "config" / "system.yaml").read_text(encoding="utf-8"))

    def find(d, key):
        if isinstance(d, dict):
            for k, v in d.items():
                if k == key:
                    return v
                got = find(v, key)
                if got is not None:
                    return got
        return None
    return {"non_global_kill_scope_refs_outside_scenarios_mc_and_its_module": prod,
            "traded_universe (config/system.yaml)": find(cfg, "traded_universe")}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--vault", default=str(Path.home() / "Documents" / "AMOS-vault"))
    a = ap.parse_args()
    out = {"env_ceiling": env_ceiling(), "order_only": order_only_scenarios(),
           "namespace": namespace(Path(a.vault)), "scope_axis": scope_axis()}
    print(json.dumps(out, indent=1, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

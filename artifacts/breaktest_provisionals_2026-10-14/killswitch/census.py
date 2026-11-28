"""W-A: the authoring census. Classifies every way the global switch gets written
under (a) ruled, (b) lenient, (b') BOM-tolerant strict, (c) HEAD-before-705.
Writes census_results.json beside itself. Touches nothing outside scratch."""
import importlib.util, json, os, sys, codecs
from pathlib import Path

REPO = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod"
sys.path.insert(0, REPO)
HERE = Path(__file__).resolve().parent
CEN = HERE / "census"
SYN = HERE / "census_syn"
SYN.mkdir(exist_ok=True)

from adaptive_apex.runtime.kill_switch import KillSwitch as Ruled  # noqa
spec = importlib.util.spec_from_file_location("ks_head", HERE / "ks_head_pre705.py")
ks_head = importlib.util.module_from_spec(spec); spec.loader.exec_module(ks_head)


def read_ruled(p):
    r = Ruled(path=str(p)).check()
    return ("GO" if r["enabled"] and not r["fail_closed"] else "STOP"), r["status"]


def read_head(p):
    try:
        r = ks_head.KillSwitch(path=str(p)).check()
    except Exception as e:
        return "RAISE", type(e).__name__
    return ("GO" if r["enabled"] and not r["fail_closed"] else "STOP"), r["status"]


def _decode_bom(b):
    if b.startswith(codecs.BOM_UTF8):
        return b[3:].decode("utf-8")
    if b.startswith(codecs.BOM_UTF16_LE) or b.startswith(codecs.BOM_UTF16_BE):
        return b.decode("utf-16")
    return b.decode("utf-8")


TOK = {"true": True, "yes": True, "on": True, "1": True,
       "false": False, "no": False, "off": False, "0": False}


def read_alt(p, coerce):
    try:
        b = Path(p).read_bytes()
    except FileNotFoundError:
        return "STOP", "MISSING"
    except Exception:
        return "STOP", "UNREADABLE"
    try:
        d = json.loads(_decode_bom(b))
    except Exception:
        return "STOP", "CORRUPTED"
    if not isinstance(d, dict):
        return "STOP", "CORRUPTED"
    if "enabled" not in d:
        return "STOP", "NO_KEY"
    v = d["enabled"]
    if type(v) is bool:
        return ("GO" if v else "STOP"), "OK"
    if not coerce:
        return "STOP", "CORRUPTED"
    if type(v) is int and v in (0, 1):
        return ("GO" if v else "STOP"), "COERCED"
    if isinstance(v, str) and v.strip().lower() in TOK:
        return ("GO" if TOK[v.strip().lower()] else "STOP"), "COERCED"
    return "STOP", "CORRUPTED"


def syn(name, data: bytes):
    p = SYN / name
    p.write_bytes(data)
    return p


cases = []  # (name, path, intended, class)
# --- in-tree writers, real code on scratch paths
from adaptive_apex.testing import risk_switches
p = SYN / "intree_trip_operational.json"
risk_switches.trip_operational(sorted(risk_switches.OPERATIONAL_FAULTS)[0],
                               detail="breaktest", kill_switch_path=p)
cases.append(("in-tree risk_switches.trip_operational", p, "STOP", "in-tree"))
# KillSwitchMonitor._write_disabled body reproduced byte-for-byte via the same call
p = SYN / "intree_monitor_write_disabled.json"
p.write_text(json.dumps({"enabled": False, "fired_by": "KillSwitchMonitor",
                         "condition": "x", "threshold": 1, "source": "s",
                         "tick": 1, "scope": "GLOBAL", "scope_id": None},
                        indent=2), encoding="utf-8")
cases.append(("in-tree KillSwitchMonitor._write_disabled (same call)", p, "STOP", "in-tree"))

# --- real PowerShell 5.1 and cmd outputs
for f in sorted(CEN.iterdir()):
    n = f.name
    intended = "STOP" if "false" in n else "GO"
    cls = "PS5.1 default" if ("default" in n or n in ("ps51_gt_true.json", "ps51_gt_false.json",
                                                      "ps51_convertto_gt_true.json",
                                                      "ps51_convertto_setcontent_true.json",
                                                      "ps51_addcontent_new_true.json"))\
        else "PS5.1 explicit"
    if n.startswith("cmd_"):
        cls = "cmd default"
    if "stringtrue" in n:
        cls = "hand-typed value"
    if "interp" in n:
        cls = "PS5.1 interpolation trap"
    if "writealltext" in n:
        cls = "PS5.1 .NET default"
    cases.append((n, f, intended, cls))

# --- Python writers
p = SYN / "py_json_dump.json"
with open(p, "w", encoding="utf-8") as fh:
    json.dump({"enabled": True}, fh)
cases.append(("python json.dump(True) utf-8", p, "GO", "python default"))
p = SYN / "py_write_text_indent.json"
p.write_text(json.dumps({"enabled": True}, indent=2), encoding="utf-8")
cases.append(("python write_text(json.dumps indent)", p, "GO", "python default"))
p = SYN / "py_json_dump_sig.json"
with open(p, "w", encoding="utf-8-sig") as fh:
    json.dump({"enabled": True}, fh)
cases.append(("python json.dump encoding=utf-8-sig", p, "GO", "python explicit"))
p = SYN / "py_str_True.json"
p.write_text(str({"enabled": True}), encoding="utf-8")
cases.append(("python str(dict) -> {'enabled': True}", p, "GO", "hand/script slip"))

# --- editors by documented save defaults (bytes synthesised, GUI not driven)
body = b'{\r\n  "enabled": true\r\n}\r\n'
cases.append(("Notepad Win11 default (UTF-8, no BOM)", syn("np11_true.json", body), "GO", "editor default"))
cases.append(("Notepad Win11 'UTF-8 with BOM'", syn("np11_bom_true.json", codecs.BOM_UTF8 + body), "GO", "editor explicit"))
cases.append(("Notepad legacy (<1903) default ANSI", syn("np_legacy_true.json", body), "GO", "editor default"))
cases.append(("Notepad 'Unicode' (UTF-16LE BOM)", syn("np_u16_true.json", body.decode().encode("utf-16")), "GO", "editor explicit"))
cases.append(("VS Code default (UTF-8, LF)", syn("vsc_true.json", body.replace(b"\r\n", b"\n")), "GO", "editor default"))
cases.append(("editor saved empty file", syn("empty.json", b""), "GO", "slip"))

# --- hand-typed values (intended state stated)
hv = [("true", "GO"), ("True", "GO"), ('"true"', "GO"), ('"True"', "GO"), ("1", "GO"),
      ('"yes"', "GO"), ('"on"', "GO"), ("TRUE", "GO"),
      ("false", "STOP"), ("False", "STOP"), ('"false"', "STOP"), ('"False"', "STOP"),
      ("0", "STOP"), ('"no"', "STOP"), ('"off"', "STOP"), ("null", "STOP"), ('""', "STOP"),
      ('"disabled"', "STOP"), ('"stop"', "STOP"), ('"0"', "STOP")]
for i, (v, intended) in enumerate(hv):
    cases.append((f'hand-typed {{"enabled": {v}}}',
                  syn(f"hand_{i:02d}.json", ('{"enabled": %s}' % v).encode()), intended, "hand-typed value"))
# non-object bodies (R-CL230-2's domain)
for i, (v, intended) in enumerate([("true", "GO"), ("false", "STOP"), ("[]", "STOP"), ("null", "STOP"),
                                    ('"enabled"', "GO"), ('[{"enabled": true}]', "GO"),
                                    ('[{"enabled": false}]', "STOP")]):
    cases.append((f"non-object body {v}", syn(f"nonobj_{i:02d}.json", v.encode()), intended, "hand-typed body"))
# typos / structure
for i, (v, intended) in enumerate([('{"enabled": true,}', "GO"), ('{"enable": true}', "GO"),
                                    ('{"Enabled": true}', "GO"), ("{enabled: true}", "GO"),
                                    ('{"enabled": true} // re-armed', "GO"),
                                    ('{"enabled": false, "enabled": true}', "GO"),
                                    ('{"enabled": true, "enabled": false}', "STOP")]):
    cases.append((f"typo {v}", syn(f"typo_{i:02d}.json", v.encode()), intended, "typo"))
# deletion
cases.append(("file deleted (intended stop by delete)", SYN / "__absent__.json", "STOP", "delete"))
cases.append(("file deleted ('reset' intending go)", SYN / "__absent__.json", "GO", "delete"))

DES = {"a_ruled": read_ruled, "b_lenient": lambda p: read_alt(p, True),
       "b2_bom_strict": lambda p: read_alt(p, False), "c_head705": read_head}
rows = []
tot = {d: {"STOP->GO": 0, "GO->STOP": 0, "RAISE": 0} for d in DES}
for name, p, intended, cls in cases:
    raw = p.read_bytes()[:12] if p.exists() else None
    r = {"case": name, "class": cls, "intended": intended,
         "bom": None if raw is None else (raw.startswith(codecs.BOM_UTF8) and "utf-8-bom"
                                          or raw[:2] in (codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE) and "utf-16-bom"
                                          or "none"),
         "head_bytes": None if raw is None else raw.hex()}
    for d, fn in DES.items():
        got, st = fn(p)
        r[d] = f"{got}:{st}"
        if got == "RAISE":
            tot[d]["RAISE"] += 1
            if intended == "GO":
                tot[d]["GO->STOP"] += 1
        elif intended == "STOP" and got == "GO":
            tot[d]["STOP->GO"] += 1
        elif intended == "GO" and got == "STOP":
            tot[d]["GO->STOP"] += 1
    rows.append(r)

out = {"n_cases": len(rows), "totals": tot, "rows": rows}
(HERE / "census_results.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
w = max(len(r["case"]) for r in rows)
for r in rows:
    print(f'{r["case"]:<{w}} {r["class"]:<24} {r["intended"]:<4} bom={str(r["bom"]):<10} '
          f'a={r["a_ruled"]:<22} b={r["b_lenient"]:<16} b2={r["b2_bom_strict"]:<16} c={r["c_head705"]}')
print(json.dumps(tot, indent=1))

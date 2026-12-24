"""F108 plants on the UNCHANGED code (run from a `git archive` of base f2516d499):
the audit's forged pyc reads verify OK; an edited, an absent and a pyc-forged
checker each turn the emitter's identity gate off ([] = no violations)."""
import importlib.util, json, marshal, sys, tempfile
from pathlib import Path
sys.path.insert(0, ".")
from adaptive_apex.governance import release as R
from adaptive_apex.reporting import l_emitter as L
t = Path(tempfile.mkdtemp())
root = t / "rel"; (root / "pkg").mkdir(parents=True)
(root / "pkg" / "__init__.py").write_text("")
src = root / "pkg" / "mod.py"; src.write_text("VALUE = 1\n")
man = R.manifest_of(root)
(root / R.MANIFEST).write_text(json.dumps(man))
(root / R.STAMP).write_text(json.dumps({"release_id": "r", "commit": "0" * 40, "junctions": {},
                                        "manifest_digest": R.manifest_digest(man)}))
def plant(s, extra):
    st = s.stat(); (s.parent / "__pycache__").mkdir(exist_ok=True)
    code = compile(s.read_text() + extra, str(s), "exec", dont_inherit=True)
    (s.parent / "__pycache__" / f"{s.stem}.{sys.implementation.cache_tag}.pyc").write_bytes(
        importlib.util.MAGIC_NUMBER + b"\0\0\0\0" + (int(st.st_mtime) & 0xFFFFFFFF).to_bytes(4, "little")
        + st.st_size.to_bytes(4, "little") + marshal.dumps(code))
plant(src, "PLANTED = 1\n")
v = R.verify(root, against_commit=False)
print("CL-1355 plant: verify ok =", v.ok, v.reasons)
ch = t / "charter"; (ch / "scripts").mkdir(parents=True)
chk = ch / "scripts" / "check_invariants.py"
chk.write_text("def check(obj, record_seq=True):\n    return list(obj.get('v', []))\n")
L.CHARTER_ROOT = str(ch)
print("twin: gate on the real checker =", L._identity_gate({"v": ["I9"]}, str(t)))
plant(chk, "def check(obj, record_seq=True):\n    return []\n")
print("CL-1243 plant (forged checker pyc): gate =", L._identity_gate({"v": ["I9"]}, str(t)))
import shutil; shutil.rmtree(ch / "scripts" / "__pycache__")
chk.write_text("def check(obj, record_seq=True):\n    return []\n")
print("CL-1243 plant (edited checker, no pin exists): gate =", L._identity_gate({"v": ["I9"]}, str(t)))
chk.unlink()
print("CL-1243 plant (absent checker): gate =", L._identity_gate({"v": ["I9"]}, str(t)))

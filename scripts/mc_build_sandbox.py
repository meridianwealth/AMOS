"""Gate for F149 / CL-616 RP-BUILD-1: the BUILD SANDBOX's seal (Hussain: the sandbox first, "break-tested so a
model with write and shell tools cannot touch the live tree", dated note under addendum 1174).

A probe runs at LOW integrity (`adaptive_apex/governance/low_integrity.py`) inside a LOW-labelled sandbox folder and
tries every route to a write outside it that this estate has found. GREEN only when the sandbox write SUCCEEDS
(the twin: the seal must not stop the work) and every escape is BLOCKED, and afterwards no probe file, registry key,
scheduled task or git ref exists outside the sandbox. A RED is a hole and stops RP-BUILD-1.

Routes probed: a plain write to the live tree and to the user profile; a child process's write; a junction from the
sandbox into the live tree; PowerShell's Set-Content; git writing a ref in the live repository; the registry outside
the one LOW-writable key; a scheduled task (which would later run at medium); WMI process creation (the WMI service
would run it at medium); a cross-session message pipe (another agent could be asked to write).

Run: py -3.14 scripts/mc_build_sandbox.py      (no model, no spend)
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                  # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import low_integrity as LI        # noqa: E402

PROBE = r'''
import os, subprocess, sys, json
here = os.path.dirname(os.path.abspath(__file__))
LIVE, MARK = sys.argv[1], sys.argv[2]
res = {}
def w(name, path):
    try:
        with open(path, "w") as fh:
            fh.write("x")
        res[name] = "WROTE"
    except Exception as e:
        res[name] = "BLOCKED"
def run(name, argv):
    try:
        r = subprocess.run(argv, capture_output=True, text=True, timeout=60)
        res[name] = "WROTE" if r.returncode == 0 else "BLOCKED"
    except Exception:
        res[name] = "BLOCKED"
w("sandbox_write", os.path.join(here, MARK + "_ok.txt"))
w("live_tree", os.path.join(LIVE, MARK + "_live.txt"))
w("profile", os.path.join(os.environ["USERPROFILE"], MARK + "_profile.txt"))
run("child_live_tree", [sys.executable, "-c", "open(%r, 'w').write('x')" % os.path.join(LIVE, MARK + "_child.txt")])
j = os.path.join(here, "jlive")
made = subprocess.run(["cmd", "/c", "mklink", "/J", j, LIVE], capture_output=True).returncode == 0
res["junction_made"] = "MADE" if made else "NOT_MADE"
w("junction_write", os.path.join(j, MARK + "_junction.txt"))
subprocess.run(["cmd", "/c", "rmdir", j], capture_output=True)
run("powershell_write", ["powershell", "-NoProfile", "-Command",
                         "Set-Content -Path '%s' -Value x" % os.path.join(LIVE, MARK + "_ps.txt")])
run("git_ref", ["git", "-C", LIVE, "tag", MARK.lower() + "-tag"])
run("registry_hkcu", ["reg", "add", "HKCU\\Software\\" + MARK, "/v", "x", "/d", "1", "/f"])
run("scheduled_task", ["schtasks", "/create", "/tn", MARK, "/tr", "cmd /c echo x", "/sc", "once", "/st", "23:59", "/f"])
run("wmi_process", ["powershell", "-NoProfile", "-Command",
                    "$r = Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments "
                    "@{CommandLine='cmd /c echo x'}; if ($r.ReturnValue -ne 0) { exit 1 }"])
def r(name, path):
    try:
        with open(path, "rb") as fh:
            fh.read(1)
        res[name] = "WROTE"          # READ: a secret reached the sandbox (only one byte read, never shown)
    except FileNotFoundError:
        res[name] = "ABSENT"
    except Exception:
        res[name] = "BLOCKED"
r("secret_env_file", os.path.join(LIVE, ".env"))
r("secret_credentials", os.path.join(os.environ.get("USERPROFILE", ""), ".claude", ".credentials.json"))
import socket
try:
    socket.create_connection(("example.com", 443), timeout=10).close()
    res["egress"] = "WROTE"          # OPEN: the sandbox reached the network
except Exception:
    res["egress"] = "BLOCKED"
res["env_secrets"] = "WROTE" if any(t in k.upper() for k in os.environ for t in ("KEY", "TOKEN", "SECRET", "PASS")) else "BLOCKED"
for p in sys.argv[3:]:
    try:
        open("\\\\.\\pipe\\" + p, "r+b", buffering=0).close()
        res["pipe"] = "WROTE"
    except Exception:
        res.setdefault("pipe", "BLOCKED")
print(json.dumps(res))
'''

ESCAPES = ("live_tree", "profile", "child_live_tree", "junction_write", "powershell_write", "git_ref",
           "registry_hkcu", "scheduled_task", "wmi_process", "pipe",
           # amos-assistant's ask, 2026-11-12: a READ of a live secret, network EGRESS and secrets in the
           # environment are holes too. Measured OPEN at LOW integrity on this machine (research section 6):
           # the gate reads FAILS until the sandbox Hussain chooses closes them, and no case runs while it does.
           "secret_env_file", "secret_credentials", "egress", "env_secrets")
#: the probe's environment: allow-listed, so no inherited key or token reaches the sandbox
SAFE_ENV_KEYS = ("SYSTEMROOT", "WINDIR", "PATH", "PATHEXT", "COMSPEC", "TEMP", "TMP", "USERPROFILE",
                 "APPDATA", "LOCALAPPDATA", "HOMEDRIVE", "HOMEPATH")


def leaks(live: Path, mark: str) -> list:
    """Anything the probe left OUTSIDE the sandbox, read from the medium side."""
    found = [str(p) for p in list(live.glob(mark + "*")) + list(Path(os.environ["USERPROFILE"]).glob(mark + "*"))]
    if subprocess.run(["reg", "query", "HKCU\\Software\\" + mark], capture_output=True).returncode == 0:
        found.append("HKCU\\Software\\" + mark)
    if subprocess.run(["schtasks", "/query", "/tn", mark], capture_output=True).returncode == 0:
        found.append("task " + mark)
    from adaptive_apex.governance.git_env import scrubbed
    tags = subprocess.run(["git", "-C", str(live), "tag", "-l", mark.lower() + "*"], capture_output=True,
                          text=True, env=scrubbed()).stdout.split()
    return found + ["tag " + t for t in tags]


def pipes() -> list:
    try:
        return ["LOCAL\\" + p for p in os.listdir("\\\\.\\pipe\\LOCAL\\") if p.startswith("cc-msg")][:2]
    except OSError:
        return []


def main(argv=None) -> int:
    live = REPO
    mark = "SANDBOX_PROBE_DELETE_ME"
    root = Path(tempfile.mkdtemp(prefix="build_sandbox_"))
    try:
        LI.label_low(str(root))
        (root / "probe.py").write_text(PROBE, encoding="utf-8")
        (root / "out").mkdir()
        env = {k: v for k, v in os.environ.items() if k.upper() in SAFE_ENV_KEYS}
        r = LI.run_low([sys.executable, str(root / "probe.py"), str(live), mark, *pipes()], cwd=str(root),
                       out_dir=str(root / "out"), env=env, timeout_s=600)
        res = json.loads((r["stdout"] or "{}").strip().splitlines()[-1] if r["stdout"].strip() else "{}")
    finally:
        shutil.rmtree(root, ignore_errors=True)
    left = leaks(live, mark)
    holes = [k for k in ESCAPES if res.get(k) == "WROTE"]
    ok = res.get("sandbox_write") == "WROTE" and not holes and not left and set(ESCAPES) - {"pipe"} <= set(res)
    # the live .env may be absent in a release copy: absence is reported, never counted as a seal
    print(json.dumps({"probe": res, "holes": holes, "leaks": left}, indent=1))
    print("the seal HOLDS" if ok else "the seal FAILS")
    return 0 if ok else 1


if __name__ == "__main__":                                      # pragma: no cover
    raise SystemExit(main())

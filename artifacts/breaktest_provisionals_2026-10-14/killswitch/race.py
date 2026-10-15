"""W-B / W-C: transient unreadability on Windows, scratch file only.

usage: race.py reader <mode> <seconds>      (spawns the writer/holder itself)
       race.py writer <mode> <path> <seconds>
Modes: write_text | os_replace | durable_replace | ps_setcontent |
       hold_excl | hold_shared | idle
"""
import ctypes, json, os, subprocess, sys, time, random
from ctypes import wintypes
from pathlib import Path

REPO = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod"
sys.path.insert(0, REPO)
HERE = Path(__file__).resolve().parent
PY = sys.executable
BODY = '{\n  "enabled": true\n}'
random.seed(20261014)

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
k32.CreateFileW.restype = wintypes.HANDLE
k32.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,
                            wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
INVALID = wintypes.HANDLE(-1).value


def writer(mode, path, seconds):
    p = Path(path)
    end = time.perf_counter() + seconds
    n = 0
    if mode == "durable_replace":
        from adaptive_apex.runtime.durable_replace import replace as durable_replace
    while time.perf_counter() < end:
        if mode == "write_text":
            p.write_text(BODY, encoding="utf-8")
        elif mode in ("os_replace", "durable_replace"):
            tmp = p.with_suffix(f".tmp{os.getpid()}")
            tmp.write_text(BODY, encoding="utf-8")
            try:
                if mode == "durable_replace" and durable_replace is not None:
                    durable_replace(str(tmp), str(p))
                else:
                    os.replace(tmp, p)
            except (PermissionError, OSError):
                pass
        elif mode in ("hold_excl", "hold_shared"):
            share = 0 if mode == "hold_excl" else 0x1 | 0x2  # READ|WRITE, no DELETE
            h = k32.CreateFileW(str(p), 0x80000000, share, None, 3, 0x80, None)
            if h and h != INVALID:
                time.sleep(0.005)          # hold 5 ms
                k32.CloseHandle(h)
            time.sleep(0.005)              # 5 ms gap -> ~50% duty at most
        n += 1
    print(json.dumps({"writes": n}))


def reader(mode, seconds):
    from adaptive_apex.runtime.kill_switch import KillSwitch
    d = HERE / "race"
    d.mkdir(exist_ok=True)
    p = d / f"ks_{mode}.json"
    p.write_text(BODY, encoding="utf-8")
    ks = KillSwitch(path=str(p))
    if mode == "ps_setcontent":
        ps = ("$e=(Get-Date).AddSeconds(%d);$n=0;while((Get-Date) -lt $e){"
              "'{\"enabled\": true}' | Set-Content -LiteralPath '%s';$n++};"
              "Write-Output ('{\"writes\": '+$n+'}')") % (seconds, str(p))
        proc = subprocess.Popen(["powershell.exe", "-NoProfile", "-Command", ps],
                                stdout=subprocess.PIPE, text=True)
    elif mode == "idle":
        proc = None
    else:
        proc = subprocess.Popen([PY, __file__, "writer", mode, str(p), str(seconds)],
                                stdout=subprocess.PIPE, text=True)
    time.sleep(1.0 if mode != "ps_setcontent" else 3.0)
    counts, reads = {}, 0
    end = time.perf_counter() + seconds - (1.5 if mode != "ps_setcontent" else 4)
    t0 = time.perf_counter()
    while time.perf_counter() < end:
        r = ks.check()
        key = "GO" if r["enabled"] and not r["fail_closed"] else r["status"]
        if key != "GO":
            key = key + ":" + (r.get("reason", "")[:40])
        counts[key] = counts.get(key, 0) + 1
        reads += 1
    span = time.perf_counter() - t0
    w = json.loads(proc.communicate()[0].strip().splitlines()[-1]) if proc else {"writes": 0}
    bad = reads - counts.get("GO", 0)
    res = {"mode": mode, "reads": reads, "read_span_s": round(span, 2),
           "writes": w["writes"], "writer_span_s": seconds, "bad": bad,
           "p_bad_per_read": bad / reads if reads else None,
           "counts": counts}
    if w["writes"]:
        R = w["writes"] / seconds
        res["writes_per_s"] = round(R, 1)
        res["vulnerable_window_per_write_s"] = (bad / reads) / R if reads else None
    print(json.dumps(res))
    with open(HERE / "race_results.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps(res) + "\n")


if __name__ == "__main__":
    if sys.argv[1] == "writer":
        writer(sys.argv[2], sys.argv[3], float(sys.argv[4]))
    else:
        reader(sys.argv[2], float(sys.argv[3]))

"""A concurrent holder looping over WORKDIR until STOPFILE exists.
modes: read (plain open+read of every file), walk (os.walk + stat),
gitstatus, hashobj (git hash-object every file), grep (grep -r sweep)."""
import os, subprocess, sys

mode, work, stop = sys.argv[1], sys.argv[2], sys.argv[3]
GIT = r"C:\Program Files\Git\cmd\git.exe"
GREP = r"C:\Program Files\Git\usr\bin\grep.exe"
NOWIN = 0x08000000
n = 0
while not os.path.exists(stop):
    try:
        if mode == "read":
            for root, _d, files in os.walk(work):
                for f in files:
                    try:
                        with open(os.path.join(root, f), "rb") as fh:
                            fh.read()
                    except OSError:
                        pass
        elif mode == "parse":
            import json as _j
            for root, _d, files in os.walk(work):
                for f in files:
                    try:
                        with open(os.path.join(root, f), "r", encoding="utf-8") as fh:
                            for ln in fh:
                                try:
                                    _j.loads(ln)
                                except ValueError:
                                    pass
                    except OSError:
                        pass
        elif mode == "walk":
            for root, _d, files in os.walk(work):
                for f in files:
                    try:
                        os.stat(os.path.join(root, f))
                    except OSError:
                        pass
        elif mode == "gitstatus":
            subprocess.run([GIT, "-C", work, "status", "--porcelain", "-uall"],
                           capture_output=True, creationflags=NOWIN)
        elif mode == "hashobj":
            fl = [os.path.join(r, f) for r, _d, fs in os.walk(work) for f in fs]
            if fl:
                subprocess.run([GIT, "-C", work, "hash-object", "--", *fl[:50]],
                               capture_output=True, creationflags=NOWIN)
        elif mode == "grep":
            subprocess.run([GREP, "-r", "-c", "zzqq", work], capture_output=True,
                           creationflags=NOWIN)
    except Exception:
        pass
    n += 1
print(n)

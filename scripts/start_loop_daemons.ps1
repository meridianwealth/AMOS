# AMOS loop daemons - SUPERSEDED 2026-09-16 by scripts/daemon_manager.py.
#
# This script's cmd-wrapper launch, lack of version-awareness, and
# reliance on CommandLine matching produced the "stale ghost daemon"
# class of failure (a daemon running old code kept overwriting emits;
# restart was unreliable; dead processes left locked log handles).
# R-DAEMON records the diagnosis. The reliable lifecycle now lives in
# the Python manager: PID files, git-commit stamping, subprocess.Popen
# (no shell, no quotes), taskkill /T /F, and ghost clearing.
#
# The scheduled task "AMOS Loop Manager" runs `daemon_manager.py ensure`
# at boot/logon and every 5 min. This shim only delegates, so any old
# reference to it keeps working.
$repo = "C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod"
$py = "C:\Users\info\AppData\Local\Python\pythoncore-3.14-64\python.exe"
& $py "$repo\scripts\daemon_manager.py" ensure

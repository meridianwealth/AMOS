# AMOS loop daemons - guarded starter (installed 2026-09-07).
# Invoked by the scheduled task "AMOS Loop Daemons Guard", and safe to
# run by hand: a daemon already running is SKIPPED - one daemon per loop,
# never two - so this never double-starts anything.
#
# Arguments are the daemons' own original arguments, verbatim - reboot-
# proofing must not change loop semantics. Continuous mode re-keys cells
# by each instrument's latest data date, so a restart re-asks nothing.
#
# 2026-09-16: two gaps closed after a 04:05 reboot left the estate dark
# until logon (~10:18). (1) The guard now APPENDS its own actions to
# data\health\daemon_starts.log - previously only hand-runs with a shell
# redirect ever landed there, so nine days of guard cycles left no trace
# and a dead estate was indistinguishable from a quiet one. (2) The
# charter bridge (UI, 127.0.0.1:8787) joins the guarded set with its own
# working directory; its match pattern is the path fragment, not the
# bare name, so it cannot collide with another serve.py.

$repo = "C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod"
# INTERPRETER PINNED (2026-09-08, health finding Q32): scheduled/logon
# contexts resolved a bare `python` to an interpreter missing the
# estate's packages. Absolute path removes the whole class.
$python = "C:\Users\info\AppData\Local\Python\pythoncore-3.14-64\python.exe"
$charter = "C:\dev\AdaptiveApex\apex_wiring_charter_v41\charter"
$startLog = Join-Path $repo "data\health\daemon_starts.log"

$loops = @(
    @{ Name = "loop_fabric";     Match = "loop_fabric";           Args = "scripts/loop_fabric.py --run-on 2026-09-04 --continuous --interval-seconds 3600"; Log = "data\prospecting\fabric_run.log"; Dir = $repo },
    @{ Name = "loop_background"; Match = "loop_background";       Args = "scripts/loop_background.py --run-on 2026-09-01 --continuous";                     Log = "data\loop_state\bg_run.log";     Dir = $repo },
    @{ Name = "loop_tester";     Match = "loop_tester";           Args = "scripts/loop_tester.py --run-on 2026-09-03 --continuous --interval-seconds 3600"; Log = "data\tester\loop_run.log";       Dir = $repo },
    @{ Name = "charter_bridge";  Match = "bridge[\\/]serve\.py";  Args = "bridge/serve.py";                                                                 Log = "$repo\data\health\bridge_run.log"; Dir = $charter }
)

$procs = Get-CimInstance Win32_Process -Filter "Name like 'python%'" |
    Select-Object -ExpandProperty CommandLine

foreach ($loop in $loops) {
    $running = $procs | Where-Object { $_ -match $loop.Match }
    if ($running) {
        $msg = (Get-Date -Format s) + " " + $loop.Name + ": already running - skipped"
        Write-Output $msg
        continue
    }
    $cmdline = "/c `"$python`" " + $loop.Args + " >> " + $loop.Log + " 2>&1"
    Start-Process -FilePath "cmd.exe" -ArgumentList $cmdline `
        -WorkingDirectory $loop.Dir -WindowStyle Hidden
    $msg = (Get-Date -Format s) + " " + $loop.Name + ": STARTED headless, log " + $loop.Log
    Write-Output $msg
    Add-Content -Path $startLog -Value $msg -Encoding utf8
}

# AMOS loop daemons - guarded starter (installed 2026-09-07).
# Invoked by the scheduled task "AMOS Loop Daemons" at logon, and safe to
# run by hand: a loop already running is SKIPPED - one daemon per loop,
# never two - so this never double-starts anything.
#
# Arguments are the daemons' own original arguments, verbatim - reboot-
# proofing must not change loop semantics. Continuous mode re-keys cells
# by each instrument's latest data date, so a restart re-asks nothing.

$repo = "C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod"
# INTERPRETER PINNED (2026-09-08, health finding Q32): scheduled/logon
# contexts resolved a bare `python` to an interpreter missing the
# estate's packages. Absolute path removes the whole class.
$python = "C:\Users\info\AppData\Local\Python\pythoncore-3.14-64\python.exe"

$loops = @(
    @{ Name = "loop_fabric";     Args = "scripts/loop_fabric.py --run-on 2026-09-04 --continuous --interval-seconds 3600"; Log = "data\prospecting\fabric_run.log" },
    @{ Name = "loop_background"; Args = "scripts/loop_background.py --run-on 2026-09-01 --continuous";                     Log = "data\loop_state\bg_run.log" },
    @{ Name = "loop_tester";     Args = "scripts/loop_tester.py --run-on 2026-09-03 --continuous --interval-seconds 3600"; Log = "data\tester\loop_run.log" }
)

$procs = Get-CimInstance Win32_Process -Filter "Name like 'python%'" |
    Select-Object -ExpandProperty CommandLine

foreach ($loop in $loops) {
    $running = $procs | Where-Object { $_ -match $loop.Name }
    if ($running) {
        $msg = (Get-Date -Format s) + " " + $loop.Name + ": already running - skipped"
        Write-Output $msg
        continue
    }
    $cmdline = "/c `"$python`" " + $loop.Args + " >> " + $loop.Log + " 2>&1"
    Start-Process -FilePath "cmd.exe" -ArgumentList $cmdline `
        -WorkingDirectory $repo -WindowStyle Hidden
    $msg = (Get-Date -Format s) + " " + $loop.Name + ": STARTED headless, log " + $loop.Log
    Write-Output $msg
}

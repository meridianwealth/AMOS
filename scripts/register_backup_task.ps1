# Register the scheduled task "AMOS Nightly Backup" (F104 / CL-368).
#
# NOT RUN BY ANY SESSION. Option (A) was ruled by Hussain in ledger addendum
# 863; the deploy key, the task and the first push are his acts (addenda 859
# and 863). Run it yourself, from an ordinary PowerShell, when you are ready:
#
#     powershell -ExecutionPolicy Bypass -File scripts\register_backup_task.ps1
#
# Before the first scheduled run, once, by hand:
#     py -3.14 scripts\run_backup.py --dry-run       # guard + plan, nothing sent or written
#     py -3.14 scripts\run_backup.py --dest D:\AMOS-backup --drill always   # the first copy, drilled, no push
#
# The task runs as the current user with S4U and Limited rights, the same
# principal as "AMOS Health Checker Nightly", at 05:30, three hours after the
# nightly starts at 02:30. To push with the deploy key rather than your own key,
# set AMOS_BACKUP_SSH_KEY in the user environment to the key's path first.
$ErrorActionPreference = 'Stop'
$repo   = 'C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod'
$cmd    = Join-Path $repo 'scripts\run_backup_nightly.cmd'
New-Item -ItemType Directory -Force (Join-Path $repo 'data\governance\backup') | Out-Null
$action    = New-ScheduledTaskAction -Execute $cmd -WorkingDirectory $repo
$trigger   = New-ScheduledTaskTrigger -Daily -At '05:30'
$principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType S4U -RunLevel Limited
$settings  = New-ScheduledTaskSettingsSet -StartWhenAvailable -DontStopIfGoingOnBatteries `
               -ExecutionTimeLimit (New-TimeSpan -Hours 3) -MultipleInstances IgnoreNew
Register-ScheduledTask -TaskName 'AMOS Nightly Backup' -Action $action -Trigger $trigger `
    -Principal $principal -Settings $settings `
    -Description 'F104 / CL-368: push the trunk and vault master through the guard, copy to D:\AMOS-backup, record.'
Get-ScheduledTask -TaskName 'AMOS Nightly Backup' | Format-List TaskName, State

@echo off
rem AMOS nightly backup (F104 / CL-368, option A ruled in ledger addendum 863).
rem Invoked by the Windows scheduled task "AMOS Nightly Backup", which Hussain
rem registers himself (scripts\register_backup_task.ps1): the push to GitLab and
rem the copy to D: are his outward acts (addenda 859, 863).
rem INTERPRETER PINNED, as run_health_checker_nightly.cmd (the Q32 finding).
rem AMOS_BACKUP_SSH_KEY names the deploy key; unset, ssh uses its default key.
cd /d "C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod"
"C:\Users\info\AppData\Local\Python\pythoncore-3.14-64\python.exe" scripts\run_backup.py --dest D:\AMOS-backup --push >> data\governance\backup\backup_run.log 2>&1

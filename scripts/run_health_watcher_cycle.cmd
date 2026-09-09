@echo off
rem AMOS health watcher — one 5-minute cycle (installed 2026-09-07).
rem Invoked by the Windows scheduled task "AMOS Health Watcher".
rem Quiet cycles log nothing; alarms and heartbeat go to data\health\.
rem INTERPRETER PINNED (2026-09-08, Q32 finding): absolute path, see
rem run_health_checker_nightly.cmd.
cd /d "C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod"
"C:\Users\info\AppData\Local\Python\pythoncore-3.14-64\python.exe" scripts\run_health_watcher.py >> data\health\watcher.log 2>&1

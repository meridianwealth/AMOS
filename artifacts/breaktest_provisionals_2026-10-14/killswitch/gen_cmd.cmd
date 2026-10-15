@echo off
cd /d "%~dp0census"
echo {"enabled": true}> cmd_echo_true.json
echo {"enabled": true} > cmd_echo_space_true.json
echo {"enabled": false}> cmd_echo_false.json

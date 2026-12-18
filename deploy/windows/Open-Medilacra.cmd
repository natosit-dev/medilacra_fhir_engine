@echo off
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0Medilacra.ps1" open
if errorlevel 1 pause

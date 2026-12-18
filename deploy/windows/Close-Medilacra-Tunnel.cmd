@echo off
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0Medilacra.ps1" close
if errorlevel 1 pause

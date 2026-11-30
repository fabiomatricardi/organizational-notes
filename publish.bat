@echo off
setlocal

:: Publish the encrypted log to the public viewer (GitHub Pages).
::
::   publish.bat                 the normal run: checkpoint, encrypt, push
::   publish.bat -DryRun         encrypt into the viewer folder, do not commit
::
:: Everything else lives in tools\publish.ps1. The password is prompted for
:: and never stored; the plaintext database is never copied or committed.
::
:: Uses powershell.exe (5.1, always present) rather than pwsh: the script needs
:: nothing newer, and the WindowsApps pwsh alias can be slow or unavailable in
:: some terminals.

cd /d "%~dp0"

powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\publish.ps1" %*

echo.
pause

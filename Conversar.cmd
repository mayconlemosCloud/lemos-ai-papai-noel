@echo off
cd /d "%~dp0"
for /f "delims=" %%i in ('powershell.exe -NoProfile -Command "(Get-AppxPackage OpenAI.Codex).InstallLocation"') do set "PATH=%%i\app\resources;%PATH%"
"%LocalAppData%\Programs\Python\Python312\pythonw.exe" natal.py



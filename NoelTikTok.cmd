@echo off
cd /d "%~dp0noel3d"
for /f "delims=" %%i in ('powershell.exe -NoProfile -Command "(Get-AppxPackage OpenAI.Codex).InstallLocation"') do set "PATH=%%i\app\resources;%PATH%"
start "" "%LocalAppData%\Programs\Python\Python312\pythonw.exe" live\iniciar_live.py %*

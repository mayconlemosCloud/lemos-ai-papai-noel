@echo off
chcp 65001 >nul
title IA do Papai Noel (feche para desligar)
cd /d "%~dp0noel3d"
set PYTHONIOENCODING=utf-8
"%LocalAppData%\Programs\Python\Python312\python.exe" -u ponte.py
pause

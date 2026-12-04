@echo off
rem Startet das Testlabor der Dynamic Icon Engine mit der lokalen venv (.venv).
rem Optionen werden durchgereicht, z. B.:  start_testlab.bat --color-scheme dark
setlocal
set "ROOT=%~dp0"
if not exist "%ROOT%.venv\Scripts\python.exe" (
  echo Lokale venv fehlt. Einmalig anlegen mit:
  echo   py -3.12 -m venv .venv
  echo   .venv\Scripts\python.exe -m pip install "PySide6>=6.8,<7" pytest
  exit /b 1
)
set "PYTHONPATH=%ROOT%src;%PYTHONPATH%"
"%ROOT%.venv\Scripts\python.exe" -m dynamic_icon_engine.testlab %*
exit /b %ERRORLEVEL%

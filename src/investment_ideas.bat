@echo off
REM Build investment ideas into Nsedata.investment-long-term / -medium-term / -short-term
REM from breakout scans, Screener order books, NSE bulk/block deals, and celebrity buys.
REM Celebrity buys are skipped by default (slow NSE shareholding fetch).
REM Extra args pass through, e.g.:
REM   investment_ideas.bat --with-celebrity
REM   investment_ideas.bat --only breakout
REM   investment_ideas.bat --only celebrity --celebrity-months 3
REM   investment_ideas.bat --months 6 --sleep 1.5
REM Output goes to src\output\investment_ideas_YYYYMMDD_HHMM.log
REM Educational only, not SEBI advice.

CD /D "%~dp0indian-trading-skills"
echo Now in directory: %CD%

if not exist "%~dp0output" mkdir "%~dp0output"
for /f %%d in ('powershell -NoProfile -Command "Get-Date -Format yyyyMMdd_HHmm"') do set STAMP=%%d
set LOG=%~dp0output\investment_ideas_%STAMP%.log

set PYTHONIOENCODING=utf-8
set PYTHONUNBUFFERED=1

echo Running investment-ideas ... log: %LOG%
py -3.10 skills\investment-ideas\scripts\run_investment_ideas.py %* <nul >"%LOG%" 2>&1
set RC=%ERRORLEVEL%

echo Exit code %RC%. Last lines:
powershell -NoProfile -Command "Get-Content -Tail 40 -Encoding UTF8 '%LOG%'"
exit /b %RC%

@echo off
REM Refresh Nsedata.scrip_news with scan-news-conviction using local FinBERT
REM headline sentiment (no API, no LLM tokens).
REM Extra args pass through, e.g.:
REM   scan_news_finbert.bat --scrips RELIANCE,TCS
REM   scan_news_finbert.bat --compare-sentiment
REM   scan_news_finbert.bat --recompute-only
REM Output goes to src\output\scan_news_finbert_YYYYMMDD_HHMM.log

CD /D "%~dp0indian-trading-skills"
echo Now in directory: %CD%

if not exist "%~dp0output" mkdir "%~dp0output"
for /f %%d in ('powershell -NoProfile -Command "Get-Date -Format yyyyMMdd_HHmm"') do set STAMP=%%d
set LOG=%~dp0output\scan_news_finbert_%STAMP%.log

set PYTHONIOENCODING=utf-8
set PYTHONUNBUFFERED=1
set TOKENIZERS_PARALLELISM=false

echo Running scan-news-conviction (FinBERT) ... log: %LOG%
py -3.10 skills\scan-news-conviction\scripts\ingest_scan_news.py --sentiment finbert %* <nul >"%LOG%" 2>&1
set RC=%ERRORLEVEL%

echo Exit code %RC%. Last lines:
powershell -NoProfile -Command "Get-Content -Tail 25 -Encoding UTF8 '%LOG%'"
exit /b %RC%

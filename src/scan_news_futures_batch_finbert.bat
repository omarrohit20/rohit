@echo off
REM Intraday scheduled BATCH news scan (FinBERT) -> Nsedata.scrip_news.
REM One batched pull per cycle from all sources (India RSS, Google News themes,
REM CNBC-TV18 / Zee Business / ET Now / ET results + TV stock calls, RBI/SEBI/IRDAI),
REM mapped to scrips; writes High conviction rows not yet captured in scrip_news.
REM Output shows live in this window AND in src\output\scan_news_futures_batch_YYYYMMDD_HHMM.log
REM
REM ---- Configure here (or override on the command line) ----
set START_TIME=09:00
set END_TIME=12:00
set INTERVAL_MIN=15
REM ------------------------------------------------------------
REM Extra args pass through, e.g.:
REM   scan_news_futures_batch_finbert.bat --once              (one cycle now, ignore window)
REM   scan_news_futures_batch_finbert.bat --universe all      (every NSE scrip, not only futures)
REM   scan_news_futures_batch_finbert.bat --write-mode all    (also Med/Low with new headlines)
REM   scan_news_futures_batch_finbert.bat --dry-run           (no Mongo writes)
REM   scan_news_futures_batch_finbert.bat --start 09:15 --end 15:30 --interval 10

CD /D "%~dp0indian-trading-skills"
echo Now in directory: %CD%

if not exist "%~dp0output" mkdir "%~dp0output"
for /f %%d in ('powershell -NoProfile -Command "Get-Date -Format yyyyMMdd_HHmm"') do set STAMP=%%d
set LOG=%~dp0output\scan_news_futures_batch_%STAMP%.log

set PYTHONIOENCODING=utf-8
set PYTHONUNBUFFERED=1
set TOKENIZERS_PARALLELISM=false

echo Batch news scan (FinBERT) %START_TIME%-%END_TIME% every %INTERVAL_MIN% min ... log: %LOG%
py -3.10 skills\scan-news-conviction-futures\scripts\batch_news_scheduler.py --sentiment finbert --start %START_TIME% --end %END_TIME% --interval %INTERVAL_MIN% --log "%LOG%" %* <nul
set RC=%ERRORLEVEL%

echo Exit code %RC%.
exit /b %RC%

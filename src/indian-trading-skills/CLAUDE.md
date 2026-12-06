# Claude — Indian Trading Skills

## Mongo Trade Agent

For local MongoDB multi-horizon trade/investment suggestions:

- Skill: `skills/mongo-trade-agent/SKILL.md`
- Why rules: `skills/mongo-trade-agent/references/priority-why.md`
- Scoring: `skills/mongo-trade-agent/references/conviction-sentiment.md`
- Helper: `skills/nsedata-trade-advisor/scripts/query_suggestions.py`
- Report: `skills/nsedata-trade-advisor/assets/four-horizon-report.md`

**Always:**
1. Use **all columns** from the given scan collection document(s).
2. Lead with **Priority | Symbol | LastDay% | Today% | Sentiment | Conviction | Prob% | Why** — add **Table** when multiple tables are given.
3. **MUST** then emit Executive Summary, News & Extension Snapshot, Scan Columns, asked horizon detail table(s), Watchlist/Avoid, Disclaimer (template `four-horizon-report.md`). Do not stop at Priority.
4. **MUST put Cursor Canvas last** — copy `skills/mongo-trade-agent/assets/priority-canvas-snippet.tsx` into a **new** uniquely named `.canvas.tsx` every query (never overwrite; never `Pill tone` — use Text + backgroundColor), **always** open via `open_resource` (`file:///...`), mention basename after Disclaimer. On Windows avoid `[label](C:/...)` links. Colours render in Canvas; chat keeps the full tables.
5. Highlights (Canvas snippet): buy Symbol orange if LastDay% or Today% > 3; sell orange if LastDay% or Today% < -3; colour **MLBuy** / **MLSell** tokens in Why via Text `#C6F6D5` / `#FEB2B2`; **News catalyst** Positive `#C6F6D5` / Negative `#FEB2B2` / Mixed `#FEFCBF`; **Sentiment** green when Bullish + positive news, red when Bearish + negative news. **Momentum keyword chips** in Why: green `#C6F6D5` on UpStairs when Today% > 2 or UpPostLunchConsolidation when Today% > 3; red `#FEB2B2` on DownStairs when Today% < -2 or DownPostLunchConsolidation when Today% < -3 (keyword only — not full row).
6. Include News catalyst and May extend?.
7. Disclaimer: educational, not SEBI advice — then Canvas.
8. % / colour detail: `skills/mongo-trade-agent/references/pct-highlight.md`; news colours: `skills/mongo-trade-agent/references/news-extension.md`

## Mongo AI Analysis (persist)

- Skill: `skills/mongo-ai-analysis/SKILL.md`
- Helper: `skills/nsedata-trade-advisor/scripts/save_ai_analysis.py`
- Collection: `Nsedata.ai-analysis`
- High conviction top 2 for 3–5 days / short-term / long-term only
- Save entry, targets, stoploss, R:R, sentiment/conviction/Prob%, last 5 trading days
- Do not re-insert when `dedupe_key` exists

## Investment ideas

- Skill: `skills/investment-ideas/SKILL.md`
- Helper: `skills/investment-ideas/scripts/run_investment_ideas.py`
- Investors: `skills/investment-ideas/references/investors.md`
- Sources: breakout scans plus `nearY5H` (long) and `movingavg_crossed_up` (medium), Screener order books, NSE bulk/block deal buys (stored daily in `Nsedata.nse_large_deals`), NSE celebrity holdings (skipped in a default run; `--with-celebrity` or `--only celebrity` to include)
- Collections: `Nsedata.investment-long-term` (3 months, target upside > 50%), `investment-medium-term` (1 month, upside > 30%, no long-term symbols), `investment-short-term` (10 days, upside > 20%, no long- or medium-term symbols)
- Save High or Med conviction and Bullish only (store the actual `conviction`); celebrity buys are saved regardless of conviction and target upside, with `why`, `buy_price`, `target_price`, `target_pct`, `target_reason`, `target_days`, and `target_date`
- After the run, report inserted / updated / deleted / skipped per collection, then a symbol, buy, target, target %, days, target date, target reason, conviction, why table
- Do not place live orders. Educational only, not SEBI advice

## Superstar holdings

- Skill: `skills/superstar-holdings/SKILL.md`
- Helper: `skills/superstar-holdings/scripts/run_superstar_holdings.py` (reuses `investment-ideas` NSE fetcher, cache, name matching)
- Investors: `skills/superstar-holdings/references/investors.md`
- Collections: `Nsedata.superstar_holdings` (current state per scrip|investor), `superstar_holdings_history`, `superstar_scan_state`, `superstar_runs`
- Incremental: stocks whose latest quarter is already read are skipped, so daily runs are cheap
- After the run relay only the `SUMMARY superstar-holdings` block. Educational only, not SEBI advice

## Scan News Conviction Futures

- Skill: `skills/scan-news-conviction-futures/SKILL.md`
- Helper: `skills/scan-news-conviction-futures/scripts/ingest_futures_news.py`
- Universe: `Nsedata.scrip` `futures=Yes`
- Skip if `scrip_news` created or updated in last 3 days, unless company news is published today
- Write **only** `Nsedata.scrip_news`; print SUMMARY after run

Default URI: `mongodb://localhost:27017` (`Nsedata`, `chartlink`).

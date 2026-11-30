---
name: scan-news-conviction
description: >-
  Ingest last-5-day NON-futures scrips from Nsedata breakoutM2HR, breakoutM2LR,
  breakoutMHR, breakoutMLR, breakoutW2HR, breakoutW2LR, movingavg_crossed_up,
  movingavg_crossed_down, breakoutY2H, and breakoutYH (max 499 names; futures
  stocks are covered by scan-news-conviction-futures). Same rules as the futures
  skill: company + analyst + regulatory headlines from today/yesterday (or
  board/results/dividend events today/tomorrow), company name in title, no
  sectoral news, write only when a headline is new and append it to stored ones.
  Headline sentiment from local FinBERT (no tokens). Upserts Nsedata.scrip_news.
  Use when asked to refresh scan news, conviction, or scrip news DB.
---

# Scan News Conviction

Non-futures scan-table stocks → company/analyst/regulatory news scrape →
**FinBERT sentiment + conviction** → `Nsedata.scrip_news`.

Apart from **which stocks** it covers and **FinBERT sentiment**, every rule
matches [`scan-news-conviction-futures`](../scan-news-conviction-futures/SKILL.md)
and reuses the same functions.

## Run this skill

Skill name: **`scan-news-conviction`**

```bash
python skills/scan-news-conviction/scripts/ingest_scan_news.py
```

From `src/` (logs to `src\output\`): `scan_news_finbert.bat`

| Flag | Default | Meaning |
|------|---------|---------|
| `--days` | `5` | How far back to read scan-table `date` / `eventtime` |
| `--company-news-days` | `2` | Published-headline window (2 = today + yesterday). Board/results/dividend items also count when the event date is **today or tomorrow** |
| `--news-days` | `7` | Unused (kept for old callers) |
| `--min-impact` | `4` | Keep high-impact items (1–10) |
| `--sleep` | `0.35` | Pause between Google News requests |
| `--limit` | `499` | Max scrips (always **< 500**); scrips on the most scan tables are kept first |
| `--scrips` | | Comma-separated filter, e.g. `ABBOTINDIA,63MOONS` |
| `--skip-media-tv` | off | Skip the end-of-run CNBC/Zee/ET batched pass |
| `--recompute-only` | | Recalculate `overall_sentiment` / `conviction` on existing `scrip_news` (no scrape) |
| `--retain-futures-days` | `2` | Delete **futures-skill-only** `scrip_news` rows older than this (breakout-tagged rows kept) |
| `--sentiment` | `finbert` | Headline sentiment backend: `finbert` (local model, no API, no tokens) or `keyword` |
| `--compare-sentiment` | | Read-only: compare keyword vs FinBERT on stored `scrip_news` headlines, then exit |

## Universe (differs from the futures skill)

| DB | Collections |
|----|-------------|
| `Nsedata` | `breakoutM2HR`, `breakoutM2LR`, `breakoutMHR`, `breakoutMLR`, `breakoutW2HR`, `breakoutW2LR`, `movingavg_crossed_up`, `movingavg_crossed_down`, `breakoutY2H`, `breakoutYH` |

- Rows from the last `--days` (5); if a table has none, its live snapshot is used.
- **Exclude futures stocks** (`Nsedata.scrip` `futures=Yes`) from every table.
- All 10 tables, including `breakoutW2HR` / `breakoutW2LR`, contribute their non-futures scrips.
- Hard cap **< 500** (`--limit` 499).

## Headline sentiment (differs from the futures skill)

Every step is local; no API key and no LLM tokens.

- `finbert` (default): [`scripts/finbert_sentiment.py`](scripts/finbert_sentiment.py)
  runs `ProsusAI/finbert` on CPU against the headline title. positive → Bullish,
  negative → Bearish, neutral → Neutral. A directional label below 0.60
  confidence becomes Neutral (`FINBERT_MIN_CONFIDENCE` env var). The model
  downloads once (~440 MB) to the Hugging Face cache.
- If `transformers` / `torch` or the model can't load, the run falls back to `keyword`.
- `--recompute-only` with `finbert` re-labels each stored headline first.
  `--sentiment keyword --recompute-only` recomputes without re-labelling.
- `scan-news-conviction-futures` defaults to `keyword`; its `--sentiment finbert`
  flag (used by `scan_news_futures_finbert.bat`) switches it to FinBERT.

## Write rule (same as futures skill)

| Condition | Action |
|-----------|--------|
| New company/analyst headline **published today or yesterday**, not already stored | **Insert** or **update** |
| New **board / results / dividend** headline whose **event date is today or tomorrow**, not already stored | **Insert** or **update** |
| New **regulatory** headline for a high-exposure scrip, impact ≥ 6, **High conviction** | **Insert** or **update** |
| None of the above | **Skip** — do not write |

New headlines are **appended** to the stored articles (deduped by title).
`scan_tables` is merged with existing tags. **Sectoral** headlines are not
scraped, and any left from older runs are removed when a row is rewritten.

## Headline filter (same as futures skill)

Each **new** headline must pass all checks:

- Published today or yesterday (`--company-news-days`). Undated RSS items count as today when the title has a company catalyst.
- Board/results/dividend items also count when the **event date in the headline is today or tomorrow**.
- **Company name in the title** — ticker or `Nsedata.scrip.company` short/full name; summary-only matches are ignored.
- Drop market/sector roundups, FII flows, top gainers/losers, weak price-only headlines without a catalyst, and listicles naming 3+ symbols.
- Analyst items must match upgrade/downgrade/target/rating patterns in the title.
- Titles already stored on `scrip_news` are ignored.

## Regulatory sector news (high exposure + High conviction)

Sector-wide **IRDAI / RBI / SEBI** headlines attach only to **high-exposure
scrips** in [`references/regulatory_exposure.md`](references/regulatory_exposure.md),
with `impact_score >= 6` and **High** conviction after scoring. Stored on
`regulatory_news` with `kind=regulatory`.

## Media TV batch (end of run, default on)

Same pass as the futures skill: one batched pull of CNBC-TV18, Zee Business,
ET Now and Economic Times results/earnings headlines **published today**,
mapped by strict title match to **all** `Nsedata.scrip` symbols. Upserts only a
new title with **High** conviction, a TV results/earnings headline (impact ≥ 6),
or an index-name catalyst. Disable with `--skip-media-tv`.

## What is stored (`Nsedata.scrip_news`)

One document per `scrip`: `scrip`, `industry`, `scan_tables`,
`overall_sentiment` (`Bullish` · `Bearish` · `Neutral` · `Mixed`), `conviction`
(`High` · `Med` · `Low`), `news`, `analyst_calls`, `regulatory_news`,
`articles`, `insertion_date` (first insert), `updated_at`.

**30-day overwrite:** if `insertion_date` (else `updated_at`) is **≥ 30 days**
old, the document is replaced and gets a new `insertion_date`.

## Futures-skill retention purge

At the **start of every run** (including `--recompute-only`): delete rows whose
`scan_tables` is **only** `futures` and that are older than 2 days. Rows with
any breakout scan-table tag are never deleted.

## Scoring

See [references/scoring.md](references/scoring.md). Company news, analyst calls
and regulatory headlines all count toward `overall_sentiment` and `conviction`.

## Prerequisites

- MongoDB `mongodb://localhost:27017`
- `pip install pymongo feedparser transformers torch` (CPU is fine)
- Outbound access to at least one configured RSS source. The script checks feed access before database writes and stops if all sources are unreachable.

## After the run

Printed like the futures skill:

1. **SUMMARY - scan-news-conviction** — counts, skipped (no new headline), insert/update/overwrite, errors, sentiment/conviction tallies, High conviction list, directional High/Med list.
2. **SUMMARY NEWS DIGEST** — company news from scrips processed this run.
3. **HIGH CONVICTION GIST** — Bullish/Bearish tables with full headlines, today's new inserts, and regulatory headlines.
4. **SUMMARY - MEDIA TV BATCH** when the TV pass wrote anything.

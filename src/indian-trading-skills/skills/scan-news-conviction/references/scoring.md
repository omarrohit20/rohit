# Sentiment and conviction scoring

Used by `ingest_scan_news.py` after scrape + 7-day / dedupe / impact filters.

## Headline sentiment (per article)

Each article's `sentiment` comes from local FinBERT (`--sentiment finbert`, the
default) or from the keyword lists in `news_fetcher.detect_sentiment`
(`--sentiment keyword`, or the fallback when FinBERT can't load). Article
impact gets +1 when the sentiment is directional, so a re-label can move impact
by ±1.

## Sentiment (`overall_sentiment`)

Count Bullish vs Bearish among **scoring** articles:

- **Company news** (`kind=news`) — always included, even if only 1–2 items.
- **Analyst calls** (`kind=analyst`) — always included, even if only 1–2 items.
- **Regulatory sector news** (`kind=regulatory`) — always included when stored. Applies only to **high-exposure scrips** for IRDAI/RBI/SEBI themes with `impact_score >= 6` and **High conviction** (see `references/regulatory_exposure.md`).
- **Sectoral news** (`kind=sectoral`) — included **only if sectoral count ≥ 3**. One or two sector headlines are ignored for overall sentiment (and for conviction, which uses the same pool) and are **not stored** on `scrip_news`.

| Condition | Value |
|-----------|--------|
| Bullish count > Bearish and Bullish ≥ 1 | `Bullish` |
| Bearish count > Bullish and Bearish ≥ 1 | `Bearish` |
| Both > 0 | `Mixed` |
| Else | `Neutral` |

## Conviction

Let `hi` = items with `impact_score >= 6`, `aligned` = items whose sentiment matches overall Bullish/Bearish.

| Conviction | When |
|------------|------|
| **High** | Overall is Bullish or Bearish, **and** `aligned >= 3`, **and** (`hi >= 2` or average impact ≥ 6) — **or** at least one aligned **regulatory** headline with impact ≥ 6 |
| **Med** | Overall is Mixed with `hi >= 1`, **or** directional with `aligned >= 2`, **or** average impact ≥ 5 |
| **Low** | Everything else (thin news, Neutral, weak impact) |

## Impact

`india-news-tracker` `score_impact` (1–10). Ingest keeps items ≥ `--min-impact` (default 4), then takes the top slices per kind (news / sectoral / analyst).

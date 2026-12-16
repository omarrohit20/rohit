#!/usr/bin/env python3
"""Intraday BATCH news scan (FinBERT) on a schedule -> Nsedata.scrip_news.

Runs every ``--interval`` minutes between ``--start`` and ``--end`` (default
09:00-12:00, every 15 min). Each cycle does ONE batched pull from every source
(no per-stock queries) and maps the headlines onto the scrip universe:

  * India RSS feeds (MoneyControl, ET, Mint, Business Standard, NDTV Profit)
  * Broad Google News themes (results, analyst calls, orders, board/dividend, deals)
  * Media / TV: CNBC-TV18, Zee Business, ET Now, ET (results + TV stock calls)
  * Regulatory pool (RBI / SEBI / IRDAI) -> high-exposure scrips only

Every headline is scored with local FinBERT (``ProsusAI/finbert``; keyword fallback
if the model can't load). Write rule (default ``--write-mode high``): upsert a scrip
only when its merged news is **High** conviction and that is not already stored
(new row, stored conviction != High, or new High headlines). ``--write-mode all``
also writes Med/Low rows with new headlines (same rule as ingest_futures_news.py).

A reconcile pass re-scores recently stored rows with FinBERT and promotes any row
that is now High conviction but is not stored as High.

Reuses ingest_scan_news helpers read-only; existing scripts are unchanged.
Skill: scan-news-conviction-futures   Writes: Nsedata.scrip_news only
"""
from __future__ import annotations

import argparse
import sys
import time
import traceback
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from pymongo import MongoClient

SCRIPTS_DIR = Path(__file__).resolve().parents[2] / "scan-news-conviction" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))
import ingest_scan_news as ingest  # noqa: E402

nf = ingest.nf
SKILL = "scan-news-conviction-futures-batch"
UNIVERSE_TAG = ingest.FUTURES_SKILL_TAG

# Broad (not per-stock) Google News themes. Results are mapped to scrips afterwards.
BATCH_GOOGLE_QUERIES: tuple[tuple[str, str, str], ...] = (
    ("NSE stock quarterly results profit revenue India", "Google Batch Results", "news"),
    ("India stock Q3 results net profit jumps OR falls", "Google Batch Earnings", "news"),
    ('NSE stock analyst upgrade OR downgrade OR "target price"', "Google Batch Analyst", "analyst"),
    ('brokerage "buy rating" OR "sell rating" India stock target', "Google Batch Brokerage", "analyst"),
    ("India company bags order OR wins contract NSE stock", "Google Batch Orders", "news"),
    ("board meeting dividend OR bonus OR split OR buyback India stock", "Google Batch Corporate", "news"),
    ("block deal OR bulk deal OR stake sale OR acquisition NSE stock", "Google Batch Deals", "news"),
    ("India stock guidance concall management commentary", "Google Batch Guidance", "news"),
    ("stocks to watch today India NSE", "Google Batch Stocks To Watch", "news"),
)

# TV discussions / expert stock calls (CNBC-TV18, Zee Business, ET Now).
TV_DISCUSSION_QUERIES: tuple[tuple[str, str, str], ...] = (
    ('CNBC-TV18 OR site:cnbctv18.com "buy" OR "sell" stock target expert', "Media CNBC-TV18 Calls", "news"),
    ('"Zee Business" OR site:zeebiz.com stock pick buy target', "Media Zee Business Calls", "news"),
    ('"ET Now" OR site:etnownews.com stock recommendation buy sell', "Media ET Now Calls", "news"),
    ("site:economictimes.indiatimes.com stock recommendation buy target price", "Media ET Calls", "news"),
)


# --------------------------------------------------------------------------- io
class _Tee:
    """Write to the console and a log file at once."""

    def __init__(self, stream, fh):
        self._stream = stream
        self._fh = fh

    def write(self, data):
        self._stream.write(data)
        self._fh.write(data)
        return len(data)

    def flush(self):
        self._stream.flush()
        self._fh.flush()

    def __getattr__(self, name):
        return getattr(self._stream, name)


def _setup_log(path: str) -> None:
    if not path:
        return
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    fh = open(p, "a", encoding="utf-8", buffering=1)
    sys.stdout = _Tee(sys.stdout, fh)
    sys.stderr = _Tee(sys.stderr, fh)
    print(f"Log file: {p}")


# ------------------------------------------------------------------ batch fetch
def _rss_pool(days_back: int) -> list[dict]:
    """All India RSS items (no stock filter), re-scored via _as_article (FinBERT)."""
    out: list[dict] = []
    for it in nf.fetch_rss_feeds(days_back=days_back):
        kind = "news"
        if ingest.ANALYST_RE.search(it.title) or it.event_type == "Rating":
            kind = "analyst"
        out.append(
            ingest._as_article(it.title, it.summary, it.link, it.source, it.published, kind)
        )
    return out


def fetch_batch_pool(sleep_s: float) -> tuple[list[dict], list[dict], dict[str, int]]:
    """One batched pull from every source. Returns (headlines, regulatory_pool, stats)."""
    stats: dict[str, int] = {}
    pool: list[dict] = []
    ok_sources = 0

    try:
        items = _rss_pool(days_back=2)
        stats["india_rss"] = len(items)
        pool.extend(items)
        ok_sources += 1
    except Exception as exc:
        print(f"  warn: India RSS: {exc}", file=sys.stderr)

    for query, source, kind in BATCH_GOOGLE_QUERIES + TV_DISCUSSION_QUERIES:
        try:
            items = ingest._parse_feed(ingest._google_rss(query), source, kind)
            stats[source] = len(items)
            pool.extend(items)
            ok_sources += 1
        except nf.FeedFetchError as exc:
            print(f"  warn: {source}: {exc}", file=sys.stderr)
        if sleep_s:
            time.sleep(sleep_s)

    try:
        media = ingest.fetch_media_tv_results_batch(sleep_s)
        stats["media_tv_results"] = len(media)
        pool.extend(media)
        ok_sources += 1
    except Exception as exc:
        print(f"  warn: media TV batch: {exc}", file=sys.stderr)

    try:
        regulatory = ingest.fetch_regulatory_sector_news(sleep_s)
        stats["regulatory"] = len(regulatory)
        ok_sources += 1
    except Exception as exc:
        regulatory = []
        print(f"  warn: regulatory: {exc}", file=sys.stderr)

    if ok_sources == 0:
        raise nf.FeedFetchError("Batch fetch failed: no news source reachable")
    return pool, regulatory, stats


# ------------------------------------------------------------------- mapping
def _tv_boost_if_eligible(article: dict, scrip: str, meta: dict) -> dict:
    if ingest.is_media_tv_outlet(article) and ingest.media_tv_scrip_eligible(article, scrip, meta):
        return ingest.boost_media_tv_article(article)
    return article


def title_targets_scrip(title: str, scrip: str, company: str) -> bool:
    """Shared strict rule (ingest.headline_targets_scrip): ticker written as a ticker
    (blocks OIL/IDEA/ROUTE in plain English) or distinctive company name (no
    generic "small"/"fintech"/"technologies", no "Axis Capital" for Axis Bank)."""
    return ingest.headline_targets_scrip(title, scrip, company)


def map_pool_to_scrips(
    pool: list[dict], universe: dict[str, dict]
) -> dict[str, list[dict]]:
    """Strict title match (ticker / distinctive company name) -> per-scrip candidates."""
    by_scrip: dict[str, list[dict]] = {}
    for article in pool:
        title = (article.get("title") or "").strip()
        summary = (article.get("summary") or "").strip()
        if not title or ingest.GENERIC_MARKET_NEWS_RE.search(title):
            continue
        # Move already happened / stock tip / chart page: kept as kind=discarded
        # (stored in discarded_news, never scored).
        stale = ingest.is_stale_move_or_tip_headline(title)
        candidates: set[str] = set()
        for sym in nf.detect_stocks(title, summary):
            su = ingest._norm_scrip(sym) or ""
            if su in universe:
                candidates.add(su)
        for scrip, meta in universe.items():
            if title_targets_scrip(title, scrip, meta.get("company") or ""):
                candidates.add(scrip)
        for scrip in candidates:
            meta = universe[scrip]
            if not title_targets_scrip(title, scrip, meta.get("company") or ""):
                continue
            if stale:
                if article.get("kind") in ("news", "analyst"):
                    by_scrip.setdefault(scrip, []).append(ingest.as_discarded(article))
                continue
            if ingest._is_multi_stock_roundup(title, summary, scrip):
                continue
            by_scrip.setdefault(scrip, []).append(_tv_boost_if_eligible(dict(article), scrip, meta))
    return by_scrip


def collect_universe(client: MongoClient, which: str) -> dict[str, dict]:
    full = ingest.collect_media_tv_universe(client)
    if which == "all":
        return full
    return {k: v for k, v in full.items() if v.get("futures")}


# ------------------------------------------------------------------ one cycle
EXISTING_PROJ = {
    "scrip": 1, "insertion_date": 1, "updated_at": 1, "scan_tables": 1,
    "news": 1, "analyst_calls": 1, "regulatory_news": 1, "sectoral_news": 1,
    "articles": 1, "conviction": 1, "overall_sentiment": 1,
}


def _relabel_all(articles: list[dict]) -> int:
    return sum(1 for a in articles if ingest._relabel_article(a))


def process_scrips(
    coll,
    universe: dict[str, dict],
    by_scrip: dict[str, list[dict]],
    regulatory_pool: list[dict],
    *,
    now: datetime,
    args,
) -> tuple[dict[str, int], list[dict[str, Any]], list[tuple[str, str]]]:
    counts = {"insert": 0, "update": 0, "overwrite": 0, "skipped": 0}
    processed: list[dict[str, Any]] = []
    errors: list[tuple[str, str]] = []

    # Regulatory headlines only attach to high-exposure scrips.
    for scrip, meta in universe.items():
        reg = ingest.apply_regulatory_news_for_scrip(
            regulatory_pool, scrip, meta.get("company") or ""
        )
        if reg:
            by_scrip.setdefault(scrip, []).extend(reg)

    scrips = sorted(by_scrip)
    existing_by = {
        ingest._norm_scrip(d.get("scrip")): d
        for d in coll.find({"scrip": {"$in": scrips}}, EXISTING_PROJ)
        if ingest._norm_scrip(d.get("scrip"))
    }

    for scrip in scrips:
        meta = universe[scrip]
        company = meta.get("company") or ""
        industry = meta.get("industry") or ""
        existing = existing_by.get(scrip)
        try:
            fresh = ingest.dedupe_fresh_calendar(by_scrip[scrip], args.company_news_days, now)
            filtered = ingest.filter_futures_company_news(
                fresh, scrip, company, existing, now, args.company_news_days
            )
            if not filtered:
                continue
            cleaned = ingest.select_futures_company_news(filtered, args.min_impact, now)
            if not cleaned:
                continue
            merged = [dict(a) for a in ingest.merge_stored_and_new_articles(existing, cleaned, scrip, company)]
            _relabel_all(merged)  # stored keyword labels -> FinBERT
            merged = ingest.drop_regulatory_unless_high_conviction(merged)
            before_keys = ingest.stored_futures_headline_title_keys(existing)
            new_items = [
                a for a in merged
                if ingest._title_key(a.get("title") or "") not in before_keys
            ]
            if not new_items:
                continue
            sentiment, conviction = ingest.conviction_from_articles(merged)
            stored_conv = (existing or {}).get("conviction")

            new_discarded = [a for a in new_items if a.get("kind") == ingest.DISCARDED_KIND]
            if args.write_mode == "high":
                # Discarded (finished move / tip) are stored too so the report icon
                # can flag them; they never change sentiment/conviction.
                write = conviction == "High" or bool(new_discarded)
            else:
                write = ingest.futures_should_write(new_items, merged, now) or \
                    ingest.media_tv_batch_should_write(new_items, merged, meta)
            if not write:
                counts["skipped"] += 1
                print(f"    skip {scrip:12} new={len(new_items)} {sentiment}/{conviction}")
                continue

            tables = sorted(
                set(ingest.media_tv_scan_tables(meta, UNIVERSE_TAG))
                | {str(t) for t in ((existing or {}).get("scan_tables") or []) if t}
            )
            if args.dry_run:
                action = "dry-run"
            else:
                action = ingest.upsert_scrip(coll, scrip, industry, tables, merged)
                counts[action] = counts.get(action, 0) + 1
            row = ingest.summary_row(scrip, industry, tables, merged, action)
            row["new_articles"] = new_items
            row["prev_conviction"] = stored_conv or "-"
            processed.append(row)
            tag = "NEW-HIGH" if row["conviction"] == "High" and stored_conv != "High" else ""
            if new_discarded:
                tag = (tag + f" discarded={len(new_discarded)}").strip()
            print(
                f"    {action:9} {scrip:12} new={len(new_items)} "
                f"{row['sentiment']}/{row['conviction']} (was {stored_conv or '-'}) {tag}"
            )
        except Exception as exc:
            errors.append((scrip, str(exc)))
            print(f"    ERROR {scrip}: {exc}", file=sys.stderr)
    return counts, processed, errors


def reconcile_high(
    coll, universe: dict[str, dict], *, now: datetime, days: int, dry_run: bool
) -> list[dict[str, Any]]:
    """Re-score recently stored rows with FinBERT; promote to High if not captured."""
    promoted: list[dict[str, Any]] = []
    since = now - timedelta(days=days)
    query = {
        "scrip": {"$in": sorted(universe)},
        "conviction": {"$ne": "High"},
        "$or": [{"updated_at": {"$gte": since}}, {"insertion_date": {"$gte": since}}],
    }
    for doc in coll.find(query):
        stored = [dict(a) for a in ingest.articles_from_doc(doc)]
        if not stored:
            continue
        _relabel_all(stored)
        full = ingest.drop_regulatory_unless_high_conviction(stored)
        articles = ingest.articles_for_overall_sentiment(full)
        sentiment = ingest.overall_sentiment(articles)
        conviction = ingest.conviction_for(articles, sentiment)
        if conviction != "High":
            continue
        scrip = ingest._norm_scrip(doc.get("scrip")) or str(doc.get("scrip"))
        if not dry_run:
            news, sectoral, analyst, regulatory = ingest.split_article_kinds(articles)
            coll.update_one(
                {"_id": doc["_id"]},
                {"$set": {
                    "articles": articles, "news": news, "sectoral_news": sectoral,
                    "analyst_calls": analyst, "regulatory_news": regulatory,
                    "article_count": len(articles), "overall_sentiment": sentiment,
                    "conviction": conviction, "updated_at": now,
                }},
            )
        industry = doc.get("industry") or universe.get(scrip, {}).get("industry") or ""
        row = ingest.summary_row(
            scrip, industry, list(doc.get("scan_tables") or []), articles,
            "dry-run" if dry_run else "promote",
        )
        row["prev_conviction"] = doc.get("conviction") or "-"
        row["new_articles"] = []
        promoted.append(row)
        print(
            f"    promote   {scrip:12} {doc.get('overall_sentiment')}/{doc.get('conviction')}"
            f" -> {sentiment}/{conviction} (FinBERT)"
        )
    return promoted


def _driver_title(row: dict[str, Any]) -> str:
    art = ingest._best_driver_article(row)
    if not art:
        return ""
    return ingest.headline_driver_full(art, row.get("industry") or "")[:110]


def print_cycle_summary(
    *, n: int, started: datetime, universe_n: int, stats: dict[str, int],
    pool_n: int, mapped_n: int, counts: dict[str, int],
    processed: list[dict], promoted: list[dict], errors: list[tuple[str, str]],
) -> None:
    high = [r for r in processed + promoted if r.get("conviction") == "High"]
    secs = (datetime.now() - started).total_seconds()
    print("\n" + "=" * 78)
    print(f"SUMMARY - {SKILL}  cycle #{n}  {started:%Y-%m-%d %H:%M:%S}  ({secs:.0f}s)")
    print("=" * 78)
    print(f"Sentiment backend:   {ingest.SENTIMENT_BACKEND}")
    print(f"Universe:            {universe_n} scrips")
    print("Sources (headlines): " + ", ".join(f"{k}={v}" for k, v in stats.items()))
    print(f"Batch pool:          {pool_n} headlines -> {mapped_n} scrips matched")
    print(
        f"Written:             insert={counts.get('insert', 0)} update={counts.get('update', 0)} "
        f"overwrite={counts.get('overwrite', 0)}  skipped={counts.get('skipped', 0)}"
    )
    print(f"Promoted to High:    {len(promoted)} (FinBERT reconcile)")
    print(f"Errors:              {len(errors)}")
    if high:
        print("\nHIGH CONVICTION (this cycle):")
        print(f"  {'SCRIP':12} {'SENT':8} {'WAS':5} {'ACTION':9} HEADLINE")
        for r in high:
            print(
                f"  {r['scrip']:12} {r['sentiment']:8} {str(r.get('prev_conviction', '-')):5} "
                f"{r['action']:9} {_driver_title(r)}"
            )
    else:
        print("\nHIGH CONVICTION: none new this cycle")
    for scrip, err in errors:
        print(f"  error {scrip}: {err}")
    print("=" * 78, flush=True)


def run_cycle(n: int, args) -> None:
    started = datetime.now()
    print(f"\n##### Cycle #{n} start {started:%Y-%m-%d %H:%M:%S} #####", flush=True)
    client = MongoClient(args.uri, serverSelectionTimeoutMS=8000)
    try:
        client.admin.command("ping")
        coll = client[ingest.SCAN_DB][ingest.TARGET_COLLECTION]
        ingest.setup_indexes(coll)
        universe = collect_universe(client, args.universe)
        print(f"  universe ({args.universe}): {len(universe)} scrips; fetching batch ...", flush=True)
        pool, regulatory, stats = fetch_batch_pool(args.sleep)
        pool = ingest.dedupe_fresh_calendar(pool, args.company_news_days, started)
        pool = [a for a in pool if int(a.get("impact_score") or 0) >= args.min_impact
                or ingest.is_upcoming_corporate_event(a, started)]
        by_scrip = map_pool_to_scrips(pool, universe)
        mapped_n = len(by_scrip)
        print(f"  fresh pool={len(pool)} matched scrips={mapped_n}", flush=True)
        counts, processed, errors = process_scrips(
            coll, universe, by_scrip, regulatory, now=started, args=args
        )
        promoted: list[dict] = []
        if not args.no_reconcile:
            promoted = reconcile_high(
                coll, universe, now=started, days=args.reconcile_days, dry_run=args.dry_run
            )
        print_cycle_summary(
            n=n, started=started, universe_n=len(universe), stats=stats,
            pool_n=len(pool), mapped_n=mapped_n, counts=counts,
            processed=processed, promoted=promoted, errors=errors,
        )
        if processed and args.digest:
            ingest.print_news_digest(processed, skill_name=SKILL)
    finally:
        client.close()


# ------------------------------------------------------------------ scheduler
def _hhmm(value: str) -> tuple[int, int]:
    try:
        h, m = value.strip().split(":")
        h, m = int(h), int(m)
        if not (0 <= h < 24 and 0 <= m < 60):
            raise ValueError
        return h, m
    except ValueError:
        raise argparse.ArgumentTypeError(f"time must be HH:MM, got {value!r}")


def _at(day: datetime, hm: tuple[int, int]) -> datetime:
    return day.replace(hour=hm[0], minute=hm[1], second=0, microsecond=0)


def _sleep_until(target: datetime) -> None:
    while True:
        left = (target - datetime.now()).total_seconds()
        if left <= 0:
            return
        time.sleep(min(left, 30))


def main() -> None:
    ingest._configure_stdio()
    p = argparse.ArgumentParser(description=f"{SKILL}: scheduled batch news scan")
    p.add_argument("--start", type=_hhmm, default=_hhmm("09:00"), help="Window start HH:MM (default 09:00)")
    p.add_argument("--end", type=_hhmm, default=_hhmm("12:00"), help="Window end HH:MM (default 12:00)")
    p.add_argument("--interval", type=int, default=15, help="Minutes between cycles (default 15)")
    p.add_argument("--once", action="store_true", help="Run one cycle now and exit (ignores window)")
    p.add_argument("--universe", choices=("futures", "all"), default="futures",
                   help="futures = Nsedata.scrip futures=Yes (default); all = every NSE scrip")
    p.add_argument("--write-mode", choices=("high", "all"), default="high",
                   help="high = write only High conviction not yet stored (default); all = also Med/Low with new headlines")
    p.add_argument("--sentiment", choices=("finbert", "keyword"), default="finbert")
    p.add_argument("--company-news-days", type=int, default=ingest.DEFAULT_FUTURES_COMPANY_NEWS_DAYS,
                   help="Headline window in calendar days (2 = today + yesterday)")
    p.add_argument("--min-impact", type=int, default=4)
    p.add_argument("--sleep", type=float, default=0.35, help="Pause between feed requests (s)")
    p.add_argument("--reconcile-days", type=int, default=2,
                   help="FinBERT re-score rows updated in last N days; promote to High if missed")
    p.add_argument("--no-reconcile", action="store_true")
    p.add_argument("--digest", action="store_true", help="Also print full headline digest per cycle")
    p.add_argument("--dry-run", action="store_true", help="Compute and print; no Mongo writes")
    p.add_argument("--log", default="", help="Also append console output to this file")
    p.add_argument("--uri", default=ingest.DEFAULT_URI)
    args = p.parse_args()
    if args.interval < 1:
        p.error("--interval must be >= 1 minute")

    _setup_log(args.log)
    ingest.SENTIMENT_BACKEND = args.sentiment
    if args.sentiment == "finbert":
        print(f"Loading FinBERT ({ingest.fb.MODEL_NAME}) on CPU ...", flush=True)
        if not ingest.fb.available():
            print(f"FinBERT unavailable ({ingest.fb.load_error()}); falling back to keyword")
            ingest.SENTIMENT_BACKEND = "keyword"
    print(f"Sentiment backend: {ingest.SENTIMENT_BACKEND}")
    print(
        f"Skill: {SKILL} | universe={args.universe} write-mode={args.write_mode} "
        f"| window {args.start[0]:02d}:{args.start[1]:02d}-{args.end[0]:02d}:{args.end[1]:02d} "
        f"every {args.interval} min{' | DRY RUN' if args.dry_run else ''}"
    )

    if args.once:
        run_cycle(1, args)
        return

    today = datetime.now()
    start, end = _at(today, args.start), _at(today, args.end)
    if end <= start:
        p.error("--end must be after --start")
    step = timedelta(minutes=args.interval)
    # First slot aligned to the window grid (start, start+15, ...) at/after now.
    slot = start
    while slot < datetime.now() - timedelta(seconds=59):
        slot += step
    if slot > end:
        print(f"Window already over for today (ends {end:%H:%M}). Use --once to run now.")
        return

    n = 0
    while slot <= end:
        if datetime.now() < slot:
            print(f"\nNext cycle at {slot:%H:%M} (window ends {end:%H:%M}) ...", flush=True)
            _sleep_until(slot)
        n += 1
        try:
            run_cycle(n, args)
        except KeyboardInterrupt:
            raise
        except Exception as exc:  # keep the schedule alive
            print(f"Cycle #{n} FAILED: {exc}", file=sys.stderr)
            traceback.print_exc()
        slot += step
        while slot < datetime.now():  # a slow cycle overran: skip missed slots
            slot += step
    print(f"\nWindow finished at {datetime.now():%H:%M}. {n} cycle(s) run.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nStopped by user.")

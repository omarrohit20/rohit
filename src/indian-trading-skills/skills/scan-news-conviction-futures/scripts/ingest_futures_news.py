#!/usr/bin/env python3
"""Futures skill: per-scrip loop (futures=Yes only), then MEDIA TV BATCH (all NSE).

Phase 1 — scrip-by-scrip: every ``Nsedata.scrip`` row with ``futures=Yes``; fetch
company/analyst/regulatory headlines; upsert on new today/yesterday headline or
board/results/dividend event today/tomorrow.

Phase 2 — MEDIA TV BATCH (unless ``--skip-media-tv``): one batched CNBC/Zee/ET pull;
map headlines to **all** rows in ``Nsedata.scrip`` (full NSE symbol map), not
futures-only.

Skill: scan-news-conviction-futures
Writes: Nsedata.scrip_news only
"""
from __future__ import annotations

import argparse
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

from pymongo import MongoClient

SCRIPTS_DIR = Path(__file__).resolve().parents[2] / "scan-news-conviction" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))
import ingest_scan_news as ingest  # noqa: E402

DEFAULT_URI = ingest.DEFAULT_URI
SCAN_DB = ingest.SCAN_DB
TARGET_COLLECTION = ingest.TARGET_COLLECTION
SCRIP_COLLECTION = "scrip"
UNIVERSE_TAG = ingest.FUTURES_SKILL_TAG
DEFAULT_RETAIN_DAYS = ingest.DEFAULT_FUTURES_RETAIN_DAYS
DEFAULT_COMPANY_NEWS_DAYS = ingest.DEFAULT_FUTURES_COMPANY_NEWS_DAYS


def collect_futures_scrips(client: MongoClient) -> dict[str, dict]:
    """Per-scrip loop universe: ``Nsedata.scrip`` where ``futures=Yes`` only."""
    found: dict[str, dict] = {}
    for doc in client[SCAN_DB][SCRIP_COLLECTION].find(
        {"futures": "Yes"},
        {"scrip": 1, "industry": 1, "company": 1, "index": 1},
    ):
        scrip = ingest._norm_scrip(doc.get("scrip"))
        if not scrip:
            continue
        rec = found.setdefault(
            scrip,
            {"industry": "", "company": "", "index": "", "scan_tables": {UNIVERSE_TAG}},
        )
        rec["scan_tables"].add(UNIVERSE_TAG)
        ind = doc.get("industry")
        if ind and not rec["industry"]:
            rec["industry"] = str(ind).strip()
        comp = doc.get("company")
        if comp and not rec["company"]:
            rec["company"] = str(comp).strip()
        idx = doc.get("index")
        if idx is not None and not rec.get("index"):
            rec["index"] = str(idx).strip()
    return found


def merge_scan_tables(existing: dict | None, extra: list[str]) -> list[str]:
    tables = set(extra)
    if existing:
        for t in existing.get("scan_tables") or []:
            if t:
                tables.add(str(t))
    return sorted(tables)


def print_summary(
    *,
    now: datetime,
    futures_count: int,
    skipped: list[str],
    processed: list[dict[str, Any]],
    errors: list[tuple[str, str]],
    counts: dict[str, int],
    purge_count: int,
    purge_scrips: list[str],
    retain_days: int,
    company_news_days: int,
) -> None:
    sent = Counter(p["sentiment"] for p in processed)
    conv = Counter(p["conviction"] for p in processed)
    high = [p for p in processed if p["conviction"] == "High"]
    directional = [
        p
        for p in processed
        if p["sentiment"] in ("Bullish", "Bearish") and p["conviction"] in ("High", "Med")
    ]

    print("\n========================================================================")
    print("SUMMARY - scan-news-conviction-futures")
    print("========================================================================")
    print(f"Ran at:              {now.strftime('%Y-%m-%d %H:%M:%S')}")
    print("Universe:            Nsedata.scrip where futures=Yes")
    print(f"Target (only):       {SCAN_DB}.{TARGET_COLLECTION}")
    print(
        f"Update rule:         only when new company/analyst/regulatory headline in last "
        f"{company_news_days} calendar days (regulatory: high-exposure + High conviction)"
    )
    print(
        f"Retention purge:     delete futures-only rows older than {retain_days} days (breakout-tagged rows kept)"
    )
    print(f"Purged (expired):    {purge_count}")
    print(f"Futures scrips:      {futures_count}")
    print(f"Skipped (no new):    {len(skipped)}")
    print(f"Written insert:      {counts.get('insert', 0)}")
    print(f"Written update:      {counts.get('update', 0)}")
    print(f"Written overwrite:   {counts.get('overwrite', 0)}")
    print(f"Errors:              {len(errors)}")
    print()
    print(
        "Sentiment (processed): "
        + (", ".join(f"{k}={v}" for k, v in sorted(sent.items())) or "none")
    )
    print(
        "Conviction (processed): "
        + (", ".join(f"{k}={v}" for k, v in sorted(conv.items())) or "none")
    )

    if high:
        print("\nHigh conviction:")
        for p in high:
            print(
                f"  {p['scrip']:12} {p['action']:9} {p['sentiment']:8} items={p['items']}  {p['industry']}"
            )

    if directional:
        print("\nDirectional High/Med:")
        for p in directional:
            print(
                f"  {p['scrip']:12} {p['conviction']:4} {p['sentiment']:8} {p['action']:9} items={p['items']}"
            )

    if errors:
        print("\nErrors:")
        for scrip, err in errors:
            print(f"  {scrip}: {err}")

    if purge_scrips and len(purge_scrips) <= 40:
        print("\nPurged (futures-only, expired): " + ", ".join(purge_scrips))
    elif purge_scrips:
        print(
            f"\nPurged sample ({min(20, len(purge_scrips))} of {len(purge_scrips)}): "
            + ", ".join(purge_scrips[:20])
        )

    if skipped and len(skipped) <= 40:
        print(
            "\nSkipped (no new today/yesterday headline or today/tomorrow board-results-dividend): "
            + ", ".join(skipped)
        )
    elif skipped:
        print(
            f"\nSkipped sample ({min(20, len(skipped))} of {len(skipped)}): "
            + ", ".join(skipped[:20])
        )

    print("========================================================================")
    ingest.print_news_digest(processed, skill_name="scan-news-conviction-futures")
    ingest.print_high_conviction_gist_summary(
        processed,
        now=now,
        skill_name="scan-news-conviction-futures",
    )


def main() -> None:
    ingest._configure_stdio()
    parser = argparse.ArgumentParser(description="scan-news-conviction-futures ingest")
    parser.add_argument("--uri", default=DEFAULT_URI)
    parser.add_argument(
        "--stale-days",
        type=int,
        default=3,
        help="Unused (writes on new today/yesterday headlines or today/tomorrow board-results-dividend)",
    )
    parser.add_argument(
        "--retain-days",
        type=int,
        default=DEFAULT_RETAIN_DAYS,
        help="Delete futures-only scrip_news rows older than this many days (breakout-tagged rows kept)",
    )
    parser.add_argument(
        "--company-news-days",
        type=int,
        default=DEFAULT_COMPANY_NEWS_DAYS,
        help="Write when published headlines from these days are new (2 = today + yesterday); also write for board/results/dividend dated today or tomorrow",
    )
    parser.add_argument(
        "--news-days",
        type=int,
        default=7,
        help="Unused (futures skill uses --company-news-days for headline window)",
    )
    parser.add_argument("--min-impact", type=int, default=4)
    parser.add_argument("--sleep", type=float, default=0.35)
    parser.add_argument(
        "--scrips",
        default="",
        help="Comma filter for per-scrip futures loop only (full NSE map still used for media batch unless --media-tv-only)",
    )
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument(
        "--skip-media-tv",
        action="store_true",
        help="Skip end-of-run CNBC/Zee/ET batched media pass",
    )
    parser.add_argument(
        "--media-tv-only",
        action="store_true",
        help="Run only the batched CNBC/Zee/ET media pass (no per-scrip scrape or purge)",
    )
    parser.add_argument(
        "--sentiment",
        choices=("keyword", "finbert"),
        default="keyword",
        help="Headline sentiment: keyword rules (default) or local FinBERT (no API/tokens)",
    )
    args = parser.parse_args()
    if args.media_tv_only and args.skip_media_tv:
        parser.error("--media-tv-only and --skip-media-tv cannot be used together")

    ingest.SENTIMENT_BACKEND = args.sentiment
    if args.sentiment == "finbert":
        print(f"Loading FinBERT ({ingest.fb.MODEL_NAME}) on CPU ...")
        if not ingest.fb.available():
            print(
                f"FinBERT unavailable ({ingest.fb.load_error()}); "
                "falling back to keyword sentiment"
            )
            ingest.SENTIMENT_BACKEND = "keyword"
    print(f"Sentiment backend: {ingest.SENTIMENT_BACKEND}")

    now = datetime.now()
    client = MongoClient(args.uri, serverSelectionTimeoutMS=8000)
    client.admin.command("ping")
    coll = client[SCAN_DB][TARGET_COLLECTION]
    ingest.setup_indexes(coll)

    if args.media_tv_only:
        try:
            ingest.check_news_source_connectivity()
        except ingest.nf.FeedFetchError as exc:
            parser.error(str(exc))
        universe = ingest.collect_media_tv_universe(client)
        if args.scrips:
            want = {
                ingest._norm_scrip(s)
                for s in args.scrips.split(",")
                if ingest._norm_scrip(s)
            }
            universe = {k: v for k, v in universe.items() if k in want}
        print("Skill: scan-news-conviction-futures (MEDIA TV BATCH only)")
        print(f"Scrips in media map (all Nsedata.scrip): {len(universe)}")
        print(f"Writes only: {SCAN_DB}.{TARGET_COLLECTION}")
        counts = {"insert": 0, "update": 0, "overwrite": 0}
        processed: list[dict[str, Any]] = []
        errors: list[tuple[str, str]] = []
        media_counts, media_processed, media_errors = ingest.apply_futures_media_tv_batch(
            coll,
            universe,
            now=now,
            min_impact=args.min_impact,
            sleep_s=args.sleep,
            universe_tag=UNIVERSE_TAG,
        )
        counts.update(media_counts)
        processed.extend(media_processed)
        errors.extend(media_errors)
        ingest.print_media_tv_summary_and_news(
            now=now,
            counts=counts,
            processed=processed,
            errors=errors,
        )
        ingest.print_high_conviction_gist_summary(
            processed,
            now=now,
            skill_name="scan-news-conviction-futures",
        )
        client.close()
        return

    try:
        ingest.check_news_source_connectivity()
        regulatory_pool = ingest.dedupe_fresh_calendar(
            ingest.fetch_regulatory_sector_news(args.sleep),
            args.company_news_days,
            now,
        )
    except ingest.nf.FeedFetchError as exc:
        parser.error(str(exc))

    purge_count, purge_scrips = ingest.purge_stale_futures_skill_rows(
        coll, now, args.retain_days
    )
    ingest.print_futures_skill_purge(purge_count, purge_scrips, args.retain_days)

    universe = collect_futures_scrips(client)
    if args.scrips:
        want = {ingest._norm_scrip(s) for s in args.scrips.split(",") if ingest._norm_scrip(s)}
        universe = {k: v for k, v in universe.items() if k in want}

    all_scrips = sorted(universe.keys())
    existing_by_scrip = {
        ingest._norm_scrip(d.get("scrip")): d
        for d in coll.find(
            {"scrip": {"$in": all_scrips}},
            {
                "scrip": 1,
                "insertion_date": 1,
                "updated_at": 1,
                "scan_tables": 1,
                "news": 1,
                "analyst_calls": 1,
                "regulatory_news": 1,
                "articles": 1,
            },
        )
        if ingest._norm_scrip(d.get("scrip"))
    }

    due = all_scrips
    if args.limit:
        due = due[: args.limit]

    print("Skill: scan-news-conviction-futures")
    print(f"Futures scrips: {len(all_scrips)}")
    print(
        f"Write when new company/analyst/regulatory headline in last {args.company_news_days} calendar days "
        "(today/yesterday) or board/results/dividend event dated today or tomorrow "
        "(regulatory = high-exposure scrips + High conviction)"
    )
    print(
        f"Headlines: company + analyst + regulatory (high exposure); "
        "ticker + company short name search; guidance/concall/board/dividend query; "
        "company name in title for news/analyst; no generic sectoral"
    )
    print(f"Candidates: {len(due)}")
    print(f"Writes only: {SCAN_DB}.{TARGET_COLLECTION}")

    print(
        f"Regulatory pool: {len(regulatory_pool)} headlines "
        f"(impact>={ingest.REGULATORY_SECTOR_MIN_IMPACT}, stored if High conviction)"
    )

    counts = {"insert": 0, "update": 0, "overwrite": 0}
    processed: list[dict[str, Any]] = []
    skipped: list[str] = []
    errors: list[tuple[str, str]] = []

    for i, scrip in enumerate(due, 1):
        meta = universe[scrip]
        existing = existing_by_scrip.get(scrip)
        tables = merge_scan_tables(existing, sorted(meta["scan_tables"]))
        industry = meta.get("industry") or ""
        company = meta.get("company") or ""
        print(f"[{i}/{len(due)}] {scrip}")
        try:
            raw = ingest.fetch_futures_company_analyst_news(
                scrip, args.sleep, company=company
            )
            raw.extend(
                ingest.apply_regulatory_news_for_scrip(regulatory_pool, scrip, company)
            )
            fresh_arts = ingest.dedupe_fresh_calendar(raw, args.company_news_days, now)
            before = len(fresh_arts)
            filtered = ingest.filter_futures_company_news(
                fresh_arts,
                scrip,
                company,
                existing,
                now,
                args.company_news_days,
            )
            dropped = before - len(filtered)
            cleaned = ingest.select_futures_company_news(
                filtered, args.min_impact, now
            )
            merged = ingest.merge_stored_and_new_articles(existing, cleaned, scrip, company)
            merged = ingest.drop_regulatory_unless_high_conviction(merged)
            before_keys = ingest.stored_futures_headline_title_keys(existing)
            new_items = [
                a
                for a in merged
                if ingest._title_key(a.get("title") or "") not in before_keys
            ]
            if not ingest.futures_should_write(new_items, merged, now):
                skipped.append(scrip)
                if dropped:
                    print(
                        f"    skip: no new storable headline "
                        f"({dropped} dropped: filter/conviction/already stored)"
                    )
                else:
                    print("    skip: no new storable headline")
                continue
            if dropped:
                print(
                    f"    dropped {dropped} headline(s) (filter/already stored/generic)"
                )
            action = ingest.upsert_scrip(coll, scrip, industry, tables, merged)
            counts[action] = counts.get(action, 0) + 1
            row = ingest.summary_row(scrip, industry, tables, merged, action)
            row["new_articles"] = list(new_items)
            processed.append(row)
            n_reg = sum(1 for a in new_items if a.get("kind") == ingest.REGULATORY_KIND)
            print(
                f"    {action}  new={len(new_items)} (reg={n_reg}) total={row['items']}  "
                f"sentiment={row['sentiment']}  conviction={row['conviction']}"
            )
        except Exception as exc:
            errors.append((scrip, str(exc)))
            print(f"    ERROR: {exc}", file=sys.stderr)

    if not args.skip_media_tv:
        media_universe = ingest.collect_media_tv_universe(client)
        print(
            f"\nMEDIA TV BATCH map: all Nsedata.scrip ({len(media_universe)} symbols; "
            f"per-scrip loop was futures-only, n={len(all_scrips)})"
        )
        media_counts, media_processed, media_errors = ingest.apply_futures_media_tv_batch(
            coll,
            media_universe,
            now=now,
            min_impact=args.min_impact,
            sleep_s=args.sleep,
            universe_tag=UNIVERSE_TAG,
        )
        for key in ("insert", "update", "overwrite"):
            counts[key] = counts.get(key, 0) + media_counts.get(key, 0)
        processed.extend(media_processed)
        errors.extend(media_errors)
        if media_processed:
            ingest.print_media_tv_summary_and_news(
                now=now,
                counts=media_counts,
                processed=media_processed,
                errors=media_errors,
            )

    print_summary(
        now=now,
        futures_count=len(all_scrips),
        skipped=skipped,
        processed=processed,
        errors=errors,
        counts=counts,
        purge_count=purge_count,
        purge_scrips=purge_scrips,
        retain_days=args.retain_days,
        company_news_days=args.company_news_days,
    )
    client.close()


if __name__ == "__main__":
    main()

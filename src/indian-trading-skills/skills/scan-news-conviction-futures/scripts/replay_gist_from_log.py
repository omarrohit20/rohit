#!/usr/bin/env python3
"""Replay print_high_conviction_gist_summary for a past futures scan log."""
from __future__ import annotations

import argparse
import re
import sys
from datetime import datetime
from pathlib import Path

from pymongo import MongoClient

SCRIPTS_DIR = Path(__file__).resolve().parents[2] / "scan-news-conviction" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))
import ingest_scan_news as ingest  # noqa: E402

RUN_AT_RE = re.compile(r"Ran at:\s+(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})")
SCRIP_LINE_RE = re.compile(r"^\[(\d+)/\d+\]\s+(\S+)")
WRITE_LINE_RE = re.compile(r"^\s+(insert|update|overwrite)\s+new=(\d+)(?:\s|$)")
MEDIA_LINE_RE = re.compile(r"^\s+media (?:insert|update|overwrite)\s+(\w+)\s+new=(\d+)")


def _read_log_text(path: Path) -> str:
    raw = path.read_bytes()
    if raw.startswith(b"\xff\xfe") or raw.startswith(b"\xfe\xff"):
        return raw.decode("utf-16")
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw.decode("utf-8-sig")
    return raw.decode("utf-8")


def parse_log(path: Path) -> tuple[datetime | None, dict[str, int], dict[str, int]]:
    run_at: datetime | None = None
    loop_new: dict[str, int] = {}
    media_new: dict[str, int] = {}
    current: str | None = None
    for line in _read_log_text(path).splitlines():
        m = RUN_AT_RE.search(line)
        if m and run_at is None:
            run_at = datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S")
        m = SCRIP_LINE_RE.match(line)
        if m:
            current = m.group(2)
            continue
        m = WRITE_LINE_RE.match(line)
        if m and current:
            loop_new[current] = int(m.group(2))
            current = None
            continue
        m = MEDIA_LINE_RE.match(line)
        if m:
            media_new[m.group(1)] = int(m.group(2))
    return run_at, loop_new, media_new


def build_processed(
    client: MongoClient,
    loop_new: dict[str, int],
    media_new: dict[str, int],
    run_at: datetime,
) -> list[dict]:
    scrips = sorted(set(loop_new) | set(media_new))
    coll = client[ingest.SCAN_DB][ingest.TARGET_COLLECTION]
    ind_map: dict[str, str] = {}
    for doc in client[ingest.SCAN_DB]["scrip"].find(
        {"futures": "Yes", "scrip": {"$in": scrips}},
        {"scrip": 1, "industry": 1},
    ):
        s = ingest._norm_scrip(doc.get("scrip"))
        if s:
            ind_map[s] = str(doc.get("industry") or "")

    processed: list[dict] = []
    for scrip in scrips:
        doc = coll.find_one({"scrip": scrip})
        if not doc:
            continue
        arts = ingest.articles_from_doc(doc)
        arts = ingest.drop_regulatory_unless_high_conviction(arts)
        scoring = ingest.articles_for_overall_sentiment(arts)
        tables = [str(t) for t in (doc.get("scan_tables") or []) if t] or [ingest.FUTURES_SKILL_TAG]
        row = ingest.summary_row(scrip, ind_map.get(scrip, ""), tables, scoring, "update")

        new_n = loop_new.get(scrip, 0)
        if new_n:
            keyed = sorted(
                scoring,
                key=lambda a: (
                    ingest.parse_published(a.get("published")) or datetime.min,
                    int(a.get("impact_score") or 0),
                ),
                reverse=True,
            )
            row["new_articles"] = keyed[:new_n]

        mn = media_new.get(scrip, 0)
        if mn:
            today = [
                a
                for a in scoring
                if ingest.is_published_today_strict(a.get("published"), run_at)
            ]
            row["media_new"] = today[:mn]

        processed.append(row)
    return processed


def main() -> None:
    ingest._configure_stdio()
    parser = argparse.ArgumentParser(description="Replay HIGH CONVICTION GIST from a futures scan log")
    parser.add_argument(
        "--log",
        type=Path,
        default=Path(__file__).resolve().parents[4] / "futures_scan_20251117.log",
        help="Path to futures_scan_*.log",
    )
    parser.add_argument("--uri", default=ingest.DEFAULT_URI)
    parser.add_argument(
        "-o",
        "--out",
        type=Path,
        default=None,
        help="Also write gist stdout to this file (UTF-8)",
    )
    args = parser.parse_args()

    if not args.log.is_file():
        parser.error(f"log not found: {args.log}")

    run_at, loop_new, media_new = parse_log(args.log)
    if run_at is None:
        run_at = datetime.now()
        print(f"warn: no 'Ran at:' in log; using {run_at}", file=sys.stderr)

    client = MongoClient(args.uri, serverSelectionTimeoutMS=8000)
    client.admin.command("ping")
    processed = build_processed(client, loop_new, media_new, run_at)
    client.close()

    tag = f"scan-news-conviction-futures ({run_at.strftime('%d %b %Y %H:%M')} run replay)"
    print(
        f"Replay: {len(processed)} processed rows (loop_writes={len(loop_new)} media_writes={len(media_new)})",
        file=sys.stderr,
    )
    if args.out:
        import io

        buf = io.StringIO()
        old = sys.stdout
        sys.stdout = buf
        try:
            ingest.print_high_conviction_gist_summary(processed, now=run_at, skill_name=tag)
        finally:
            sys.stdout = old
        text = buf.getvalue()
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8")
        print(text, end="")
    else:
        ingest.print_high_conviction_gist_summary(processed, now=run_at, skill_name=tag)


if __name__ == "__main__":
    main()
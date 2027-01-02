#!/usr/bin/env python3
"""Last-5-day scan scrips → scrape news/sector/analyst → sentiment + conviction → Mongo.

Skill: scan-news-conviction
Collection: Nsedata.scrip_news
"""
from __future__ import annotations

import argparse
import re
import sys
import time
from datetime import date, datetime, timedelta
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any
from urllib.parse import quote_plus

try:
    from pymongo import ASCENDING, MongoClient
except ImportError:
    print("pymongo is required: pip install pymongo", file=sys.stderr)
    sys.exit(1)

try:
    import feedparser
except ImportError:
    print("feedparser is required: pip install feedparser", file=sys.stderr)
    sys.exit(1)

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "skills" / "india-news-tracker" / "scripts"))
import news_fetcher as nf  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import finbert_sentiment as fb  # noqa: E402

# Headline sentiment backend. Module default stays "keyword" so other skills that
# import this module (scan-news-conviction-futures) are unchanged; this script's
# main() switches to "finbert" via --sentiment (default finbert).
SENTIMENT_BACKEND = "keyword"


def article_sentiment(title: str, summary: str = "") -> str:
    """Bullish/Bearish/Neutral for one headline using the active backend."""
    if SENTIMENT_BACKEND == "finbert":
        label = fb.classify(title or summary or "")
        if label:
            return label
    return nf.detect_sentiment(title or "", summary or "")


def _relabel_article(article: dict) -> bool:
    """Re-score sentiment in place; nudge impact by the sentiment +1 rule. True if changed."""
    old = article.get("sentiment") or "Neutral"
    new = article_sentiment(article.get("title") or "", article.get("summary") or "")
    if new == old:
        return False
    article["sentiment"] = new
    try:
        impact = int(article.get("impact_score") or 0)
    except (TypeError, ValueError):
        impact = 0
    if impact:
        was_dir = old in ("Bullish", "Bearish")
        is_dir = new in ("Bullish", "Bearish")
        if was_dir and not is_dir:
            impact -= 1
        elif is_dir and not was_dir:
            impact += 1
        article["impact_score"] = min(10, max(1, impact))
    return True

DEFAULT_URI = "mongodb://localhost:27017"
SCAN_DB = "Nsedata"
TARGET_COLLECTION = "scrip_news"
SCAN_TABLES = [
    "breakoutM2HR",
    "breakoutM2LR",
    "breakoutMHR",
    "breakoutMLR",
    "breakoutW2HR",
    "breakoutW2LR",
    "movingavg_crossed_up",
    "movingavg_crossed_down",
    "breakoutY2H",
    "breakoutYH",
]
ANALYST_RE = re.compile(
    r"upgrade|downgrade|target price|analyst|outperform|underperform|"
    r"buy rating|sell rating|initiate coverage|brokerage|price target",
    re.I,
)
OVERWRITE_DAYS = 30
DEFAULT_NEWS_DAYS = 7
# Sectoral headlines only count toward overall sentiment / conviction
# when there are at least this many. Company news and analyst calls always count.
MIN_SECTORAL_FOR_SENTIMENT = 3
FUTURES_SKILL_TAG = "futures"
DEFAULT_FUTURES_RETAIN_DAYS = 2
DEFAULT_FUTURES_COMPANY_NEWS_DAYS = 2
FUTURES_SCORING_KINDS = frozenset({"news", "analyst", "regulatory"})
REGULATORY_KIND = "regulatory"
REGULATORY_SECTOR_MIN_IMPACT = 6
REGULATORY_STORAGE_CONVICTION = "High"
EXPOSURE_LANGUAGE_RE = re.compile(
    r"\b("
    r"most exposed|higher exposure|greater exposure|hit hardest|worst hit|"
    r"most impacted|high(?:er)? exposure|material(?:ly)? impacted|"
    r"unit economics.*?unravels|earnings.*?(?:fall|drop|cut)"
    r")\b",
    re.I,
)
REGULATORY_THEMES: dict[str, dict[str, Any]] = {
    "irdai_distribution": {
        "pattern": re.compile(
            r"\b("
            r"irdai|insurance regulator|distribution reform|commission cap|"
            r"bancassurance|expense of management|\beom\b|credit[\s-]?protect|"
            r"loan[\s-]?linked insurance|insurance bundling"
            r")\b",
            re.I,
        ),
        "high_exposure_scrips": frozenset(
            {
                "POLICYBZR",
                "HDFCLIFE",
                "MAXFIN",
                "IDFCFIRSTB",
                "INDUSINDBK",
                "AXISBANK",
                "HDFCBANK",
                "STARHEALTH",
                "ICICIGI",
            }
        ),
    },
    "rbi_banking": {
        "pattern": re.compile(
            r"\b("
            r"\brbi\b|reserve bank|monetary policy|repo rate|crr|slr|"
            r"nbfc regulation|digital lending|npa norm|asset classification"
            r")\b",
            re.I,
        ),
        "high_exposure_scrips": frozenset(
            {
                "IDFCFIRSTB",
                "INDUSINDBK",
                "AXISBANK",
                "HDFCBANK",
                "RBLBANK",
                "AUBANK",
            }
        ),
    },
    "sebi_market": {
        "pattern": re.compile(
            r"\b("
            r"\bsebi\b|securities and exchange board|fno ban|derivatives rule|"
            r"margin norm|insider trading norm|takeover code"
            r")\b",
            re.I,
        ),
        "high_exposure_scrips": frozenset({"POLICYBZR", "BSE", "MCX"}),
    },
}
GENERIC_MARKET_NEWS_RE = re.compile(
    r"\b("
    r"nifty\s*50?|nifty\s+bank|sensex|bank\s+nifty|"
    r"market\s+(?:today|wrap|close|open|update|outlook|mood|pulse|watch|live)|"
    r"stock\s+market\s+(?:today|update|wrap)|"
    r"stocks?\s+to\s+watch|top\s+(?:gainers|losers|picks|movers)|"
    r"sector(?:al)?\s+(?:outlook|rally|view|update|performance)|"
    r"investors?\s+(?:watch|await|should)|"
    r"pre[\s-]?market|post[\s-]?market|opening\s+bell|closing\s+bell|"
    r"weekly\s+wrap|market\s+recap|market\s+live|hot\s+stocks|"
    r"why\s+(?:the\s+)?(?:market|nifty|sensex)\b|"
    r"fii\s+(?:flow|activity|selling|buying)|dii\s+(?:flow|activity)|"
    r"global\s+(?:cues|markets)|wall\s+street|"
    r"crude\s+oil\s+(?:prices?|falls?|rises?)|rupee\s+(?:vs|against)"
    r")\b",
    re.I,
)
WEAK_PRICE_HEADLINE_RE = re.compile(
    r"\b(share price|stock price|in focus|technical view|trading at|"
    r"hits?\s+52[\s-]?week|approaches?\s+52[\s-]?week)\b",
    re.I,
)
COMPANY_CATALYST_RE = re.compile(
    r"\b(results|earnings|profit|revenue|dividend|split|bonus|buyback|"
    r"order|contract|deal|stake|merger|acquisition|upgrade|downgrade|"
    r"target|guidance|board|ceo|md|cfo|sebi|rbi|penalty|fine|"
    r"block deal|bulk deal|promoter|filing|announcement|outlook|"
    r"concall|conference call|earnings call)\b",
    re.I,
)
GENERIC_COMPANY_SHORT_TOKENS = frozenset(
    {
        "india",
        "indian",
        "bank",
        "power",
        "steel",
        "energy",
        "finance",
        "financial",
        "industries",
        "industry",
        "services",
        "holdings",
        "group",
        "global",
        "international",
        "national",
        "general",
        "united",
        "enterprises",
        "products",
        "limited",
        "company",
        "corporation",
        "electric",
        "electronics",
        "the",
        "and",
    }
)
GUIDANCE_GOOGLE_TERMS = (
    'results OR earnings OR guidance OR concall OR "earnings call" '
    'OR "conference call" OR outlook OR "board meeting" OR "board meet" '
    'OR "interim dividend" OR dividend OR "quarterly results"'
)
CORPORATE_EVENT_RE = re.compile(
    r"\b("
    r"board meeting|board meet|"
    r"interim dividend|final dividend|"
    r"quarterly results|unaudited financial results|"
    r"to consider.{0,60}(?:results|dividend)|"
    r"results on|dividend on"
    r")\b",
    re.I,
)
MEDIA_TV_OUTLET_RE = re.compile(
    r"\b("
    r"cnbc[\s-]?tv18|cnbc\s+tv|"
    r"zee\s+business|zeebiz|"
    r"et\s+now|etnow|"
    r"economic\s+times|economictimes|et\s+markets|etmarkets"
    r")\b",
    re.I,
)
MEDIA_TV_RESULTS_RE = re.compile(
    r"\b("
    r"results?|earnings|quarterly|q1|q2|q3|q4|"
    r"guidance|concall|conference call|pat\b|profit|revenue|"
    r"net\s+income|ebitda|bottom\s*line|top\s*line"
    r")\b",
    re.I,
)
MEDIA_TV_IMPACT_FLOOR = 6
MEDIA_TV_GOOGLE_QUERIES = (
    (
        'CNBC-TV18 OR "CNBC TV18" OR site:cnbctv18.com India stock results earnings',
        "Media CNBC-TV18",
    ),
    (
        '"Zee Business" OR site:zeebiz.com India stock results earnings quarterly',
        "Media Zee Business",
    ),
    (
        '"ET Now" OR site:etnownews.com India stock results earnings',
        "Media ET Now",
    ),
    (
        "site:economictimes.indiatimes.com markets stocks results earnings guidance India",
        "Media Economic Times",
    ),
)
_MONTH_NUM = {
    "jan": 1,
    "january": 1,
    "feb": 2,
    "february": 2,
    "mar": 3,
    "march": 3,
    "apr": 4,
    "april": 4,
    "may": 5,
    "jun": 6,
    "june": 6,
    "jul": 7,
    "july": 7,
    "aug": 8,
    "august": 8,
    "sep": 9,
    "sept": 9,
    "september": 9,
    "oct": 10,
    "october": 10,
    "nov": 11,
    "november": 11,
    "dec": 12,
    "december": 12,
}
_MONTH_NAME_RE = (
    r"Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
    r"Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|"
    r"Nov(?:ember)?|Dec(?:ember)?"
)
BROAD_MARKET_EVENT_TYPES = frozenset({"Macro", "Global"})
COMPANY_SPECIFIC_EVENT_TYPES = frozenset(
    {
        "Earnings",
        "Corporate Action",
        "M&A",
        "Management",
        "Regulatory",
        "Institutional",
        "IPO",
        "Rating",
    }
)
COMPANY_SUFFIX_RE = re.compile(
    r"\b(ltd\.?|limited|inc\.?|corp\.?|corporation|plc|co\.?)\b",
    re.I,
)
SCRIP_COLLECTION = "scrip"
# Weekly 2H/2L scans: drop cash names; keep futures. Other tables keep everyone.
FUTURES_ONLY_TABLES = frozenset({"breakoutW2HR", "breakoutW2LR"})
MAX_SCRIPS = 499  # hard cap: less than 500


def _norm_scrip(value: Any) -> str | None:
    if value is None:
        return None
    s = str(value).strip().upper()
    return None if (not s or s in {"NAN", "NONE"}) else s


def _title_key(title: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (title or "").lower())[:56]


def _near_dup_key(title: str) -> str:
    words = re.findall(r"[a-z0-9]+", (title or "").lower())[:8]
    return " ".join(words)


def _company_match_tokens(company: str) -> list[str]:
    if not company:
        return []
    cleaned = COMPANY_SUFFIX_RE.sub("", company)
    cleaned = re.sub(r"[^a-z0-9\s&]", " ", cleaned.lower())
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    tokens = [t for t in cleaned.split() if len(t) >= 4]
    if cleaned:
        tokens.append(cleaned)
    seen: set[str] = set()
    out: list[str] = []
    for token in tokens:
        if token and token not in seen:
            seen.add(token)
            out.append(token)
    return out


def company_short_name(company: str) -> str:
    """Search form used in Google/RSS, e.g. Data Patterns (India) Ltd. → Data Patterns."""
    if not company:
        return ""
    cleaned = COMPANY_SUFFIX_RE.sub("", company)
    cleaned = re.sub(r"\([^)]*\)", " ", cleaned)
    cleaned = re.sub(r"[^a-zA-Z0-9\s&]", " ", cleaned)
    drop = {"india", "indian", "of", "the", "and", "&"}
    tokens = [t for t in cleaned.split() if t.lower() not in drop]
    keep: list[str] = []
    for token in tokens:
        if len(token) >= 3:
            keep.append(token)
        if len(keep) >= 3:
            break
    if not keep:
        return ""
    if all(t.lower() in GENERIC_COMPANY_SHORT_TOKENS for t in keep):
        return ""
    if len(keep) >= 2:
        return " ".join(keep[:2])
    if keep[0].lower() in GENERIC_COMPANY_SHORT_TOKENS or len(keep[0]) < 4:
        return ""
    return keep[0]


def company_search_aliases(scrip: str, company: str = "") -> list[str]:
    """Ticker plus company short/full names for RSS matching."""
    aliases: list[str] = []
    seen: set[str] = set()
    scrip_l = (scrip or "").strip().lower()
    if scrip_l:
        seen.add(scrip_l)

    def _add(value: str) -> None:
        text = (value or "").strip()
        if not text:
            return
        key = text.lower()
        if key in seen:
            return
        seen.add(key)
        aliases.append(text)

    _add(company_short_name(company))
    _add(company)
    return aliases


def _google_or_clause(scrip: str, company: str = "") -> str:
    short = company_short_name(company)
    if short and short.upper() != (scrip or "").upper():
        return f'{scrip} OR "{short}"'
    return scrip


def google_news_queries(
    scrip: str,
    company: str = "",
    *,
    include_analyst: bool = True,
    include_guidance: bool = True,
    industry: str = "",
) -> list[tuple[str, str, str]]:
    """Google News RSS (url, source, kind) using ticker and company short name."""
    clause = _google_or_clause(scrip, company)
    queries = [
        (_google_rss(f"{clause} (NSE OR BSE OR stock)"), "Google News", "news"),
    ]
    if include_guidance:
        queries.append(
            (
                _google_rss(f"{clause} ({GUIDANCE_GOOGLE_TERMS})"),
                "Google News Guidance",
                "news",
            )
        )
    if include_analyst:
        queries.append(
            (
                _google_rss(
                    f'{clause} (analyst OR upgrade OR downgrade OR "target price")'
                ),
                "Google News Analyst",
                "analyst",
            )
        )
    if industry:
        queries.append(
            (
                _google_rss(f"{industry} sector India stocks news"),
                "Google News Sector",
                "sectoral",
            )
        )
    return queries


def _fetch_india_rss_for_scrip(
    scrip: str,
    company: str,
    days_back: int,
    allowed_kinds: set[str] | None = None,
) -> list[dict]:
    merged: list[dict] = []
    for it in nf.fetch_rss_feeds(
        days_back=days_back,
        stock_filter=scrip,
        stock_aliases=company_search_aliases(scrip, company),
    ):
        kind = "news"
        if ANALYST_RE.search(it.title) or it.event_type == "Rating":
            kind = "analyst"
        elif it.sectors and it.event_type in ("Macro", "Global", "Uncategorized", "General"):
            kind = "sectoral"
        if allowed_kinds is not None and kind not in allowed_kinds:
            continue
        merged.append(
            _as_article(it.title, it.summary, it.link, it.source, it.published, kind)
        )
    return merged


def _mentions_scrip_or_company(text: str, scrip: str, company: str = "") -> bool:
    if not text:
        return False
    # Strict: ticker written as a ticker or distinctive company name (no generic
    # tokens such as "small", "fintech", "technologies", lowercase "route").
    return headline_targets_scrip(text, scrip, company)


def headline_primarily_mentions_company(title: str, scrip: str, company: str = "") -> bool:
    """Headline must name the scrip or company; summary-only matches do not count."""
    return _mentions_scrip_or_company((title or "").strip(), scrip, company)


def _title_has_word(title: str, word: str) -> bool:
    w = (word or "").strip().lower()
    if not w or not title:
        return False
    return bool(re.search(rf"\b{re.escape(w)}\b", title.lower()))


def _title_has_phrase(title: str, phrase: str) -> bool:
    p = (phrase or "").strip().lower()
    if not p or not title:
        return False
    parts = [re.escape(t) for t in p.split() if t]
    if not parts:
        return False
    pat = r"\b" + r"\s+".join(parts) + r"\b"
    return bool(re.search(pat, title.lower()))


# ---------------------------------------------------------------- strict scrip match
# Group / family names: never identify one listed company on their own.
COMPANY_GROUP_PREFIXES = frozenset(
    {
        "tata", "adani", "bajaj", "hdfc", "icici", "aditya", "birla", "mahindra",
        "jsw", "godrej", "hindustan", "bharat", "bharti", "larsen", "state", "union",
        "central", "punjab", "jindal", "torrent", "kalyani", "murugappa", "hinduja",
    }
)
# Company first words that are ordinary English (Route Mobile, Quick Heal, ...).
COMMON_WORD_FIRST_NAMES = frozenset(
    {
        "route", "quick", "persistent", "future", "prestige", "delta", "natural",
        "alpha", "first", "great", "happy", "super", "smart", "fine", "gold", "silver",
        "star", "royal", "prime", "modern", "classic", "standard", "premier", "supreme",
        "new", "oil", "idea", "coal", "gateway", "eternal", "swan", "care", "safe",
        "sterling", "ideal", "bright", "vision", "apex", "unity", "crown", "wonder",
        "page", "life", "home", "max", "info", "sun", "capital", "credit", "equity",
        "magic", "solar", "wind", "energy", "small", "axis", "focus", "trust", "data",
        "network", "global", "metro", "city", "zen", "nippon", "sky", "blue", "green",
    }
)
# Words that, following a company's first word, name a *different* entity
# ("Axis Capital" is not Axis Bank, "Reliance Power" is not Reliance Industries).
ENTITY_SUFFIX_WORDS = frozenset(
    {
        "capital", "finance", "financial", "securities", "power", "steel", "motors",
        "energy", "green", "ports", "life", "general", "amc", "insurance", "health",
        "healthcare", "technologies", "technology", "tech", "infra", "infrastructure",
        "realty", "pharma", "bank", "industries", "mobile", "systems", "ventures",
        "holdings", "enterprises", "chemicals", "cement", "cements", "electric",
        "solar", "wind", "housing", "airlines", "telecom", "logistics", "consumer",
        "foods", "retail", "jio", "money", "broking", "wealth", "asset", "mutual",
        "fund", "auto", "metals", "mining", "renewables", "gas", "petroleum", "labs",
        "laboratories", "hospitals", "projects", "construction", "communications",
    }
)
_NAME_STOPWORDS = frozenset({"of", "and", "the", "&"})


def _company_name_words(company: str) -> list[str]:
    cleaned = COMPANY_SUFFIX_RE.sub(" ", company or "")
    cleaned = re.sub(r"\([^)]*\)", " ", cleaned)
    cleaned = re.sub(r"[^A-Za-z0-9&\s]", " ", cleaned)
    words = [w for w in cleaned.split() if w]
    while words and words[0].lower() == "the":
        words = words[1:]
    return words


def _ticker_in_title(title: str, scrip: str) -> bool:
    """Ticker as a whole word, written as a ticker: ``AXISBANK`` / ``HCLTech``.

    Plain-English casing (``Route``, ``Idea``, ``oil``) does not count.
    """
    su = (_norm_scrip(scrip) or "")
    if len(su) < 2 or not title:
        return False
    for m in re.finditer(rf"(?<![A-Za-z0-9]){re.escape(su)}(?![A-Za-z0-9])", title, re.I):
        span = m.group(0)
        if span == su or sum(1 for ch in span if ch.isupper()) >= 2:
            return True
    return False


# Listed brokerages / research houses: their name in a headline is usually the
# source of a call on another stock ("Motilal Oswal sees 49% upside in ...").
BROKER_SCRIP_NAMES: dict[str, str] = {
    "MOTILALOFS": r"Motilal\s+Oswal",
    "ANANDRATHI": r"Anand\s+Rathi",
    "ARSSBL": r"Anand\s+Rathi",
    "JMFINANCIL": r"JM\s+Financial",
    "NUVAMA": r"Nuvama",
    "EMKAY": r"Emkay",
    "GEOJITFSL": r"Geojit",
    "IIFLCAPS": r"IIFL(?:\s+(?:Securities|Capital))?",
    "CHOICEIN": r"Choice\s+(?:Broking|Institutional|International)",
    "DAMCAPITAL": r"DAM\s+Capital",
    "SMCGLOBAL": r"SMC(?:\s+Global)?",
    "MONARCH": r"Monarch\s+Networth",
    "LKPSEC": r"LKP(?:\s+Securities)?",
    "ANGELONE": r"Angel\s+One",
    "SHAREINDIA": r"Share\s+India",
    "5PAISA": r"5paisa",
}
# Words after the broker name that make it a research / fund arm.
_BROKER_ARM = (
    r"(?:['\u2019]s)?(?:\s+(?:MF|AMC|Mutual\s+Fund|Securities|Institutional(?:\s+Equities)?|"
    r"Financial\s+Services|Research|Wealth|PMS|analysts?|Broking|Capital))*"
)
_BROKER_CALL_VERB = (
    r"(?:sees?|saw|says?|recommends?|picks?|bets?|stays?|is|are|retains?|maintains?|initiates?|"
    r"upgrades?|downgrades?|rates?|raises?|cuts?|expects?|targets?|gives?|suggests?|likes?|"
    r"prefers?|predicts?|projects?|estimates?|values?|reiterates?|turns?|remains?|upbeat|"
    r"bullish|bearish|positive|negative|has)"
)
# The broker's own corporate news keeps the match ("Motilal Oswal Q3 profit ...").
_BROKER_OWN_NEWS = (
    r"(?:\s+Financial\s+Services)?(?:\s+Ltd\.?)?\s+(?:shares?|stock|Q[1-4]|results?|profit|net\s+profit|"
    r"revenue|board|dividend|bonus|buyback|ipo|stake|acquires?|to\s+acquire|raises?\s+(?:Rs|\u20b9)|"
    r"appoints?|ceo|md|promoters?)\b"
)


def broker_call_mention_only(title: str, scrip: str) -> bool:
    """True when a brokerage scrip is named only as the source of a call or market
    view ("top stock picks from Motilal Oswal", "Motilal Oswal Sees 49% Upside",
    ": Motilal Oswal MF") and the headline is not about the broker itself."""
    name = BROKER_SCRIP_NAMES.get((_norm_scrip(scrip) or ""))
    if not name or not re.search(rf"\b{name}\b", title, re.I):
        return False
    if re.search(rf"\b{name}{_BROKER_OWN_NEWS}", title, re.I):
        return False
    call = (
        rf"\b{name}{_BROKER_ARM}\s+{_BROKER_CALL_VERB}\b"
        rf"|\b(?:from|by|per|according\s+to|via|says)\s+{name}\b"
        rf"|:\s*{name}{_BROKER_ARM}\s*(?:-|$)"
        rf"|\b(?:does|did|do)\s+{name}\b"
        rf"|\b{name}\b.{{0,60}}\b(?:target\s+price|upside|downside|buy\s+call|sell\s+call|"
        rf"estimates|top\s+picks?|stock\s+picks?|rating)\b"
    )
    return bool(re.search(call, title, re.I))


def headline_targets_scrip(title: str, scrip: str, company: str = "") -> bool:
    """Strict match used by every scan-news path: the title must name this company.

    - ticker written as a ticker (``AUBANK``, ``HCLTech``; not ``route``)
    - full company name, or its first two words as a phrase (``AU Small``,
      ``Axis Bank``, ``PB Fintech``, ``Route Mobile``, ``HCL Technologies``)
    - first word alone only when it is distinctive (not a group name such as
      Tata/Adani, not an ordinary English word) and not followed by another
      entity word (``Axis Capital``, ``Reliance Power``)
    Generic words such as ``small``, ``fintech``, ``technologies``, ``capital``
    never match on their own.
    """
    title = (title or "").strip()
    if not title:
        return False
    if scrip and broker_call_mention_only(title, scrip):
        return False  # "Motilal Oswal sees 49% upside in X": the broker, not the subject
    if scrip and _ticker_in_title(title, scrip):
        return True
    words = _company_name_words(company)
    if not words:
        return False
    if len(words) >= 2 and _title_has_phrase(title, " ".join(words)):
        return True
    # Phrase up to the 2nd non-stopword: "Bank of Baroda", "State Bank", "AU Small".
    phrase: list[str] = []
    real = 0
    for w in words:
        phrase.append(w)
        if w.lower() not in _NAME_STOPWORDS:
            real += 1
        if real == 2:
            break
    if real == 2 and _title_has_phrase(title, " ".join(phrase)):
        lead = words[0].lower()
        if lead not in COMMON_WORD_FIRST_NAMES and lead not in GENERIC_COMPANY_SHORT_TOKENS:
            return True
        # Generic lead word ("Life Insurance" Corporation of India): a capitalised
        # word right before it names another company ("HDFC Life Insurance",
        # "SBI Life Insurance"), so only an unprefixed mention counts.
        pat = r"\b" + r"\s+".join(re.escape(w) for w in phrase) + r"\b"
        for m in re.finditer(pat, title, re.I):
            # Only a word directly before it ("HDFC Life"), not a list ("India, Solar ...").
            prev = re.search(r"([A-Za-z&][\w&.'\u2019-]*)\s+$", title[: m.start()])
            if not prev or not prev.group(1)[0].isupper():
                return True

    first = words[0]
    fl = first.lower()
    if (
        fl in GENERIC_COMPANY_SHORT_TOKENS
        or fl in COMPANY_GROUP_PREFIXES
        or fl in COMMON_WORD_FIRST_NAMES
    ):
        return False
    rest = [w.lower() for w in words[1:] if w.lower() not in _NAME_STOPWORDS]
    rest_generic = all(w in GENERIC_COMPANY_SHORT_TOKENS or w in ENTITY_SUFFIX_WORDS for w in rest)
    if len(first) < 4:
        # Short names (BSE, HCL, ITC) only when written in capitals.
        if not (first.isupper() and re.search(rf"(?<![A-Za-z0-9]){re.escape(first)}(?![A-Za-z0-9])", title)):
            return False
    elif not (rest_generic or len(first) >= 6):
        return False
    second = rest[0] if rest else ""
    for m in re.finditer(rf"\b{re.escape(fl)}\b", title.lower()):
        nxt = re.match(r"\W+([A-Za-z]+)", title[m.end():])
        nxt_w = nxt.group(1).lower() if nxt else ""
        same_second = bool(second) and (second.startswith(nxt_w) or nxt_w.startswith(second))
        if nxt_w and not same_second and nxt_w in ENTITY_SUFFIX_WORDS:
            continue  # "Axis Capital", "Reliance Power": a different company
        if len(first) < 4 and title[m.start():m.end()] != first:
            continue
        return True
    return False


# ------------------------------------------- already-happened moves / stock tips
# Headline reports a price move that has already happened (no fresh catalyst
# left to trade) — "Gains 6.04%", "26% up in 2026", "rise up to 7%".
_PRICE_MOVE_VERB = (
    r"(?:gain(?:s|ed)?|ris(?:e|es|ing)|rose|jump(?:s|ed)?|surg(?:e|es|ed)|soar(?:s|ed)?|"
    r"rall(?:y|ies|ied)|climb(?:s|ed)?|zoom(?:s|ed)?|spurt(?:s|ed)?|up|"
    r"fall(?:s|ing)?|fell|drop(?:s|ped)?|slip(?:s|ped)?|declin(?:e|es|ed)|tank(?:s|ed)?|"
    r"plung(?:e|es|ed)|crash(?:es|ed)?|sink(?:s)?|sank|slump(?:s|ed)?|tumbl(?:e|es|ed)|"
    r"down|skid(?:s|ded)?|crack(?:s|ed)?|shed(?:s)?|lose(?:s)?|lost)"
)
PRICE_MOVE_RE = re.compile(
    rf"\b{_PRICE_MOVE_VERB}\b(?:\W+[\w.]+){{0,4}}?\W+\d+(?:\.\d+)?\s*%"
    r"|\b\d+(?:\.\d+)?\s*%\s*(?:up|down|higher|lower|gains?|rise|jump|surge|rally|fall|drop|returns?)\b",
    re.I,
)
# A % move of a business number is news, not a price move ("Q3 profit jumps 30%").
FUNDAMENTAL_NOUN_RE = re.compile(
    r"\b(profit|pat|revenue|sales|income|ebitda|margins?|earnings|eps|orders?|order\s+book|"
    r"loans?|advances|deposits?|aum|premiums?|production|output|volumes?|dispatch(?:es)?|"
    r"deliveries|bookings|exports?|imports?|dividend|capex|guidance|subscribers?|gmv|nii|nim|"
    r"disbursements?|collections?|traffic|capacity|"
    r"holdings?|shareholding|stake|promoters?|pledge[sd]?|ownership|"
    # results and sector metrics: insurance VNB/APE, bank NPA/CASA, telecom ARPU, ...
    r"results?|vnb|ape|nav|opm|gnpa|nnpa|npas?|casa|arpu|occupancy|realis(?:ation|ations)|"
    r"realiz(?:ation|ations)|throughput|footfalls?|same[\s-]store)\b",
    re.I,
)
FORWARD_LOOKING_RE = re.compile(
    r"\b(can|could|may|might|will|to|seen|expected|likely|set|poised|upside|potential)\b\W*$",
    re.I,
)
STALE_OR_TIP_HEADLINE_RE = re.compile(
    r"\b(?:upper|lower)\s+circuit\b"
    r"|\b52[\s-]?week\s+(?:high|low)\b"
    r"|\b(?:record|all[\s-]?time|lifetime)\s+(?:high|low)\b"
    r"|\bmultibagger\b|\bwealth\s+creat|\bcagr\b"
    r"|\b(?:share|stock)\s+returns?\b|\bcheck\s+(?:share\s+)?returns?\b|\bexpected\s+returns?\b"
    r"|\bstop[\s-]?loss\b|\bstocks?\s+to\s+(?:buy|sell)\b|\b(?:buy|sell)\s+or\s+(?:sell|buy|hold)\b"
    r"|\bintraday\b|\bkey\s+factors?\s+driving\b|\bmomentum\b"
    r"|\bin\s+\d+\s+(?:sessions|trading\s+days|days|weeks)\b|\b(?:sessions?|days?)\s+in\s+a\s+row\b"
    r"|\btechnical\s+(?:view|picks?|chart|analysis|outlook)\b"
    r"|\bchartbild\b|\btradingview\b"
    r"|\btop\s+\d+\s+stocks?\b|\bbest\s+(?:performing|all[\s-]?round)\b|\bwinners?\s+and\s+losers?\b"
    # "Stock Picks Today: ... On Brokerages' Radar", "among top stock picks from ..."
    r"|\b(?:top\s+)?stock\s+picks?\b|\bon\s+brokerages?['\u2019]?\s+radar\b"
    # Finished move without a %: "BSE shares rise as new fees kick in",
    # "Explained - Why shares of Delhivery and Shadowfax sold-off on Friday".
    r"|\bshares?\s+(?:rise|rises|rose|fall|falls|fell|jump|jumps|jumped|surge|surges|surged|"
    r"slump|slumps|slumped|rally|rallies|rallied|gain|gains|gained|drop|drops|dropped|"
    r"decline|declines|declined|tank|tanks|tanked|climb|climbs|climbed|sink|sinks|sank|"
    r"plunge|plunges|plunged|soar|soars|soared|slip|slips|slipped|crash|crashes|crashed)\s+(?:as|after|on)\b"
    r"|\bwhy\s+(?:the\s+)?shares?\s+of\b|\bsold[\s-]?off\s+on\s+(?:mon|tues|wednes|thurs|fri|satur|sun)day\b"
    # "falls to Rs 294.60 after buyback pause", "hits Rs 1,893.60 amid eight-session
    # sell-off" (a price, not "Rs 500 crore" of business).
    r"|\b(?:falls?|fell|rises?|rose|slips?|slipped|jumps?|jumped|drops?|dropped|climbs?|climbed|"
    r"hits?|tumbles?|tumbled|surges?|surged)\s+(?:to\s+)?(?:\u20b9|rs\.?\s*)\s*[\d,]+(?:\.\d+)?(?![\d,.])"
    r"(?!\s*(?:crore|cr\b|lakh|bn|billion|mn|million|thousand|k\b|b\b|m\b))"
    r"|\b[\w-]+[\s-]sessions?\s+(?:sell[\s-]?off|rally|fall|decline|gain|winning|losing)\b",
    re.I,
)


def is_stale_move_or_tip_headline(title: str) -> bool:
    """True when the headline only reports a move that already happened, or is a
    stock tip / chart page with no news (buy-sell calls with stop loss, multibagger,
    wealth-creator lists, "Gains 6%", upper circuit, 52-week high, TradingView)."""
    # % move of a business number ("profit jumps 30%") and forward-looking calls
    # ("can rise 32%") are not stale: see stale_or_tip_reason.
    return bool(stale_or_tip_reason(title))


DISCARDED_KIND = "discarded"
MAX_DISCARDED_STORED = 10
DISCARD_TYPE_MOVE_OR_TIP = "move_or_tip"
DISCARD_TYPE_NO_IMPACT = "no_impact"

# Headlines that name the company but carry no price impact -> discarded_news.
# (label, pattern); the label is stored as discard_reason.
NO_IMPACT_RULES: tuple[tuple[str, re.Pattern], ...] = (
    (
        "investor meet / call",
        re.compile(
            r"\b(?:virtual\s+)?(?:investors?|analysts?|institutional\s+investors?)['’]?\s+"
            r"(?:meet(?:ing)?s?|conference|call|day|presentation|interaction)\b"
            r"|\b(?:earnings\s+|concall\s+)?call\s+transcripts?\b",
            re.I,
        ),
    ),
    (
        "exchange timing / holiday",
        re.compile(
            r"\b(?:remain|stay)s?\s+(?:open|closed|shut)\b"
            r"|\b(?:market|trading|stock\s+exchange)\s+holiday\b"
            r"|\bspecial\s+(?:live\s+)?trading\s+session\b|\bmuhurat\s+trading\b|\bmock\s+trading\b",
            re.I,
        ),
    ),
    (
        "commodity price",
        re.compile(
            r"\b(?:gold|silver)\b.{0,30}\b(?:prices?|rates?)\b.{0,20}\btoday\b"
            r"|\bmcx\s+(?:gold|silver|crude|copper|natural\s+gas)\b"
            r"|\b(?:gold|silver)\s+rates?\s+in\s+india\b",
            re.I,
        ),
    ),
    (
        "chart / breakout list",
        re.compile(
            r"\bchart[\s-]?related\b|\bbreakout\s+(?:stocks?|stks?|picks?|candidates?)\b"
            r"|\btrade\s+spotlight\b|\bhow\s+should\s+you\s+trade\b|\bstocks?\s+to\s+(?:trade|watch)\b"
            r"|\btechnical\s+(?:picks?|calls?|charts?)\b|\b(?:draws?|attracts?)\b.{0,20}\battention\b",
            re.I,
        ),
    ),
    (
        "opinion / listicle",
        re.compile(
            r"\breasons?\s+to\s+(?:buy|sell|own|avoid|like)\b|\bshould\s+you\s+buy\b"
            r"|\bstock\s+should\s+you\b|\bvaluation\s+looks\b|\bstock\s+i\s+prefer\b"
            r"|\b(?:stock|price)\s+forecasts?\b|\bprice\s+targets?\s*(?:&|and)\s*recommendations\b"
            r"|\banalyst\s+insights\b|\blatest\s+stock\s+news\b|\bmajor\s+holders\b"
            r"|\bhow\s+(?:well|much)\b.{0,60}\bdividends?\b|\bhow\b.{0,60}\bperformed\b"
            r"|\b(?:chairman|founder|ceo|md)\s+recalls\b|\bmanifesting\b",
            re.I,
        ),
    ),
    (
        "routine filing / admin",
        re.compile(
            r"\b(?:independent\s+director|company\s+secretary|compliance\s+officer|scrutini[sz]er)\b"
            r"|\bcorrigendum\b|\bnewspaper\s+(?:advertisement|publication)\b|\btrading\s+window\b"
            r"|\bshare\s+certificates?\b|\bphysical\s+share\s+transfer\b|\besg\s+rating\b"
            r"|\b(?:goes|go)\s+live\b|\bdigiti[sz]e\b|\bsap\s+ariba\b"
            r"|\bseeks?\s+(?:an?\s+)?(?:fast[\s-]?track|early|urgent)\s+hearing\b"
            # "HDFC Life files BRSR for FY 2025-26"
            r"|\bBRSR\b|\bbusiness\s+responsibility\s+(?:and\s+sustainability\s+)?report\b",
            re.I,
        ),
    ),
    (
        "foreign listing / other company",
        re.compile(
            r"\b(?:TSX|TSXV|NYSE|NASDAQ|Nasdaq|ASX|LSE|OTC|FRA|ETR)\s*:\s*[A-Z]"
            r"|\b[A-Z][\w-]*\s+(?:Inc|plc|PLC|N\.V)\b"
            r"|\b(?:[Mm]otley\s+[Ff]ool|kalkine\.ca|Kalkine\s+Media|Globe\s+and\s+Mail|Barchart|"
            r"Yahoo\s+Finance\s+(?:UK|Australia|Canada)|Benzinga|MarketBeat|Zacks)\b"
        ),
    ),
    (
        # "Waaree Energies stock performance in 2026: Returns and 2027 Outlook",
        # "Persistent Systems Stock: Price, Balance Sheet and Valuation",
        # "Compare MANAPPURAM FINANCE with Crest Ventures"
        "stock profile / comparison",
        re.compile(
            r"\bstock\s+performance\s+in\s+\d{4}\b|\breturns\s+and\s+\d{4}\s+outlook\b"
            r"|\bprice,?\s+balance\s+sheet\b|\bbalance\s+sheet\s+and\s+valuation\b"
            r"|^\s*compare\b|\bcompare\s+.{0,60}\bwith\b"
            # "HDFC Life Share Price Analysis 2027: Q2 Results, Levels and Risks - Univest"
            r"|\bshare\s+price\s+(?:analysis|target\s+\d{4})\b|\bprice\s+analysis\s+\d{4}\b"
            r"|\blevels\s+and\s+risks\b",
            re.I,
        ),
    ),
    (
        # "HDFC Life Insurance Q3 Results: Date, Time, Dividend News, Earnings Call
        # Schedule And More": a calendar explainer, not the results themselves.
        "results schedule explainer",
        re.compile(
            r"\bresults?:?\s+date,?\s+time\b|\bdate,\s*time\b.{0,40}\b(?:results?|earnings|dividend)\b"
            r"|\bearnings\s+call\s+schedule\b|\bresults?\s+(?:calendar|schedule)\b",
            re.I,
        ),
    ),
    (
        # "Open Interest Surge Amid Mixed Technical Signals", "Rs 13,500 Calls on
        # Maruti ... See Heavy Activity — What the Strike Price Tells You",
        # "Golden Cross Confirmed: Do ... Technical Indicators Agree?"
        "derivatives / technical signal",
        re.compile(
            r"\bopen\s+interest\b|\bheavy\s+(?:options?\s+)?activity\b|\bstrike\s+price\b"
            r"|\b(?:calls?|puts?)\s+on\s+[A-Z]|\b(?:golden|death)\s+cross\b"
            r"|\btechnical\s+(?:indicators?|signals?|rating|score|parameters|trend|strength|downgrade|upgrade)\b"
            r"|\bmixed\s+(?:technical|market)\s+signals\b|\bmixed\s+technicals\b"
            r"|\b(?:bearish|bullish|mixed)\s+(?:near[\s-]term\s+|short[\s-]term\s+)?signals\b",
            re.I,
        ),
    ),
    (
        # "BSE tops global IPO rankings ...", "BSE retains global IPO exchange crown",
        # "BSE gains options premium market share from NSE in December; check turnover trends"
        "rankings / monthly statistics",
        re.compile(
            r"\btops?\s+global\b|\bretains?\s+global\b"
            r"|\bipo\s+(?:listings?|rankings?|league\s+table|(?:exchange\s+)?crown)\b"
            r"|\bexchange\s+crown\b|\bturnover\s+trends\b|\bcheck\s+turnover\b"
            r"|\bmarket\s+share\b.{0,40}\bin\s+(?:january|february|march|april|may|june|july|"
            r"august|september|october|november|december)\b",
            re.I,
        ),
    ),
    (
        # "Vaswani Industries gets BSE, NSE listing nod", "Sagar Defence Shares List At
        # 7% Premium On BSE, NSE": the exchange is only where a stock is listed.
        "exchange listing mention",
        re.compile(
            r"\bBSE\W+(?:and\s+)?NSE\b|\bNSE\W+(?:and\s+)?BSE\b"
            r"|\b(?:list(?:s|ed|ing)?|debut|stake|shares?|sells?|sold|buys?|bought|"
            r"block\s+deals?|bulk\s+deals?|trades?|traded)\b.{0,40}\bon\s+(?:the\s+)?(?:BSE|NSE)\b"
            r"|\bBSE\s+SME\b|\bNSE\s+Emerge\b|\bjoin\s+hands\b",
            re.I,
        ),
    ),
    (
        # "Bharat Petroleum promotes nine employees to Executive Director roles",
        # "BPCL Senior Management Change: Key Roles Shift", "... Approval for ED Appointment"
        "junior management change",
        re.compile(
            r"\bexecutive\s+directors?\s+roles?\b|\bED\s+appointment\b|\bappointment\s+of\s+ED\b"
            r"|\bsenior\s+management\s+change\b|\bkey\s+roles?\s+shift\b"
            r"|\bpromotes?\s+.{0,30}\bemployees\b",
            re.I,
        ),
    ),
    (
        # "MCX subsidiary pays ₹1 crore disincentive for Oct 2026 technical glitches":
        # a small regulatory charge for a past glitch. A live outage / trading halt
        # ("NSE faces technical glitch, trading halted") is not matched and stays scored.
        "minor penalty / disincentive",
        re.compile(
            r"\bdisincentives?\b"
            r"|\b(?:pays?|paid|levie[sd])\b.{0,40}\b(?:penalty|fine)\b.{0,40}\bglitch(?:es)?\b",
            re.I,
        ),
    ),
    (
        # "BSE Ltd website data gaps persist despite 99.94% uptime - Multibagg AI".
        # Not a source ban: Multibagg AI also carries real order / buyback news.
        "website / data quality",
        re.compile(
            r"\bwebsite\s+data\s+gaps\b|\b\d+(?:\.\d+)?%\s+uptime\b",
            re.I,
        ),
    ),
)
# A real catalyst in the same headline keeps it scored ("PNB cancels investor
# meeting for USD 1.5 bn fund raise"). Only for meet / filing / timing rules:
# opinion, chart lists and foreign listings stay discarded.
NO_IMPACT_CATALYST_OVERRIDE_RE = re.compile(
    r"\b(cancel(?:s|led|lation)?|fund[\s-]?rais\w*|qip|ofs|buyback|acqui(?:re|res|red|sition)|"
    r"merger|demerger|orders?|contract|stake\s+sale|default|fraud|raids?|penalty|"
    r"resign(?:s|ed|ation)?)\b",
    re.I,
)
_CATALYST_OVERRIDABLE_LABELS = frozenset(
    {"investor meet / call", "routine filing / admin", "exchange timing / holiday"}
)


def no_impact_reason(title: str) -> str:
    """'<label>: <matched text>' when the headline carries no price impact, else ''."""
    title = (title or "").strip()
    has_catalyst = bool(NO_IMPACT_CATALYST_OVERRIDE_RE.search(title))
    for label, pattern in NO_IMPACT_RULES:
        m = pattern.search(title)
        if m:
            if has_catalyst and label in _CATALYST_OVERRIDABLE_LABELS:
                continue
            return f"{label}: {m.group(0).strip()}"
    return ""


def stale_or_tip_reason(title: str) -> str:
    """Short reason for a discarded headline ('' when it is not one):
    finished move, stock tip, or no-impact news (``NO_IMPACT_RULES``)."""
    title = (title or "").strip()
    reason = no_impact_reason(title)
    if reason:
        return reason
    for m in STALE_OR_TIP_HEADLINE_RE.finditer(title):
        # "Net Profit Surges to Rs 6.6B": a business number, not a share price.
        if re.search(r"(?:\u20b9|\brs\b)", m.group(0), re.I) and FUNDAMENTAL_NOUN_RE.search(
            title[max(0, m.start() - 30): m.end()]
        ):
            continue
        return m.group(0).strip()
    for pm in PRICE_MOVE_RE.finditer(title):
        window = title[max(0, pm.start() - 30): pm.end()]
        if FUNDAMENTAL_NOUN_RE.search(window):
            continue
        if FORWARD_LOOKING_RE.search(title[max(0, pm.start() - 16): pm.start()]):
            continue
        return pm.group(0).strip()
    return ""


def as_discarded(article: dict) -> dict:
    """Copy tagged kind=discarded: stored in ``discarded_news``, never scored."""
    out = dict(article)
    if out.get("kind") != DISCARDED_KIND:
        out["discarded_from"] = out.get("kind") or "news"
    out["kind"] = DISCARDED_KIND
    out.pop("media_tv", None)
    out["discard_reason"] = out.get("discard_reason") or stale_or_tip_reason(out.get("title") or "")
    # move_or_tip: finished price move / generic buy-sell call (report shows red ✗);
    # no_impact: investor meet, foreign listing, opinion, filing, ... (no ✗).
    title = out.get("title") or ""
    chart_page = re.search(r"\b(?:tradingview|chartbild)\b", title, re.I)
    out["discard_type"] = (
        DISCARD_TYPE_NO_IMPACT if (no_impact_reason(title) or chart_page) else DISCARD_TYPE_MOVE_OR_TIP
    )
    return out


def discard_if_stale(article: dict, scrip: str, company: str = "") -> dict | None:
    """Company/analyst headline naming this scrip but only a finished move or a tip
    (``is_stale_move_or_tip_headline``) -> discarded copy; otherwise None."""
    if article.get("kind") not in ("news", "analyst"):
        return None
    title = (article.get("title") or "").strip()
    if not is_stale_move_or_tip_headline(title):
        return None
    if not headline_targets_scrip(title, scrip, company):
        return None
    return as_discarded(article)


def classify_stored_article(article: dict, scrip: str, company: str = "") -> dict | None:
    """Re-check a stored headline with the current rules.

    Returns the article (unchanged), a discarded copy (finished move / tip), or
    None (wrong company -> drop).
    """
    kind = article.get("kind")
    if kind not in ("news", "analyst"):
        return article
    title = (article.get("title") or "").strip()
    if not headline_targets_scrip(title, scrip, company):
        return None
    if is_stale_move_or_tip_headline(title):
        return as_discarded(article)
    return article


def keep_scoring_article(article: dict, scrip: str, company: str = "") -> bool:
    """Stored/new company or analyst headline still valid for scoring this scrip."""
    out = classify_stored_article(article, scrip, company)
    return out is not None and out.get("kind") != DISCARDED_KIND


def media_tv_headline_targets_scrip(title: str, scrip: str, company: str = "") -> bool:
    """Strict media-TV match: company/scrip must appear in the **title**.

    Same rule as :func:`headline_targets_scrip` (blocks ``Axis Capital`` → AXISBANK,
    ``enterprises`` fan-out, plain-English tickers).
    """
    return headline_targets_scrip(title, scrip, company)


def _is_multi_stock_roundup(title: str, summary: str, scrip: str) -> bool:
    mentioned = nf.detect_stocks(title, summary)
    symbols = {str(s).upper() for s in mentioned}
    return len(symbols) >= 3 and scrip.upper() in symbols


def is_company_specific_news(article: dict, scrip: str, company: str = "") -> bool:
    """True when kind=news is about this company, not a generic market/sector headline."""
    if article.get("kind") in ("news", "analyst") and is_stale_move_or_tip_headline(
        article.get("title") or ""
    ):
        return False
    if article.get("kind") != "news":
        return True

    title = (article.get("title") or "").strip()
    summary = (article.get("summary") or "").strip()
    text = f"{title} {summary}".strip()
    if not text or not _mentions_scrip_or_company(text, scrip, company):
        return False

    if GENERIC_MARKET_NEWS_RE.search(title):
        return False
    if _is_multi_stock_roundup(title, summary, scrip):
        return False

    event_type = article.get("event_type") or "General"
    title_mentions = _mentions_scrip_or_company(title, scrip, company)

    if event_type in BROAD_MARKET_EVENT_TYPES and not title_mentions:
        return False

    if event_type in ("Uncategorized", "General"):
        if not title_mentions:
            return False
        if WEAK_PRICE_HEADLINE_RE.search(title) and not COMPANY_CATALYST_RE.search(title):
            return False

    if event_type in COMPANY_SPECIFIC_EVENT_TYPES:
        return True

    return title_mentions


def is_futures_headline_news(article: dict, scrip: str, company: str = "") -> bool:
    """Futures skill: company or analyst headline with company name primarily in title."""
    kind = article.get("kind")
    if kind not in FUTURES_SCORING_KINDS:
        return False

    title = (article.get("title") or "").strip()
    summary = (article.get("summary") or "").strip()
    if is_stale_move_or_tip_headline(title):
        return False
    if not headline_primarily_mentions_company(title, scrip, company):
        return False
    if GENERIC_MARKET_NEWS_RE.search(title):
        return False
    if _is_multi_stock_roundup(title, summary, scrip):
        return False

    if kind == "analyst":
        return bool(ANALYST_RE.search(title) or article.get("event_type") == "Rating")

    event_type = article.get("event_type") or "General"
    if event_type in BROAD_MARKET_EVENT_TYPES:
        return False
    if event_type in ("Uncategorized", "General"):
        if WEAK_PRICE_HEADLINE_RE.search(title) and not COMPANY_CATALYST_RE.search(title):
            return False
    return True


def match_regulatory_theme(article: dict) -> str | None:
    title = (article.get("title") or "").strip()
    summary = (article.get("summary") or "").strip()
    text = f"{title} {summary}".strip()
    if not text:
        return None
    for theme_id, meta in REGULATORY_THEMES.items():
        if meta["pattern"].search(text):
            return theme_id
    return None


def is_regulatory_sector_headline(article: dict) -> bool:
    return match_regulatory_theme(article) is not None


def _headline_flags_scrip_exposure(article: dict, scrip: str, company: str = "") -> bool:
    title = (article.get("title") or "").strip()
    summary = (article.get("summary") or "").strip()
    text = f"{title} {summary}".strip()
    if not EXPOSURE_LANGUAGE_RE.search(text):
        return False
    return _mentions_scrip_or_company(text, scrip, company)


def is_high_exposure_regulatory_scrip(
    scrip: str, theme_id: str, article: dict, company: str = ""
) -> bool:
    scrip_u = _norm_scrip(scrip) or ""
    if not scrip_u:
        return False
    theme = REGULATORY_THEMES.get(theme_id) or {}
    if scrip_u in theme.get("high_exposure_scrips", frozenset()):
        return True
    return _headline_flags_scrip_exposure(article, scrip_u, company)


def tag_regulatory_article(article: dict, theme_id: str, scrip: str) -> dict:
    row = dict(article)
    row["kind"] = REGULATORY_KIND
    row["regulatory_theme"] = theme_id
    row["applies_to_scrip"] = _norm_scrip(scrip)
    impact = int(row.get("impact_score") or 0)
    if impact < REGULATORY_SECTOR_MIN_IMPACT:
        row["impact_score"] = REGULATORY_SECTOR_MIN_IMPACT
    return row


def apply_regulatory_news_for_scrip(
    candidates: list[dict], scrip: str, company: str = ""
) -> list[dict]:
    """Attach high-impact regulatory headlines to high-exposure scrips only."""
    out: list[dict] = []
    for article in candidates:
        theme_id = match_regulatory_theme(article)
        if not theme_id:
            continue
        if int(article.get("impact_score") or 0) < REGULATORY_SECTOR_MIN_IMPACT:
            continue
        if GENERIC_MARKET_NEWS_RE.search(article.get("title") or ""):
            continue
        if not is_high_exposure_regulatory_scrip(scrip, theme_id, article, company):
            continue
        out.append(tag_regulatory_article(article, theme_id, scrip))
    return out


def fetch_regulatory_sector_news(sleep_s: float) -> list[dict]:
    """Shared regulatory headline pool (IRDAI / RBI / SEBI sector reforms)."""
    merged: list[dict] = []
    successful_sources = 0
    failures = []
    try:
        for it in nf.fetch_rss_feeds(days_back=3):
            article = _as_article(
                it.title, it.summary, it.link, it.source, it.published, "sectoral"
            )
            if is_regulatory_sector_headline(article):
                merged.append(article)
        successful_sources += 1
    except SystemExit:
        pass
    except Exception as exc:
        failures.append(f"India news RSS: {exc}")
        print(f"  warn: RSS regulatory: {exc}", file=sys.stderr)

    queries = [
        ("IRDAI insurance distribution commission reform India", "Google IRDAI"),
        ("IRDAI bancassurance bank commission India stocks", "Google IRDAI Banks"),
        ("RBI banking regulation circular India stocks", "Google RBI"),
        ("SEBI regulation circular India listed companies", "Google SEBI"),
    ]
    for query, source in queries:
        try:
            merged.extend(_parse_feed(_google_rss(query), source, "sectoral"))
            successful_sources += 1
        except nf.FeedFetchError as exc:
            failures.append(f"{source}: {exc}")
            print(f"  warn: RSS {source}: {exc}", file=sys.stderr)
        if sleep_s:
            time.sleep(sleep_s)
    if successful_sources == 0:
        detail = "; ".join(failures[:3]) or "no feed source was reachable"
        raise nf.FeedFetchError(f"Regulatory news fetch failed for every source. {detail}")
    return merged


def is_futures_regulatory_news(
    article: dict, scrip: str, company: str = ""
) -> bool:
    if article.get("kind") != REGULATORY_KIND:
        return False
    theme_id = article.get("regulatory_theme") or match_regulatory_theme(article)
    if not theme_id:
        return False
    if int(article.get("impact_score") or 0) < REGULATORY_SECTOR_MIN_IMPACT:
        return False
    if GENERIC_MARKET_NEWS_RE.search(article.get("title") or ""):
        return False
    return is_high_exposure_regulatory_scrip(scrip, theme_id, article, company)


def is_futures_scoring_news(article: dict, scrip: str, company: str = "") -> bool:
    kind = article.get("kind")
    if kind == REGULATORY_KIND:
        return is_futures_regulatory_news(article, scrip, company)
    if kind not in {"news", "analyst"}:
        return False
    return is_futures_headline_news(article, scrip, company)


def filter_company_specific_news(
    articles: list[dict], scrip: str, company: str = ""
) -> list[dict]:
    return [a for a in articles if is_company_specific_news(a, scrip, company)]


def stored_company_news_title_keys(doc: dict | None) -> set[str]:
    if not doc:
        return set()
    keys: set[str] = set()
    for a in list(doc.get("news") or []):
        key = _title_key(a.get("title") or "")
        if key:
            keys.add(key)
    for a in doc.get("articles") or []:
        if a.get("kind") == "news":
            key = _title_key(a.get("title") or "")
            if key:
                keys.add(key)
    return keys


def stored_futures_headline_title_keys(doc: dict | None) -> set[str]:
    if not doc:
        return set()
    keys: set[str] = set()
    for a in list(doc.get("news") or []) + list(doc.get("analyst_calls") or []):
        key = _title_key(a.get("title") or "")
        if key:
            keys.add(key)
    for a in list(doc.get("regulatory_news") or []) + list(doc.get("discarded_news") or []):
        key = _title_key(a.get("title") or "")
        if key:
            keys.add(key)
    for a in doc.get("articles") or []:
        if a.get("kind") in FUTURES_SCORING_KINDS:
            key = _title_key(a.get("title") or "")
            if key:
                keys.add(key)
    return keys


def is_new_company_news(article: dict, stored_doc: dict | None) -> bool:
    """False when this company headline is already stored on scrip_news."""
    if article.get("kind") != "news":
        return True
    key = _title_key(article.get("title") or "")
    if not key:
        return True
    return key not in stored_company_news_title_keys(stored_doc)


def is_new_futures_headline(article: dict, stored_doc: dict | None) -> bool:
    """False when this company/analyst/discarded headline is already stored on scrip_news."""
    if article.get("kind") not in FUTURES_SCORING_KINDS | {DISCARDED_KIND}:
        return True
    key = _title_key(article.get("title") or "")
    if not key:
        return True
    return key not in stored_futures_headline_title_keys(stored_doc)


def filter_futures_company_news(
    articles: list[dict],
    scrip: str,
    company: str,
    stored_doc: dict | None,
    now: datetime,
    company_news_days: int = DEFAULT_FUTURES_COMPANY_NEWS_DAYS,
) -> list[dict]:
    """Futures skill: company, analyst, or high-exposure regulatory headlines.

    Company/analyst headlines that only report a finished move or a tip come back
    as kind=discarded (stored apart, never scored).
    """
    out: list[dict] = []
    for a in articles:
        if a.get("kind") not in FUTURES_SCORING_KINDS | {DISCARDED_KIND}:
            continue
        if not article_in_company_news_window(a, now, company_news_days):
            continue
        if a.get("kind") != DISCARDED_KIND:
            disc = discard_if_stale(a, scrip, company)
            if disc is not None:
                a = disc
            elif not is_futures_scoring_news(a, scrip, company):
                continue
        if not is_new_futures_headline(a, stored_doc):
            continue
        if not is_new_futures_headline(a, stored_doc):
            continue
        out.append(a)
    return out


def has_new_futures_scoring_news(
    scrip: str,
    now: datetime,
    sleep_s: float,
    stored_doc: dict | None = None,
    company: str = "",
    company_news_days: int = DEFAULT_FUTURES_COMPANY_NEWS_DAYS,
    regulatory_pool: list[dict] | None = None,
) -> bool:
    """True when fresh company/analyst/regulatory headline not already stored."""
    raw = fetch_futures_company_analyst_news(scrip, sleep_s, company=company)
    if regulatory_pool is None:
        regulatory_pool = fetch_regulatory_sector_news(sleep_s)
    raw.extend(apply_regulatory_news_for_scrip(regulatory_pool, scrip, company))
    return any(
        article_in_company_news_window(a, now, company_news_days)
        and is_futures_scoring_news(a, scrip, company)
        and is_new_futures_headline(a, stored_doc)
        for a in raw
    )


def parse_published(value: Any) -> datetime | None:
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        dt = value
    else:
        text = str(value).strip()
        dt = None
        try:
            dt = parsedate_to_datetime(text)
        except Exception:
            pass
        if dt is None:
            for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%Y/%m/%d", "%d %b %Y", "%d %B %Y"):
                try:
                    dt = datetime.strptime(text[:32], fmt)
                    break
                except Exception:
                    continue
        if dt is None:
            return None
    if dt.tzinfo is not None:
        dt = dt.astimezone().replace(tzinfo=None)
    return dt


def is_fresh(published: Any, news_days: int, now: datetime) -> bool:
    dt = parse_published(published)
    if dt is None:
        return True
    return dt >= now - timedelta(days=news_days)


def is_published_within_calendar_days(
    published: Any, now: datetime, window_days: int, title: str = ""
) -> bool:
    """Calendar-date window. window_days=2 -> today and yesterday only.

    Undated items with a company catalyst in the title (results, guidance,
    concall) count as published today so TV/RSS blurbs are not dropped.
    """
    if window_days <= 0:
        return False
    dt = parse_published(published)
    if dt is None:
        return bool(title and COMPANY_CATALYST_RE.search(title))
    pub_date = dt.date()
    cur = now.date()
    oldest = cur - timedelta(days=window_days - 1)
    return oldest <= pub_date <= cur


def _safe_date(year: int, month: int, day: int) -> date | None:
    try:
        return date(year, month, day)
    except ValueError:
        return None


def _month_from_name(name: str) -> int:
    key = name.lower()
    if key.startswith("sept"):
        return 9
    return _MONTH_NUM[key[:3]]


def _headline_date_candidates(text: str, now: datetime) -> list[date]:
    """Parse calendar dates from a headline (India-first numeric order)."""
    if not text:
        return []
    today = now.date()
    found: list[date] = []
    seen: set[date] = set()

    def _add(d: date | None) -> None:
        if d is None or d in seen:
            return
        seen.add(d)
        found.append(d)

    def _with_years(month: int, day: int, year: int | None) -> None:
        if year:
            _add(_safe_date(year, month, day))
            return
        for y in (today.year - 1, today.year, today.year + 1):
            _add(_safe_date(y, month, day))

    for m in re.finditer(
        rf"\b(\d{{1,2}})\s+({_MONTH_NAME_RE})\.?,?\s*(\d{{4}})?\b",
        text,
        re.I,
    ):
        _with_years(
            _month_from_name(m.group(2)),
            int(m.group(1)),
            int(m.group(3)) if m.group(3) else None,
        )

    for m in re.finditer(
        rf"\b({_MONTH_NAME_RE})\s+(\d{{1,2}})(?:st|nd|rd|th)?,?\s*(\d{{4}})?\b",
        text,
        re.I,
    ):
        _with_years(
            _month_from_name(m.group(1)),
            int(m.group(2)),
            int(m.group(3)) if m.group(3) else None,
        )

    for m in re.finditer(r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b", text):
        _add(_safe_date(int(m.group(1)), int(m.group(2)), int(m.group(3))))

    for m in re.finditer(r"\b(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})\b", text):
        a, b, yraw = int(m.group(1)), int(m.group(2)), int(m.group(3))
        year = yraw + 2000 if yraw < 100 else yraw
        if a > 12:
            _add(_safe_date(year, b, a))
        elif b > 12:
            _add(_safe_date(year, a, b))
        else:
            _add(_safe_date(year, b, a))  # DMY

    return found


def headline_event_date_today_or_tomorrow(text: str, now: datetime) -> date | None:
    """Event date in the headline if it is today or tomorrow; else None."""
    if not text:
        return None
    today = now.date()
    tomorrow = today + timedelta(days=1)
    wanted = {today, tomorrow}
    for d in _headline_date_candidates(text, now):
        if d in wanted:
            return d
    text_l = text.lower()
    if re.search(r"\btomorrow\b", text_l):
        return tomorrow
    if re.search(r"\btoday\b", text_l):
        return today
    return None


def is_upcoming_corporate_event(article: dict, now: datetime) -> bool:
    """True when a board/results/dividend headline is for today or tomorrow only."""
    title = (article.get("title") or "").strip()
    summary = (article.get("summary") or "").strip()
    blob = f"{title} {summary}".strip()
    if not blob or not CORPORATE_EVENT_RE.search(blob):
        return False
    event_date = headline_event_date_today_or_tomorrow(blob, now)
    if event_date is None:
        return False
    article["event_date"] = event_date.isoformat()
    return True


def article_in_company_news_window(
    article: dict, now: datetime, window_days: int
) -> bool:
    """Published today/yesterday, or a corporate event dated today or tomorrow."""
    if is_upcoming_corporate_event(article, now):
        return True
    return is_published_within_calendar_days(
        article.get("published"),
        now,
        window_days,
        title=article.get("title") or "",
    )


def _date_cutoff_query(days: int) -> dict:
    cutoff = datetime.now() - timedelta(days=days)
    cutoff_s = cutoff.strftime("%Y-%m-%d")
    return {
        "$or": [
            {"date": {"$gte": cutoff}},
            {"date": {"$gte": cutoff_s}},
            {"eventtime": {"$gte": cutoff}},
            {"eventtime": {"$gte": cutoff_s}},
        ]
    }


def futures_scrip_set(client: MongoClient) -> set[str]:
    found: set[str] = set()
    for doc in client[SCAN_DB][SCRIP_COLLECTION].find({"futures": "Yes"}, {"scrip": 1}):
        scrip = _norm_scrip(doc.get("scrip"))
        if scrip:
            found.add(scrip)
    return found


_FUTURES_FLAG_RE = re.compile(r"^(yes|y|true|1)$", re.I)


def _scrip_doc_is_futures(value) -> bool:
    return bool(_FUTURES_FLAG_RE.match(str(value or "").strip()))


def collect_media_tv_universe(client: MongoClient, *, scan_days: int = 14) -> dict[str, dict]:
    """Full NSE symbol map for MEDIA TV BATCH only (every ``Nsedata.scrip`` row).

    The futures per-scrip scrape uses ``futures=Yes`` only; this map is wider.
    """
    db = client[SCAN_DB]
    futures = futures_scrip_set(client)
    found: dict[str, dict] = {}
    for doc in db[SCRIP_COLLECTION].find(
        {},
        {"scrip": 1, "industry": 1, "company": 1, "index": 1, "futures": 1},
    ):
        scrip = _norm_scrip(doc.get("scrip"))
        if not scrip:
            continue
        is_fut = _scrip_doc_is_futures(doc.get("futures")) or scrip in futures
        rec = found.setdefault(
            scrip,
            {
                "industry": "",
                "company": "",
                "index": "",
                "futures": is_fut,
                "scan_tables": set(),
            },
        )
        rec["futures"] = rec["futures"] or is_fut
        if is_fut:
            rec["scan_tables"].add(FUTURES_SKILL_TAG)
        ind = doc.get("industry")
        if ind and not rec["industry"]:
            rec["industry"] = str(ind).strip()
        comp = doc.get("company")
        if comp and not rec["company"]:
            rec["company"] = str(comp).strip()
        idx = doc.get("index")
        if idx is not None and not rec.get("index"):
            rec["index"] = str(idx).strip()

    scan_uni, _ = collect_scrips(client, scan_days, futures)
    for scrip, meta in scan_uni.items():
        if scrip in found:
            found[scrip]["scan_tables"] |= set(meta.get("scan_tables") or [])
            if not found[scrip]["industry"] and meta.get("industry"):
                found[scrip]["industry"] = str(meta["industry"]).strip()
            if not found[scrip]["company"] and meta.get("company"):
                found[scrip]["company"] = str(meta["company"]).strip()
        else:
            found[scrip] = {
                "industry": str(meta.get("industry") or "").strip(),
                "company": str(meta.get("company") or "").strip(),
                "index": "",
                "futures": scrip in futures,
                "scan_tables": set(meta.get("scan_tables") or []),
            }
            if scrip in futures:
                found[scrip]["scan_tables"].add(FUTURES_SKILL_TAG)
    _enrich_company_names(client, found)
    return found


def media_tv_scan_tables(meta: dict, universe_tag: str = FUTURES_SKILL_TAG) -> list[str]:
    """scan_tables for media-TV upsert — do not tag non-futures with futures-only."""
    tables = {str(t) for t in (meta.get("scan_tables") or set()) if t}
    if not tables and meta.get("futures"):
        tables.add(universe_tag)
    return sorted(tables)


def collect_scrips(
    client: MongoClient,
    days: int,
    futures: set[str] | None = None,
    *,
    exclude_futures: bool = False,
) -> tuple[dict[str, dict], dict[str, int]]:
    """Scan-table universe.

    Default (used by the media-TV batch): non-futures are excluded only from
    breakoutW2HR / breakoutW2LR, and every futures scrip is merged in.

    exclude_futures=True (scan-news-conviction main run): futures scrips are
    dropped from every table (scan-news-conviction-futures covers them), the
    W2HR/W2LR futures-only rule is off, and the futures list is not merged in.
    """
    if futures is None:
        futures = futures_scrip_set(client)
    db = client[SCAN_DB]
    found: dict[str, dict] = {}
    stats = {"w2_non_futures_skipped": 0, "futures_skipped": 0}
    query = _date_cutoff_query(days)
    for table in SCAN_TABLES:
        coll = db[table]
        docs = list(coll.find(query, {"scrip": 1, "industry": 1}))
        if not docs:
            docs = list(coll.find({}, {"scrip": 1, "industry": 1}))
        for doc in docs:
            scrip = _norm_scrip(doc.get("scrip"))
            if not scrip:
                continue
            if exclude_futures:
                if scrip in futures:
                    stats["futures_skipped"] += 1
                    continue
            elif table in FUTURES_ONLY_TABLES and scrip not in futures:
                stats["w2_non_futures_skipped"] += 1
                continue
            rec = found.setdefault(scrip, {"industry": "", "company": "", "scan_tables": set()})
            rec["scan_tables"].add(table)
            ind = doc.get("industry")
            if ind and not rec["industry"]:
                rec["industry"] = str(ind).strip()
    if exclude_futures:
        _enrich_company_names(client, found)
        return found, stats
    for doc in db[SCRIP_COLLECTION].find(
        {"futures": "Yes"}, {"scrip": 1, "industry": 1, "company": 1}
    ):
        scrip = _norm_scrip(doc.get("scrip"))
        if not scrip:
            continue
        rec = found.setdefault(scrip, {"industry": "", "company": "", "scan_tables": set()})
        rec["scan_tables"].add(FUTURES_SKILL_TAG)
        ind = doc.get("industry")
        if ind and not rec["industry"]:
            rec["industry"] = str(ind).strip()
        comp = doc.get("company")
        if comp and not rec["company"]:
            rec["company"] = str(comp).strip()
    _enrich_company_names(client, found)
    return found, stats


def _enrich_company_names(client: MongoClient, found: dict[str, dict]) -> None:
    """Fill company names from Nsedata.scrip for exposure matching."""
    missing = [s for s, rec in found.items() if not rec.get("company")]
    if not missing:
        return
    for doc in client[SCAN_DB][SCRIP_COLLECTION].find(
        {"scrip": {"$in": missing}}, {"scrip": 1, "company": 1}
    ):
        scrip = _norm_scrip(doc.get("scrip"))
        comp = doc.get("company")
        if scrip and scrip in found and comp and not found[scrip].get("company"):
            found[scrip]["company"] = str(comp).strip()


def cap_universe(
    universe: dict[str, dict],
    futures: set[str],
    max_scrips: int = MAX_SCRIPS,
) -> tuple[dict[str, dict], int]:
    """Keep every futures scrip; fill remaining slots with non-futures (most scan tables first)."""
    if max_scrips <= 0 or len(universe) <= max_scrips:
        return universe, 0
    fut_keys = sorted(k for k in universe if k in futures)
    non_keys = sorted(
        (k for k in universe if k not in futures),
        key=lambda k: (-len(universe[k].get("scan_tables") or []), k),
    )
    keep = list(fut_keys)
    if len(keep) >= max_scrips:
        print(
            f"  warn: futures count {len(keep)} >= cap {max_scrips}; "
            "keeping all futures, dropping all non-futures",
            file=sys.stderr,
        )
        kept = {k: universe[k] for k in keep}
        return kept, len(universe) - len(kept)
    room = max_scrips - len(keep)
    keep.extend(non_keys[:room])
    kept = {k: universe[k] for k in keep}
    return kept, len(universe) - len(kept)


def _google_rss(query: str) -> str:
    return (
        "https://news.google.com/rss/search?q="
        + quote_plus(query)
        + "&hl=en-IN&gl=IN&ceid=IN:en"
    )


def _entry_published(entry: Any) -> str:
    if hasattr(entry, "published"):
        return str(entry.published)
    if hasattr(entry, "updated"):
        return str(entry.updated)
    return ""


def _as_article(title, summary, link, source, published, kind_hint: str) -> dict:
    event_type = nf.classify_event(title, summary)
    sentiment = article_sentiment(title, summary)
    sectors = nf.detect_sectors(title, summary)
    ni = nf.NewsItem(
        title=title,
        source=source,
        published=published or "",
        link=link or "",
        summary=summary or "",
    )
    ni.event_type = event_type
    ni.sentiment = sentiment
    ni.sectors = sectors
    ni.stocks_mentioned = nf.detect_stocks(title, summary)
    impact = nf.score_impact(ni)
    kind = kind_hint
    if ANALYST_RE.search(title or "") or event_type == "Rating":
        kind = "analyst"
    return {
        "title": title,
        "summary": (summary or "")[:400],
        "link": link or "",
        "source": source,
        "published": published or "",
        "event_type": event_type,
        "sentiment": sentiment,
        "sectors": sectors,
        "kind": kind,
        "impact_score": impact,
    }


def is_media_tv_outlet(article: dict) -> bool:
    blob = " ".join(
        str(article.get(k) or "")
        for k in ("title", "summary", "link", "source")
    )
    return bool(MEDIA_TV_OUTLET_RE.search(blob))


def is_futures_index_scrip(meta: dict) -> bool:
    index = str(meta.get("index") or "").strip().lower()
    return index in {"yes", "y", "true", "1"}


def media_tv_scrip_eligible(
    article: dict, scrip: str, meta: dict
) -> bool:
    title = (article.get("title") or "").strip()
    summary = (article.get("summary") or "").strip()
    text = f"{title} {summary}".strip()
    company = meta.get("company") or ""
    if is_stale_move_or_tip_headline(title):
        return False
    if not media_tv_headline_targets_scrip(title, scrip, company):
        return False
    if article.get("event_type") == "Earnings" or MEDIA_TV_RESULTS_RE.search(text):
        return True
    if not COMPANY_CATALYST_RE.search(text):
        return False
    if is_futures_index_scrip(meta):
        return True
    return False


def boost_media_tv_article(article: dict) -> dict:
    out = dict(article)
    out["kind"] = "news"
    out["media_tv"] = True
    impact = int(out.get("impact_score") or 0) + 2
    out["impact_score"] = min(10, max(impact, MEDIA_TV_IMPACT_FLOOR))
    return out


def fetch_media_tv_results_batch(sleep_s: float) -> list[dict]:
    """One batched pull from CNBC / Zee / ET — not per-scrip Google queries."""
    merged: list[dict] = []
    seen_title: set[str] = set()
    for query, source in MEDIA_TV_GOOGLE_QUERIES:
        try:
            items = _parse_feed(_google_rss(query), source, "news")
        except nf.FeedFetchError as exc:
            print(f"  warn: media TV {source}: {exc}", file=sys.stderr)
            if sleep_s:
                time.sleep(sleep_s)
            continue
        for article in items:
            if not is_media_tv_outlet(article):
                continue
            title = (article.get("title") or "").strip()
            if GENERIC_MARKET_NEWS_RE.search(title):
                continue
            key = _title_key(title)
            if not key or key in seen_title:
                continue
            seen_title.add(key)
            merged.append(article)
        if sleep_s:
            time.sleep(sleep_s)
    return merged


def map_media_articles_to_scrips(
    articles: list[dict],
    universe: dict[str, dict],
) -> dict[str, list[dict]]:
    by_scrip: dict[str, list[dict]] = {}
    for article in articles:
        if not is_media_tv_outlet(article):
            continue
        title = (article.get("title") or "").strip()
        summary = (article.get("summary") or "").strip()
        if not title:
            continue
        candidates: set[str] = set()
        for sym in nf.detect_stocks(title, summary):
            su = _norm_scrip(sym) or ""
            if su in universe and media_tv_headline_targets_scrip(
                title, su, universe[su].get("company") or ""
            ):
                candidates.add(su)
        for scrip, meta in universe.items():
            company = meta.get("company") or ""
            if media_tv_headline_targets_scrip(title, scrip, company):
                candidates.add(scrip)
        for scrip in candidates:
            meta = universe[scrip]
            disc = discard_if_stale(article, scrip, meta.get("company") or "")
            if disc is not None:
                by_scrip.setdefault(scrip, []).append(disc)  # finished move / tip
                continue
            if _is_multi_stock_roundup(title, summary, scrip):
                continue
            if not media_tv_scrip_eligible(article, scrip, meta):
                continue
            by_scrip.setdefault(scrip, []).append(boost_media_tv_article(article))
    return by_scrip


def media_tv_batch_should_write(
    new_items: list[dict],
    merged_articles: list[dict],
    meta: dict,
) -> bool:
    """Write when conviction is High or a new TV results / index headline qualifies."""
    if not new_items:
        return False
    if any(a.get("kind") == DISCARDED_KIND for a in new_items):
        return True  # store it so the news icon can show "discarded"
    scoring = drop_regulatory_unless_high_conviction(merged_articles)
    _, conviction = conviction_from_articles(scoring)
    if conviction == REGULATORY_STORAGE_CONVICTION or conviction == "High":
        return True
    for article in new_items:
        if not article.get("media_tv"):
            continue
        if int(article.get("impact_score") or 0) < MEDIA_TV_IMPACT_FLOOR:
            continue
        title = (article.get("title") or "").strip()
        summary = (article.get("summary") or "").strip()
        text = f"{title} {summary}"
        if MEDIA_TV_RESULTS_RE.search(text) or is_futures_index_scrip(meta):
            return True
    return False


def apply_futures_media_tv_batch(
    coll,
    universe: dict[str, dict],
    *,
    now: datetime,
    min_impact: int,
    sleep_s: float,
    universe_tag: str = FUTURES_SKILL_TAG,
) -> tuple[dict[str, int], list[dict[str, Any]], list[tuple[str, str]]]:
    """End-of-run: batch CNBC/Zee/ET headlines → scrip_news (no per-scrip scrape).

    Universe is all Nsedata.scrip symbols (futures + non-futures). Headlines must be
    published **today** only (strict date; no undated/yesterday).
    """
    counts = {"insert": 0, "update": 0, "overwrite": 0}
    processed: list[dict[str, Any]] = []
    errors: list[tuple[str, str]] = []
    print(
        "\nMEDIA TV BATCH (CNBC-TV18 / Zee Business / ET Now / ET — batched, "
        "all Nsedata.scrip map, today only, not per-scrip)"
    )
    raw = fetch_media_tv_results_batch(sleep_s)
    fresh = dedupe_media_tv_today(raw, now)
    fresh = [a for a in fresh if int(a.get("impact_score") or 0) >= min_impact]
    by_scrip = map_media_articles_to_scrips(fresh, universe)
    print(
        f"  media headlines: fetched={len(raw)} published_today={len(fresh)} "
        f"scrips_matched={len(by_scrip)} universe={len(universe)}"
    )
    if not by_scrip:
        print("  media TV: no scrip matches")
        return counts, processed, errors

    for scrip in sorted(by_scrip):
        meta = universe[scrip]
        industry = meta.get("industry") or ""
        company = meta.get("company") or ""
        tables = list(media_tv_scan_tables(meta, universe_tag))
        existing = coll.find_one(
            {"scrip": scrip},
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
        if existing:
            tables = sorted(
                set(tables) | {str(t) for t in (existing.get("scan_tables") or []) if t}
            )
        candidates = by_scrip[scrip]
        filtered: list[dict] = []
        for article in candidates:
            if not is_published_today_strict(article.get("published"), now):
                continue
            if not media_tv_headline_targets_scrip(
                (article.get("title") or "").strip(), scrip, company
            ):
                continue
            if not is_new_futures_headline(article, existing):
                continue
            filtered.append(article)
        if not filtered:
            continue
        cleaned = select_futures_company_news(filtered, min_impact, now)
        if not cleaned:
            continue
        merged = merge_stored_and_new_articles(existing, cleaned, scrip, company)
        merged = drop_regulatory_unless_high_conviction(merged)
        before_keys = stored_futures_headline_title_keys(existing)
        new_items = [
            a
            for a in merged
            if _title_key(a.get("title") or "") not in before_keys
        ]
        if not media_tv_batch_should_write(new_items, merged, meta):
            continue
        try:
            action = upsert_scrip(coll, scrip, industry, tables, merged)
            counts[action] = counts.get(action, 0) + 1
            row = summary_row(scrip, industry, tables, merged, action)
            row["media_tv"] = True
            row["new_articles"] = new_items
            row["media_new"] = [a for a in new_items if a.get("media_tv")]
            processed.append(row)
            print(
                f"  media {action} {scrip} new={len(new_items)} "
                f"conviction={row['conviction']} sentiment={row['sentiment']}"
            )
        except Exception as exc:
            errors.append((scrip, str(exc)))
            print(f"  media ERROR {scrip}: {exc}", file=sys.stderr)
    written = counts["insert"] + counts["update"] + counts["overwrite"]
    print(f"  media TV writes: {written}")
    return counts, processed, errors


def _parse_feed(url: str, source: str, kind_hint: str) -> list[dict]:
    try:
        feed = feedparser.parse(url, request_headers=nf.RSS_REQUEST_HEADERS)
    except Exception as exc:
        raise nf.FeedFetchError(str(exc)) from exc
    failure = nf.feed_fetch_error(feed)
    if failure:
        raise nf.FeedFetchError(failure)
    items = []
    for entry in getattr(feed, "entries", [])[:18]:
        title = str(entry.get("title") or "").strip()
        if not title:
            continue
        summary = re.sub(r"<[^>]+>", "", str(entry.get("summary") or ""))[:400]
        items.append(
            _as_article(
                title,
                summary,
                str(entry.get("link") or ""),
                source,
                _entry_published(entry),
                kind_hint,
            )
        )
    return items


def check_news_source_connectivity() -> None:
    """Fail before database writes when neither configured RSS path is reachable."""
    available = []
    failures = []
    try:
        nf.fetch_rss_feeds(days_back=1)
        available.append("India news tracker RSS")
    except Exception as exc:
        failures.append(f"India news tracker RSS: {exc}")
    try:
        _parse_feed(_google_rss("India stock market news"), "Google News preflight", "news")
        available.append("Google News RSS")
    except nf.FeedFetchError as exc:
        failures.append(f"Google News RSS: {exc}")
    if not available:
        detail = "; ".join(failures)
        raise nf.FeedFetchError(
            "News preflight failed: no RSS source is reachable. "
            f"Check network access before retrying. {detail}"
        )
    print("Feed preflight: reachable: " + ", ".join(available))


def scrape_scrip(
    scrip: str, industry: str, days: int, sleep_s: float, company: str = ""
) -> list[dict]:
    merged: list[dict] = []
    successful_sources = 0
    failures = []
    try:
        merged.extend(_fetch_india_rss_for_scrip(scrip, company, max(days, 7)))
        successful_sources += 1
    except SystemExit:
        pass
    except Exception as exc:
        failures.append(f"India news RSS: {exc}")
        print(f"  warn: RSS {scrip}: {exc}", file=sys.stderr)

    queries = google_news_queries(
        scrip, company, include_analyst=True, include_guidance=True, industry=industry
    )
    for url, source, kind in queries:
        try:
            merged.extend(_parse_feed(url, source, kind))
            successful_sources += 1
        except nf.FeedFetchError as exc:
            failures.append(f"{source}: {exc}")
            print(f"  warn: RSS {scrip} {source}: {exc}", file=sys.stderr)
        if sleep_s:
            time.sleep(sleep_s)

    if industry:
        try:
            for it in nf.fetch_rss_feeds(days_back=max(days, 7), sector_filter=industry)[:15]:
                merged.append(
                    _as_article(
                        it.title,
                        it.summary,
                        it.link,
                        it.source,
                        it.published,
                        "sectoral",
                    )
                )
            successful_sources += 1
        except Exception as exc:
            failures.append(f"Industry RSS: {exc}")
            print(f"  warn: RSS sector {industry}: {exc}", file=sys.stderr)
    if successful_sources == 0:
        detail = "; ".join(failures[:3]) or "no feed source was reachable"
        raise nf.FeedFetchError(f"All news sources failed for {scrip}. {detail}")
    return merged


def is_published_today(published: Any, now: datetime, title: str = "") -> bool:
    dt = parse_published(published)
    if dt is None:
        return bool(title and COMPANY_CATALYST_RE.search(title))
    return dt.date() == now.date()


def is_published_today_strict(published: Any, now: datetime) -> bool:
    """Calendar today only; undated headlines do not qualify."""
    dt = parse_published(published)
    if dt is None:
        return False
    return dt.date() == now.date()


def dedupe_media_tv_today(articles: list[dict], now: datetime) -> list[dict]:
    """Media TV batch: dedupe headlines published today only."""
    out: list[dict] = []
    seen_title: set[str] = set()
    seen_near: set[str] = set()
    for article in articles:
        if not is_published_today_strict(article.get("published"), now):
            continue
        tk = _title_key(article.get("title") or "")
        nk = _near_dup_key(article.get("title") or "")
        if not tk or tk in seen_title or (nk and nk in seen_near):
            continue
        seen_title.add(tk)
        if nk:
            seen_near.add(nk)
        out.append(article)
    return out


def stored_company_news_today(doc: dict | None, now: datetime) -> bool:
    if not doc:
        return False
    items = list(doc.get("news") or [])
    for a in doc.get("articles") or []:
        if a.get("kind") == "news":
            items.append(a)
    return any(
        is_published_today(a.get("published"), now, title=a.get("title") or "")
        for a in items
    )


def fetch_company_news(scrip: str, sleep_s: float, company: str = "") -> list[dict]:
    """Company headlines only (no sectoral / analyst Google queries)."""
    merged: list[dict] = []
    successful_sources = 0
    failures = []
    try:
        merged.extend(
            _fetch_india_rss_for_scrip(scrip, company, 2, allowed_kinds={"news"})
        )
        successful_sources += 1
    except Exception as exc:
        failures.append(f"India news RSS: {exc}")
        print(f"  warn: RSS company {scrip}: {exc}", file=sys.stderr)
    queries = google_news_queries(
        scrip, company, include_analyst=False, include_guidance=True
    )
    for url, source, kind in queries:
        try:
            merged.extend(_parse_feed(url, source, kind))
            successful_sources += 1
        except nf.FeedFetchError as exc:
            failures.append(f"{source}: {exc}")
            print(f"  warn: RSS company {scrip} {source}: {exc}", file=sys.stderr)
        if sleep_s:
            time.sleep(sleep_s)
    if successful_sources == 0:
        detail = "; ".join(failures[:3]) or "no feed source was reachable"
        raise nf.FeedFetchError(f"Company news fetch failed for {scrip}. {detail}")
    return [a for a in merged if a.get("kind") == "news"]


def fetch_futures_company_analyst_news(
    scrip: str, sleep_s: float, company: str = ""
) -> list[dict]:
    """Company + analyst headlines only; no sectoral feeds."""
    merged: list[dict] = []
    successful_sources = 0
    failures = []
    try:
        merged.extend(
            _fetch_india_rss_for_scrip(
                scrip, company, 2, allowed_kinds=set(FUTURES_SCORING_KINDS)
            )
        )
        successful_sources += 1
    except Exception as exc:
        failures.append(f"India news RSS: {exc}")
        print(f"  warn: RSS futures {scrip}: {exc}", file=sys.stderr)

    queries = google_news_queries(
        scrip, company, include_analyst=True, include_guidance=True
    )
    for url, source, kind in queries:
        try:
            merged.extend(_parse_feed(url, source, kind))
            successful_sources += 1
        except nf.FeedFetchError as exc:
            failures.append(f"{source}: {exc}")
            print(f"  warn: RSS futures {scrip} {source}: {exc}", file=sys.stderr)
        if sleep_s:
            time.sleep(sleep_s)
    if successful_sources == 0:
        detail = "; ".join(failures[:3]) or "no feed source was reachable"
        raise nf.FeedFetchError(f"Company/analyst news fetch failed for {scrip}. {detail}")
    return [a for a in merged if a.get("kind") in FUTURES_SCORING_KINDS]


def has_company_news_today(
    scrip: str,
    now: datetime,
    sleep_s: float,
    stored_doc: dict | None = None,
    company: str = "",
) -> bool:
    if stored_company_news_today(stored_doc, now):
        return True
    return any(
        is_published_today(a.get("published"), now, title=a.get("title") or "")
        for a in fetch_company_news(scrip, sleep_s, company=company)
    )


def stored_company_specific_news_today(
    doc: dict | None, now: datetime, scrip: str, company: str = ""
) -> bool:
    if not doc:
        return False
    items = list(doc.get("news") or [])
    for a in doc.get("articles") or []:
        if a.get("kind") == "news":
            items.append(a)
    return any(
        is_published_today(a.get("published"), now, title=a.get("title") or "")
        and is_company_specific_news(a, scrip, company)
        for a in items
    )


def has_company_specific_news_today(
    scrip: str,
    now: datetime,
    sleep_s: float,
    stored_doc: dict | None = None,
    company: str = "",
) -> bool:
    if stored_company_specific_news_today(stored_doc, now, scrip, company):
        return True
    articles = fetch_company_news(scrip, sleep_s, company=company)
    return any(
        is_published_today(a.get("published"), now, title=a.get("title") or "")
        and is_company_specific_news(a, scrip, company)
        for a in articles
    )


def has_new_company_specific_news(
    scrip: str,
    now: datetime,
    sleep_s: float,
    stored_doc: dict | None = None,
    company: str = "",
    company_news_days: int = DEFAULT_FUTURES_COMPANY_NEWS_DAYS,
    regulatory_pool: list[dict] | None = None,
) -> bool:
    """True when there is fresh company/analyst/regulatory headline not already stored."""
    return has_new_futures_scoring_news(
        scrip,
        now,
        sleep_s,
        stored_doc,
        company,
        company_news_days,
        regulatory_pool,
    )


def dedupe_fresh(articles: list[dict], news_days: int, now: datetime) -> list[dict]:
    out = []
    seen_title = set()
    seen_near = set()
    for a in articles:
        if not is_fresh(a.get("published"), news_days, now):
            continue
        tk = _title_key(a.get("title") or "")
        nk = _near_dup_key(a.get("title") or "")
        if not tk or tk in seen_title or (nk and nk in seen_near):
            continue
        seen_title.add(tk)
        if nk:
            seen_near.add(nk)
        out.append(a)
    return out


def dedupe_fresh_calendar(
    articles: list[dict], window_days: int, now: datetime
) -> list[dict]:
    """Dedupe with today/yesterday published window, or event dated today/tomorrow."""
    out = []
    seen_title = set()
    seen_near = set()
    for a in articles:
        if not article_in_company_news_window(a, now, window_days):
            continue
        tk = _title_key(a.get("title") or "")
        nk = _near_dup_key(a.get("title") or "")
        if not tk or tk in seen_title or (nk and nk in seen_near):
            continue
        seen_title.add(tk)
        if nk:
            seen_near.add(nk)
        out.append(a)
    return out


def select_high_impact(articles: list[dict], min_impact: int) -> list[dict]:
    ranked = sorted(articles, key=lambda a: int(a.get("impact_score") or 0), reverse=True)

    def take(kind: str, n: int) -> list[dict]:
        pool = [a for a in ranked if a.get("kind") == kind]
        strong = [a for a in pool if int(a.get("impact_score") or 0) >= min_impact]
        if len(strong) >= 3:
            return strong[:n]
        return (strong + [a for a in pool if a not in strong])[:n]

    news = take("news", 10)
    sectoral = take("sectoral", 6)
    analyst = take("analyst", 6)
    regulatory = take(REGULATORY_KIND, 4)
    other = [
        a
        for a in ranked
        if a.get("kind") not in {"news", "sectoral", "analyst", REGULATORY_KIND}
    ][:4]
    combined = news + sectoral + analyst + regulatory + other
    # stable unique by title key
    seen = set()
    uniq = []
    for a in combined:
        k = _title_key(a.get("title") or "")
        if k in seen:
            continue
        seen.add(k)
        uniq.append(a)
    return uniq


def select_futures_company_news(
    articles: list[dict], min_impact: int, now: datetime | None = None
) -> list[dict]:
    """Futures skill: high-impact company + analyst headlines (no sectoral).

    Board/results/dividend items dated today or tomorrow always qualify as a write.
    """
    now = now or datetime.now()
    ranked = sorted(
        [a for a in articles if a.get("kind") in FUTURES_SCORING_KINDS],
        key=lambda a: int(a.get("impact_score") or 0),
        reverse=True,
    )
    for a in ranked:
        if is_upcoming_corporate_event(a, now):
            a["impact_score"] = max(int(a.get("impact_score") or 0), min_impact)

    def take(kind: str, n: int) -> list[dict]:
        pool = [a for a in ranked if a.get("kind") == kind]
        events = [a for a in pool if is_upcoming_corporate_event(a, now)]
        strong = [a for a in pool if int(a.get("impact_score") or 0) >= min_impact]
        if len(strong) >= 3:
            picked = events + [a for a in strong[:n] if a not in events]
            return picked[: n + len(events)]
        fallback = strong + [a for a in pool if a not in strong]
        picked = events + [a for a in fallback if a not in events]
        return picked[:n]

    combined = take("news", 10) + take("analyst", 6) + take(REGULATORY_KIND, 4)
    # Discarded (finished move / tip) pass through unscored, regardless of impact.
    combined += [a for a in articles if a.get("kind") == DISCARDED_KIND][:MAX_DISCARDED_STORED]
    seen = set()
    uniq = []
    for a in combined:
        k = _title_key(a.get("title") or "")
        if k in seen:
            continue
        seen.add(k)
        uniq.append(a)
    return uniq


def articles_for_overall_sentiment(articles: list[dict]) -> list[dict]:
    """Company, analyst, and regulatory always count; sectoral only if count >= 3.

    Discarded headlines (finished move / tip) never count.
    """
    articles = [a for a in articles if a.get("kind") != DISCARDED_KIND]
    sectoral = [a for a in articles if a.get("kind") == "sectoral"]
    if len(sectoral) >= MIN_SECTORAL_FOR_SENTIMENT:
        return list(articles)
    return [a for a in articles if a.get("kind") != "sectoral"]


def conviction_from_articles(articles: list[dict]) -> tuple[str, str]:
    scoring = articles_for_overall_sentiment(articles)
    sentiment = overall_sentiment(scoring)
    conviction = conviction_for(scoring, sentiment)
    return sentiment, conviction


def drop_regulatory_unless_high_conviction(articles: list[dict]) -> list[dict]:
    """Keep regulatory headlines only when recomputed conviction is High."""
    if not any(a.get("kind") == REGULATORY_KIND for a in articles):
        return articles
    _, conviction = conviction_from_articles(articles)
    if conviction == REGULATORY_STORAGE_CONVICTION:
        return articles
    return [a for a in articles if a.get("kind") != REGULATORY_KIND]


def retain_recent_stored_articles(
    existing: dict | None,
    articles: list[dict],
    news_days: int,
    now: datetime,
) -> list[dict]:
    """Keep still-fresh stored headlines when the current scrape found none."""
    if articles or not existing:
        return articles
    return dedupe_fresh(articles_from_doc(existing), news_days, now)


def futures_should_write(
    new_articles: list[dict],
    merged_articles: list[dict],
    now: datetime | None = None,
) -> bool:
    """Write on new company/analyst news, T-1/today board-results-dividend, or High-conviction regulatory."""
    if not new_articles:
        return False
    now = now or datetime.now()
    if any(is_upcoming_corporate_event(a, now) for a in new_articles):
        return True
    non_reg = [a for a in new_articles if a.get("kind") != REGULATORY_KIND]
    if non_reg:
        return True
    _, conviction = conviction_from_articles(merged_articles)
    return conviction == REGULATORY_STORAGE_CONVICTION


def merge_stored_and_new_articles(
    existing: dict | None,
    new_articles: list[dict],
    scrip: str = "",
    company: str = "",
) -> list[dict]:
    """Append new headlines to stored scrip_news articles; dedupe by title.

    With ``scrip``, stored company/analyst headlines that fail the current rules
    (wrong company, already-happened move, stock tip) are dropped.
    """
    if not new_articles:
        return articles_from_doc(existing) if existing else []
    if not existing:
        return list(new_articles)
    merged = articles_from_doc(existing)
    if scrip:
        merged = [
            out for out in (classify_stored_article(a, scrip, company) for a in merged)
            if out is not None
        ]
    seen = {_title_key(a.get("title") or "") for a in merged if _title_key(a.get("title") or "")}
    for article in new_articles:
        key = _title_key(article.get("title") or "")
        if key and key in seen:
            continue
        merged.append(article)
        if key:
            seen.add(key)
    return merged


def articles_from_doc(doc: dict) -> list[dict]:
    """Rebuild a kind-tagged article list from a stored scrip_news document.

    ``discarded_news`` is stored apart from ``articles``; it is appended here
    (kind=discarded) so merges keep it.
    """
    discarded = []
    for item in doc.get("discarded_news") or []:
        if isinstance(item, dict):
            row = dict(item)
            row["kind"] = DISCARDED_KIND
            discarded.append(row)
    stored = list(doc.get("articles") or [])
    if stored and any(a.get("kind") for a in stored):
        return stored + discarded
    rebuilt: list[dict] = []
    for kind, key in (
        ("news", "news"),
        ("sectoral", "sectoral_news"),
        ("analyst", "analyst_calls"),
        (REGULATORY_KIND, "regulatory_news"),
    ):
        for item in doc.get(key) or []:
            row = dict(item)
            row["kind"] = row.get("kind") or kind
            rebuilt.append(row)
    return (rebuilt or stored) + discarded


def discarded_for_storage(articles: list[dict]) -> list[dict]:
    """Discarded headlines to store: newest first, deduped, capped."""
    seen: set[str] = set()
    items: list[dict] = []
    for a in articles:
        if a.get("kind") != DISCARDED_KIND:
            continue
        key = _title_key(a.get("title") or "")
        if key and key in seen:
            continue
        if key:
            seen.add(key)
        items.append(a)
    items.sort(key=lambda a: _as_naive(parse_published(a.get("published"))) or datetime.min, reverse=True)
    return items[:MAX_DISCARDED_STORED]


def overall_sentiment(articles: list[dict]) -> str:
    scored = articles_for_overall_sentiment(articles)
    bull = sum(1 for a in scored if a.get("sentiment") == "Bullish")
    bear = sum(1 for a in scored if a.get("sentiment") == "Bearish")
    if bull > bear and bull:
        return "Bullish"
    if bear > bull and bear:
        return "Bearish"
    if bull and bear:
        return "Mixed"
    return "Neutral"


def conviction_for(articles: list[dict], sentiment: str) -> str:
    articles = articles_for_overall_sentiment(articles)
    if not articles:
        return "Low"
    regulatory = [a for a in articles if a.get("kind") == REGULATORY_KIND]
    if regulatory and sentiment in ("Bullish", "Bearish"):
        aligned_reg = [
            a
            for a in regulatory
            if a.get("sentiment") == sentiment
            and int(a.get("impact_score") or 0) >= REGULATORY_SECTOR_MIN_IMPACT
        ]
        if aligned_reg:
            return REGULATORY_STORAGE_CONVICTION
    hi = [a for a in articles if int(a.get("impact_score") or 0) >= 6]
    aligned = [
        a
        for a in articles
        if sentiment in ("Bullish", "Bearish") and a.get("sentiment") == sentiment
    ]
    avg = sum(int(a.get("impact_score") or 0) for a in articles) / max(1, len(articles))
    if sentiment in ("Bullish", "Bearish") and len(aligned) >= 3 and (len(hi) >= 2 or avg >= 6):
        return "High"
    if (sentiment == "Mixed" and hi) or (sentiment in ("Bullish", "Bearish") and len(aligned) >= 2) or avg >= 5:
        return "Med"
    return "Low"


def _as_naive(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is not None:
        return dt.astimezone().replace(tzinfo=None)
    return dt


def split_article_kinds(
    articles: list[dict],
) -> tuple[list[dict], list[dict], list[dict], list[dict]]:
    news = [a for a in articles if a.get("kind") == "news"]
    sectoral = [a for a in articles if a.get("kind") == "sectoral"]
    analyst = [a for a in articles if a.get("kind") == "analyst"]
    regulatory = [a for a in articles if a.get("kind") == REGULATORY_KIND]
    return news, sectoral, analyst, regulatory


def summary_row(scrip: str, industry: str, tables: list[str], articles: list[dict], action: str) -> dict[str, Any]:
    scoring = articles_for_overall_sentiment(articles)
    sentiment = overall_sentiment(scoring)
    conviction = conviction_for(scoring, sentiment)
    news, sectoral, analyst, regulatory = split_article_kinds(scoring)
    return {
        "scrip": scrip,
        "industry": industry or "",
        "scan_tables": tables,
        "action": action,
        "sentiment": sentiment,
        "conviction": conviction,
        "items": len(scoring),
        "news": news,
        "sectoral": sectoral,
        "analyst": analyst,
        "regulatory": regulatory,
    }


def _headline_line(scrip: str, industry: str, article: dict) -> str:
    title = (article.get("title") or "").replace("\n", " ").strip()
    if len(title) > 140:
        title = title[:137] + "..."
    impact = article.get("impact_score") or 0
    sent = article.get("sentiment") or ""
    pub = (article.get("published") or "")[:16]
    extra = f"  {industry}" if industry else ""
    when = f"  {pub}" if pub else ""
    return f"  {scrip:12} [{sent:8} i={impact}]{when}{extra}\n    {title}"


def print_media_tv_summary_and_news(
    *,
    now: datetime,
    counts: dict[str, int],
    processed: list[dict[str, Any]],
    errors: list[tuple[str, str]],
    skill_name: str = "scan-news-conviction-futures-media",
) -> None:
    """Summary plus today’s new media-TV headlines from this run."""
    written = (
        counts.get("insert", 0)
        + counts.get("update", 0)
        + counts.get("overwrite", 0)
    )
    new_headlines = sum(len(r.get("media_new") or []) for r in processed)
    high = [r for r in processed if r.get("conviction") == "High"]

    print("\n" + "=" * 72)
    print(f"SUMMARY - MEDIA TV BATCH ({skill_name})")
    print("=" * 72)
    print(f"Ran at:              {now.strftime('%Y-%m-%d %H:%M:%S')}")
    print("Headline window:     published today only")
    print(f"Written insert:      {counts.get('insert', 0)}")
    print(f"Written update:      {counts.get('update', 0)}")
    print(f"Written overwrite:   {counts.get('overwrite', 0)}")
    print(f"Scrips written:      {written}")
    print(f"New headlines added: {new_headlines}")
    print(f"High conviction:     {len(high)}")
    print(f"Errors:              {len(errors)}")
    if high:
        print("\nHigh conviction (this media pass):")
        for row in high:
            n_new = len(row.get("media_new") or [])
            print(
                f"  {row['scrip']:12} {row['action']:9} {row['sentiment']:8} "
                f"new={n_new} total={row['items']}"
            )
    if errors:
        print("\nErrors:")
        for scrip, err in errors:
            print(f"  {scrip}: {err}")

    print("\n" + "-" * 72)
    print("MEDIA TV NEWS (today — new headlines this run)")
    print("-" * 72)
    lines: list[tuple[int, str, str, dict]] = []
    for row in processed:
        for article in row.get("media_new") or []:
            lines.append(
                (
                    int(article.get("impact_score") or 0),
                    row["scrip"],
                    row.get("industry") or "",
                    article,
                )
            )
    lines.sort(key=lambda t: (-t[0], t[1]))
    if not lines:
        print("  (none)")
    else:
        for _impact, scrip, industry, article in lines:
            print(_headline_line(scrip, industry, article))
    print("=" * 72)


def _strip_headline_source(title: str) -> str:
    t = (title or "").replace("\n", " ").strip()
    if " - " in t:
        left, right = t.rsplit(" - ", 1)
        if right and len(right) <= 72:
            t = left.strip()
    return t


def _dedupe_summary_rows_by_scrip(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by: dict[str, dict[str, Any]] = {}
    for row in rows:
        scrip = str(row.get("scrip") or "").upper()
        if not scrip:
            continue
        prev = by.get(scrip)
        if prev is None or int(row.get("items") or 0) >= int(prev.get("items") or 0):
            by[scrip] = row
    return [by[k] for k in sorted(by)]


def _best_driver_article(row: dict[str, Any]) -> dict | None:
    cands: list[dict] = []
    for a in row.get("news") or []:
        cands.append(a)
    for a in row.get("analyst") or []:
        cands.append(a)
    for a in row.get("regulatory") or []:
        cands.append(a)
    if not cands:
        return None

    def _key(a: dict) -> tuple[datetime, int]:
        dt = parse_published(a.get("published")) or datetime.min
        return (dt, int(a.get("impact_score") or 0))

    return max(cands, key=_key)


def headline_driver_full(article: dict, industry: str = "") -> str:
    """Full headline text for gist tables (no truncation)."""
    title = _strip_headline_source(article.get("title") or "").replace("\n", " ").strip()
    if title:
        return title
    theme = article.get("regulatory_theme") or ""
    if theme:
        return f"[{theme}] {industry or 'Regulatory headline'}".strip()
    return industry or "Company headline"


def headline_driver_gist(article: dict, industry: str = "") -> str:
    """Short 'recent driver' line (legacy; gist summary uses headline_driver_full)."""
    title = _strip_headline_source(article.get("title") or "")
    tlow = title.lower()
    kind = article.get("kind")

    if kind == REGULATORY_KIND:
        theme = str(article.get("regulatory_theme") or "")
        if theme == "rbi_banking":
            if "rupee" in tlow:
                return "RBI/rupee-yield macro"
            return "RBI / banking regulation"
        if theme == "sebi_market":
            return "SEBI / market-structure rules"
        if theme == "irdai_distribution":
            return "IRDAI / insurance distribution"
        short = title[:70] + ("..." if len(title) > 70 else "")
        return short or (industry or "Regulatory headline")

    if MEDIA_TV_RESULTS_RE.search(title) or "q2" in tlow or "quarter" in tlow:
        if any(w in tlow for w in ("plunge", "fall", "drop", "miss", "weak", "slump", "tank")):
            return "Weak Q2 print"
        if "dividend" in tlow:
            return "Q2 results & dividend"
        if any(w in tlow for w in ("target", "upgrade", "downgrade", "split on", "guidance")):
            return "Post-Q2 analyst / target commentary"
        return "Q2 results / earnings"

    if "earnings slowdown" in tlow:
        return "Earnings slowdown flagged (broker view)"
    if "debt-free" in tlow or "buyback" in tlow:
        return "Debt-free / buyback narrative"
    if "top stock pick" in tlow or "top picks" in tlow:
        return "Broker top picks after Q2 beats"
    if ANALYST_RE.search(title) or "target price" in tlow:
        return "Analyst / target price"
    if GENERIC_MARKET_NEWS_RE.search(title) and industry:
        return f"{industry} sector flow"
    if industry and len(title) > 85:
        return f"{industry} — " + title[:72] + "..."
    if title:
        return title[:75] + ("..." if len(title) > 75 else "")
    return industry or "Company headline"


_BANK_HIGH_EXPOSURE = frozenset(
    {
        "HDFCBANK",
        "IDFCFIRSTB",
        "RBLBANK",
        "AUBANK",
        "AXISBANK",
        "SBIN",
        "INDUSINDBK",
        "ICICIBANK",
        "KOTAKBANK",
        "BANDHANBNK",
        "FEDERALBNK",
        "BANKBARODA",
        "CANBK",
        "UNIONBANK",
        "PNB",
    }
)


def _regulatory_gist_blurb(high_rows: list[dict[str, Any]]) -> str:
    titles: list[str] = []
    for row in high_rows:
        for a in row.get("regulatory") or []:
            titles.append(_strip_headline_source(a.get("title") or "").lower())
    if not titles:
        return ""
    blob = " ".join(titles)
    phrases: list[str] = []
    if "rupee" in blob or " rbi" in blob or blob.startswith("rbi"):
        phrases.append("rupee / RBI–banking macro")
    if "inflation" in blob or "bond yield" in blob or "housing" in blob:
        phrases.append("inflation & bond-yield impact on housing")
    if "sebi" in blob:
        line = "SEBI KYC / derivatives rules"
        if any(r.get("scrip") == "BSE" for r in high_rows):
            line += " on BSE (exchange exposure)"
        phrases.append(line)
    if "irdai" in blob or "insurance" in blob:
        phrases.append("IRDAI / insurance distribution reform")
    if not phrases:
        short = titles[0][:90] + ("..." if len(titles[0]) > 90 else "")
        phrases.append(short)
    banks = any(str(r.get("scrip") or "").upper() in _BANK_HIGH_EXPOSURE for r in high_rows)
    who = "high-exposure banks" if banks else "high-exposure scrips"
    return f"Regulatory ({who}, stored with High conviction): {'; '.join(phrases)}."


def _published_within_hours(
    published: Any, now: datetime, *, hours: int = 12
) -> bool:
    """Today-only headline with publish time within the last *hours* (date-only = same day)."""
    if not is_published_today_strict(published, now):
        return False
    dt = parse_published(published)
    if dt is None:
        return False
    pub_text = str(published or "")
    if (dt.hour == 0 and dt.minute == 0) and not re.search(
        r"\d{1,2}:\d{2}", pub_text
    ):
        return True
    age = now - dt
    if age.total_seconds() < 0:
        return True
    return age <= timedelta(hours=hours)


def _row_new_insertions(row: dict[str, Any]) -> list[dict]:
    out: list[dict] = []
    seen: set[str] = set()
    for a in row.get("new_articles") or []:
        if a.get("kind") == DISCARDED_KIND:
            continue  # never a conviction driver
        key = _title_key(a.get("title") or "")
        if key and key not in seen:
            seen.add(key)
            out.append(a)
    for a in row.get("media_new") or []:
        key = _title_key(a.get("title") or "")
        if key and key not in seen:
            seen.add(key)
            out.append(a)
    return out


def _today_new_high_conviction_articles(
    row: dict[str, Any], now: datetime, *, hours: int = 12
) -> list[dict]:
    """Headlines newly inserted this run (else today's news fallback) within the window."""
    scored_kinds = {"news", "analyst", REGULATORY_KIND}
    inserts = _row_new_insertions(row)
    pool = (
        inserts
        if inserts
        else list(row.get("news") or []) + list(row.get("analyst") or [])
    )
    out: list[dict] = []
    for article in pool:
        if article.get("kind") not in scored_kinds:
            continue
        if _published_within_hours(article.get("published"), now, hours=hours):
            out.append(article)
    return out


def _md_table_cell(value: Any) -> str:
    return str(value or "").replace("|", "\\|").replace("\n", " ").strip()


def _print_markdown_table(headers: list[str], rows: list[list[Any]]) -> None:
    """Pipe table for terminals, logs, and chat renderers."""
    print("| " + " | ".join(headers) + " |")
    print("| " + " | ".join("---" for _ in headers) + " |")
    for row in rows:
        print("| " + " | ".join(_md_table_cell(c) for c in row) + " |")


def _print_high_conviction_gist_table(
    sentiment: str,
    groups: dict[tuple[str, str], set[str]],
) -> int:
    """One table: scrips sharing the same recent driver (single overall sentiment)."""
    rows: list[tuple[str, list[str]]] = []
    scrip_count = 0
    for (sent, driver), scrips in groups.items():
        if sent != sentiment:
            continue
        uniq = sorted(scrips)
        rows.append((driver, uniq))
        scrip_count += len(uniq)
    if not rows:
        return 0
    rows.sort(key=lambda item: item[1][0])
    print(f"\n{sentiment} — High conviction ({scrip_count})")
    table_rows = [
        [", ".join(sorted(set(scrips))), driver] for driver, scrips in rows
    ]
    _print_markdown_table(["Scrip", "Recent driver"], table_rows)
    return scrip_count


def _best_today_new_article(row: dict[str, Any], now: datetime, *, hours: int = 12) -> dict | None:
    cands = _today_new_high_conviction_articles(row, now, hours=hours)
    if not cands:
        return None

    def _key(a: dict) -> tuple[int, datetime]:
        return (int(a.get("impact_score") or 0), parse_published(a.get("published")) or datetime.min)

    return max(cands, key=_key)


def _today_new_gist_for_row(row: dict[str, Any], now: datetime, *, hours: int = 12) -> str:
    industry = str(row.get("industry") or "").strip()
    article = _best_today_new_article(row, now, hours=hours)
    if not article:
        return ""
    return headline_driver_full(article, industry)


def _print_today_new_high_conviction_table(
    high: list[dict[str, Any]],
    now: datetime,
    *,
    hours: int = 12,
) -> None:
    """One today-window gist per High scrip (best new headline), grouped when identical."""
    groups: dict[str, set[str]] = {}
    for row in high:
        gist = _today_new_gist_for_row(row, now, hours=hours)
        if not gist:
            continue
        scrip = str(row.get("scrip") or "").upper()
        groups.setdefault(gist, set()).add(scrip)
    print(f"\nToday only — new High conviction inserts (last {hours}h, per scrip gist)")
    if not groups:
        print("  (none)")
        return
    scrip_count = sum(len(s) for s in groups.values())
    print(f"  ({scrip_count} scrips)")
    table_rows: list[list[str]] = []
    for gist in sorted(groups.keys()):
        scrips = sorted(groups[gist])
        table_rows.append([", ".join(scrips), gist])
    table_rows.sort(key=lambda r: r[0])
    _print_markdown_table(["Scrip", "Today news gist"], table_rows)


def _best_regulatory_article(row: dict[str, Any]) -> dict | None:
    cands = list(row.get("regulatory") or [])
    if not cands:
        return None

    def _key(a: dict) -> tuple[datetime, int]:
        dt = parse_published(a.get("published")) or datetime.min
        return (dt, int(a.get("impact_score") or 0))

    return max(cands, key=_key)


def _regulatory_gist_for_row(row: dict[str, Any]) -> str:
    industry = str(row.get("industry") or "").strip()
    article = _best_regulatory_article(row)
    if not article:
        return ""
    gist = headline_driver_full(article, industry)
    theme = str(article.get("regulatory_theme") or "")
    if theme and gist and not gist.startswith("["):
        gist = f"[{theme}] {gist}"
    return gist


def _print_regulatory_high_conviction_gist(high: list[dict[str, Any]]) -> None:
    """One regulatory gist per High scrip (best headline), grouped when identical."""
    groups: dict[str, set[str]] = {}
    for row in high:
        gist = _regulatory_gist_for_row(row)
        if not gist:
            continue
        scrip = str(row.get("scrip") or "").upper()
        groups.setdefault(gist, set()).add(scrip)
    if not groups:
        print("\nRegulatory — High conviction (per scrip gist)")
        print("  (none)")
        return
    scrip_count = sum(len(s) for s in groups.values())
    print(f"\nRegulatory — High conviction (per scrip gist, {scrip_count} scrips)")
    table_rows: list[list[str]] = []
    for gist in sorted(groups.keys()):
        scrips = sorted(groups[gist])
        table_rows.append([", ".join(scrips), gist])
    table_rows.sort(key=lambda r: r[0])
    _print_markdown_table(["Scrip", "Regulatory gist"], table_rows)


def print_high_conviction_gist_summary(
    rows: list[dict[str, Any]],
    *,
    now: datetime | None = None,
    recent_hours: int = 12,
    skill_name: str = "scan-news-conviction-futures",
) -> None:
    """Tabular High conviction gist + regulatory blurb (end of futures skill)."""
    if now is None:
        now = datetime.now()
    deduped = _dedupe_summary_rows_by_scrip(rows)
    high = [r for r in deduped if r.get("conviction") == "High"]
    if not high:
        return

    entries: list[tuple[str, str, str]] = []
    for row in high:
        scrip = str(row.get("scrip") or "").upper()
        sentiment = str(row.get("sentiment") or "Neutral")
        industry = str(row.get("industry") or "").strip()
        article = _best_driver_article(row)
        if article:
            driver = headline_driver_full(article, industry)
        elif industry:
            driver = f"{industry} headlines"
        else:
            driver = "New stored headlines"
        if row.get("regulatory") and "(also regulatory pool)" not in driver:
            driver = f"{driver} (also regulatory pool)"
        entries.append((scrip, sentiment, driver))

    groups: dict[tuple[str, str], list[str]] = {}
    for scrip, sentiment, driver in entries:
        key = (sentiment, driver)
        groups.setdefault(key, set()).add(scrip)

    print("\n" + "=" * 72)
    print(f"HIGH CONVICTION GIST — {skill_name}")
    print("=" * 72)
    print(f"High conviction ({len(high)}) — headline gist")

    _print_high_conviction_gist_table("Bullish", groups)
    _print_high_conviction_gist_table("Bearish", groups)
    other_sentiments = sorted(
        {sent for sent, _ in groups if sent not in ("Bullish", "Bearish")}
    )
    for sent in other_sentiments:
        _print_high_conviction_gist_table(sent, groups)

    _print_today_new_high_conviction_table(high, now, hours=recent_hours)
    _print_regulatory_high_conviction_gist(high)
    print("=" * 72)


def print_news_digest(rows: list[dict[str, Any]], skill_name: str = "") -> None:
    """End-of-run list of company news and high-conviction sectoral headlines."""
    header = f"SUMMARY NEWS DIGEST - {skill_name}" if skill_name else "SUMMARY NEWS DIGEST"
    print("\n" + "=" * 72)
    print(header)
    print("=" * 72)

    company: list[tuple[int, str, str, dict]] = []
    for row in rows:
        for a in row.get("news") or []:
            company.append((int(a.get("impact_score") or 0), row["scrip"], row.get("industry") or "", a))
    company.sort(key=lambda t: (-t[0], t[1]))

    print(f"\nCOMPANY NEWS ({len(company)})")
    if not company:
        print("  (none)")
    else:
        for _impact, scrip, industry, article in company:
            print(_headline_line(scrip, industry, article))

    sectoral_lines: list[tuple[int, str, str, dict]] = []
    seen = set()
    high_rows = [r for r in rows if r.get("conviction") == "High"]
    for row in high_rows:
        for a in row.get("sectoral") or []:
            key = _title_key(a.get("title") or "")
            if not key or key in seen:
                continue
            seen.add(key)
            sectoral_lines.append(
                (int(a.get("impact_score") or 0), row["scrip"], row.get("industry") or "", a)
            )
    sectoral_lines.sort(key=lambda t: (-t[0], t[1]))

    print(f"\nHIGH CONVICTION SECTORAL NEWS ({len(sectoral_lines)})")
    print(f"  High-conviction scrips this run: {len(high_rows)}")
    if not sectoral_lines:
        print("  (none stored — High conviction needs >= 3 sectoral items, or none High this run)")
        for row in high_rows:
            n_sec = len(row.get("sectoral") or [])
            print(f"  {row['scrip']:12} {row['sentiment']:8} sectoral={n_sec}  {row.get('industry') or ''}")
    else:
        for _impact, scrip, industry, article in sectoral_lines:
            print(_headline_line(scrip, industry, article))

    regulatory_lines: list[tuple[int, str, str, dict]] = []
    for row in high_rows:
        for a in row.get("regulatory") or []:
            regulatory_lines.append(
                (int(a.get("impact_score") or 0), row["scrip"], row.get("industry") or "", a)
            )
    regulatory_lines.sort(key=lambda t: (-t[0], t[1]))
    print(f"\nHIGH CONVICTION REGULATORY NEWS ({len(regulatory_lines)})")
    if not regulatory_lines:
        print("  (none — regulatory headlines require High conviction + impact >= 6)")
    else:
        for _impact, scrip, industry, article in regulatory_lines:
            theme = article.get("regulatory_theme") or ""
            line = _headline_line(scrip, industry, article)
            if theme:
                line = line.replace("\n    ", f"\n    [{theme}] ", 1)
            print(line)
    print("=" * 72)


def upsert_scrip(
    coll,
    scrip: str,
    industry: str,
    tables: list[str],
    articles: list[dict],
    news_days: int = DEFAULT_NEWS_DAYS,
) -> str:
    now = datetime.now()
    existing = coll.find_one({"scrip": scrip})
    discarded = discarded_for_storage(articles)
    articles = drop_regulatory_unless_high_conviction(articles)
    articles = articles_for_overall_sentiment(articles)  # discarded excluded
    if not articles:
        retained = retain_recent_stored_articles(existing, [], news_days, now)
        articles = articles_for_overall_sentiment(
            drop_regulatory_unless_high_conviction(retained)
        )
    if not articles and not discarded and not existing:
        return "skip_empty"
    sentiment = overall_sentiment(articles)
    conviction = conviction_for(articles, sentiment)
    news, sectoral, analyst, regulatory = split_article_kinds(articles)
    payload = {
        "scrip": scrip,
        "industry": industry,
        "scan_tables": tables,
        "articles": articles,
        "news": news,
        "sectoral_news": sectoral,
        "analyst_calls": analyst,
        "regulatory_news": regulatory,
        # Finished move / tip headlines: shown in the preview, never scored.
        "discarded_news": discarded,
        "overall_sentiment": sentiment,
        "conviction": conviction,
        "article_count": len(articles),
        "updated_at": now,
    }
    if existing:
        stamp = _as_naive(existing.get("insertion_date") or existing.get("updated_at"))
        if stamp and (now - stamp).days >= OVERWRITE_DAYS:
            payload["insertion_date"] = now
            coll.replace_one({"scrip": scrip}, payload)
            return "overwrite"
        coll.update_one({"scrip": scrip}, {"$set": payload})
        return "update"
    payload["insertion_date"] = now
    coll.insert_one(payload)
    return "insert"


def setup_indexes(coll) -> None:
    coll.create_index([("scrip", ASCENDING)], unique=True)
    coll.create_index([("insertion_date", ASCENDING)])
    coll.create_index([("updated_at", ASCENDING)])


def doc_last_touch(doc: dict | None) -> datetime | None:
    if not doc:
        return None
    dates = [
        _as_naive(doc.get("insertion_date")),
        _as_naive(doc.get("updated_at")),
    ]
    dates = [d for d in dates if d]
    return max(dates) if dates else None


def is_from_breakout_scan_table(doc: dict) -> bool:
    return any(str(t) in SCAN_TABLES for t in (doc.get("scan_tables") or []) if t)


def is_futures_skill_only(doc: dict) -> bool:
    tables = {str(t) for t in (doc.get("scan_tables") or []) if t}
    return bool(tables) and tables <= {FUTURES_SKILL_TAG}


def purge_stale_futures_skill_rows(
    coll, now: datetime, retain_days: int = DEFAULT_FUTURES_RETAIN_DAYS
) -> tuple[int, list[str]]:
    """Drop scrip_news rows written only by scan-news-conviction-futures."""
    cutoff = now - timedelta(days=retain_days)
    deleted: list[str] = []
    for doc in coll.find(
        {"scan_tables": FUTURES_SKILL_TAG},
        {"scrip": 1, "scan_tables": 1, "insertion_date": 1, "updated_at": 1},
    ):
        if is_from_breakout_scan_table(doc) or not is_futures_skill_only(doc):
            continue
        stamp = doc_last_touch(doc)
        if stamp is None or stamp >= cutoff:
            continue
        scrip = _norm_scrip(doc.get("scrip"))
        if not scrip:
            continue
        coll.delete_one({"_id": doc["_id"]})
        deleted.append(scrip)
    return len(deleted), sorted(deleted)


def print_futures_skill_purge(
    purge_count: int, purge_scrips: list[str], retain_days: int
) -> None:
    if purge_count:
        print(
            f"Purged {purge_count} expired futures-skill-only {TARGET_COLLECTION} rows "
            f"(>{retain_days} days; breakout-tagged rows ignored)"
        )
    else:
        print(
            f"No expired futures-skill-only {TARGET_COLLECTION} rows to purge "
            f"(>{retain_days} days)"
        )
    if purge_scrips and len(purge_scrips) <= 40:
        print("Purged scrips: " + ", ".join(purge_scrips))
    elif purge_scrips:
        print(
            f"Purged sample ({min(20, len(purge_scrips))} of {len(purge_scrips)}): "
            + ", ".join(purge_scrips[:20])
        )


def recompute_scrip_news(coll, relabel: bool = False) -> dict[str, int]:
    """Recalculate overall_sentiment / conviction; apply regulatory + sectoral rules.

    relabel=True re-scores each stored headline's sentiment with the active backend first.
    """
    counts = {"checked": 0, "updated": 0, "unchanged": 0, "relabeled": 0, "dropped": 0, "discarded": 0}
    now = datetime.now()
    try:
        companies = {
            _norm_scrip(d.get("scrip")): d.get("company") or ""
            for d in coll.database[SCRIP_COLLECTION].find({}, {"scrip": 1, "company": 1, "_id": 0})
            if _norm_scrip(d.get("scrip"))
        }
    except Exception:
        companies = {}
    for doc in coll.find({}):
        counts["checked"] += 1
        stored = articles_from_doc(doc)
        # Re-check stored company/analyst headlines with the current rules:
        # wrong company -> dropped; finished move / tip -> discarded_news (unscored).
        scrip_key = _norm_scrip(doc.get("scrip"))
        n_moved = 0
        if scrip_key:
            kept = []
            for a in stored:
                out = classify_stored_article(a, scrip_key, companies.get(scrip_key, ""))
                if out is None:
                    counts["dropped"] += 1
                    print(f"    drop {scrip_key}: {(a.get('title') or '')[:110]}")
                    continue
                if out.get("kind") == DISCARDED_KIND and a.get("kind") != DISCARDED_KIND:
                    n_moved += 1
                    print(f"    discard {scrip_key}: {(a.get('title') or '')[:110]}")
                kept.append(out)
            counts["discarded"] += n_moved
            stored = kept
        discarded = discarded_for_storage(stored)
        n_relabeled = 0
        if relabel:
            stored = [dict(a) for a in stored]
            n_relabeled = sum(1 for a in stored if _relabel_article(a))
            counts["relabeled"] += n_relabeled
        full = drop_regulatory_unless_high_conviction(stored)
        articles = articles_for_overall_sentiment(full)
        sentiment = overall_sentiment(articles)
        conviction = conviction_for(articles, sentiment)
        news, sectoral, analyst, regulatory = split_article_kinds(articles)
        prev_sent = doc.get("overall_sentiment")
        prev_conv = doc.get("conviction")
        prev_sectoral = len(doc.get("sectoral_news") or [])
        prev_regulatory = len(doc.get("regulatory_news") or [])
        same_score = prev_sent == sentiment and prev_conv == conviction
        same_sectoral = prev_sectoral == len(sectoral)
        same_regulatory = prev_regulatory == len(regulatory)
        same_discarded = len(doc.get("discarded_news") or []) == len(discarded)
        if (
            same_score
            and not n_relabeled
            and not n_moved
            and same_sectoral
            and same_regulatory
            and same_discarded
            and len(doc.get("articles") or []) == len(articles)
        ):
            counts["unchanged"] += 1
            continue
        coll.update_one(
            {"_id": doc["_id"]},
            {
                "$set": {
                    "articles": articles,
                    "news": news,
                    "sectoral_news": sectoral,
                    "analyst_calls": analyst,
                    "regulatory_news": regulatory,
                    "discarded_news": discarded,
                    "article_count": len(articles),
                    "overall_sentiment": sentiment,
                    "conviction": conviction,
                    "updated_at": now,
                }
            },
        )
        counts["updated"] += 1
        scrip = doc.get("scrip") or doc.get("_id")
        print(
            f"    {scrip}: {prev_sent}/{prev_conv} -> {sentiment}/{conviction} "
            f"sectoral {prev_sectoral}->{len(sectoral)} "
            f"regulatory {prev_regulatory}->{len(regulatory)}"
        )
    return counts


def compare_sentiment_backends(coll, samples: int = 25) -> None:
    """Read-only: keyword vs FinBERT on stored scrip_news headlines; no writes."""
    global SENTIMENT_BACKEND
    docs = list(coll.find({}))
    pairs: list[tuple[str, dict]] = []
    for doc in docs:
        for a in articles_from_doc(doc):
            if a.get("title"):
                pairs.append((str(doc.get("scrip") or ""), a))
    titles = [a.get("title") or "" for _, a in pairs]
    print(f"Comparing {len(titles)} stored headlines across {len(docs)} scrips (no writes)")
    fin = [f or "Neutral" for f in fb.classify_many(titles)]
    kw = [nf.detect_sentiment(a.get("title") or "", a.get("summary") or "") for _, a in pairs]
    labels = ["Bullish", "Neutral", "Bearish"]
    matrix = {(k, f): 0 for k in labels for f in labels}
    for k, f in zip(kw, fin):
        matrix[(k, f)] = matrix.get((k, f), 0) + 1
    agree = sum(matrix[(lab, lab)] for lab in labels)
    pct = f" ({100 * agree / len(titles):.1f}%)" if titles else ""
    print(f"\nHeadline agreement: {agree}/{len(titles)}{pct}")
    print("rows=keyword, cols=finbert " + "  ".join(f"{lab:>8}" for lab in labels))
    for k in labels:
        print(f"{k:>26} " + "  ".join(f"{matrix[(k, f)]:>8}" for f in labels))
    shown = 0
    print(f"\nSample disagreements (max {samples}):")
    for (scrip, a), k, f in zip(pairs, kw, fin):
        if k != f and shown < samples:
            print(f"  {scrip:<12} kw={k:<8} fin={f:<8} {str(a.get('title'))[:110]}")
            shown += 1
    # Per-scrip overall sentiment / conviction under each backend.
    changed = 0
    moves: dict[str, int] = {}
    saved = SENTIMENT_BACKEND
    try:
        for doc in docs:
            base = articles_from_doc(doc)
            res = {}
            for backend in ("keyword", "finbert"):
                SENTIMENT_BACKEND = backend
                arts = [dict(a) for a in base]
                for a in arts:
                    _relabel_article(a)
                arts = articles_for_overall_sentiment(drop_regulatory_unless_high_conviction(arts))
                sent = overall_sentiment(arts)
                res[backend] = (sent, conviction_for(arts, sent))
            if res["keyword"] != res["finbert"]:
                changed += 1
                key = (f"{res['keyword'][0]}/{res['keyword'][1]} -> "
                       f"{res['finbert'][0]}/{res['finbert'][1]}")
                moves[key] = moves.get(key, 0) + 1
    finally:
        SENTIMENT_BACKEND = saved
    print(f"\nScrips whose sentiment/conviction would change: {changed}/{len(docs)}")
    for key, n in sorted(moves.items(), key=lambda kv: -kv[1])[:20]:
        print(f"  {n:>4}  {key}")


def _configure_stdio() -> None:
    """Avoid Windows cp1252 crashes on rupee/en-dash in headline digest."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if not reconfigure:
            continue
        try:
            reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def main() -> None:
    _configure_stdio()
    parser = argparse.ArgumentParser(description="scan-news-conviction ingest")
    parser.add_argument("--uri", default=DEFAULT_URI)
    parser.add_argument("--days", type=int, default=5, help="Scan-table lookback")
    parser.add_argument(
        "--company-news-days",
        type=int,
        default=DEFAULT_FUTURES_COMPANY_NEWS_DAYS,
        help="Write when published headlines from these days are new (2 = today + yesterday); "
        "also board/results/dividend dated today or tomorrow",
    )
    parser.add_argument(
        "--news-days",
        type=int,
        default=7,
        help="Unused (kept for old callers; headline window is --company-news-days)",
    )
    parser.add_argument("--min-impact", type=int, default=4)
    parser.add_argument("--sleep", type=float, default=0.35)
    parser.add_argument("--scrips", default="")
    parser.add_argument(
        "--limit",
        type=int,
        default=MAX_SCRIPS,
        help=f"Max scrips (default {MAX_SCRIPS}, always < 500). Futures are excluded.",
    )
    parser.add_argument(
        "--recompute-only",
        action="store_true",
        help="Recalculate overall_sentiment/conviction on existing scrip_news; do not scrape",
    )
    parser.add_argument(
        "--retain-futures-days",
        type=int,
        default=DEFAULT_FUTURES_RETAIN_DAYS,
        help="Delete futures-skill-only scrip_news rows older than this (breakout-tagged rows kept)",
    )
    parser.add_argument(
        "--sentiment",
        choices=("finbert", "keyword"),
        default="finbert",
        help="Headline sentiment: local FinBERT (default, no API/tokens) or keyword rules",
    )
    parser.add_argument(
        "--compare-sentiment",
        action="store_true",
        help="Read-only: compare keyword vs FinBERT on stored scrip_news headlines and exit",
    )
    parser.add_argument(
        "--skip-media-tv",
        action="store_true",
        help="Skip end-of-run CNBC/Zee/ET batched media pass",
    )
    args = parser.parse_args()

    global SENTIMENT_BACKEND
    SENTIMENT_BACKEND = args.sentiment
    if args.sentiment == "finbert" or args.compare_sentiment:
        print(f"Loading FinBERT ({fb.MODEL_NAME}) on CPU ...")
        if not fb.available():
            if args.compare_sentiment:
                parser.error(f"--compare-sentiment needs FinBERT: {fb.load_error()}")
            print(f"FinBERT unavailable ({fb.load_error()}); falling back to keyword sentiment")
            SENTIMENT_BACKEND = "keyword"
    print(f"Sentiment backend: {SENTIMENT_BACKEND}")

    if args.compare_sentiment:
        client = MongoClient(args.uri, serverSelectionTimeoutMS=8000)
        client.admin.command("ping")
        compare_sentiment_backends(client[SCAN_DB][TARGET_COLLECTION])
        client.close()
        return

    now = datetime.now()
    regulatory_pool = None
    if not args.recompute_only:
        try:
            check_news_source_connectivity()
            regulatory_pool = dedupe_fresh_calendar(
                fetch_regulatory_sector_news(args.sleep), args.company_news_days, now
            )
        except nf.FeedFetchError as exc:
            parser.error(str(exc))
    client = MongoClient(args.uri, serverSelectionTimeoutMS=8000)
    client.admin.command("ping")
    coll = client[SCAN_DB][TARGET_COLLECTION]
    setup_indexes(coll)

    purge_count, purge_scrips = purge_stale_futures_skill_rows(
        coll, now, args.retain_futures_days
    )
    print_futures_skill_purge(purge_count, purge_scrips, args.retain_futures_days)

    if args.recompute_only:
        print("Skill: scan-news-conviction (recompute existing scrip_news)")
        print(
            f"Sectoral news counts toward sentiment only if "
            f"count >= {MIN_SECTORAL_FOR_SENTIMENT}; company, analyst, and regulatory "
            f"(High conviction, impact >= {REGULATORY_SECTOR_MIN_IMPACT}) always count"
        )
        counts = recompute_scrip_news(coll, relabel=SENTIMENT_BACKEND == "finbert")
        print(
            f"\nDone. checked={counts['checked']} updated={counts['updated']} "
            f"relabeled_headlines={counts['relabeled']} "
            f"unchanged={counts['unchanged']} dropped_headlines={counts['dropped']} discarded_headlines={counts['discarded']} "
            f"purged_futures_skill={purge_count} "
            f"collection={SCAN_DB}.{TARGET_COLLECTION}"
        )
        client.close()
        return

    futures = futures_scrip_set(client)
    universe, collect_stats = collect_scrips(
        client, args.days, futures, exclude_futures=True
    )
    if args.scrips:
        want = {_norm_scrip(s) for s in args.scrips.split(",") if _norm_scrip(s)}
        universe = {k: v for k, v in universe.items() if k in want}
    cap = args.limit if args.limit > 0 else MAX_SCRIPS
    cap = min(cap, MAX_SCRIPS)
    raw_count = len(universe)
    universe, trimmed = cap_universe(universe, futures, cap)
    scrips = sorted(universe.keys())

    print("Skill: scan-news-conviction")
    print(f"Scan tables: {', '.join(SCAN_TABLES)}")
    print(
        f"Futures excluded (covered by scan-news-conviction-futures): "
        f"skipped {collect_stats['futures_skipped']} scan-table rows"
    )
    print(f"Cap: {cap} (<500)")
    print(
        f"Scrips (last {args.days}d): {len(scrips)} "
        f"(raw={raw_count} trimmed={trimmed})"
    )
    print(
        f"Write when new company/analyst/regulatory headline in last {args.company_news_days} "
        "calendar days (today/yesterday) or board/results/dividend event dated today or tomorrow"
    )
    print(
        "Headlines: company + analyst + regulatory (high exposure); company name in title "
        "for news/analyst; no sectoral; new headlines appended to stored ones"
    )
    print(f"Writes only: {SCAN_DB}.{TARGET_COLLECTION}")
    print(
        f"Regulatory pool: {len(regulatory_pool)} headlines "
        f"(impact>={REGULATORY_SECTOR_MIN_IMPACT}, stored if High conviction)"
    )

    existing_by_scrip = {
        _norm_scrip(d.get("scrip")): d
        for d in coll.find({"scrip": {"$in": scrips}})
        if _norm_scrip(d.get("scrip"))
    }
    counts = {"insert": 0, "update": 0, "overwrite": 0}
    processed: list[dict[str, Any]] = []
    skipped: list[str] = []
    errors: list[tuple[str, str]] = []

    for i, scrip in enumerate(scrips, 1):
        meta = universe[scrip]
        existing = existing_by_scrip.get(scrip)
        tables = sorted(
            set(meta["scan_tables"])
            | {str(t) for t in ((existing or {}).get("scan_tables") or []) if t}
        )
        industry = meta.get("industry") or ""
        company = meta.get("company") or ""
        print(f"[{i}/{len(scrips)}] {scrip} ({', '.join(sorted(meta['scan_tables']))})")
        try:
            raw = fetch_futures_company_analyst_news(scrip, args.sleep, company=company)
            raw.extend(apply_regulatory_news_for_scrip(regulatory_pool, scrip, company))
            fresh_arts = dedupe_fresh_calendar(raw, args.company_news_days, now)
            before = len(fresh_arts)
            filtered = filter_futures_company_news(
                fresh_arts, scrip, company, existing, now, args.company_news_days
            )
            dropped = before - len(filtered)
            cleaned = select_futures_company_news(filtered, args.min_impact, now)
            merged = merge_stored_and_new_articles(existing, cleaned, scrip, company)
            # No sectoral news in this skill: drop any stored from older runs.
            merged = [a for a in merged if a.get("kind") != "sectoral"]
            merged = drop_regulatory_unless_high_conviction(merged)
            before_keys = stored_futures_headline_title_keys(existing)
            new_items = [
                a for a in merged if _title_key(a.get("title") or "") not in before_keys
            ]
            if not futures_should_write(new_items, merged, now):
                skipped.append(scrip)
                note = f" ({dropped} dropped: filter/conviction/already stored)" if dropped else ""
                print(f"    skip: no new storable headline{note}")
                continue
            if dropped:
                print(f"    dropped {dropped} headline(s) (filter/already stored/generic)")
            action = upsert_scrip(coll, scrip, industry, tables, merged)
            counts[action] = counts.get(action, 0) + 1
            row = summary_row(scrip, industry, tables, merged, action)
            row["new_articles"] = list(new_items)
            processed.append(row)
            n_reg = sum(1 for a in new_items if a.get("kind") == REGULATORY_KIND)
            print(
                f"    {action}  new={len(new_items)} (reg={n_reg}) total={row['items']}  "
                f"sentiment={row['sentiment']}  conviction={row['conviction']}"
            )
        except Exception as exc:
            errors.append((scrip, str(exc)))
            print(f"    ERROR: {exc}", file=sys.stderr)

    if not args.skip_media_tv:
        media_universe = collect_media_tv_universe(client)
        print(f"\nMEDIA TV BATCH map: all Nsedata.scrip ({len(media_universe)} symbols)")
        media_counts, media_processed, media_errors = apply_futures_media_tv_batch(
            coll,
            media_universe,
            now=now,
            min_impact=args.min_impact,
            sleep_s=args.sleep,
        )
        for key in ("insert", "update", "overwrite"):
            counts[key] = counts.get(key, 0) + media_counts.get(key, 0)
        processed.extend(media_processed)
        errors.extend(media_errors)
        if media_processed:
            print_media_tv_summary_and_news(
                now=now, counts=media_counts, processed=media_processed, errors=media_errors
            )

    print_scan_run_summary(
        now=now,
        scrip_count=len(scrips),
        skipped=skipped,
        processed=processed,
        errors=errors,
        counts=counts,
        purge_count=purge_count,
        company_news_days=args.company_news_days,
    )
    client.close()


def print_scan_run_summary(
    *,
    now: datetime,
    scrip_count: int,
    skipped: list[str],
    processed: list[dict[str, Any]],
    errors: list[tuple[str, str]],
    counts: dict[str, int],
    purge_count: int,
    company_news_days: int,
    skill_name: str = "scan-news-conviction",
) -> None:
    """Futures-style SUMMARY + NEWS DIGEST + HIGH CONVICTION GIST."""
    from collections import Counter

    sent = Counter(p["sentiment"] for p in processed)
    conv = Counter(p["conviction"] for p in processed)
    high = [p for p in processed if p["conviction"] == "High"]
    directional = [
        p
        for p in processed
        if p["sentiment"] in ("Bullish", "Bearish") and p["conviction"] in ("High", "Med")
    ]
    bar = "=" * 72
    print(f"\n{bar}\nSUMMARY - {skill_name}\n{bar}")
    print(f"Ran at:              {now.strftime('%Y-%m-%d %H:%M:%S')}")
    print("Universe:            breakout scan tables, non-futures only")
    print(f"Sentiment backend:   {SENTIMENT_BACKEND}")
    print(f"Target (only):       {SCAN_DB}.{TARGET_COLLECTION}")
    print(
        f"Update rule:         only when new company/analyst/regulatory headline in last "
        f"{company_news_days} calendar days (regulatory: high-exposure + High conviction)"
    )
    print(f"Purged (expired):    {purge_count}")
    print(f"Scan scrips:         {scrip_count}")
    print(f"Skipped (no new):    {len(skipped)}")
    print(f"Written insert:      {counts.get('insert', 0)}")
    print(f"Written update:      {counts.get('update', 0)}")
    print(f"Written overwrite:   {counts.get('overwrite', 0)}")
    print(f"Errors:              {len(errors)}")
    print()
    print("Sentiment (processed): " + (", ".join(f"{k}={v}" for k, v in sorted(sent.items())) or "none"))
    print("Conviction (processed): " + (", ".join(f"{k}={v}" for k, v in sorted(conv.items())) or "none"))
    if high:
        print("\nHigh conviction:")
        for p in high:
            print(f"  {p['scrip']:12} {p['action']:9} {p['sentiment']:8} items={p['items']}  {p['industry']}")
    if directional:
        print("\nDirectional High/Med:")
        for p in directional:
            print(f"  {p['scrip']:12} {p['conviction']:4} {p['sentiment']:8} {p['action']:9} items={p['items']}")
    if errors:
        print("\nErrors:")
        for scrip, err in errors:
            print(f"  {scrip}: {err}")
    if skipped:
        shown = skipped if len(skipped) <= 40 else skipped[:20]
        label = "Skipped" if len(skipped) <= 40 else f"Skipped sample ({len(shown)} of {len(skipped)})"
        print(f"\n{label}: " + ", ".join(shown))
    print(bar)
    print_news_digest(processed, skill_name=skill_name)
    print_high_conviction_gist_summary(processed, now=now, skill_name=skill_name)


if __name__ == "__main__":
    main()

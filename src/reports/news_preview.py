"""News preview via an ℹ strip to the LEFT of the table (not inside it).

The dataframe is unchanged — same chart_preview / Styler path as before.
"""
from __future__ import annotations

import json
import hashlib
from datetime import datetime, timedelta
import time

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

PURPLE_BG = "#E9D5FF"  # popup row: headline published today
ORANGE_BG = "#FED7AA"  # news icon: company news today
YELLOW_BG = "#FFF59D"  # news icon: analyst call today; popup row: published yesterday
GREY_BG = "#E5E7EB"  # news icon: company news yesterday / analyst call in last 2 days
# Match scan-news-conviction SCAN_TABLES in ingest_scan_news.py
BREAKOUT_SCAN_TABLES = frozenset({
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
})
# Match scan-news-conviction: sectoral headlines count only when there are >= 3.
MIN_SECTORAL_FOR_SENTIMENT = 3

_SESSION_ENABLED = "news_preview_enabled"
_NEWS_SENTIMENT_KEY = "news_sentiment_filter"
NEWS_SENTIMENT_CHOICES = (
    "All",
    "Bullish",
    "Bearish",
    "Bullish or Bearish",
    "Bullish high conviction",
    "Bearish high conviction",
    "Bullish or Bearish high conviction",
)
_ROW_H = 35
_HEADER_H = 36


def _news_sort_keys(widget_id):
    token = hashlib.sha1(str(widget_id).encode("utf-8")).hexdigest()[:12]
    return (
        f"news_sort_{token}",
        f"news_sort_toggle_{token}",
        f"news-sort-control-{token}",
    )


def sort_dataframe_by_news(st_mod, data, widget_id):
    """Sort a report dataframe by signed news conviction when toggled on."""
    if not widget_id or data is None or getattr(data, "empty", True):
        return data
    state_key, _, _ = _news_sort_keys(widget_id)
    direction = st_mod.session_state.get(state_key)
    if direction not in {"asc", "desc"} or "scrip" not in getattr(data, "columns", []):
        return data

    news_map = load_news_map()
    conviction_order = {
        ("bullish", "high"): 0,
        ("bullish", "medium"): 1,
        ("bullish", "low"): 2,
        ("bearish", "low"): 3,
        ("bearish", "medium"): 4,
        ("bearish", "high"): 5,
    }

    def score_for_scrip(value):
        scrip = _scrip_key(value)
        doc = news_map.get(scrip) or {}
        sentiment = str(doc.get("overall_sentiment") or "").strip().lower()
        conviction = str(doc.get("conviction") or "").strip().lower()
        conviction = conviction.removesuffix(" conviction").strip()
        conviction = {"med": "medium"}.get(conviction, conviction)
        return conviction_order.get((sentiment, conviction))

    sorted_df = data.copy()
    sorted_df["_news_sort_rank"] = sorted_df["scrip"].map(score_for_scrip)
    sorted_df["_news_sort_unknown"] = sorted_df["_news_sort_rank"].isna()
    sorted_df = sorted_df.sort_values(
        ["_news_sort_unknown", "_news_sort_rank"],
        ascending=[True, direction == "asc"],
        kind="stable",
    ).drop(columns=["_news_sort_unknown", "_news_sort_rank"])
    return sorted_df.reset_index(drop=True)


def is_enabled():
    return bool(st.session_state.get(_SESSION_ENABLED, True))


def current_news_sentiment():
    try:
        choice = str(st.session_state.get(_NEWS_SENTIMENT_KEY) or "")
    except Exception:
        choice = ""
    if choice in NEWS_SENTIMENT_CHOICES:
        return choice
    return "All"


def render_sidebar_controls():
    try:
        import rbase as _rb
        _rb.apply_sidebar_prefs_from_db()
    except Exception:
        pass
    st.sidebar.markdown("---")
    st.sidebar.subheader("News & sentiment")
    st.sidebar.checkbox(
        "Show news info icons",
        value=st.session_state.get(_SESSION_ENABLED, True),
        key=_SESSION_ENABLED,
        help="ℹ sits to the left of the table. Hover for conviction, sentiment, and news. Leave to close; stay on the preview to keep it open.",
    )
    if _NEWS_SENTIMENT_KEY not in st.session_state:
        st.session_state[_NEWS_SENTIMENT_KEY] = "All"
    try:
        import rbase as _rb
        _on_sentiment_change = _rb.persist_sidebar_prefs
    except Exception:
        _on_sentiment_change = None
    st.sidebar.selectbox(
        "News sentiment",
        list(NEWS_SENTIMENT_CHOICES),
        key=_NEWS_SENTIMENT_KEY,
        on_change=_on_sentiment_change,
        help="Keep table rows whose scrip_news overall_sentiment is Bullish, Bearish, or either. "
        "The 'high conviction' options also require scrip_news conviction = High, "
        "and turn on 'Skip row-count checks' so tables always show. "
        "Saved in Nsedata.reports_sidebar_prefs.",
    )
    choice = current_news_sentiment()
    if choice != "All":
        try:
            import rbase as _rb
            n = len(_rb.news_sentiment_scrips(choice))
            st.sidebar.caption(f"{n} scrips with {choice.lower()} news")
            if choice.lower().endswith(" high conviction"):
                st.sidebar.caption("Row-count checks skipped (tables always show).")
        except Exception:
            pass



def _scrip_key(value):
    if value is None:
        return ""
    try:
        if isinstance(value, float) and pd.isna(value):
            return ""
    except Exception:
        pass
    s = str(value).strip().upper()
    return "" if (not s or s in {"NAN", "NONE"}) else s


def _underlying_df(data):
    if data is None or isinstance(data, str):
        return None
    if hasattr(data, "data") and hasattr(data, "to_html"):
        return data.data
    return data


def _scrip_list(data):
    df = _underlying_df(data)
    if df is None or "scrip" not in getattr(df, "columns", []):
        return []
    return [_scrip_key(v) for v in df["scrip"].tolist()]


@st.cache_data(ttl=3600)
def _fetch_news_docs(cache_ver=6):
    del cache_ver
    try:
        from pymongo import MongoClient
    except Exception:
        return []
    try:
        client = MongoClient("mongodb://localhost:27017", serverSelectionTimeoutMS=2500)
        docs = list(
            client.Nsedata.scrip_news.find(
                {},
                {
                    "_id": 0,
                    "scrip": 1,
                    "industry": 1,
                    "overall_sentiment": 1,
                    "conviction": 1,
                    "scan_tables": 1,
                    "insertion_date": 1,
                    "updated_at": 1,
                    "news": 1,
                    "sectoral_news": 1,
                    "analyst_calls": 1,
                    "discarded_news": 1,
                },
            )
        )
        client.close()
        return docs
    except Exception:
        return []


_NEWS_CACHE = {"t": 0.0, "map": {}, "ver": 0}
_NEWS_CACHE_VER = 6
_NEWS_TTL = 3600.0


def load_news_map():
    now = time.time()
    if (
        _NEWS_CACHE["map"]
        and _NEWS_CACHE.get("ver") == _NEWS_CACHE_VER
        and (now - _NEWS_CACHE["t"]) < _NEWS_TTL
    ):
        return _NEWS_CACHE["map"]
    out = {}
    for doc in _fetch_news_docs(cache_ver=6):
        key = _scrip_key(doc.get("scrip"))
        if key:
            out[key] = _public_doc(doc)
    _NEWS_CACHE["t"] = now
    _NEWS_CACHE["ver"] = _NEWS_CACHE_VER
    _NEWS_CACHE["map"] = out
    return out


def _fmt_dt(value):
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M")
    return str(value or "")


def _to_date(value):
    ts = pd.to_datetime(value, errors="coerce")
    if ts is None or pd.isna(ts):
        return None
    try:
        return ts.date()
    except Exception:
        return None


def is_today_or_yesterday(value, today=None):
    """True when a scan-news date is today or yesterday (calendar days)."""
    d = _published_on_date(value)
    if d is None:
        return False
    cur = today or datetime.now().date()
    return d in (cur, cur - timedelta(days=1))


def _published_on_date(value):
    """Parse an article published timestamp to a calendar date."""
    dt = _published_sort_dt(value)  # article's own time, GMT converted to local
    return dt.date() if dt is not None else None


def _published_sort_dt(value):
    """Parse an article published timestamp to a naive local datetime (None if unknown)."""
    if value is None or value == "":
        return None
    dt = None
    if isinstance(value, datetime):
        dt = value
    else:
        # RFC-822 first ("Thu, 10 Dec 2026 00:54:30 GMT"): pandas drops "GMT" and
        # returns a naive time 5h30 early; parsedate_to_datetime keeps it as UTC.
        try:
            from email.utils import parsedate_to_datetime

            dt = parsedate_to_datetime(str(value).strip())
        except Exception:
            dt = None
        if dt is None:
            ts = pd.to_datetime(value, errors="coerce")
            if ts is not None and not pd.isna(ts):
                dt = ts.to_pydatetime()
    if dt is None:
        return None
    if getattr(dt, "tzinfo", None) is not None:
        dt = dt.astimezone().replace(tzinfo=None)
    return dt


def _sort_articles_newest_first(items):
    """Newest published first; items without a parseable date go last (original order kept)."""
    if not isinstance(items, list):
        return []
    keyed = [(_published_sort_dt(it.get("published")) if isinstance(it, dict) else None, i, it)
             for i, it in enumerate(items)]
    dated = sorted((k for k in keyed if k[0] is not None), key=lambda k: (k[0], -k[1]), reverse=True)
    undated = [k for k in keyed if k[0] is None]
    return [k[2] for k in dated + undated]


def _fmt_published(value):
    d = _published_on_date(value)
    if d is not None:
        return d.strftime("%Y-%m-%d")
    text = str(value or "").strip()
    return text[:16] if text else ""


def _published_recency(value, today=None):
    d = _published_on_date(value)
    if d is None:
        return ""
    cur = today or datetime.now().date()
    if d == cur:
        return "today"
    if d == cur - timedelta(days=1):
        return "yesterday"
    return ""


def _company_news_items(doc):
    items = (doc or {}).get("news") or []
    if not isinstance(items, list):
        return []
    out = []
    for it in items:
        if not isinstance(it, dict):
            continue
        kind = str(it.get("kind") or "news").strip().lower()
        if kind and kind != "news":
            continue
        if str(it.get("title") or it.get("link") or "").strip():
            out.append(it)
    return out


# News-icon recency is measured from the last traded session's close (15:00 on the
# date of the first highBuy / lowSell record), not from today's calendar date.
#   "today"     = published at/after the cutoff
#   "yesterday" = published in the 24 h before the cutoff
_TRADE_CUTOFF_HOUR = 15
_TRADE_CUTOFF_TTL = 300
_TRADE_CUTOFF_CACHE = {"ts": 0.0, "val": None}


def last_trade_cutoff():
    """datetime of last traded date 15:00 (from Nsedata highBuy, else lowSell); cached 5 min.

    Falls back to today 00:00 (old calendar-day behaviour) when neither has a date.
    """
    now = time.time()
    if _TRADE_CUTOFF_CACHE["val"] is not None and now - _TRADE_CUTOFF_CACHE["ts"] < _TRADE_CUTOFF_TTL:
        return _TRADE_CUTOFF_CACHE["val"]
    trade_date = None
    try:
        from pymongo import MongoClient

        db = MongoClient("localhost", 27017, serverSelectionTimeoutMS=2000)["Nsedata"]
        for coll in ("highBuy", "lowSell"):
            rec = db[coll].find_one({"date": {"$nin": [None, ""]}}, {"date": 1, "_id": 0})
            trade_date = _to_date((rec or {}).get("date"))
            if trade_date is not None:
                break
    except Exception:
        trade_date = None
    if trade_date is not None:
        cutoff = datetime(trade_date.year, trade_date.month, trade_date.day, _TRADE_CUTOFF_HOUR)
    else:
        cutoff = datetime.combine(datetime.now().date(), datetime.min.time())
    _TRADE_CUTOFF_CACHE.update(ts=now, val=cutoff)
    return cutoff


def _icon_recency(value, cutoff=None):
    """'today' / 'yesterday' / '' for a published timestamp relative to the trade cutoff."""
    dt = _published_sort_dt(value)
    if dt is None:
        return ""
    cutoff = cutoff or last_trade_cutoff()
    if dt >= cutoff:
        return "today"
    if dt >= cutoff - timedelta(days=1):
        return "yesterday"
    return ""


def _company_news_published_dates(doc=None, today=None):
    """Set of icon recencies ('today'/'yesterday') present in the company news.

    `today` may be a cutoff datetime; default is last_trade_cutoff().
    """
    cutoff = today if isinstance(today, datetime) else None
    found = set()
    for it in _company_news_items(doc):
        r = _icon_recency(it.get("published"), cutoff)
        if r:
            found.add(r)
    return found


def has_company_news_today(doc=None, today=None):
    return "today" in _company_news_published_dates(doc, today=today)


def has_company_news_yesterday(doc=None, today=None):
    return "yesterday" in _company_news_published_dates(doc, today=today)


def has_company_news_today_or_yesterday(doc=None, today=None):
    """True when any company news headline was published since 24 h before the trade cutoff."""
    return bool(_company_news_published_dates(doc, today=today))


def has_recent_analyst_calls(doc=None, today=None, days=2):
    """True when any analyst call was published after the trade cutoff minus `days` days.

    days=0 means "today" (after the last traded date's 15:00).
    """
    items = (doc or {}).get("analyst_calls") or []
    if not isinstance(items, list):
        return False
    cutoff = today if isinstance(today, datetime) else last_trade_cutoff()
    oldest = cutoff - timedelta(days=days)
    for it in items:
        if not isinstance(it, dict):
            continue
        dt = _published_sort_dt(it.get("published"))
        if dt is not None and dt >= oldest:
            return True
    return False


def company_news_recency(doc=None, today=None):
    """Return 'today', 'yesterday', or '' for company-news icon highlight."""
    if has_company_news_today(doc, today=today):
        return "today"
    if has_company_news_yesterday(doc, today=today):
        return "yesterday"
    return ""


def is_from_breakout_scan_table(doc=None):
    """True when scrip_news scan_tables includes a breakout scan table."""
    tables = (doc or {}).get("scan_tables") or []
    if not isinstance(tables, list):
        tables = [tables] if tables else []
    return any(str(t).strip() in BREAKOUT_SCAN_TABLES for t in tables)


def news_icon_glyph(doc=None):
    """Return the source marker and signed sentiment/conviction score."""
    marker = "ℹ" if is_from_breakout_scan_table(doc) else "F"
    sentiment = str((doc or {}).get("overall_sentiment") or "").strip().lower()
    conviction = str((doc or {}).get("conviction") or "").strip().lower()
    conviction = {"med": "medium"}.get(conviction, conviction)
    strength = {"low": 1, "medium": 2, "high": 3}.get(conviction)
    if strength is None or sentiment not in {"bullish", "bearish"}:
        return marker
    score = strength if sentiment == "bullish" else -strength
    sign = "+" if score > 0 else "-"
    return f"{abs(score)}{sign}{marker}"


def _nonempty_articles(items):
    if not items:
        return False
    if not isinstance(items, list):
        return bool(str(items).strip())
    for it in items:
        if isinstance(it, dict):
            if str(it.get("title") or it.get("link") or "").strip():
                return True
        elif str(it or "").strip():
            return True
    return False


def _sectoral_for_sentiment(items):
    """Sectoral headlines are ignored unless there are at least 3."""
    items = items or []
    if not isinstance(items, list) or len(items) < MIN_SECTORAL_FOR_SENTIMENT:
        return []
    return items


def has_news_and_sentiment(doc):
    """True when scrip_news has sentiment and at least one scoring news item."""
    if not doc:
        return False
    sentiment = str(doc.get("overall_sentiment") or "").strip()
    if not sentiment:
        return False
    return (
        _nonempty_articles(doc.get("news"))
        or _nonempty_articles(_sectoral_for_sentiment(doc.get("sectoral_news")))
        or _nonempty_articles(doc.get("analyst_calls"))
    )


# No-impact discard labels (scan-news NO_IMPACT_RULES): stored as "<label>: ...".
# These are discarded but do NOT get the red ✗ icon.
_NO_IMPACT_DISCARD_LABELS = (
    "investor meet / call",
    "exchange timing / holiday",
    "commodity price",
    "chart / breakout list",
    "opinion / listicle",
    "routine filing / admin",
    "foreign listing / other company",
)


def is_move_or_tip_discard(item) -> bool:
    """True for a discarded headline that reports a finished price move or is a
    generic buy/sell call; False for no-impact discards (investor meet, foreign
    listing, opinion, filing, ...)."""
    if not isinstance(item, dict):
        return False
    dtype = str(item.get("discard_type") or "").strip().lower()
    if dtype:
        return dtype == "move_or_tip"
    reason = str(item.get("discard_reason") or item.get("reason") or "").strip().lower()
    if reason in ("tradingview", "chartbild"):  # chart page: not a move or a call
        return False
    return not any(reason.startswith(label + ":") for label in _NO_IMPACT_DISCARD_LABELS)


def has_discarded_today(doc=None, today=None):
    """True when a finished-move / generic buy-sell discarded headline was published
    after the last traded date's 15:00 cutoff (drives the red ✗ icon)."""
    cutoff = today if isinstance(today, datetime) else None
    for it in (doc or {}).get("discarded_news") or []:
        if not is_move_or_tip_discard(it):
            continue
        if _icon_recency(it.get("published"), cutoff) == "today":
            return True
    return False


def should_yellow_highlight(doc=None, today=None):
    """Yellow when company news was published today or yesterday."""
    return has_company_news_today_or_yesterday(doc, today=today)


def _trim_articles(items, n=10):
    out = []
    for it in _sort_articles_newest_first(items or [])[:n]:
        if not isinstance(it, dict):
            continue
        published = it.get("published") or ""
        out.append(
            {
                "title": it.get("title") or "",
                "link": it.get("link") or "",
                "sentiment": it.get("sentiment") or "",
                "source": it.get("source") or "",
                "impact_score": it.get("impact_score"),
                "published": published,
                "published_date": _fmt_published(published),
                "published_recency": _published_recency(published),
                "reason": it.get("discard_reason") or "",
                "discard_type": it.get("discard_type") or "",
            }
        )
    return out


def _public_doc(doc: dict) -> dict:
    news = _trim_articles(doc.get("news"), 10)
    sectoral_raw = doc.get("sectoral_news") or []
    sectoral = _trim_articles(_sectoral_for_sentiment(sectoral_raw), 6)
    analyst = _trim_articles(doc.get("analyst_calls"), 6)
    today_items = []
    for label, items in (("News", news), ("Sectoral", sectoral), ("Analyst", analyst)):
        for it in items:
            if it.get("published_recency") == "today":
                today_items.append({**it, "section": label})
    today_items = _sort_articles_newest_first(today_items)
    sentiment = doc.get("overall_sentiment") or "Neutral"
    # Thin sectoral-only rows must not stay Bullish/Bearish in the preview.
    if not news and not analyst and len(sectoral_raw) < MIN_SECTORAL_FOR_SENTIMENT:
        sentiment = "Neutral"
    return {
        "scrip": doc.get("scrip"),
        "industry": doc.get("industry") or "",
        "overall_sentiment": sentiment,
        "conviction": doc.get("conviction") or "Low",
        "scan_tables": doc.get("scan_tables") or [],
        "insertion_date": _fmt_dt(doc.get("insertion_date")),
        "updated_at": _fmt_dt(doc.get("updated_at")),
        "today_news": today_items,
        "news": news,
        "sectoral_news": sectoral,
        "analyst_calls": analyst,
        # Finished move / tip headlines (not scored): popup + discarded icon.
        "discarded_news": _trim_articles(doc.get("discarded_news"), 10),
    }


def is_grey_icon(doc):
    """True when the news icon shows the grey background (same rules as _icon_strip_page):
    company news yesterday or an analyst call in the last 2 days, nothing today, not discarded."""
    if not doc:
        return False
    news_recency = company_news_recency(doc)
    analyst_today = has_recent_analyst_calls(doc, days=0)
    if has_discarded_today(doc) and news_recency != "today" and not analyst_today:
        return False
    has_analyst = has_recent_analyst_calls(doc)
    if not has_news_and_sentiment(doc) and not should_yellow_highlight(doc) and not has_analyst:
        return False
    if news_recency == "today" or analyst_today:
        return False
    return news_recency == "yesterday" or has_analyst


def grey_icon_scrips():
    """Upper-case scrips whose news icon currently has the grey background."""
    return {scrip for scrip, doc in load_news_map().items() if is_grey_icon(doc)}


def _icon_strip_page(scrips, news_map, height, sort_button_container=None):
    icons = []
    for scrip in scrips:
        esc = (
            str(scrip)
            .replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace('"', "&quot;")
        )
        doc = news_map.get(scrip)
        has_analyst = bool(doc) and has_recent_analyst_calls(doc)
        news_recency = company_news_recency(doc) if doc else ""
        analyst_today = bool(doc) and has_recent_analyst_calls(doc, days=0)
        # Discarded (no impact / finished move / tip) after the cutoff: the usual
        # bullish/bearish icon, struck through in red with a red ✗, no background,
        # unless company news or an analyst call after the cutoff supersedes it.
        discarded_mark = (
            bool(doc)
            and has_discarded_today(doc)
            and news_recency != "today"
            and not analyst_today
        )
        if discarded_mark:
            d_sent = str(doc.get("overall_sentiment") or "").strip().lower()
            d_cls = " bull" if d_sent == "bullish" else (" bear" if d_sent == "bearish" else "")
            d_score = ""
            if d_sent in ("bullish", "bearish") and doc.get("conviction"):
                d_score = f" · {d_sent.title()} {str(doc.get('conviction')).strip().title()} conviction"
            title = (
                f"{esc} · discarded news only (no impact / move already happened / "
                f"stock tip; not scored){d_score}"
            )
            icons.append(
                f'<div class="nws-ico discarded{d_cls}" data-scrip="{esc}" title="{title}">'
                f'<span class="g">{news_icon_glyph(doc)}</span><span class="x">✗</span></div>'
            )
            continue
        if not doc or (not has_news_and_sentiment(doc) and not should_yellow_highlight(doc) and not has_analyst):
            icons.append(f'<div class="nws-ico empty" data-scrip="{esc}"></div>')
            continue
        # Purple: company news or analyst call today.
        # Grey: company news yesterday or analyst call in the last 2 days.
        if news_recency == "today" or analyst_today:
            recency = "today"
        elif news_recency == "yesterday" or has_analyst:
            recency = "recent"
        else:
            recency = ""
        glyph = news_icon_glyph(doc)
        from_breakout = is_from_breakout_scan_table(doc)
        sent = str((doc or {}).get("overall_sentiment") or "").strip().lower()
        sent_cls = " bull" if sent == "bullish" else (" bear" if sent == "bearish" else "")
        source = "breakout scan" if from_breakout else "futures / non-breakout"
        sentiment = str((doc or {}).get("overall_sentiment") or "").strip().title()
        conviction = str((doc or {}).get("conviction") or "").strip().title()
        score_detail = f" · {sentiment} {conviction} conviction" if sentiment and conviction else ""
        if recency == "today" and analyst_today:
            cls = "nws-ico recent-analyst" + sent_cls  # yellow: analyst call today
        elif recency == "today":
            cls = "nws-ico recent-today" + sent_cls
        elif recency == "recent":
            cls = "nws-ico recent-grey" + sent_cls
        else:
            cls = "nws-ico" + sent_cls
        title = f"{esc} news · {source}{score_detail}"
        if news_recency:
            title += f" · company news {news_recency}"
        if analyst_today:
            title += " · analyst call today"
        elif has_analyst:
            title += " · analyst calls (last 2 days)"
        icons.append(f'<div class="{cls}" data-scrip="{esc}" title="{title}">{glyph}</div>')
    icons_html = "".join(icons)
    payload = json.dumps({"news": news_map})
    h = int(height)
    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8">
<style>
  html,body{{margin:0;padding:0;background:transparent;overflow:clip;height:100%;width:100%;
    overscroll-behavior:none;touch-action:none;}}
  .pad{{height:{_HEADER_H}px;flex:0 0 {_HEADER_H}px;}}
  .list{{height:{max(h - _HEADER_H, 40)}px;overflow:clip;overscroll-behavior:none;touch-action:none;}}
  .track{{will-change:transform;}}
  .nws-ico{{height:{_ROW_H}px;line-height:{_ROW_H}px;text-align:center;cursor:pointer;
    font-size:11px;color:#1d4ed8;user-select:none;white-space:nowrap;}}
  .nws-ico.empty{{cursor:default;}}
  .nws-ico.bull{{color:#16A34A;font-weight:700;text-shadow:0 0 3px #4ADE80;}}
  .nws-ico.bear{{color:#FF073A;font-weight:700;text-shadow:0 0 6px #FF073A;}}
  .nws-ico:hover{{background:#dbeafe;border-radius:4px;}}
  .nws-ico.empty:hover{{background:transparent;}}
  .nws-ico.recent-today{{background:{ORANGE_BG};border-radius:4px;font-weight:700;
    box-shadow:inset 0 0 0 1px #fb923c;}}
  .nws-ico.recent-today:hover{{background:#fdba74;}}
  .nws-ico.recent-analyst{{background:{YELLOW_BG};border-radius:4px;font-weight:700;
    box-shadow:inset 0 0 0 1px #eab308;}}
  .nws-ico.recent-analyst:hover{{background:#fde047;}}
  .nws-ico.recent-grey{{background:{GREY_BG};border-radius:4px;font-weight:700;
    box-shadow:inset 0 0 0 1px #9ca3af;}}
  .nws-ico.recent-grey:hover{{background:#d1d5db;}}
  .nws-ico.discarded,.nws-ico.discarded:hover{{background:transparent;}}
  .nws-ico.discarded .g{{text-decoration:line-through;text-decoration-color:#DC2626;
    text-decoration-thickness:2px;}}
  .nws-ico.discarded .x{{color:#DC2626;font-weight:700;margin-left:1px;text-shadow:none;}}
</style></head>
<body>
<div class="pad"></div>
<div class="list"><div class="track">{icons_html}</div></div>
<script>
(function() {{
  const cfg = {payload};
  const sortButtonContainer = {json.dumps(sort_button_container or "")};
  const P = window.parent.document;
  if (!P.getElementById('news-preview-layout-style')) {{
    const style = P.createElement('style');
    style.id = 'news-preview-layout-style';
    style.textContent = `
      div[data-testid="stHorizontalBlock"] {{ column-gap: 0.5rem; }}
      div[data-testid="stElementContainer"]:has([class*="st-key-news-sort-control-"]) {{ display:none !important; }}
      div[class*="st-key-news-sort-control-"] {{
        position:absolute !important; left:-10000px !important; width:0 !important;
        height:0 !important; overflow:hidden !important; margin:0 !important; padding:0 !important;
      }}
    `;
    P.head.appendChild(style);
  }}
  let pop = P.getElementById('scrip-news-pop');
  if (!pop) {{
    pop = P.createElement('div');
    pop.id = 'scrip-news-pop';
    pop.style.cssText = 'display:none;position:fixed;z-index:2147483646;width:460px;max-height:74vh;overflow:auto;'
      + 'background:#0f172a;color:#e2e8f0;border-radius:8px;box-shadow:0 12px 40px rgba(0,0,0,.45);'
      + 'padding:12px 14px;font:13px/1.4 sans-serif;';
    P.body.appendChild(pop);
  }}
  function esc(s) {{
    return String(s||'').replace(/[&<>"]/g, function(c) {{
      return {{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}}[c];
    }});
  }}
  function listHtml(items, emptyText, highlightDates) {{
    if (!items || !items.length) return '<p style="color:#94a3b8">' + emptyText + '</p>';
    return '<ul style="margin:4px 0 12px;padding-left:0;list-style:none">' + items.map(function(it) {{
      const t = esc(it.title);
      const href = it.link ? '<a href="' + esc(it.link) + '" target="_blank" rel="noopener" style="color:#93c5fd">' + t + '</a>' : t;
      const imp = it.impact_score != null ? ' · impact ' + it.impact_score : '';
      const dt = esc(it.published_date || '');
      const datePart = dt ? '<span style="color:#64748b;margin-right:6px;font-weight:600">' + dt + '</span>' : '';
      let rowStyle = 'margin:4px 0;padding:6px 8px;border-radius:4px;';
      if (highlightDates) {{
        if (it.published_recency === 'today') rowStyle += 'background:{PURPLE_BG};';
        else if (it.published_recency === 'yesterday') rowStyle += 'background:{YELLOW_BG};';
      }}
      const sec = it.section ? '<span style="padding:0 6px;border-radius:8px;background:#334155;color:#e2e8f0;margin-right:6px;font-size:11px">' + esc(it.section) + '</span>' : '';
      return '<li style="' + rowStyle + '">' + sec + datePart + href + ' <span style="color:#94a3b8">(' + esc(it.sentiment) + ' · ' + esc(it.source) + imp + ')</span></li>';
    }}).join('') + '</ul>';
  }}
  function render(scrip) {{
    const d = cfg.news[scrip];
    if (!d) {{
      pop.innerHTML = '<div style="font-size:15px;font-weight:700;color:#fff">' + esc(scrip) + '</div>'
        + '<p style="color:#94a3b8">No saved news. Run skill scan-news-conviction.</p>';
      return;
    }}
    pop.innerHTML =
      '<div style="font-size:15px;font-weight:700;color:#fff">' + esc(d.scrip) + '</div>'
      + '<div style="margin:8px 0">'
      + '<span style="padding:2px 8px;border-radius:10px;background:#1e3a5f;margin-right:6px">Sentiment: ' + esc(d.overall_sentiment) + '</span>'
      + '<span style="padding:2px 8px;border-radius:10px;background:#3b2f1a">Conviction: ' + esc(d.conviction) + '</span></div>'
      + '<div style="color:#94a3b8;margin-bottom:8px">' + esc(d.industry)
      + (d.scan_tables && d.scan_tables.length ? ' · ' + esc(d.scan_tables.join(', ')) : '')
      + '<br>Inserted ' + esc(d.insertion_date) + ' · Updated ' + esc(d.updated_at) + '</div>'
      + (d.today_news && d.today_news.length
          ? '<strong style="color:#c084fc">Today</strong>' + listHtml(d.today_news, '', true)
          : '')
      + '<strong>News</strong>' + listHtml(d.news, 'No company news', true)
      + '<strong>Sectoral</strong>' + listHtml(d.sectoral_news, 'No sector news', false)
      + '<strong>Analyst calls</strong>' + listHtml(d.analyst_calls, 'No analyst items', true)
      + (d.discarded_news && d.discarded_news.length
          ? '<strong style="color:#f87171">Discarded (no impact / move already happened / tip; not scored)</strong>'
            + listHtml(d.discarded_news, '', true)
          : '');
  }}
  function place(el) {{
    const frame = window.frameElement;
    const r = el.getBoundingClientRect();
    let left = r.right - 2, top = r.top;
    if (frame) {{
      const fr = frame.getBoundingClientRect();
      left = fr.left + r.right - 2;
      top = fr.top + r.top;
    }}
    const vw = window.parent.innerWidth, vh = window.parent.innerHeight;
    if (left + 460 > vw - 8) left = Math.max(8, vw - 468);
    if (top + 300 > vh - 8) top = Math.max(8, vh - 308);
    pop.style.left = left + 'px';
    pop.style.top = top + 'px';
    pop.style.display = 'block';
  }}
  let hideT = null;
  function hideNow() {{
    if (pop.dataset.over === '1') return;
    pop.style.display = 'none';
  }}
  function hideSoon() {{
    clearTimeout(hideT);
    hideT = setTimeout(hideNow, 400);
  }}
  function show(el) {{
    const scrip = el.getAttribute('data-scrip');
    if (!scrip) return;
    clearTimeout(hideT);
    render(scrip);
    place(el);
  }}
  pop.onmouseenter = function() {{
    pop.dataset.over = '1';
    clearTimeout(hideT);
  }};
  pop.onmouseleave = function() {{
    pop.dataset.over = '0';
    hideSoon();
  }};
  document.querySelectorAll('.nws-ico[data-scrip]').forEach(function(el) {{
    el.addEventListener('mouseenter', function() {{ show(el); }});
    el.addEventListener('mouseleave', hideSoon);
  }});
  if (!P._scripNewsDocClick) {{
    P._scripNewsDocClick = true;
    P.addEventListener('click', function(e) {{
      if (pop.contains(e.target)) return;
      pop.dataset.over = '0';
      pop.style.display = 'none';
    }});
  }}

  const track = document.querySelector('.track');
  const list = document.querySelector('.list');
  const pad = document.querySelector('.pad');
  let scroller = null;
  let df = null;
  function applyY(y) {{
    if (track) track.style.transform = 'translateY(' + (-(y || 0)) + 'px)';
  }}
  function syncIconOrder(root) {{
    if (!track || !root) return;
    const now = Date.now();
    if (track._lastSortSync && now - track._lastSortSync < 120) return;
    track._lastSortSync = now;
    const grid = root.querySelector('[role="grid"]');
    if (!grid) return;
    const headers = Array.from(grid.querySelectorAll('[role="columnheader"]'));
    const scripHeader = headers.find(function(cell) {{
      return cell.textContent.trim().toLowerCase() === 'scrip';
    }});
    if (!scripHeader) return;
    const scripColumn = scripHeader.getAttribute('aria-colindex');
    const rows = Array.from(grid.querySelectorAll('[role="row"][aria-rowindex]'));
    const rowScrips = rows.map(function(row) {{
      const cell = row.querySelector('[role="gridcell"][aria-colindex="' + scripColumn + '"]');
      return [Number(row.getAttribute('aria-rowindex')) - 2, cell && cell.textContent.trim().toUpperCase()];
    }});
    const signature = JSON.stringify(rowScrips);
    if (track._gridSortSignature === signature) return;
    track._gridSortSignature = signature;
    const icons = Array.from(track.children);
    const iconByScrip = new Map(icons.map(function(icon) {{
      return [(icon.getAttribute('data-scrip') || '').trim().toUpperCase(), icon];
    }}));
    const slots = new Array(icons.length);
    const assigned = new Set();
    rowScrips.forEach(function(item) {{
      const displayIndex = item[0];
      if (displayIndex < 0 || displayIndex >= slots.length) return;
      const scrip = item[1];
      const icon = scrip && iconByScrip.get(scrip);
      if (!icon) return;
      slots[displayIndex] = icon;
      assigned.add(icon);
    }});
    if (!assigned.size) return;
    const remaining = icons.filter(function(icon) {{ return !assigned.has(icon); }});
    for (let i = 0, next = 0; i < slots.length; i++) {{
      if (!slots[i]) slots[i] = remaining[next++];
    }}
    slots.forEach(function(icon) {{ if (icon) track.appendChild(icon); }});
  }}
  function pinLocal() {{
    document.documentElement.scrollTop = 0;
    document.body.scrollTop = 0;
    if (list) list.scrollTop = 0;
  }}
  function fitIconColumn() {{
    const frame = window.frameElement;
    const iconCol = frame && frame.closest('[data-testid="stColumn"]');
    const row = iconCol && iconCol.parentElement;
    if (!row || row.getAttribute('data-testid') !== 'stHorizontalBlock') return;
    const cols = Array.from(row.children).filter(function(el) {{
      return el.getAttribute('data-testid') === 'stColumn';
    }});
    const iconIndex = cols.indexOf(iconCol);
    const tableCol = cols[iconIndex + 1];
    if (!tableCol) return;
    // A fixed compact strip avoids a large blank gutter in wide 1–2 column
    // reports, while keeping the signed marker readable in 4+ column reports.
    iconCol.style.flex = '0 0 28px';
    iconCol.style.width = '28px';
    iconCol.style.minWidth = '28px';
    tableCol.style.flex = '1 1 0%';
    tableCol.style.minWidth = '0';
  }}
  function isVisible(el) {{
    if (!el || !el.isConnected) return false;
    const cs = P.defaultView.getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || el.offsetHeight < 20) return false;
    const r = el.getBoundingClientRect();
    return r.height >= 20 && r.width >= 20;
  }}
  function pickRightOf(frame, grids) {{
    const fr = frame.getBoundingClientRect();
    let best = null, bestScore = 1e12;
    for (let i = 0; i < grids.length; i++) {{
      const el = grids[i];
      if (!isVisible(el)) continue;
      const r = el.getBoundingClientRect();
      const dy = r.top - fr.top;
      if (dy > 48 || dy < -80) continue;
      let dx = r.left - fr.right;
      if (dx < -12) continue;
      const score = Math.abs(dy) * 12 + dx;
      if (score < bestScore) {{ best = el; bestScore = score; }}
    }}
    return best;
  }}
  function locateGrid() {{
    const frame = window.frameElement;
    if (!frame) return null;
    let col = frame.parentElement;
    for (let i = 0; i < 24 && col; i++) {{
      const tid = col.getAttribute && col.getAttribute('data-testid');
      if (tid === 'stColumn') {{
        const row = col.parentElement;
        if (row) {{
          const hit = pickRightOf(frame, row.querySelectorAll('[data-testid="stDataFrame"]'));
          if (hit) return hit;
        }}
        break;
      }}
      col = col.parentElement;
    }}
    return pickRightOf(frame, P.querySelectorAll('[data-testid="stDataFrame"]'));
  }}
  function findScroller(root) {{
    if (!root) return null;
    const named = root.querySelector('.dvn-scroller')
      || root.querySelector('[class*="dvn-scroller"]')
      || root.querySelector('[class*="gdg-"][class*="scroll"]');
    if (named && named.scrollHeight - named.clientHeight >= 0) return named;
    const nodes = root.querySelectorAll('div');
    let best = null, bestDelta = 0;
    for (let i = 0; i < nodes.length; i++) {{
      const n = nodes[i];
      const delta = n.scrollHeight - n.clientHeight;
      if (delta < 8 || n.clientHeight < 24) continue;
      const oy = P.defaultView.getComputedStyle(n).overflowY;
      if (oy !== 'auto' && oy !== 'scroll' && oy !== 'overlay') continue;
      if (delta > bestDelta) {{ best = n; bestDelta = delta; }}
    }}
    return best;
  }}
  function syncMetrics(root, s) {{
    if (!root || !s || !pad) return;
    const headerH = Math.round(s.getBoundingClientRect().top - root.getBoundingClientRect().top);
    if (headerH >= 20 && headerH <= 120 && pad._h !== headerH) {{
      pad._h = headerH;
      pad.style.height = headerH + 'px';
      pad.style.flexBasis = headerH + 'px';
      if (list) list.style.height = Math.max({h} - headerH, 40) + 'px';
    }}
    const cell = s.querySelector('[role="gridcell"]');
    let rowH = { _ROW_H };
    if (cell) {{
      const ch = cell.getBoundingClientRect().height;
      if (ch >= 20 && ch <= 64) rowH = Math.round(ch);
    }}
    if (track && track._rh !== rowH) {{
      track._rh = rowH;
      document.querySelectorAll('.nws-ico').forEach(function(el) {{
        el.style.height = rowH + 'px';
        el.style.lineHeight = rowH + 'px';
      }});
    }}
  }}
  function resolve() {{
    const next = locateGrid();
    if (next !== df) {{
      df = next;
      scroller = findScroller(df);
      if (df && sortButtonContainer && !df._newsSortHeaderBound) {{
        df._newsSortHeaderBound = true;
        df.addEventListener('click', sortFromIndexHeader, true);
      }}
      if (scroller && !scroller._nwsListen) {{
        scroller._nwsListen = true;
        scroller.addEventListener('scroll', function() {{ applyY(scroller.scrollTop); }}, {{passive: true}});
      }}
    }} else if (df && (!scroller || !scroller.isConnected)) {{
      scroller = findScroller(df);
    }}
    return scroller;
  }}
  function sync() {{
    pinLocal();
    fitIconColumn();
    const s = resolve();
    if (s) {{
      syncMetrics(df, s);
      syncIconOrder(df);
      applyY(s.scrollTop);
    }}
  }}
  function sortFromIndexHeader(e) {{
    if (!sortButtonContainer) return;
    const root = e.currentTarget;
    if (!root || !root.contains(e.target)) return;
    const canvas = root.querySelector('canvas');
    const rect = (canvas || root).getBoundingClientRect();
    // The first column is the chart index. Its header click controls the
    // Python sort so the dataframe and the adjacent news strip move together.
    if (e.clientX < rect.left || e.clientX > rect.left + 48 ||
        e.clientY < rect.top || e.clientY > rect.top + 42) return;
    const host = P.querySelector('[class~="' + sortButtonContainer + '"]');
    const button = host && host.querySelector('button');
    if (!button) return;
    e.preventDefault();
    e.stopImmediatePropagation();
    button.click();
  }}
  document.addEventListener('wheel', function(e) {{
    e.preventDefault();
    e.stopPropagation();
    pinLocal();
    const s = resolve();
    if (!s) return;
    s.scrollTop += e.deltaY;
    applyY(s.scrollTop);
  }}, {{passive: false}});
  document.addEventListener('touchmove', function(e) {{ e.preventDefault(); }}, {{passive: false}});
  (function tick() {{
    sync();
    requestAnimationFrame(tick);
  }})();
}})();
</script>
</body></html>"""


def display_dataframe(
    st_mod,
    data,
    height=110,
    column_order=None,
    column_config=None,
    use_container_width=True,
    news_widget_id=None,
):
    import chart_preview as chart_preview

    if news_widget_id and is_enabled():
        state_key, button_key, container_key = _news_sort_keys(news_widget_id)
        direction = st_mod.session_state.get(state_key)
        with st_mod.container(key=container_key):
            if st_mod.button(
                " ",
                key=button_key,
                type="tertiary",
                help="Sort by news conviction",
            ):
                st_mod.session_state[state_key] = "asc" if direction in {None, "desc"} else "desc"
                st_mod.rerun()

    news_map = load_news_map()
    scrips = _scrip_list(data) if is_enabled() else []
    table_news = {
        s: news_map[s]
        for s in scrips
        if s in news_map
        and (
            has_news_and_sentiment(news_map[s])
            or should_yellow_highlight(news_map[s])
            or has_discarded_today(news_map[s])
        )
    } if scrips else {}
    if not is_enabled():
        chart_preview.display_dataframe(
            st_mod,
            data,
            height=height,
            column_order=column_order,
            column_config=column_config,
            use_container_width=use_container_width,
        )
        return

    # The previous 5% allocation clipped the new signed glyphs (e.g. ℹ+3)
    # inside narrow report columns. Reserve a readable strip in every widget.
    left, right = st_mod.columns([0.14, 0.86], gap="small")
    with left:
        _, _, container_key = _news_sort_keys(news_widget_id) if news_widget_id else (None, None, None)
        sort_button_container = f"st-key-{container_key}" if container_key else None
        page = _icon_strip_page(scrips, table_news, height, sort_button_container=sort_button_container)
        components.html(page, height=int(height), scrolling=False)
    with right:
        chart_preview.display_dataframe(
            st_mod,
            data,
            height=height,
            column_order=column_order,
            column_config=column_config,
            use_container_width=use_container_width,
        )

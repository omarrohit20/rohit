# Create a streamlit app that shows the mongodb data
from datetime import datetime, timedelta
import inspect
import re
import time
import pandas as pd
import numpy as np
import pymongo
import streamlit as st
from pymongo import MongoClient
import chart_preview as _chart_preview
import news_preview as _news_preview

connection = MongoClient(
    'localhost',
    27017,
    serverSelectionTimeoutMS=2500,
    maxPoolSize=16,
)
dbcl = connection.chartlink
dbnse = connection.Nsedata

# In-process TTL cache for Mongo counts / scrip sets (avoids per-row DB hits
# and Streamlit cache hashing of entire dataframe rows).
_LOOKUP_TTL = 15.0
_LOOKUPS = {}


def _lookup(key, builder):
    now = time.time()
    hit = _LOOKUPS.get(key)
    if hit and (now - hit[0]) < _LOOKUP_TTL:
        return hit[1]
    val = builder()
    _LOOKUPS[key] = (now, val)
    return val


def _cnt(coll_name, regex):
    def _b():
        try:
            return dbcl[coll_name].count_documents({'systemtime': {'$regex': regex}})
        except Exception:
            return 0
    return _lookup(('c', coll_name, regex), _b)


def _estimated_len(coll_name):
    def _b():
        try:
            return dbcl[coll_name].estimated_document_count()
        except Exception:
            return 0
    return _lookup(('n', coll_name), _b)


def _scrips(coll_name, regex=None, extra=None):
    def _b():
        q = {}
        if regex:
            q['systemtime'] = {'$regex': regex}
        if extra:
            q.update(extra)
        try:
            return frozenset(
                d['scrip']
                for d in dbcl[coll_name].find(q, {'scrip': 1, '_id': 0})
                if d.get('scrip')
            )
        except Exception:
            return frozenset()
    extra_key = None
    if extra:
        extra_key = tuple(sorted((k, str(v)) for k, v in extra.items()))
    return _lookup(('s', coll_name, regex, extra_key), _b)


def _has_scrip(coll_name, scrip, regex=None, extra=None):
    if not scrip:
        return False
    return scrip in _scrips(coll_name, regex, extra)


def _mvb_filtered_lens(kind):
    """Cached row counts for morning-volume-breakout buy/sell subsets."""
    def _b():
        df = getdf(f'morning-volume-breakout-{kind}')
        if df is None or getattr(df, 'empty', True) or 'systemtime' not in df.columns:
            n = 0 if df is None else len(df)
            return n, n
        st = df['systemtime'].astype(str)
        buy_df = df[
            (~st.str.contains('09:2', case=False, regex=True, na=False)) &
            (~st.str.contains('09:5', case=False, regex=True, na=False)) &
            (~st.str.contains('10:', case=False, regex=True, na=False)) &
            (~st.str.contains('11:', case=False, regex=True, na=False))
        ]
        buy_df_2 = df[~st.str.contains('09:2', case=False, regex=True, na=False)]
        return len(buy_df), len(buy_df_2)
    return _lookup(('mvb_lens', kind), _b)


def _chartlink_names():
    def _b():
        try:
            return set(dbcl.list_collection_names())
        except Exception:
            return set()
    return _lookup('cl_names', _b)

PAGE_MODULE_CACHE = {}

# Global collection filter
selected_collection = None

column_config_default={
    "scrip": "scrip",
    "PCT_day_change": st.column_config.NumberColumn(
            "Dch",
            format="%.2f"),
    "systemtime": "systemtime",
    "industry": "industry",
    "mlData": "mlData",
    "PCT_change": st.column_config.NumberColumn(
            "PCT_change",
            format="%.2f"),
    "PCT_day_change_pre1": st.column_config.NumberColumn(
            "PCT_day_change_pre1",
            format="%.2f"),
    "PCT_day_change_pre2":  st.column_config.NumberColumn(
            "PCT_day_change_pre2",
            format="%.2f"),
    "highTail":  st.column_config.NumberColumn(
            "highTail",
            format="%.2f"),
    "lowTail":  st.column_config.NumberColumn(
            "lowTail",
            format="%.2f"),
    "year5HighChange":  st.column_config.NumberColumn(
            "year5HighChange",
            format="%.2f"),
    "yearHighChange":  st.column_config.NumberColumn(
            "yearHighChange",
            format="%.2f"),
    "yearLowChange":  st.column_config.NumberColumn(
            "yearLowChange",
            format="%.2f"),
    "month3HighChange":  st.column_config.NumberColumn(
            "month3HighChange",
            format="%.2f"),
    "month3LowChange":  st.column_config.NumberColumn(
            "month3LowChange",
            format="%.2f"),
    "monthHighChange":  st.column_config.NumberColumn(
            "monthHighChange",
            format="%.2f"),
    "monthLowChange":  st.column_config.NumberColumn(
            "monthLowChange",
            format="%.2f"),
    "week2HighChange":  st.column_config.NumberColumn(
            "week2HighChange",
            format="%.2f"),
    "week2LowChange":  st.column_config.NumberColumn(
            "week2LowChange",
            format="%.2f"),
    "weekHighChange":  st.column_config.NumberColumn(
            "weekHighChange",
            format="%.2f"),
    "weekLowChange":  st.column_config.NumberColumn(
            "weekLowChange",
            format="%.2f"),
    "forecast_day_PCT10_change":  st.column_config.NumberColumn(
            "f10ch",
            format="%.2f"),
    "forecast_day_PCT7_change":  st.column_config.NumberColumn(
            "forecast_day_PCT7_change",
            format="%.2f"),
    "forecast_day_PCT5_change":  st.column_config.NumberColumn(
            "forecast_day_PCT5_change",
            format="%.2f"),
    "filter5": "filter5",
    "filter": "filter",
    "filter3": "filter3",
    "processor": "processor"
}

column_config_ml={
    "scrip": "scrip",
    "PCT_day_change": st.column_config.NumberColumn(
            "Dch",
            format="%.2f"),
    "industry": "industry",
    "PCT_change": st.column_config.NumberColumn(
            "PCT_change",
            format="%.2f"),
    "PCT_day_change_pre1": st.column_config.NumberColumn(
            "PCT_day_change_pre1",
            format="%.2f"),
    "PCT_day_change_pre2":  st.column_config.NumberColumn(
            "PCT_day_change_pre2",
            format="%.2f"),
    "highTail":  st.column_config.NumberColumn(
            "highTail",
            format="%.2f"),
    "lowTail":  st.column_config.NumberColumn(
            "lowTail",
            format="%.2f"),
    "kNeighboursValue_reg":  st.column_config.NumberColumn(
            "kNeighboursValue_reg",
            format="%.2f"),
    "mlpValue_reg":  st.column_config.NumberColumn(
            "mlpValue_reg",
            format="%.2f"),
    "kNeighboursValue_reg_merged":  st.column_config.NumberColumn(
            "kNeighboursValue_reg_merged",
            format="%.2f"),
    "mlpValue_reg_merged":  st.column_config.NumberColumn(
            "mlpValue_reg_merged",
            format="%.2f"),
    "year5HighChange":  st.column_config.NumberColumn(
            "year5HighChange",
            format="%.2f"),
    "yearHighChange":  st.column_config.NumberColumn(
            "yearHighChange",
            format="%.2f"),
    "yearLowChange":  st.column_config.NumberColumn(
            "yearLowChange",
            format="%.2f"),
    "month3HighChange":  st.column_config.NumberColumn(
            "month3HighChange",
            format="%.2f"),
    "month3LowChange":  st.column_config.NumberColumn(
            "month3LowChange",
            format="%.2f"),
    "monthHighChange":  st.column_config.NumberColumn(
            "monthHighChange",
            format="%.2f"),
    "monthLowChange":  st.column_config.NumberColumn(
            "monthLowChange",
            format="%.2f"),
    "week2HighChange":  st.column_config.NumberColumn(
            "week2HighChange",
            format="%.2f"),
    "week2LowChange":  st.column_config.NumberColumn(
            "week2LowChange",
            format="%.2f"),
    "weekHighChange":  st.column_config.NumberColumn(
            "weekHighChange",
            format="%.2f"),
    "weekLowChange":  st.column_config.NumberColumn(
            "weekLowChange",
            format="%.2f"),
    "forecast_day_PCT10_change":  st.column_config.NumberColumn(
            "f10ch",
            format="%.2f"),
    "forecast_day_PCT7_change":  st.column_config.NumberColumn(
            "forecast_day_PCT7_change",
            format="%.2f"),
    "forecast_day_PCT5_change":  st.column_config.NumberColumn(
            "forecast_day_PCT5_change",
            format="%.2f"),
    "filter5": "filter5",
    "filter": "filter",
    "filter3": "filter3"
}

column_config_sandlterm={
    "scrip": "scrip",
    "industry": "industry",
    "date": "date",
    "close": st.column_config.NumberColumn(
            "close",
            format="%.2f"),
    "year5HighChange":  st.column_config.NumberColumn(
            "year5HighChange",
            format="%.2f"),
    "year2HighChange":  st.column_config.NumberColumn(
            "year2HighChange",
            format="%.2f"),
    "yearHighChange":  st.column_config.NumberColumn(
            "yearHighChange",
            format="%.2f"),
    "month3HighChange":  st.column_config.NumberColumn(
            "month3HighChange",
            format="%.2f"),
    "monthHighChange":  st.column_config.NumberColumn(
            "monthHighChange",
            format="%.2f"),
    "week2HighChange":  st.column_config.NumberColumn(
            "week2HighChange",
            format="%.2f"),
    "weekHighChange":  st.column_config.NumberColumn(
            "weekHighChange",
            format="%.2f"),
    "year5LowChange":  st.column_config.NumberColumn(
            "year5LowChange",
            format="%.2f"),    
    "year2LowChange":  st.column_config.NumberColumn(
            "year2LowChange",
            format="%.2f"),
    "yearLowChange":  st.column_config.NumberColumn(
            "yearLowChange",
            format="%.2f"),
    "month3LowChange":  st.column_config.NumberColumn(
            "month3LowChange",
            format="%.2f"),
    "monthLowChange":  st.column_config.NumberColumn(
            "monthLowChange",
            format="%.2f"),
    "week2LowChange":  st.column_config.NumberColumn(
            "week2LowChange",
            format="%.2f"),
    "weekLowChange":  st.column_config.NumberColumn(
            "weekLowChange",
            format="%.2f"),
    "PCT_day_change": st.column_config.NumberColumn(
            "Dch",
            format="%.2f"),
    "PCT_change": st.column_config.NumberColumn(
            "PCT_change",
            format="%.2f"),
}

column_config_result={
    "scrip": "scrip",
    "PCT_day_change": st.column_config.NumberColumn(
            "Dch",
            format="%.2f"),
    "industry": "industry",
    "PCT_change": st.column_config.NumberColumn(
            "PCT_change",
            format="%.2f"),
    "PCT_day_change_pre1": st.column_config.NumberColumn(
            "PCT_day_change_pre1",
            format="%.2f"),
    "PCT_day_change_pre2":  st.column_config.NumberColumn(
            "PCT_day_change_pre2",
            format="%.2f"),
    "highTail":  st.column_config.NumberColumn(
            "highTail",
            format="%.2f"),
    "lowTail":  st.column_config.NumberColumn(
            "lowTail",
            format="%.2f"),
    "kNeighboursValue_reg":  st.column_config.NumberColumn(
            "kNeighboursValue_reg",
            format="%.2f"),
    "mlpValue_reg":  st.column_config.NumberColumn(
            "mlpValue_reg",
            format="%.2f"),
    "kNeighboursValue_reg_other":  st.column_config.NumberColumn(
            "kNeighboursValue_reg_other",
            format="%.2f"),
    "mlpValue_reg_other":  st.column_config.NumberColumn(
            "mlpValue_reg_other",
            format="%.2f"),
    "year5HighChange":  st.column_config.NumberColumn(
            "year5HighChange",
            format="%.2f"),
    "yearHighChange":  st.column_config.NumberColumn(
            "yearHighChange",
            format="%.2f"),
    "yearLowChange":  st.column_config.NumberColumn(
            "yearLowChange",
            format="%.2f"),
    "month3HighChange":  st.column_config.NumberColumn(
            "month3HighChange",
            format="%.2f"),
    "month3LowChange":  st.column_config.NumberColumn(
            "month3LowChange",
            format="%.2f"),
    "monthHighChange":  st.column_config.NumberColumn(
            "monthHighChange",
            format="%.2f"),
    "monthLowChange":  st.column_config.NumberColumn(
            "monthLowChange",
            format="%.2f"),
    "week2HighChange":  st.column_config.NumberColumn(
            "week2HighChange",
            format="%.2f"),
    "week2LowChange":  st.column_config.NumberColumn(
            "week2LowChange",
            format="%.2f"),
    "weekHighChange":  st.column_config.NumberColumn(
            "weekHighChange",
            format="%.2f"),
    "weekLowChange":  st.column_config.NumberColumn(
            "weekLowChange",
            format="%.2f"),
    "forecast_day_PCT10_change":  st.column_config.NumberColumn(
            "f10ch",
            format="%.2f"),
    "forecast_day_PCT7_change":  st.column_config.NumberColumn(
            "forecast_day_PCT7_change",
            format="%.2f"),
    "forecast_day_PCT5_change":  st.column_config.NumberColumn(
            "forecast_day_PCT5_change",
            format="%.2f"),
    "filter5": "filter5",
    "filter": "filter",
    "filter3": "filter3",
    "intradaytech": "intradaytech",
    "index": "index"
}

column_config_merged={
    "scrip": "scrip",
    "PCT_day_change": st.column_config.NumberColumn(
            "Dch",
            format="%.2f"),
    "systemtime": "systemtime",
    "industry": "industry",
    "mlData": "mlData",
    "PCT_change": st.column_config.NumberColumn(
            "PCT_change",
            format="%.2f"),
    "PCT_day_change_pre1": st.column_config.NumberColumn(
            "PCT_day_change_pre1",
            format="%.2f"),
    "PCT_day_change_pre2":  st.column_config.NumberColumn(
            "PCT_day_change_pre2",
            format="%.2f"),
    "highTail":  st.column_config.NumberColumn(
            "highTail",
            format="%.2f"),
    "lowTail":  st.column_config.NumberColumn(
            "lowTail",
            format="%.2f"),
    "year5HighChange":  st.column_config.NumberColumn(
            "year5HighChange",
            format="%.2f"),
    "yearHighChange":  st.column_config.NumberColumn(
            "yearHighChange",
            format="%.2f"),
    "yearLowChange":  st.column_config.NumberColumn(
            "yearLowChange",
            format="%.2f"),
    "month3HighChange":  st.column_config.NumberColumn(
            "month3HighChange",
            format="%.2f"),
    "month3LowChange":  st.column_config.NumberColumn(
            "month3LowChange",
            format="%.2f"),
    "monthHighChange":  st.column_config.NumberColumn(
            "monthHighChange",
            format="%.2f"),
    "monthLowChange":  st.column_config.NumberColumn(
            "monthLowChange",
            format="%.2f"),
    "week2HighChange":  st.column_config.NumberColumn(
            "week2HighChange",
            format="%.2f"),
    "week2LowChange":  st.column_config.NumberColumn(
            "week2LowChange",
            format="%.2f"),
    "weekHighChange":  st.column_config.NumberColumn(
            "weekHighChange",
            format="%.2f"),
    "weekLowChange":  st.column_config.NumberColumn(
            "weekLowChange",
            format="%.2f"),
    "forecast_day_PCT10_change":  st.column_config.NumberColumn(
            "f10ch",
            format="%.2f"),
    "forecast_day_PCT7_change":  st.column_config.NumberColumn(
            "forecast_day_PCT7_change",
            format="%.2f"),
    "forecast_day_PCT5_change":  st.column_config.NumberColumn(
            "forecast_day_PCT5_change",
            format="%.2f"),
    "filter5": "filter5",
    "filter": "filter",
    "filter3": "filter3",
    "processor": "processor",
    "systemtime_merged": "systemtime_merged",
    "processor_merged": "processor_merged"
}

column_order_default=["scrip",
    "PCT_day_change",
    "systemtime",
    "forecast_day_PCT10_change",
    "mlData",
    "industry",
    "PCT_change",
    "PCT_day_change_pre1",
    "PCT_day_change_pre2",
    "highTail",
    "lowTail",
    "year5HighChange",
    "yearHighChange",
    "yearLowChange",
    "month3HighChange",
    "month3LowChange",
    "monthHighChange",
    "monthLowChange",
    "week2HighChange",
    "week2LowChange",
    "weekHighChange",
    "weekLowChange",
    "forecast_day_PCT7_change",
    "forecast_day_PCT5_change",
    "filter5",
    "filter",
    "filter3",
    "processor"
]

column_order_ml=["scrip",
    "PCT_day_change",
    "industry",
    "PCT_change",
    "PCT_day_change_pre1",
    "PCT_day_change_pre2",
    "forecast_day_PCT10_change",
    "highTail",
    "lowTail",
    "kNeighboursValue_reg",
    "mlpValue_reg",
    "kNeighboursValue_reg_merged",
    "mlpValue_reg_merged",
    "year5HighChange",
    "yearHighChange",
    "yearLowChange",
    "month3HighChange",
    "month3LowChange",
    "monthHighChange",
    "monthLowChange",
    "week2HighChange",
    "week2LowChange",
    "weekHighChange",
    "weekLowChange",
    "forecast_day_PCT7_change",
    "forecast_day_PCT5_change",
    "filter5",
    "filter",
    "filter3",
]

column_order_sandlterm=["scrip",
    "date",
    "industry",
    "close",
    "year5HighChange",
    "year2HighChange",
    "yearHighChange",
    "month3HighChange",
    "monthHighChange",
    "week2HighChange",
    "weekHighChange",
    "year5LowChange",
    "year2LowChange",
    "yearLowChange",
    "month3LowChange",
    "monthLowChange",
    "week2LowChange",
    "weekLowChange",
    "PCT_day_change",
    "PCT_change",
]

column_order_result=["scrip",
    "PCT_day_change",
    "industry",
    "PCT_change",
    "PCT_day_change_pre1",
    "PCT_day_change_pre2",
    "forecast_day_PCT10_change",
    "highTail",
    "lowTail",
    "kNeighboursValue_reg",
    "mlpValue_reg",
    "kNeighboursValue_reg_other",
    "mlpValue_reg_other",
    "year5HighChange",
    "yearHighChange",
    "yearLowChange",
    "month3HighChange",
    "month3LowChange",
    "monthHighChange",
    "monthLowChange",
    "week2HighChange",
    "week2LowChange",
    "weekHighChange",
    "weekLowChange",
    "forecast_day_PCT7_change",
    "forecast_day_PCT5_change",
    "filter5",
    "filter",
    "filter3",
    "intradaytech",
    "index"
]

column_order_merged=["scrip",
    "PCT_day_change",
    "systemtime",
    "forecast_day_PCT10_change",
    "mlData",
    "industry",
    "PCT_change",
    "PCT_day_change_pre1",
    "PCT_day_change_pre2",
    "highTail",
    "lowTail",
    "year5HighChange",
    "yearHighChange",
    "yearLowChange",
    "month3HighChange",
    "month3LowChange",
    "monthHighChange",
    "monthLowChange",
    "week2HighChange",
    "week2LowChange",
    "weekHighChange",
    "weekLowChange",
    "forecast_day_PCT7_change",
    "forecast_day_PCT5_change",
    "filter5",
    "filter",
    "filter3",
    "processor",
    "systemtime_merged",
    "processor_merged"
]

column_order_p=["scrip",
    "PCT_day_change",
    "systemtime",
    "processor",
    "mlData",
    "forecast_day_PCT10_change",
    "industry",
    "PCT_change",
    "PCT_day_change_pre1",
    "PCT_day_change_pre2",
    "highTail",
    "lowTail",
    "year5HighChange",
    "yearHighChange",
    "yearLowChange",
    "month3HighChange",
    "month3LowChange",
    "monthHighChange",
    "monthLowChange",
    "week2HighChange",
    "week2LowChange",
    "weekHighChange",
    "weekLowChange",
    "forecast_day_PCT7_change",
    "forecast_day_PCT5_change",
    "filter5",
    "filter",
    "filter3",
    "systemtime_merged",
    "processor_merged"
]

chartlink1=False
chartlink0=False
chartlink2=False
testLearning=False
marketOnlyUpDown=False
zshortTerm=False

 # Function to create cumulative data in 10-minute intervals
def parse_timestamp(item):
    # Prefer explicit systemtime stored as string in DB
    sys_ts = item.get('systemtime')
    if isinstance(sys_ts, str):
        try:
            return datetime.strptime(sys_ts, '%Y-%m-%d %H:%M:%S')
        except Exception:
            # Fallback to ISO parsing if format differs
            try:
                return datetime.fromisoformat(sys_ts.replace('Z', '+00:00'))
            except Exception:
                pass
    # Other possible fields
    ts = item.get('timestamp') or item.get('time') or item.get('datetime')
    if isinstance(ts, str):
        try:
            return datetime.fromisoformat(ts.replace('Z', '+00:00'))
        except Exception:
            return None
    if ts:
        return ts
    # Last resort: use ObjectId generation time
    try:
        return item.get('_id').generation_time
    except Exception:
        return None

def create_cumulative_data(data, label):
    if not data:
        return [], []
    
    # Extract timestamps using table's stored time
    timestamps = []
    for item in data:
        ts = parse_timestamp(item)
        if ts:
            timestamps.append(ts)
    
    if not timestamps:
        return [], []
    
    # Sort timestamps
    timestamps.sort()
    
    # Find the earliest timestamp and round down to 10-minute interval
    min_time = timestamps[0].replace(second=0, microsecond=0)
    min_time = min_time.replace(minute=(min_time.minute // 10) * 10)
    
    # Find the latest timestamp
    max_time = timestamps[-1]
    
    # Create 10-minute intervals
    intervals = []
    cumulative_counts = []
    current_time = min_time
    cumulative_count = 0
    
    while current_time <= max_time + timedelta(minutes=10):
        # Count records up to current_time
        count = sum(1 for ts in timestamps if ts <= current_time)
        intervals.append(current_time)
        cumulative_counts.append(count)
        current_time += timedelta(minutes=10)
    
    return intervals, cumulative_counts
            
@st.cache_data(ttl=60)
def get_futures_scrip_set():
    """Scrips marked futures=Yes in Nsedata.scrip (F&O universe)."""
    try:
        return frozenset(
            d['scrip']
            for d in dbnse.scrip.find({'futures': 'Yes'}, {'scrip': 1})
            if d.get('scrip')
        )
    except Exception:
        return frozenset()


@st.cache_data(ttl=60)
def get_scrips_by_index(index_name):
    """Scrips whose Nsedata.scrip.index is futures, nifty500, or cash."""
    name = str(index_name or "").strip().lower()
    if name not in {"futures", "nifty500", "cash"}:
        return frozenset()
    try:
        if name == "futures":
            query = {"$or": [{"index": "futures"}, {"futures": "Yes"}]}
        else:
            query = {"index": name}
        return frozenset(
            str(d["scrip"]).strip().upper()
            for d in dbnse.scrip.find(query, {"scrip": 1})
            if d.get("scrip")
        )
    except Exception:
        return frozenset()


SCRIP_INDEX_CHOICES = ("All", "futures", "nifty500", "cash")
_SCRIP_INDEX_KEY = "scrip_index_filter"
_EXCLUDED_INDUSTRIES_KEY = "excluded_industries_filter"
# Free text of scrips (comma/space separated); each scrip's industry is excluded too.
_EXCLUDED_INDUSTRY_SCRIPS_KEY = "excluded_industry_scrips_filter"
_DCH_BAND_KEY = "pct_day_change_keep_bands"
DCH_BAND_CHOICES = (
    "Between -1 and 1",
    "Between -1.5 and 1.5",
    "Dch > -1",
    "Dch < 1",
    "|Dch| > 1",
    "|Dch| > 2",
    "|Dch| > 3",
    "|Dch| < 1",
    "|Dch| < 2",
    "|Dch| < 3",
)
_UPTREND_ONLY = "Uptrend only"
_DOWNTREND_ONLY = "Downtrend only"
_EXTRA_DATA_FILTER_CHOICES = (
    "close > 50",
    "|PCT_day_change_pre1| < 1.5 or |PCT_day_change_pre2| < 1.5",
    "|month3LowChange| > 1",
    "|month3HighChange| > 1",
    "yearLowChange > 10",
    "yearHighChange < -10",
    _UPTREND_ONLY,
    _DOWNTREND_ONLY,
)
# Applied in render() (it needs the table's name): see filter_df_after_0935.
AFTER_0935_FILTER = "Only stocks after 09:35 (plus Check-News / Breakout-2 coloured; AllProcessor tables)"
# Not a row filter: makes every report's `if len(...) <op> N:` render gate pass (see len_ok).
SKIP_ROW_COUNT_CHECKS = "Skip row-count checks (always show)"
_EXTRA_DATA_FILTER_CHOICES = _EXTRA_DATA_FILTER_CHOICES + (AFTER_0935_FILTER, SKIP_ROW_COUNT_CHECKS)
DATA_FILTER_CHOICES = DCH_BAND_CHOICES + _EXTRA_DATA_FILTER_CHOICES
_DCH_BAND_CHOICE_SET = frozenset(DCH_BAND_CHOICES)
_DCH_ABS_GT_BAND_THRESHOLDS = (
    ("|Dch| > 1", 1),
    ("|Dch| > 2", 2),
    ("|Dch| > 3", 3),
)
_DCH_ABS_LT_BAND_THRESHOLDS = (
    ("|Dch| < 1", 1),
    ("|Dch| < 2", 2),
    ("|Dch| < 3", 3),
)
_EXCLUDE_MCAP_KEY = "exclude_mcap_greater_than"
# Labels shown in sidebar → crores threshold (Nsedata.scrip.marketcap).
EXCLUDE_MCAP_CHOICES = (
    "Exclude mcap > 200,000",
    "Exclude mcap > 300,000",
    "Exclude mcap > 400,000",
    "Exclude mcap > 500,000",
    "Exclude mcap > 700,000",
    "Exclude mcap > 1,000,000",
)
_EXCLUDE_MCAP_THRESHOLDS = {
    "Exclude mcap > 200,000": 200_000.0,
    "Exclude mcap > 300,000": 300_000.0,
    "Exclude mcap > 400,000": 400_000.0,
    "Exclude mcap > 500,000": 500_000.0,
    "Exclude mcap > 700,000": 700_000.0,
    "Exclude mcap > 1,000,000": 1_000_000.0,
}
_SIDEBAR_PREFS_COLL = "reports_sidebar_prefs"
_SIDEBAR_PREFS_ID = "global"
_SIDEBAR_PREFS_TS_KEY = "_reports_sidebar_prefs_ts"


def _sidebar_prefs_collection():
    return dbnse[_SIDEBAR_PREFS_COLL]


def persist_sidebar_prefs():
    """Save shared left-bar filters to Nsedata.reports_sidebar_prefs (cross-page)."""
    ts = time.time()
    sentiment = str(st.session_state.get(_news_preview._NEWS_SENTIMENT_KEY) or "All")
    if sentiment not in _news_preview.NEWS_SENTIMENT_CHOICES:
        sentiment = "All"
    scrip_index = str(st.session_state.get(_SCRIP_INDEX_KEY) or "All")
    if scrip_index not in SCRIP_INDEX_CHOICES:
        scrip_index = "All"
    excluded = st.session_state.get(_EXCLUDED_INDUSTRIES_KEY) or []
    if not isinstance(excluded, (list, tuple)):
        excluded = [excluded]
    dch = st.session_state.get(_DCH_BAND_KEY) or []
    if not isinstance(dch, (list, tuple)):
        dch = [dch]
    mcap = st.session_state.get(_EXCLUDE_MCAP_KEY) or []
    if not isinstance(mcap, (list, tuple)):
        mcap = [mcap]
    industry_scrips = ", ".join(
        _parse_scrip_list(st.session_state.get(_EXCLUDED_INDUSTRY_SCRIPS_KEY))
    )
    doc = {
        "_id": _SIDEBAR_PREFS_ID,
        "news_sentiment": sentiment,
        "scrip_index": scrip_index,
        "excluded_industries": [str(x) for x in excluded if x is not None and str(x).strip()],
        "excluded_industry_scrips": industry_scrips,
        "dch_bands": [str(x) for x in dch if x in DATA_FILTER_CHOICES],
        "exclude_mcap": [str(x) for x in mcap if x in EXCLUDE_MCAP_CHOICES],
        "updated_at": ts,
    }
    try:
        _sidebar_prefs_collection().replace_one({"_id": _SIDEBAR_PREFS_ID}, doc, upsert=True)
        st.session_state[_SIDEBAR_PREFS_TS_KEY] = ts
    except Exception:
        pass


def apply_sidebar_prefs_from_db():
    """Load shared filters when another report page (or tab) changed them."""
    try:
        doc = _sidebar_prefs_collection().find_one({"_id": _SIDEBAR_PREFS_ID})
    except Exception:
        return
    if not doc:
        return
    ts = doc.get("updated_at")
    if ts is None:
        return
    try:
        if float(st.session_state.get(_SIDEBAR_PREFS_TS_KEY, -1)) >= float(ts):
            return
    except (TypeError, ValueError):
        pass
    sentiment = str(doc.get("news_sentiment") or "All")
    if sentiment in _news_preview.NEWS_SENTIMENT_CHOICES:
        st.session_state[_news_preview._NEWS_SENTIMENT_KEY] = sentiment
    scrip_index = str(doc.get("scrip_index") or "All")
    if scrip_index in SCRIP_INDEX_CHOICES:
        st.session_state[_SCRIP_INDEX_KEY] = scrip_index
    industries = doc.get("excluded_industries") or []
    if isinstance(industries, (list, tuple)):
        valid_industries = set(get_industry_choices())
        st.session_state[_EXCLUDED_INDUSTRIES_KEY] = [
            str(x)
            for x in industries
            if x is not None and str(x).strip() and (not valid_industries or str(x) in valid_industries)
        ]
    industry_scrips = doc.get("excluded_industry_scrips")
    if isinstance(industry_scrips, str):
        st.session_state[_EXCLUDED_INDUSTRY_SCRIPS_KEY] = industry_scrips
    dch = doc.get("dch_bands") or []
    if isinstance(dch, (list, tuple)):
        st.session_state[_DCH_BAND_KEY] = [str(x) for x in dch if x in DATA_FILTER_CHOICES]
    mcap = doc.get("exclude_mcap") or []
    if isinstance(mcap, (list, tuple)):
        st.session_state[_EXCLUDE_MCAP_KEY] = [str(x) for x in mcap if x in EXCLUDE_MCAP_CHOICES]
    st.session_state[_SIDEBAR_PREFS_TS_KEY] = ts


def current_scrip_index():
    try:
        choice = str(st.session_state.get(_SCRIP_INDEX_KEY) or "All")
    except Exception:
        choice = "All"
    return choice if choice in SCRIP_INDEX_CHOICES else "All"


@st.cache_data(ttl=300)
def get_industry_choices():
    """Distinct industry labels from Nsedata.scrip (sidebar exclude filter)."""
    try:
        raw = dbnse.scrip.distinct("industry")
    except Exception:
        return []
    out = sorted({str(v).strip() for v in raw if v is not None and str(v).strip()})
    return out


def _industry_key(value):
    if value is None:
        return ""
    try:
        if isinstance(value, float) and pd.isna(value):
            return ""
    except Exception:
        pass
    return str(value).strip().casefold()


def _parse_scrip_list(text):
    """'tcs, infy  RELIANCE;hdfcbank' -> ['TCS', 'INFY', 'RELIANCE', 'HDFCBANK'] (deduped, ordered)."""
    out = []
    for tok in re.split(r"[\s,;]+", str(text or "")):
        tok = tok.strip().upper()
        if tok and tok not in out:
            out.append(tok)
    return out


@st.cache_data(ttl=300)
def _industries_for_scrips(scrips):
    """{SCRIP: industry} from Nsedata.scrip for the given scrips (missing/blank omitted)."""
    wanted = [s for s in (scrips or ()) if s]
    if not wanted:
        return {}
    try:
        out = {}
        for d in dbnse.scrip.find({"scrip": {"$in": wanted}}, {"_id": 0, "scrip": 1, "industry": 1}):
            scrip = str(d.get("scrip") or "").strip().upper()
            ind = str(d.get("industry") or "").strip()
            if scrip and ind:
                out[scrip] = ind
        return out
    except Exception:
        return {}


def current_excluded_industry_scrips():
    """Scrips typed in the 'Exclude industries of scrips' box."""
    try:
        return _parse_scrip_list(st.session_state.get(_EXCLUDED_INDUSTRY_SCRIPS_KEY))
    except Exception:
        return []


def _picked_excluded_industries():
    try:
        picked = st.session_state.get(_EXCLUDED_INDUSTRIES_KEY) or []
    except Exception:
        picked = []
    if not isinstance(picked, (list, tuple)):
        picked = [picked]
    return frozenset(_industry_key(v) for v in picked if _industry_key(v))


def current_excluded_industries():
    """Picked industries plus the industries of scrips typed in the scrip box."""
    by_scrip = _industries_for_scrips(tuple(current_excluded_industry_scrips()))
    from_scrips = {_industry_key(v) for v in by_scrip.values() if _industry_key(v)}
    return _picked_excluded_industries() | frozenset(from_scrips)


# Chartlink rows often use short sector labels; Nsedata.scrip uses full names.
_CHARTLINK_INDUSTRY_ALIASES = {
    "i.t": "information technology",
    "auto": "automobile and auto components",
    "bank": "financial services",
    "consumer discretionary": "consumer durables",
    "fmcg": "fast moving consumer goods",
    "financials": "financial services",
    "power & utilities": "power",
    "transportation": "services",
}


def _expanded_excluded_industry_keys(excluded):
    keys = set(excluded)
    for alias, canonical in _CHARTLINK_INDUSTRY_ALIASES.items():
        if canonical in excluded:
            keys.add(alias)
    return frozenset(keys)


@st.cache_data(ttl=300)
def _scrips_for_excluded_industry_keys(excluded_keys):
    """Nsedata scrips belonging to any excluded master industry (casefold keys)."""
    keys = frozenset(excluded_keys or ())
    if not keys:
        return frozenset()
    try:
        out = set()
        for d in dbnse.scrip.find({}, {"_id": 0, "scrip": 1, "industry": 1}):
            if _industry_key(d.get("industry")) not in keys:
                continue
            scrip = str(d.get("scrip") or "").strip().upper()
            if scrip:
                out.add(scrip)
        return frozenset(out)
    except Exception:
        return frozenset()


def _underlying_table(df):
    if df is None:
        return None
    if hasattr(df, "data") and hasattr(df, "to_html"):
        return df.data
    return df


def filter_df_by_excluded_industries(df):
    """Drop rows for excluded industries (master scrip map + chartlink industry labels)."""
    excluded = current_excluded_industries()
    if not excluded or df is None:
        return df
    work = _underlying_table(df)
    if work is None or getattr(work, "empty", True):
        return df
    expanded = _expanded_excluded_industry_keys(excluded)
    excluded_scrips = _scrips_for_excluded_industry_keys(tuple(sorted(excluded)))
    keep = pd.Series(True, index=work.index)
    if "scrip" in work.columns and excluded_scrips:
        scrip_keys = work["scrip"].astype(str).str.strip().str.upper()
        keep &= ~scrip_keys.isin(excluded_scrips)
    if "industry" in work.columns:
        industry_keys = work["industry"].map(_industry_key)
        keep &= ~industry_keys.isin(expanded)
    filtered = work.loc[keep].reset_index(drop=True)
    if work is not df and hasattr(df, "copy"):
        try:
            out = df.copy()
            out.data = filtered
            out.columns = filtered.columns
            return out
        except Exception:
            pass
    return filtered


def current_data_filters():
    try:
        picked = st.session_state.get(_DCH_BAND_KEY) or []
    except Exception:
        picked = []
    if not isinstance(picked, (list, tuple)):
        picked = [picked]
    return frozenset(b for b in picked if b in DATA_FILTER_CHOICES)


_COMPACT_TOP_CSS = """
<style>
/* Pull page content (title) up: Streamlit's default top padding is ~6rem. */
[data-testid="stMainBlockContainer"], .block-container {
    padding-top: 2.2rem !important;
}
/* Header bar overlays the page; keep its toolbar but make it see-through. */
[data-testid="stHeader"] { background: transparent; }
h1:first-of-type, [data-testid="stHeading"]:first-of-type h1 {
    padding-top: 0 !important;
    margin-top: 0 !important;
}
</style>
"""


def compact_page_top():
    """Remove the large blank space above each report page's title. Call every rerun."""
    try:
        st.markdown(_COMPACT_TOP_CSS, unsafe_allow_html=True)
    except Exception:
        pass


def skip_row_count_checks():
    """True when Data filtering has 'Skip row-count checks' selected,
    or News sentiment is one of the '... high conviction' choices."""
    if SKIP_ROW_COUNT_CHECKS in current_data_filters():
        return True
    return _parse_news_sentiment_choice()[1]


def len_ok(condition):
    """Wrap a report's row-count gate, e.g. `if rb.len_ok(len(filtered_df) > 3):`.

    Returns the condition as-is, or True when 'Skip row-count checks' is selected.
    """
    return True if skip_row_count_checks() else bool(condition)


def current_pct_day_change_bands():
    return current_data_filters() & _DCH_BAND_CHOICE_SET


def current_exclude_mcap_ceiling():
    """Lowest selected crores threshold (strictest hide-above rule)."""
    try:
        picked = st.session_state.get(_EXCLUDE_MCAP_KEY) or []
    except Exception:
        picked = []
    if not isinstance(picked, (list, tuple)):
        picked = [picked]
    thresholds = [
        _EXCLUDE_MCAP_THRESHOLDS[label]
        for label in picked
        if label in _EXCLUDE_MCAP_THRESHOLDS
    ]
    if not thresholds:
        return None
    return min(thresholds)


@st.cache_data(ttl=86_400)
def _scrip_mcap_map_crores():
    """scrip (upper) → marketcap in crores from Nsedata.scrip (cache 24h)."""
    caps: dict[str, float] = {}
    try:
        for d in dbnse.scrip.find({"marketcap": {"$exists": True, "$ne": None}}, {"scrip": 1, "marketcap": 1}):
            scrip = str(d.get("scrip") or "").strip().upper()
            if not scrip:
                continue
            try:
                cap = float(d.get("marketcap"))
            except (TypeError, ValueError):
                continue
            if cap > 0:
                caps[scrip] = cap
    except Exception:
        pass
    return caps


_MCAP_EXEMPT_YEAR_HIGH_COLS = ("year5HighChange", "year2HighChange")
_MCAP_EXEMPT_BELOW = -10.0


@st.cache_data(ttl=3600)
def _scrip_year_high_change_map():
    """scrip (upper) → {year5HighChange, year2HighChange} from Nsedata.regressionhigh (cache 1h)."""
    out: dict[str, dict] = {}
    try:
        proj = {"_id": 0, "scrip": 1, **{c: 1 for c in _MCAP_EXEMPT_YEAR_HIGH_COLS}}
        for d in dbnse.regressionhigh.find({}, proj):
            scrip = str(d.get("scrip") or "").strip().upper()
            if scrip:
                out[scrip] = {c: d.get(c) for c in _MCAP_EXEMPT_YEAR_HIGH_COLS}
    except Exception:
        pass
    return out


def _mcap_exempt_mask(work, keys):
    """True where year5HighChange < -10 or year2HighChange < -10 (far below the high).

    Uses the table's own columns; missing values fall back to Nsedata.regressionhigh.
    """
    fallback = None
    exempt = pd.Series(False, index=work.index)
    for col in _MCAP_EXEMPT_YEAR_HIGH_COLS:
        if col in work.columns:
            vals = pd.to_numeric(work[col], errors="coerce")
        else:
            vals = pd.Series(float("nan"), index=work.index)
        if vals.isna().any():
            if fallback is None:
                fallback = _scrip_year_high_change_map()
            filled = pd.to_numeric(keys.map(lambda k: (fallback.get(k) or {}).get(col)), errors="coerce")
            vals = vals.fillna(filled)
        exempt |= (vals < _MCAP_EXEMPT_BELOW).fillna(False)
    return exempt


def filter_df_by_exclude_mcap(df):
    """Drop rows whose Nsedata.scrip.marketcap is above the selected ceiling(s).

    Rows with year5HighChange < -10 or year2HighChange < -10 are never excluded.
    """
    ceiling = current_exclude_mcap_ceiling()
    if ceiling is None or df is None:
        return df
    work = _underlying_table(df)
    if work is None or getattr(work, "empty", True):
        return df
    if "scrip" not in getattr(work, "columns", []):
        return df
    mcap_map = _scrip_mcap_map_crores()
    if not mcap_map:
        return df
    keys = work["scrip"].astype(str).str.strip().str.upper()
    caps = keys.map(mcap_map)
    keep = caps.isna() | (caps <= ceiling)
    if not keep.all():
        keep = keep | _mcap_exempt_mask(work, keys)
    filtered = work.loc[keep].reset_index(drop=True)
    if work is not df and hasattr(df, "copy"):
        try:
            out = df.copy()
            out.data = filtered
            out.columns = filtered.columns
            return out
        except Exception:
            pass
    return filtered


def _pre1_or_pre2_abs_under_15(work):
    """|PCT_day_change_pre1| < 1.5 or |PCT_day_change_pre2| < 1.5; None if neither column exists."""
    has_pre1 = "PCT_day_change_pre1" in work.columns
    has_pre2 = "PCT_day_change_pre2" in work.columns
    if not has_pre1 and not has_pre2:
        return None
    pre_keep = pd.Series(False, index=work.index)
    if has_pre1:
        pre1 = pd.to_numeric(work["PCT_day_change_pre1"], errors="coerce")
        pre_keep |= pre1.abs() < 1.5
    if has_pre2:
        pre2 = pd.to_numeric(work["PCT_day_change_pre2"], errors="coerce")
        pre_keep |= pre2.abs() < 1.5
    return pre_keep.fillna(False)


def filter_df_by_data_filtering(df):
    """Apply sidebar Data filtering: Dch bands OR among themselves; other rules AND."""
    picked = current_data_filters() - {SKIP_ROW_COUNT_CHECKS}
    if not picked or df is None:
        return df
    work = _underlying_table(df)
    if work is None or getattr(work, "empty", True):
        return df

    keep = pd.Series(True, index=work.index)
    dch_bands = picked & _DCH_BAND_CHOICE_SET
    extra = picked - _DCH_BAND_CHOICE_SET

    if dch_bands:
        if "PCT_day_change" not in getattr(work, "columns", []):
            if not extra:
                return df
        else:
            pct = pd.to_numeric(work["PCT_day_change"], errors="coerce")
            dch_keep = pd.Series(False, index=work.index)
            if "Between -1 and 1" in dch_bands:
                dch_keep |= pct.between(-1, 1, inclusive="both")
            if "Between -1.5 and 1.5" in dch_bands:
                dch_keep |= pct.between(-1.5, 1.5, inclusive="both")
            if "Dch > -1" in dch_bands:
                dch_keep |= pct > -1
            if "Dch < 1" in dch_bands:
                dch_keep |= pct < 1
            for label, threshold in _DCH_ABS_GT_BAND_THRESHOLDS:
                if label in dch_bands:
                    dch_keep |= pct.abs() > threshold
            for label, threshold in _DCH_ABS_LT_BAND_THRESHOLDS:
                if label in dch_bands:
                    dch_keep |= pct.abs() < threshold
            keep &= dch_keep.fillna(False)

    if "close > 50" in extra and "close" in work.columns:
        close = pd.to_numeric(work["close"], errors="coerce")
        keep &= close > 50

    pre_rule = "|PCT_day_change_pre1| < 1.5 or |PCT_day_change_pre2| < 1.5"
    if pre_rule in extra:
        pre_keep = _pre1_or_pre2_abs_under_15(work)
        if pre_keep is not None:
            keep &= pre_keep

    if _UPTREND_ONLY in extra:
        if (
            "month3HighChange" in work.columns
            and "PCT_day_change" in work.columns
            and "yearLowChange" in work.columns
        ):
            m3hi = pd.to_numeric(work["month3HighChange"], errors="coerce")
            keep &= m3hi.abs() > 1
            mhi = pd.to_numeric(work["monthHighChange"], errors="coerce")
            keep &= mhi.abs() > 1
            pct = pd.to_numeric(work["PCT_day_change"], errors="coerce")
            keep &= pct > -1
            keep &= pct.abs() < 3
            ylo = pd.to_numeric(work["yearLowChange"], errors="coerce")
            keep &= ylo > 10
            pre_keep = _pre1_or_pre2_abs_under_15(work)
            if pre_keep is not None:
                keep &= pre_keep

    if _DOWNTREND_ONLY in extra:
        if (
            "month3LowChange" in work.columns
            and "PCT_day_change" in work.columns
            and "yearHighChange" in work.columns
        ):
            m3lo = pd.to_numeric(work["month3LowChange"], errors="coerce")
            keep &= m3lo.abs() > 1
            mlo = pd.to_numeric(work["monthLowChange"], errors="coerce")
            keep &= mlo.abs() > 1
            pct = pd.to_numeric(work["PCT_day_change"], errors="coerce")
            keep &= pct < 1
            keep &= pct.abs() < 3
            yhi = pd.to_numeric(work["yearHighChange"], errors="coerce")
            keep &= yhi < -10
            pre_keep = _pre1_or_pre2_abs_under_15(work)
            if pre_keep is not None:
                keep &= pre_keep

    if "|month3LowChange| > 1" in extra and "month3LowChange" in work.columns:
        m3lo = pd.to_numeric(work["month3LowChange"], errors="coerce")
        keep &= m3lo.abs() > 1

    if "|month3HighChange| > 1" in extra and "month3HighChange" in work.columns:
        m3hi = pd.to_numeric(work["month3HighChange"], errors="coerce")
        keep &= m3hi.abs() > 1

    if "yearLowChange > 10" in extra and "yearLowChange" in work.columns:
        ylo = pd.to_numeric(work["yearLowChange"], errors="coerce")
        keep &= ylo > 10

    if "yearHighChange < -10" in extra and "yearHighChange" in work.columns:
        yhi = pd.to_numeric(work["yearHighChange"], errors="coerce")
        keep &= yhi < -10

    filtered = work.loc[keep.fillna(False)].reset_index(drop=True)
    if work is not df and hasattr(df, "copy"):
        try:
            out = df.copy()
            out.data = filtered
            out.columns = filtered.columns
            return out
        except Exception:
            pass
    return filtered


def filter_df_by_pct_day_change(df):
    return filter_df_by_data_filtering(df)


def _apply_global_table_filters(df):
    df = filter_df_by_news_sentiment(df)
    df = filter_df_by_excluded_industries(df)
    df = filter_df_by_exclude_mcap(df)
    return filter_df_by_data_filtering(df)


_BULL_BEAR_SENTIMENTS = frozenset({"bullish", "bearish"})
_scrip_sentiments = None
_scrip_news_nonblank = None
_scrip_news_f_icon = None
_scrip_high_conviction = None
_scrip_sentiments_t = 0.0
_HIGH_CONVICTION_SUFFIX = " high conviction"
_SCRIP_SENT_TTL = 30.0
_MIN_SECTORAL_FOR_SENTIMENT = 3


def _scrip_sentiment_value(doc):
    """overall_sentiment, ignoring sectoral headlines unless there are at least 3."""
    sent = str(doc.get("overall_sentiment") or "").strip().lower()
    news = doc.get("news") or []
    analyst = doc.get("analyst_calls") or []
    sectoral = doc.get("sectoral_news") or []
    if len(sectoral) < _MIN_SECTORAL_FOR_SENTIMENT and not news and not analyst:
        return "neutral"
    return sent


def _news_is_nonblank(doc):
    """Company news, analyst calls, or at least 3 sectoral headlines."""
    news = doc.get("news") or []
    analyst = doc.get("analyst_calls") or []
    sectoral = doc.get("sectoral_news") or []
    if not isinstance(news, list):
        news = [news] if str(news).strip() else []
    if not isinstance(analyst, list):
        analyst = [analyst] if str(analyst).strip() else []
    return bool(news) or bool(analyst) or (
        isinstance(sectoral, list) and len(sectoral) >= _MIN_SECTORAL_FOR_SENTIMENT
    )


def _scrip_sentiment_map():
    """scrip → lowercase overall_sentiment (scrip + sentiment only, no articles)."""
    global _scrip_sentiments, _scrip_news_nonblank, _scrip_news_f_icon, _scrip_sentiments_t
    global _scrip_high_conviction
    now = time.time()
    if _scrip_sentiments is not None and (now - _scrip_sentiments_t) < _SCRIP_SENT_TTL:
        return _scrip_sentiments
    try:
        docs = dbnse.scrip_news.find(
            {},
            {
                "_id": 0,
                "scrip": 1,
                "overall_sentiment": 1,
                "news": 1,
                "sectoral_news": 1,
                "analyst_calls": 1,
                "scan_tables": 1,
                "conviction": 1,
            },
        )
        sentiments = {}
        nonblank = set()
        f_icon = set()
        high = set()
        for d in docs:
            scrip = str(d.get("scrip") or "").strip().upper()
            if not scrip:
                continue
            sentiments[scrip] = _scrip_sentiment_value(d)
            if str(d.get("conviction") or "").strip().lower() == "high":
                high.add(scrip)
            if _news_is_nonblank(d):
                nonblank.add(scrip)
            if not _news_preview.is_from_breakout_scan_table(d):
                f_icon.add(scrip)
        _scrip_sentiments = sentiments
        _scrip_news_nonblank = frozenset(nonblank)
        _scrip_news_f_icon = frozenset(f_icon)
        _scrip_high_conviction = frozenset(high)
        _scrip_sentiments_t = now
    except Exception:
        _scrip_sentiments = {}
        _scrip_news_nonblank = frozenset()
        _scrip_news_f_icon = frozenset()
        _scrip_high_conviction = frozenset()
        _scrip_sentiments_t = now
    return _scrip_sentiments


def news_nonblank_scrips():
    """Scrips whose scrip_news scan has headlines, not an empty record."""
    _scrip_sentiment_map()
    return _scrip_news_nonblank or frozenset()


def _parse_news_sentiment_choice(choice=None):
    """Return (wanted sentiments or None, high_conviction_only) for a sidebar choice."""
    if choice is None:
        try:
            choice = _news_preview.current_news_sentiment()
        except Exception:
            choice = "All"
    choice = str(choice).strip()
    high_only = choice.lower().endswith(_HIGH_CONVICTION_SUFFIX)
    if high_only:
        choice = choice[: -len(_HIGH_CONVICTION_SUFFIX)].strip()
    if choice == "All":
        return None, False
    if choice.lower() == "bullish or bearish":
        return _BULL_BEAR_SENTIMENTS, high_only
    return frozenset({choice.lower()}), high_only


def _wanted_news_sentiments(choice=None):
    return _parse_news_sentiment_choice(choice)[0]


def news_sentiment_scrips(choice=None, f_icon_only=False):
    """When f_icon_only, keep scrips whose news strip shows F (not breakout-scan ℹ)."""
    wanted, high_only = _parse_news_sentiment_choice(choice)
    if wanted is None:
        allowed = None
    else:
        allowed = frozenset(
            scrip for scrip, sent in _scrip_sentiment_map().items() if sent in wanted
        )
        if high_only:
            allowed = allowed & (_scrip_high_conviction or frozenset())
    if not f_icon_only:
        return allowed
    _scrip_sentiment_map()
    f_scrips = _scrip_news_f_icon or frozenset()
    if allowed is None:
        return f_scrips
    return allowed & f_scrips


def news_scrips_by_sentiment_conviction(sentiment, conviction, scan_news_only=True):
    """Return normalized scrips matching news sentiment and conviction."""
    sentiment_pattern = f"^{re.escape(str(sentiment).strip())}$"
    conviction_pattern = f"^{re.escape(str(conviction).strip())}$"
    query = {
        "overall_sentiment": {"$regex": sentiment_pattern, "$options": "i"},
        "conviction": {"$regex": conviction_pattern, "$options": "i"},
    }
    if scan_news_only:
        query["scan_tables"] = {"$exists": True, "$ne": []}
    return {
        str(scrip).strip().upper()
        for scrip in dbnse.scrip_news.distinct("scrip", query)
        if scrip
    }


def filter_df_by_news_sentiment(df):
    """Keep rows matching the sidebar News sentiment choice."""
    wanted, high_only = _parse_news_sentiment_choice()
    if wanted is None or df is None or getattr(df, "empty", True):
        return df
    cols = getattr(df, "columns", [])
    if "overall_sentiment" in cols and (not high_only or "conviction" in cols):
        sent = df["overall_sentiment"].astype(str).str.strip().str.lower()
        mask = sent.isin(wanted)
        if high_only:
            conv = df["conviction"].astype(str).str.strip().str.lower()
            mask = mask & (conv == "high")
        return df[mask].reset_index(drop=True)
    if "scrip" not in getattr(df, "columns", []):
        return df
    allowed = news_sentiment_scrips()
    if not allowed:
        return df
    keys = df["scrip"].astype(str).str.strip().str.upper()
    return df[keys.isin(allowed)].reset_index(drop=True)


def filter_df_by_scrip_index(df):
    """Keep rows whose scrip is in the selected Nsedata.scrip index."""
    choice = current_scrip_index()
    if choice != "All" and df is not None and not getattr(df, "empty", True):
        if "scrip" not in getattr(df, "columns", []):
            return _apply_global_table_filters(df)
        allowed = get_scrips_by_index(choice)
        if not allowed:
            return _apply_global_table_filters(df.iloc[0:0])
        keys = df["scrip"].astype(str).str.strip().str.upper()
        df = df[keys.isin(allowed)]
    return _apply_global_table_filters(df)


def render_scrip_index_sidebar():
    """Sidebar control used by the reports index and standalone pages."""
    try:
        apply_sidebar_prefs_from_db()
        st.sidebar.selectbox(
            "Scrip index",
            list(SCRIP_INDEX_CHOICES),
            key=_SCRIP_INDEX_KEY,
            on_change=persist_sidebar_prefs,
            help="Filter every table by Nsedata.scrip index: F&O (futures), Nifty 500, or cash.",
        )
        choice = current_scrip_index()
        if choice != "All":
            st.sidebar.caption(f"{len(get_scrips_by_index(choice))} scrips in {choice}")
        industries = get_industry_choices()
        st.sidebar.multiselect(
            "Exclude industries",
            options=industries,
            key=_EXCLUDED_INDUSTRIES_KEY,
            on_change=persist_sidebar_prefs,
            help="Hide rows by Nsedata industry and by scrip (matches Chartlink labels like I.T → Information Technology).",
        )
        excluded = _picked_excluded_industries()
        if excluded:
            n = len(excluded)
            st.sidebar.caption(f"Excluding {n} industr{'y' if n == 1 else 'ies'}")
        st.sidebar.text_input(
            "Exclude industries of scrips",
            key=_EXCLUDED_INDUSTRY_SCRIPS_KEY,
            on_change=persist_sidebar_prefs,
            placeholder="e.g. TCS, HDFCBANK, TATAMOTORS",
            help="Type one or more scrips (comma or space separated). Each scrip's Nsedata.scrip "
            "industry is excluded from every table, same as picking it above. Saved in "
            "Nsedata.reports_sidebar_prefs.",
        )
        typed = current_excluded_industry_scrips()
        if typed:
            by_scrip = _industries_for_scrips(tuple(typed))
            found = [f"{s} → {by_scrip[s]}" for s in typed if s in by_scrip]
            missing = [s for s in typed if s not in by_scrip]
            if found:
                st.sidebar.caption("Excluding: " + "; ".join(found))
            if missing:
                st.sidebar.caption("No industry found: " + ", ".join(missing))
        st.sidebar.multiselect(
            "Data filtering",
            options=list(DATA_FILTER_CHOICES),
            key=_DCH_BAND_KEY,
            on_change=persist_sidebar_prefs,
            help="Dch bands: keep rows matching any selected band (OR). Other rules apply together (AND). "
            "'Skip row-count checks' ignores each table's minimum/maximum row-count gate and always "
            "shows the filtered rows. 'Only stocks after 09:35' hides rows with systemtime 09:35 or "
            "earlier unless the Check-News or Breakout-Beey-2 / Breakout-Siill-2 rule colours the "
            "scrip; BuyAllProcessor / SellAllProcessor tables are not filtered. Empty = show all.",
        )
        st.sidebar.multiselect(
            "Exclude by market cap (crores)",
            options=list(EXCLUDE_MCAP_CHOICES),
            key=_EXCLUDE_MCAP_KEY,
            on_change=persist_sidebar_prefs,
            help="Hide rows whose Nsedata.scrip.marketcap is above the chosen threshold(s). "
            "With multiple picks, the lowest threshold wins. Stocks with year5HighChange < -10 or "
            "year2HighChange < -10 are always kept. Saved in Nsedata.reports_sidebar_prefs.",
        )
        mcap_ceiling = current_exclude_mcap_ceiling()
        if mcap_ceiling is not None:
            st.sidebar.caption(f"Hiding scrips with marketcap > {mcap_ceiling:,.0f} cr")
    except Exception as e:
        if "duplicate" not in type(e).__name__.lower() and "duplicate" not in str(e).lower():
            raise


def highlight_sandlterm_row(df):
    """Full-row colour for sandlterm / test.py tables.

    - scrip in futures → grey
    - else industry not blank → light grey
    - else white
    """
    if df is None:
        return df
    if getattr(df, 'empty', True):
        return df.style.set_properties(**{'background-color': '#FFFFFF', 'color': 'black'})
    futures = get_futures_scrip_set()

    def _style_row(row):
        scrip = row['scrip'] if 'scrip' in row.index else None
        if scrip in futures:
            bg = '#A1A1A1'  # grey
        else:
            industry = row['industry'] if 'industry' in row.index else ''
            if industry is None or (isinstance(industry, float) and pd.isna(industry)):
                industry = ''
            if str(industry).strip():
                bg = '#D3D3D3'  # light grey
            else:
                bg = '#FFFFFF'  # white
        return [f'background-color: {bg}; color: black'] * len(row)

    return df.style.apply(_style_row, axis=1)


def highlight_category_row(df, color='NA'):
    """Highlights the entire row based on the 'Category' column value."""
    styled_df = ''
    if color == 'G':
        styled_df = df.style.set_properties(**{'background-color': '#E0FFDE', 'color': 'black'})
    elif color == 'R':
        styled_df = df.style.set_properties(**{'background-color': '#FCCFD2', 'color': 'black'})
    elif color == 'LG':
        styled_df = df.style.set_properties(**{'background-color': '#A1A1A1', 'color': 'black'})
    else:
        styled_df = df.style.set_properties(**{'background-color': '#FFFFFF', 'color': 'black'})

    return styled_df

def highlight_category_column(value, systemtime, f10ch):
    """Highlights the entire row based on the 'Category' column value."""

    # if "0@@CROSSED" in value and "6@" in value and "CROSSED1DayL@GT6" not in value and "CROSSED1DayH@LT-6" not in value:
    #     return 'background-color: #fff4cf'
    # elif "0@@SUPER" in value and "6@" in value:
    #     return 'background-color: #fff4cf'
    
    
    count_9_2 = _cnt('morning-volume-breakout-buy', '09:2')

    if (count_9_2 > 10 and "H@" in value and ("09:2" in systemtime or "09:1" in systemtime)):
        return
    
    count_9_2 = _cnt('morning-volume-breakout-sell', '09:2')

    if (count_9_2 > 10 and "L@" in value and ("09:2" in systemtime or "09:1" in systemtime)):
        return

    count_9_3 = _cnt('09_30:checkChartBuy/Sell-morningDown(LastDaybeforeGT0-OR-MidacpCrossedMorningHigh)', '9:3')

    if (count_9_3 > 6 and "H@" in value and "09:" in systemtime and (float(f10ch) < 6)):
        return 

    count_9_3 = _cnt('09_30:checkChartSell/Buy-morningup(LastDaybeforeLT0-OR-MidacpCrossedMorningLow)', '9:3')

    if (count_9_3 > 6 and "L@" in value and "09:" in systemtime and (float(f10ch) > -6)):
        return 

    count_9_3_s = _cnt('supertrend-morning-buy', '09:')

    if (count_9_3_s > 6 and "H@" in value and ("09:" in systemtime) and (float(f10ch) < 6)):
        return

    if (count_9_3_s > 6 and "H@" in value and "CROSSED2" not in value and (float(f10ch) < 6)):
        return

    count_9_3_s = _cnt('supertrend-morning-sell', '09:')

    if (count_9_3_s > 6 and "L@" in value and ("09:" in systemtime) and (float(f10ch) > -6)):
        return

    if (count_9_3_s > 6 and "L@" in value and "CROSSED2" not in value and (float(f10ch) > -6)):
        return
    

    # if("09:2" not in systemtime):
    
    if("H@" in value):
        if "0@@CROSSED" in value and "7@" in value and (float(f10ch) > 15) and "CROSSED1DayH@GT7@" not in value and "CROSSED1DayL@LT-7@" not in value:
            return 'background-color: #590059'
        elif "0@@SUPER" in value and "7@" in value and (float(f10ch) > 15):
            return 'background-color: #590059'
        elif "0@@CROSSED" in value and "7@" in value and (float(f10ch) >= 11) and "CROSSED1DayH@GT7@" not in value and "CROSSED1DayL@LT-7@" not in value:
            return 'background-color: #800080'
        elif "0@@SUPER" in value and "7@" in value and (float(f10ch) >= 11):
            return 'background-color: #800080'
        elif "0@@CROSSED" in value and "7@" in value and (float(f10ch) < 11):
            return 'background-color: #d8b2d8'
        elif "0@@SUPER" in value and "7@" in value and (float(f10ch) < 11):
            return 'background-color: #d8b2d8'
        elif "0@@CROSSED" in value and "2@" in value and "CROSSED1DayH@GT2@" not in value and "CROSSED1DayL@LT-2@" not in value:
            return 'background-color: #3EB9FB'
        elif "0@@SUPER" in value and "2@" in value:
            return 'background-color: #3EB9FB'
        elif "0@@CROSSED" in value and "1@" in value and (float(f10ch) > -1):
            return 'background-color: #CBEDFF'
        elif "0@@SUPER" in value and "1@" in value and (float(f10ch) > -1):
            return 'background-color: #CBEDFF'
        elif "0@@CROSSED" in value and "6@" in value and "CROSSED1DayL@GT6" not in value and "CROSSED1DayH@LT-6" not in value:
            return 'background-color: #fff4cf'
        elif "0@@SUPER" in value and "6@" in value:
            return 'background-color: #fff4cf'
        elif "0@@CROSSED" in value and (float(f10ch) > 5) and (float(f10ch) < 11):
            return 'background-color: #d8b2d8'
        elif "0@@SUPER" in value and (float(f10ch) > 5) and (float(f10ch) < 11):
            return 'background-color: #d8b2d8'
    
    if("L@" in value):
        if "0@@CROSSED" in value and "7@" in value and (float(f10ch) < -15) and "CROSSED1DayH@GT7@" not in value and "CROSSED1DayL@LT-7@" not in value:
            return 'background-color: #590059'
        elif "0@@SUPER" in value and "7@" in value and (float(f10ch) < -15):
            return 'background-color: #590059'
        elif "0@@CROSSED" in value and "7@" in value and (float(f10ch) <= -11) and "CROSSED1DayH@GT7@" not in value and "CROSSED1DayL@LT-7@" not in value:
            return 'background-color: #800080'
        elif "0@@SUPER" in value and "7@" in value and (float(f10ch) <= -11):
            return 'background-color: #800080'
        elif "0@@CROSSED" in value and "7@" in value and (float(f10ch) > -11):
            return 'background-color: #d8b2d8'
        elif "0@@SUPER" in value and "7@" in value and (float(f10ch) > -11):
            return 'background-color: #d8b2d8'
        elif "0@@CROSSED" in value and "2@" in value and "CROSSED1DayH@GT2@" not in value and "CROSSED1DayL@LT-2@" not in value:
            return 'background-color: #3EB9FB'
        elif "0@@SUPER" in value and "2@" in value:
            return 'background-color: #3EB9FB'
        elif "0@@CROSSED" in value and "1@" in value and (float(f10ch) < 1):
            return 'background-color: #CBEDFF'
        elif "0@@SUPER" in value and "1@" in value and (float(f10ch) < 1):
            return 'background-color: #CBEDFF'
        elif "0@@CROSSED" in value and "6@" in value and "CROSSED1DayL@GT6" not in value and "CROSSED1DayH@LT-6" not in value:
            return 'background-color: #fff4cf'
        elif "0@@SUPER" in value and "6@" in value:
            return 'background-color: #fff4cf'
        elif "0@@CROSSED" in value and (float(f10ch) < -5) and (float(f10ch) > -11):
            return 'background-color: #d8b2d8'
        elif "0@@SUPER" in value and (float(f10ch) < -5) and (float(f10ch) > -11):
            return 'background-color: #d8b2d8'

def _set_cell_style(styles, col, value):
    """Set a style only when col exists; never expand the styles index."""
    if col in styles.index:
        styles[col] = value
    return styles

def apply_highlight_column(row):
    """Apply highlight_category_column to mlData column with systemtime context."""
    styles = pd.Series('', index=row.index)
    try:
        if 'mlData' not in row.index:
            return styles
        ml_value = str(row.get('mlData', ''))
        systime = str(row.get('systemtime', ''))
        f10ch = str(row.get('forecast_day_PCT10_change', ''))
        _set_cell_style(styles, 'mlData', highlight_category_column(ml_value, systime, f10ch) or '')
    except Exception:
        pass
    return styles

f10_cols = [
    "forecast_day_PCT10_change",
    "forecast_day_PCT7_change",
    "forecast_day_PCT5_change",
]

def apply_f10_buy(row):
    color = highlight_category_column_f10_buy(
        row["forecast_day_PCT10_change"],
        row["forecast_day_PCT7_change"],
        row["forecast_day_PCT5_change"],
        row["systemtime"],
    )
    # use the same color for every column in the row
    return pd.Series(color, index=row.index)

def apply_f10_sell(row):
    color = highlight_category_column_f10_sell(
        row["forecast_day_PCT10_change"],
        row["forecast_day_PCT7_change"],
        row["forecast_day_PCT5_change"],
        row["systemtime"],
    )
    # use the same color for every column in the row
    return pd.Series(color, index=row.index)

@st.cache_data(ttl=10)
def highlight_category_column_f10_buy(value10, value7, value5, systemtime):
    """Highlights the entire row based on the 'Category' column value."""
    count_9_2 = _cnt('morning-volume-breakout-buy', '09:2')
    
    count_9_3 = _cnt('09_30:checkChartBuy/Sell-morningDown(LastDaybeforeGT0-OR-MidacpCrossedMorningHigh)', '9:3|9:4')

    count_9_3_s = _cnt('supertrend-morning-buy', '09:')

    count_9_3_c = _cnt('buy-morning-volume-breakout(Check-News)', '09:')

    if (count_9_2 > 10) and ("9:1" in systemtime or "09:2" in systemtime):
        return 'background-color: #A1A1A1'

    if (count_9_3_s >= 10 or count_9_3_c >= 6):
        if ("9:1" in systemtime or "09:2" in systemtime or "9:3" in systemtime or float(value10) < 6 or float(value10) > 11):
            return 'background-color: #A1A1A1'

    if (count_9_3 > 8) and "9:" in systemtime:
        if ("9:1" in systemtime or "09:2" in systemtime or "9:3" in systemtime or float(value10) < 6 or float(value10) > 11):
            return 'background-color: #A1A1A1'

    if float(value10) >= 15 and float(value7) > -2 and float(value5) > -2 and (float(value7) > (float(value10)-5) or float(value5) > (float(value10)-5)):
        return 'background-color: #590059'
    elif float(value10) >= 11 and float(value10) < 15 and float(value7) > -2 and float(value5) > -2 and (float(value7) > (float(value10)-5) or float(value5) > (float(value10)-5)):
        return 'background-color: #800080'
    elif float(value10) >= 6 and float(value10) < 11 and float(value7) > -2 and float(value5) > -2 and (float(value7) > (float(value10)-5) or float(value5) > (float(value10)-5)):
        return 'background-color: #d8b2d8'
    elif float(value10) >= 2 and float(value10) < 7 and float(value7) > -3 and float(value5) > -3 and (float(value7) > (float(value10)-4) or float(value5) > (float(value10)-4)):
        return 'background-color: #3EB9FB'
    elif float(value10) >= -2 and float(value10) < 2 and float(value7) < 2 and float(value5) < 2 and float(value7) >-2 and float(value5) > -2:
        return 'background-color: #CBEDFF'
    elif float(value10) <= -9 and float(value7) < -1 and float(value5) < -1 and ("11:" not in systemtime and "10:5" not in systemtime):
        return 'background-color: #ffd546'
    elif float(value10) <= -6 and float(value7) < 0 and float(value5) < 0  and ("11:" not in systemtime and "10:5" not in systemtime):
        return 'background-color: #fff0bc'
    elif float(value10) <= -3 and float(value7) < 2 and float(value5) < 2:
        return 'background-color: #F9FAFB'
    else:
        return 'background-color: #A1A1A1'   
        
@st.cache_data(ttl=10)
def highlight_category_column_f10_sell(value10, value7, value5, systemtime):
    count_9_2 = _cnt('morning-volume-breakout-sell', '09:2')
    
    count_9_3 = _cnt('09_30:checkChartSell/Buy-morningup(LastDaybeforeLT0-OR-MidacpCrossedMorningLow)', '9:3|9:4')

    count_9_3_s = _cnt('supertrend-morning-sell', '09:')

    count_9_3_c = _cnt('sell-morning-volume-breakout(Check-News)', '09:')

    if (count_9_2 > 10) and ("9:1" in systemtime or "09:2" in systemtime):
        return 'background-color: #A1A1A1'
    
    if (count_9_3_s >= 10 or count_9_3_c >= 6):
        if ("9:1" in systemtime or "09:2" in systemtime or "9:3" in systemtime or float(value10) > -6 or float(value10) < -11):
            return 'background-color: #A1A1A1'

    if (count_9_3 > 8) and "9:" in systemtime:
        if ("9:1" in systemtime or "09:2" in systemtime or "9:3" in systemtime or float(value10) > -6 or float(value10) < -11):
            return 'background-color: #A1A1A1'

    """Highlights the entire row based on the 'Category' column value."""
    if float(value10) <= -15 and float(value5) < 2 and (float(value7) < (float(value10)+5) or float(value5) < (float(value10)+5)):
        return 'background-color: #590059'
    if float(value10) <= -11 and float(value10) > -15 and float(value7) < 2 and float(value5) < 2 and (float(value7) < (float(value10)+5) or float(value5) < (float(value10)+5)):
        return 'background-color: #800080'
    if float(value10) <= -6 and float(value10) > -11 and float(value7) < 2 and float(value5) < 2 and (float(value7) < (float(value10)+5) or float(value5) < (float(value10)+5)):
        return 'background-color: #d8b2d8'
    elif float(value10) <= -2 and float(value10) > -7 and float(value7) < 3 and float(value5) < 3 and (float(value7) < (float(value10)+4) or float(value5) < (float(value10)+4)):
        return 'background-color: #3EB9FB'
    elif float(value10) <= 2 and float(value10) > -2 and float(value7) > -2 and float(value5) > -2 and float(value7) < 2 and float(value5) < 2:
        return 'background-color: #CBEDFF'
    elif float(value10) >= 9 and float(value7) > 1 and float(value5) > 1  and ("11:" not in systemtime and "10:5" not in systemtime):
        return 'background-color: #ffd546'
    elif float(value10) >= 6 and float(value7) > 0 and float(value5) > 0  and ("11:" not in systemtime and "10:5" not in systemtime):
        return 'background-color: #fff0bc'
    elif float(value10) >= 3 and float(value7) > -2 and float(value5) > -2:
        return 'background-color: #F9FAFB'
    else:
        return 'background-color: #A1A1A1'

def apply_f10_buy_00(row):
    color = highlight_category_column_f10_buy_00(
        row["forecast_day_PCT10_change"],
        row["forecast_day_PCT7_change"],
        row["forecast_day_PCT5_change"],
        row["systemtime"],
    )
    # use the same color for every column in the row
    return pd.Series(color, index=row.index)

def apply_f10_sell_00(row):
    color = highlight_category_column_f10_sell_00(
        row["forecast_day_PCT10_change"],
        row["forecast_day_PCT7_change"],
        row["forecast_day_PCT5_change"],
        row["systemtime"],
    )
    # use the same color for every column in the row
    return pd.Series(color, index=row.index)

@st.cache_data(ttl=10)
def highlight_category_column_f10_buy_00(value10, value7, value5, systemtime):
    count_9_2 = _cnt('morning-volume-breakout-buy', '09:2')
    
    count_9_3 = _cnt('09_30:checkChartBuy/Sell-morningDown(LastDaybeforeGT0-OR-MidacpCrossedMorningHigh)', '9:3|9:4')

    count_9_3_s = _cnt('supertrend-morning-buy', '09:')

    count_9_3_c = _cnt('buy-morning-volume-breakout(Check-News)', '09:')

    if (count_9_2 > 10) and ("9:1" in systemtime or "09:2" in systemtime):
        return 'background-color: #A1A1A1'

    if (count_9_3_s >= 10 or count_9_3_c >= 6):
        if ("9:1" in systemtime or "09:2" in systemtime or "9:3" in systemtime or float(value10) < 6 or float(value10) > 11):
            return 'background-color: #A1A1A1'

    if ((count_9_3 < 8 and count_9_3_s < 6) or ("9:" not in systemtime and "10:00" not in systemtime) or (float(value10) >= 6)):
        """Highlights the entire row based on the 'Category' column value."""
        if float(value10) >= 15 and float(value7) > 7 and float(value5) > 7 and ( float(value10) > 10 or float(value7) > 10 or float(value5) > 10):
            return 'background-color: #590059'
        elif float(value10) >= 11 and float(value10) < 15 and float(value7) > 7 and float(value5) > 7 and ( float(value10) > 10 or float(value7) > 10 or float(value5) > 10):
            return 'background-color: #800080'
        elif float(value10) >= 6 and float(value10) < 11 and float(value7) > 0 and float(value5) > 0 and ( float(value10) > 7 or float(value7) > 5 or float(value5) > 5):
            return 'background-color: #d8b2d8'
        elif float(value10) >= -2 and float(value10) < 1 and float(value7) < 2 and float(value5) < 2 and float(value7) > -2 and float(value5) > -2:
            return 'background-color: #CBEDFF'
        elif float(value10) <= -9  and ("11:" not in systemtime and "10:5" not in systemtime):
            return 'background-color: #ffd546'
        elif float(value10) <= -6 and ("11:" not in systemtime and "10:5" not in systemtime):
            return 'background-color: #fff0bc'
        elif float(value10) < -3:
            return 'background-color: #A1A1A1'
        else:
            return 'background-color: #A1A1A1'
        
@st.cache_data(ttl=10)
def highlight_category_column_f10_sell_00(value10, value7, value5, systemtime):
    count_9_2 = _cnt('morning-volume-breakout-sell', '09:2')
    
    count_9_3 = _cnt('09_30:checkChartSell/Buy-morningup(LastDaybeforeLT0-OR-MidacpCrossedMorningLow)', '9:3|9:4')

    count_9_3_s = _cnt('supertrend-morning-sell', '09:')

    count_9_3_c = _cnt('sell-morning-volume-breakout(Check-News)', '09:')

    if (count_9_2 > 10) and ("9:1" in systemtime or "09:2" in systemtime):
        return 'background-color: #A1A1A1'

    if (count_9_3_s >= 10 or count_9_3_c >= 6):
        if ("9:1" in systemtime or "09:2" in systemtime or "9:3" in systemtime or float(value10) > -6 or float(value10) < -11):
            return 'background-color: #A1A1A1'

    if (((count_9_3 < 8 and count_9_3_s < 6) or ("9:" not in systemtime and "10:00" not in systemtime)) or (float(value10) <= -6)):
        """Highlights the entire row based on the 'Category' column value."""
        if float(value10) <= -15 and float(value7) < -7 and float(value5) < -7 and ( float(value10) < -10 or float(value7) < -10 or float(value5) < -10):
            return 'background-color: #590059'
        elif float(value10) <= -11 and float(value10) > -15 and float(value7) < -7 and float(value5) < -7 and ( float(value10) < -10 or float(value7) < -10 or float(value5) < -10):
            return 'background-color: #800080'
        elif float(value10) <= -6 and float(value10) > -11 and float(value7) < 0 and float(value5) < 0 and ( float(value10) < -7 or float(value7) < -5 or float(value5) < -5):
            return 'background-color: #d8b2d8'
        elif float(value10) <= 2 and float(value10) > -1 and float(value7) > -2 and float(value5) > -2 and float(value7) < 2 and float(value5) < 2:
            return 'background-color: #CBEDFF'
        elif float(value10) >= 9 and ("11:" not in systemtime and "10:5" not in systemtime):
            return 'background-color: #ffd546'
        elif float(value10) >= 6 and ("11:" not in systemtime and "10:5" not in systemtime):
            return 'background-color: #fff0bc'
        elif float(value10) >= 3:
            return 'background-color: #A1A1A1'
        else:
            return 'background-color: #A1A1A1'

def apply_f10_buy_01(row):
    color = highlight_category_column_f10_buy_01(
        row["forecast_day_PCT10_change"],
        row["forecast_day_PCT7_change"],
        row["forecast_day_PCT5_change"],
        row["systemtime"],
    )
    # use the same color for every column in the row
    return pd.Series(color, index=row.index)

def apply_f10_sell_01(row):
    color = highlight_category_column_f10_sell_01(
        row["forecast_day_PCT10_change"],
        row["forecast_day_PCT7_change"],
        row["forecast_day_PCT5_change"],
        row["systemtime"],
    )
    # use the same color for every column in the row
    return pd.Series(color, index=row.index)

@st.cache_data(ttl=10)
def highlight_category_column_f10_buy_01(value10, value7, value5, systemtime):
    count_9_2 = _cnt('morning-volume-breakout-buy', '09:2')
    
    # count_9_3 = 0
    # try:
    #     coll = dbcl['09_30:checkChartBuy/Sell-morningDown(LastDaybeforeGT0-OR-MidacpCrossedMorningHigh)']
    #     count_9_3 = coll.count_documents({'systemtime': {'$regex': '9:3'}})
    # except Exception:
    #     pass

    # count_9_3_s = 0
    # try:
    #     coll = dbcl['supertrend-morning-buy']
    #     count_9_3_s = coll.count_documents({'systemtime': {'$regex': '09:'}})
    # except Exception:
    #     pass

    # count_9_3_c = 0
    # try:
    #     coll = dbcl['buy-morning-volume-breakout(Check-News)']
    #     count_9_3_c = coll.count_documents({'systemtime': {'$regex': '09:'}})
    # except Exception:
    #     pass

    # if (count_9_3_s >= 10 or count_9_3_c >= 6):
    #     return 'background-color: #A1A1A1'

    # if (((count_9_3 < 6 and count_9_3_s < 6) or ("9:3" not in systemtime and "9:4" not in systemtime))
    #     ):
    
    if (count_9_2 > 10) and ("9:1" in systemtime or "09:2" in systemtime):
        return 'background-color: #A1A1A1'
    
    """Highlights the entire row based on the 'Category' column value."""
    if float(value10) >= 15 and float(value7) > 7 and float(value5) > 7 and ( float(value10) > 10 or float(value7) > 10 or float(value5) > 10):
        return 'background-color: #590059'
    elif float(value10) >= 11 and float(value10) < 15 and float(value7) > 7 and float(value5) > 7 and ( float(value10) > 10 or float(value7) > 10 or float(value5) > 10):
        return 'background-color: #800080'
    elif float(value10) >= 6 and float(value10) < 11 and float(value7) > 0 and float(value5) > 0 and ( float(value10) > 7 or float(value7) > 5 or float(value5) > 5):
        return 'background-color: #d8b2d8'
    elif float(value10) >= -2 and float(value10) < 1 and float(value7) < 2 and float(value5) < 2 and float(value7) > -2 and float(value5) > -2:
        return 'background-color: #CBEDFF'
    elif float(value10) <= -9  and ("11:" not in systemtime and "10:5" not in systemtime):
        return 'background-color: #ffd546'
    elif float(value10) <= -6 and ("11:" not in systemtime and "10:5" not in systemtime):
        return 'background-color: #fff0bc'
    elif float(value10) < -3:
        return 'background-color: #A1A1A1'
    else:
        return 'background-color: #A1A1A1'
        
@st.cache_data(ttl=10)
def highlight_category_column_f10_sell_01(value10, value7, value5, systemtime):
    count_9_2 = _cnt('morning-volume-breakout-sell', '09:2')
    
    # count_9_3 = 0
    # try:
    #     coll = dbcl['09_30:checkChartSell/Buy-morningup(LastDaybeforeLT0-OR-MidacpCrossedMorningLow)']
    #     count_9_3 = coll.count_documents({'systemtime': {'$regex': '9:3'}})
    # except Exception:
    #     pass

    # count_9_3_s = 0
    # try:
    #     coll = dbcl['supertrend-morning-sell']
    #     count_9_3_s = coll.count_documents({'systemtime': {'$regex': '09:'}})
    # except Exception:
    #     pass

    # count_9_3_c = 0
    # try:
    #     coll = dbcl['sell-morning-volume-breakout(Check-News)']
    #     count_9_3_c = coll.count_documents({'systemtime': {'$regex': '09:'}})
    # except Exception:
    #     pass

    # if (count_9_3_s >= 10 or count_9_3_c >= 6):
    #     return 'background-color: #A1A1A1'

    # if (((count_9_3 < 6 and count_9_3_s < 6) or ("9:3" not in systemtime and "9:4" not in systemtime))):
    #     """Highlights the entire row based on the 'Category' column value."""
    
    if (count_9_2 > 10) and ("9:1" in systemtime or "09:2" in systemtime):
        return 'background-color: #A1A1A1'

    if float(value10) <= -15 and float(value7) < -7 and float(value5) < -7 and ( float(value10) < -10 or float(value7) < -10 or float(value5) < -10):
        return 'background-color: #590059'
    elif float(value10) <= -11 and float(value10) > -15 and float(value7) < -7 and float(value5) < -7 and ( float(value10) < -10 or float(value7) < -10 or float(value5) < -10):
        return 'background-color: #800080'
    elif float(value10) <= -6 and float(value10) > -11 and float(value7) < 0 and float(value5) < 0 and ( float(value10) < -7 or float(value7) < -5 or float(value5) < -5):
        return 'background-color: #d8b2d8'
    elif float(value10) <= 2 and float(value10) > -1 and float(value7) > -2 and float(value5) > -2 and float(value7) < 2 and float(value5) < 2:
        return 'background-color: #CBEDFF'
    elif float(value10) >= 9 and ("11:" not in systemtime and "10:5" not in systemtime):
        return 'background-color: #ffd546'
    elif float(value10) >= 6 and ("11:" not in systemtime and "10:5" not in systemtime):
        return 'background-color: #fff0bc'
    elif float(value10) >= 3:
        return 'background-color: #A1A1A1'
    else:
        return 'background-color: #A1A1A1'

def highlight_category_column_super(value):
    """Highlights the entire row based on the 'Category' column value."""
    if "0@@SUPER" in value:
        return 'background-color: #CBC3E3'

def apply_breakout_highlight(row):
    """Return a Series of styles for a row: preserve existing mlData styles
    but force pink for mlData when systemtime contains '10:' and mlData
    indicates a 'CROSSED' event.
    """
    styles = pd.Series('', index=row.index)
    try:
        # # Only apply this special pink highlight for chartlink1 views
        # if not chartlink1 and not testLearning and not applyBreakOut:
        #     # preserve existing mlData style
        #     ml_value = str(row.get('mlData', ''))
        #     system_time = str(row.get('systemtime'))
        #     try:
        #         styles['mlData'] = highlight_category_column(ml_value, system_time) or ''
        #     except Exception:
        #         styles['mlData'] = ''
        #     return styles

        ml_value = str(row.get('mlData', ''))
        system_time = str(row.get('systemtime'))
        f10ch = float(row.get('forecast_day_PCT10_change', 0) or 0)
        f7ch = float(row.get('forecast_day_PCT7_change', 0) or 0)
        f5ch = float(row.get('forecast_day_PCT5_change', 0) or 0)
        pct_day_change = float(row.get('PCT_day_change', 0) or 0)
        pct_day_change_pre1 = float(row.get('PCT_day_change_pre1', 0) or 0)
        pct_day_change_pre2 = float(row.get('PCT_day_change_pre2', 0) or 0)
        yearHighChange = float(row.get('yearHighChange', 0) or 0)
        yearLowChange = float(row.get('yearLowChange', 0) or 0)
        week2HighChange = float(row.get('week2HighChange', 0) or 0)
        week2LowChange = float(row.get('week2LowChange', 0) or 0)
        scrip = row.get('scrip')

        # Default to existing mlData style
        existing = ''
        try:
            existing = highlight_category_column(ml_value, system_time, f10ch) or ''
        except Exception:
            existing = ''

        
        # If systemtime contains '10:' and the scrip is present in the
        # 'crossed-day-high' collection, set mlData cell to pink.
        try:
            BUY_NEWS = 'buy-morning-volume-breakout(Check-News)'
            count = _cnt(BUY_NEWS, '09:|10:00:00')

            if count < 5:
                if _has_scrip(BUY_NEWS, scrip, '09:|10:00:00|10:05|10:1|10:2|10:3') and pct_day_change < 3.5:
                    styles['scrip'] = 'background-color: #E0FFDE'
                    return styles
            else:
                if _has_scrip(BUY_NEWS, scrip, '10:2|10:3|10:4|10:50') and pct_day_change < 3.5:
                    styles['scrip'] = 'background-color: #E0FFDE'
                    return styles

            
        except Exception:
            # fallback to existing style on any DB error
            pass

        try:
            SELL_NEWS = 'sell-morning-volume-breakout(Check-News)'
            count = _cnt(SELL_NEWS, '09:|10:00:00')
            count10 = _cnt(SELL_NEWS, '10:0|10:1')

            if count < 5 and count10 < 5:
                if _has_scrip(SELL_NEWS, scrip, '09:|10:00:00|10:05|10:1|10:2|10:3') and pct_day_change > -3.5:
                    styles['scrip'] = 'background-color: #FCCFD2'
                    return styles
            elif count < 5:
                if _has_scrip(SELL_NEWS, scrip, '09:|10:00:00|10:05|10:1|10:2|10:3', extra={'yearLowChange': {'$gt': 50}}) and pct_day_change > -3.5:
                    styles['scrip'] = 'background-color: #FCCFD2'
                    return styles
            else:
                if _has_scrip(SELL_NEWS, scrip, '10:2|10:3|10:4|10:50') and pct_day_change > -3.5:
                    styles['scrip'] = 'background-color: #FCCFD2'
                    return styles
        except Exception:
            # fallback to existing style on any DB error
            pass


        try:
            buy_n, buy_n2 = _mvb_filtered_lens('buy')
            if ('10:' in system_time and '10:4' not in system_time and '10:5' not in system_time) and scrip and buy_n < 8:
                if buy_n2 < 15:
                    try:
                        if _estimated_len('crossed-day-high') < 12 and _has_scrip('crossed-day-high', scrip):
                            _set_cell_style(styles, 'mlData', 'background-color: #fb87ec')
                            return styles
                    except Exception:
                        pass
                
                try:
                    CHART_BUY = '09_30:checkChartBuy/Sell-morningDown(LastDaybeforeGT0-OR-MidacpCrossedMorningHigh)'
                    if _estimated_len(CHART_BUY) < 5 and _has_scrip(CHART_BUY, scrip):
                        _set_cell_style(styles, 'mlData', 'background-color: #fb87ec')
                        return styles
                except Exception:
                    pass

                try:
                    if _estimated_len('supertrend-morning-buy') < 5 and _has_scrip('supertrend-morning-buy', scrip, '09:5|10:'):
                        _set_cell_style(styles, 'mlData', 'background-color: #fb87ec')
                        return styles
                except Exception:
                    pass


            sell_n, sell_n2 = _mvb_filtered_lens('sell')
            if ('10:' in system_time and '10:4' not in system_time and '10:5' not in system_time) and scrip and sell_n < 8:
                if sell_n2 < 15:
                    try:
                        if _estimated_len('crossed-day-low') < 12 and _has_scrip('crossed-day-low', scrip, '09:5|10:'):
                            _set_cell_style(styles, 'mlData', 'background-color: #fb87ec')
                            return styles
                    except Exception:
                        pass

                try:
                    CHART_SELL = '09_30:checkChartSell/Buy-morningup(LastDaybeforeLT0-OR-MidacpCrossedMorningLow)'
                    if _estimated_len(CHART_SELL) < 5 and _has_scrip(CHART_SELL, scrip):
                        _set_cell_style(styles, 'mlData', 'background-color: #fb87ec')
                        return styles
                except Exception:
                    pass

                try:
                    if _estimated_len('supertrend-morning-sell') < 5 and _has_scrip('supertrend-morning-sell', scrip, '09:5|10:'):
                        _set_cell_style(styles, 'mlData', 'background-color: #fb87ec')
                        return styles
                except Exception:
                    pass
        except Exception:
            # fallback to existing style on any DB error
            pass

        _set_cell_style(styles, 'mlData', existing)
    except Exception:
        pass
    return styles

# Too many hits in the opening 09:20 / 09:25 slots = broad market move, not a stock signal.
_BREAKOUT_OPENING_SLOTS = (' 09:20:', ' 09:25:')
_BREAKOUT_OPENING_MAX = 3


def _breakout_colour_enabled(coll_name):
    """False when the collection has more than 3 records at 09:20 or more than 3 at 09:25."""
    return all(
        len(_scrips(coll_name, slot)) <= _BREAKOUT_OPENING_MAX
        for slot in _BREAKOUT_OPENING_SLOTS
    )


# Breakout-Beey-2 / Breakout-Siill-2 busy-opening rule: when 09:15 + 09:20 + 09:25 records
# total >= 3, or 09:20 + 09:25 + 09:30 records total >= 3, keep only records matching ANY
# clause below (each clause's conditions must all hold), and always under the tail cap:
#   Beey:  (-3 < PCT_day_change < -2
#           or (-4 < PCT_day_change < -2 and lowTail > 1)
#           or lowTail > 1.8)
#          and lowTail < 3.5
#   Siill: (2 < PCT_day_change < 3
#           or (2 < PCT_day_change < 4 and highTail > 1)
#           or highTail > 1.8)
#          and highTail < 3.5
_BREAKOUT2_OPENING_SLOTS = (' 09:15:', ' 09:20:', ' 09:25:')
_BREAKOUT2_OPENING_SLOTS1 = (' 09:20:', ' 09:25:', ' 09:30:')
_BREAKOUT2_OPENING_MIN = 3
_BREAKOUT2_RULE = {
    # the tail cap (< 3.5) is part of every clause, so it holds whichever clause matches
    'Breakout-Beey-2': [
        {'PCT_day_change': {'$gt': -3, '$lt': -2}, 'lowTail': {'$lt': 3.5}},
        {'PCT_day_change': {'$gt': -4, '$lt': -2}, 'lowTail': {'$gt': 1, '$lt': 3.5}},
        {'lowTail': {'$gt': 1.8, '$lt': 3.5}},
    ],
    'Breakout-Siill-2': [
        {'PCT_day_change': {'$gt': 2, '$lt': 3}, 'highTail': {'$lt': 3.5}},
        {'PCT_day_change': {'$gt': 2, '$lt': 4}, 'highTail': {'$gt': 1, '$lt': 3.5}},
        {'highTail': {'$gt': 1.8, '$lt': 3.5}},
    ],
}
_BREAKOUT2_PCT_OPS = {
    '$lt': lambda s, v: s < v,
    '$lte': lambda s, v: s <= v,
    '$gt': lambda s, v: s > v,
    '$gte': lambda s, v: s >= v,
}


def breakout2_opening_heavy(coll_name):
    """True when either opening window (09:15+09:20+09:25, or 09:20+09:25+09:30)
    has 3 or more records in total."""
    return any(
        sum(_cnt(coll_name, slot) for slot in slots) >= _BREAKOUT2_OPENING_MIN
        for slots in (_BREAKOUT2_OPENING_SLOTS, _BREAKOUT2_OPENING_SLOTS1)
    )


def breakout2_extra(coll_name):
    """Extra Mongo filter for the collection: the busy-opening rule ($or of the clauses) when heavy, else {}."""
    rule = _BREAKOUT2_RULE.get(coll_name)
    if rule and breakout2_opening_heavy(coll_name):
        return {'$or': [{f: dict(ops) for f, ops in clause.items()} for clause in rule]}
    return {}


def breakout2_filter_df(coll_name, df):
    """Apply the same rule to a DataFrame of that collection (a missing field fails its clause)."""
    rule = _BREAKOUT2_RULE.get(coll_name)
    if df is None or not rule or not breakout2_opening_heavy(coll_name):
        return df
    keep = pd.Series(False, index=df.index)
    for clause in rule:
        ok = pd.Series(True, index=df.index)
        for field, ops in clause.items():
            if field not in df.columns:
                ok &= False
                continue
            col = pd.to_numeric(df[field], errors='coerce')
            for op, val in ops.items():
                ok &= _BREAKOUT2_PCT_OPS[op](col, val).fillna(False)
        keep |= ok
    return df[keep]


def apply_breakout_highlight_volume(row):
    """Return a Series of styles for a row: preserve existing mlData styles
    but force pink for mlData when systemtime contains '10:' and mlData
    indicates a 'CROSSED' event.
    """
    styles = pd.Series('', index=row.index)
    try:
        # # Only apply this special pink highlight for chartlink1 views
        # if not chartlink1 and not testLearning and not applyBreakOut:
        #     # preserve existing mlData style
        #     ml_value = str(row.get('mlData', ''))
        #     system_time = str(row.get('systemtime'))
        #     try:
        #         styles['mlData'] = highlight_category_column(ml_value, system_time) or ''
        #     except Exception:
        #         styles['mlData'] = ''
        #     return styles

        ml_value = str(row.get('mlData', ''))
        system_time = str(row.get('systemtime'))
        f10ch = float(row.get('forecast_day_PCT10_change', 0) or 0)
        f7ch = float(row.get('forecast_day_PCT7_change', 0) or 0)
        f5ch = float(row.get('forecast_day_PCT5_change', 0) or 0)
        pct_day_change = float(row.get('PCT_day_change', 0) or 0)
        pct_day_change_pre1 = float(row.get('PCT_day_change_pre1', 0) or 0)
        pct_day_change_pre2 = float(row.get('PCT_day_change_pre2', 0) or 0)
        yearHighChange = float(row.get('yearHighChange', 0) or 0)
        yearLowChange = float(row.get('yearLowChange', 0) or 0)
        week2HighChange = float(row.get('week2HighChange', 0) or 0)
        week2LowChange = float(row.get('week2LowChange', 0) or 0)
        scrip = row.get('scrip')

        # Default to existing mlData style
        existing = ''
        try:
            existing = highlight_category_column(ml_value, system_time, f10ch) or ''
        except Exception:
            existing = ''

        # Green skipped when year5HighChange > 0; red skipped when year5LowChange < 0
        # (values from the Breakout-Beey-2 / Breakout-Siill-2 record).
        # When 09:15+09:20+09:25 or 09:20+09:25+09:30 records total >= 3, only records
        # matching the busy-opening rule are coloured (_BREAKOUT2_RULE).
        if _has_scrip(
            'Breakout-Beey-2', scrip,
            extra={'year5HighChange': {'$not': {'$gt': 0}}, **breakout2_extra('Breakout-Beey-2')}
        ):
            styles['scrip'] = 'background-color: #009600'
            return styles

        if _has_scrip(
            'Breakout-Siill-2', scrip,
            extra={'year5LowChange': {'$not': {'$lt': 0}}, **breakout2_extra('Breakout-Siill-2')}
        ):
            styles['scrip'] = 'background-color: #e50e1d'
            return styles

        
    except Exception:
        pass
    return styles

def apply_breakout_highlight_ml(row):
    """Return a Series of styles for a row: preserve existing mlData styles
    but force pink for mlData when systemtime contains '10:' and mlData
    indicates a 'CROSSED' event.
    """
    styles = pd.Series('', index=row.index)
    try:
        pct_day_change = float(row.get('PCT_day_change', 0) or 0)
        scrip = row.get('scrip')

        if zshortTerm:
            if _has_scrip('Breakout-Beey-2', scrip):
                styles['scrip'] = 'background-color: #009600'
                return styles
            if _has_scrip('Breakout-Siill-2', scrip):
                styles['scrip'] = 'background-color: #e50e1d'
                return styles

    except Exception:
        pass
    return styles


def get_chartlink_collections():
    """Get list of collection names in chartlink database"""
    return sorted(_chartlink_names())

def get_collection_scrips(collection_name):
    """Get unique scrips from a collection"""
    collection = dbcl[collection_name]
    scrips = collection.distinct('scrip')
    return sorted(scrips) if scrips else []

def set_selected_collection(collection_name):
    """Set the selected collection globally"""
    global selected_collection
    selected_collection = collection_name

def get_selected_collection():
    """Get the currently selected collection"""
    global selected_collection
    return selected_collection

@st.cache_data(ttl=10)
def _getdf_cached(collection_name):
    collection = dbcl[collection_name]
    df = pd.DataFrame(list(collection.find({}, {'_id': 0})))
    
    # Filter by selected collection scrips if set
    selected_coll = get_selected_collection()
    if selected_coll and selected_coll != "All":
        try:
            scrips = get_collection_scrips(selected_coll)
            if scrips:
                df = df[df['scrip'].isin(scrips)]
        except Exception as e:
            print(f"Error filtering by collection: {e}")
    
    try:
        df['PCT_day_change'] = pd.to_numeric(df['PCT_day_change'])
        df['PCT_change'] = pd.to_numeric(df['PCT_change'], errors='coerce')
        df['PCT_day_change_pre1'] = pd.to_numeric(df['PCT_day_change_pre1'], errors='coerce')
        df['PCT_day_change_pre2'] = pd.to_numeric(df['PCT_day_change_pre2'], errors='coerce')

        df['highTail'] = pd.to_numeric(df['highTail'], errors='coerce')
        df['lowTail'] = pd.to_numeric(df['lowTail'], errors='coerce')
        df['year5HighChange'] = pd.to_numeric(df['year5HighChange'], errors='coerce')
        df['yearHighChange'] = pd.to_numeric(df['year5HighChange'], errors='coerce')
        df['yearLowChange'] = pd.to_numeric(df['yearLowChange'], errors='coerce')
        df['month3HighChange'] = pd.to_numeric(df['month3HighChange'], errors='coerce')
        df['month3LowChange'] = pd.to_numeric(df['month3LowChange'], errors='coerce')
        df['monthHighChange'] = pd.to_numeric(df['monthHighChange'], errors='coerce')
        df['monthLowChange'] = pd.to_numeric(df['monthLowChange'], errors='coerce')
        df['week2HighChange'] = pd.to_numeric(df['week2HighChange'], errors='coerce')
        df['week2LowChange'] = pd.to_numeric(df['week2LowChange'], errors='coerce')
        df['weekHighChange'] = pd.to_numeric(df['weekHighChange'], errors='coerce')
        df['weekLowChange'] = pd.to_numeric(df['weekLowChange'], errors='coerce')
        df['forecast_day_PCT10_change'] = pd.to_numeric(df['forecast_day_PCT10_change'], errors='coerce')
        df['forecast_day_PCT7_change'] = pd.to_numeric(df['forecast_day_PCT7_change'], errors='coerce')
        df['forecast_day_PCT5_change'] = pd.to_numeric(df['forecast_day_PCT5_change'], errors='coerce')
        if 'year5LowChange' in df.columns:
            df['year5LowChange'] = pd.to_numeric(df['year5LowChange'], errors='coerce')
        if 'year2HighChange' in df.columns:
            df['year2HighChange'] = pd.to_numeric(df['year2HighChange'], errors='coerce')
        if 'year2LowChange' in df.columns:
            df['year2LowChange'] = pd.to_numeric(df['year2LowChange'], errors='coerce')
        df['systemtime'] = pd.to_datetime(df['systemtime']).dt.time.astype(str)
        df['mlData'] = df['mlData'].fillna('').astype(str)
    except KeyError as e:
        print(f"")
    return df

def getdf(collection_name):
    return filter_df_by_scrip_index(_getdf_cached(collection_name))

def _resolve_collection(collection_name):
    """Resolve a collection from chartlink (preferred) or Nsedata."""
    if collection_name in _chartlink_names():
        return dbcl[collection_name]
    return dbnse[collection_name]

def _coerce_intersect_columns(df):
    """Best-effort numeric/time coercion for intersected frames (schemas may differ)."""
    numeric_cols = [
        'PCT_day_change', 'PCT_change', 'PCT_day_change_pre1', 'PCT_day_change_pre2',
        'highTail', 'lowTail', 'year5HighChange', 'year5LowChange',
        'year2HighChange', 'year2LowChange', 'yearHighChange', 'yearLowChange',
        'month3HighChange', 'month3LowChange', 'monthHighChange', 'monthLowChange',
        'week2HighChange', 'week2LowChange', 'weekHighChange', 'weekLowChange',
        'forecast_day_PCT10_change', 'forecast_day_PCT7_change', 'forecast_day_PCT5_change',
        'forecast_day_PCT4_change', 'forecast_day_PCT3_change',
    ]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')
    for col in ('systemtime', 'systemtime_merged'):
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors='coerce').dt.time.astype(str)
    if 'mlData' in df.columns:
        df['mlData'] = df['mlData'].fillna('').astype(str)
    return df

@st.cache_data(ttl=10)
def _getintersectdf_cached(collection_name1, collection_name2):
    collection1 = _resolve_collection(collection_name1)
    collection2 = _resolve_collection(collection_name2)
    df1 = pd.DataFrame(list(collection1.find({}, {'_id': 0})))
    df2 = pd.DataFrame(list(collection2.find({}, {'_id': 0})))
    expected_columns = list(set(df1.columns)) if not df1.empty else []
    df = pd.DataFrame(columns=expected_columns)
    if df1.empty or df2.empty or 'scrip' not in df1.columns or 'scrip' not in df2.columns:
        return df
    try:
        df = df1.merge(
            df2,
            on='scrip',
            how='inner',
            suffixes=('', '_merged')
        )
        df = _coerce_intersect_columns(df)
    except Exception as e:
        print(f"getintersectdf error: {e}")

    return df

def getintersectdf(collection_name1, collection_name2):
    return filter_df_by_scrip_index(_getintersectdf_cached(collection_name1, collection_name2))

@st.cache_data(ttl=10)
def _getintersectdf_ml_cached(collection_name1, collection_name2):
    collection1 = dbnse[collection_name1]
    collection2 = dbnse[collection_name2]
    df1 = pd.DataFrame(list(collection1.find({}, {'_id': 0})))
    df2 = pd.DataFrame(list(collection2.find({}, {'_id': 0})))
    expected_columns = list(set(df1.columns))
    df = pd.DataFrame(columns=expected_columns)
    try:
        df = df1.merge(
            df2,
            on='scrip',
            how='inner',
            suffixes=('', '_merged')
        )
        df['PCT_day_change'] = pd.to_numeric(df['PCT_day_change'])
        df['PCT_change'] = pd.to_numeric(df['PCT_change'], errors='coerce')
        df['PCT_day_change_pre1'] = pd.to_numeric(df['PCT_day_change_pre1'], errors='coerce')
        df['PCT_day_change_pre2'] = pd.to_numeric(df['PCT_day_change_pre2'], errors='coerce')

        df['highTail'] = pd.to_numeric(df['highTail'], errors='coerce')
        df['lowTail'] = pd.to_numeric(df['lowTail'], errors='coerce')
        df['year5HighChange'] = pd.to_numeric(df['year5HighChange'], errors='coerce')
        df['yearHighChange'] = pd.to_numeric(df['year5HighChange'], errors='coerce')
        df['yearLowChange'] = pd.to_numeric(df['yearLowChange'], errors='coerce')
        df['month3HighChange'] = pd.to_numeric(df['month3HighChange'], errors='coerce')
        df['month3LowChange'] = pd.to_numeric(df['month3LowChange'], errors='coerce')
        df['monthHighChange'] = pd.to_numeric(df['monthHighChange'], errors='coerce')
        df['monthLowChange'] = pd.to_numeric(df['monthLowChange'], errors='coerce')
        df['week2HighChange'] = pd.to_numeric(df['week2HighChange'], errors='coerce')
        df['week2LowChange'] = pd.to_numeric(df['week2LowChange'], errors='coerce')
        df['weekHighChange'] = pd.to_numeric(df['weekHighChange'], errors='coerce')
        df['weekLowChange'] = pd.to_numeric(df['weekLowChange'], errors='coerce')
        df['forecast_day_PCT10_change'] = pd.to_numeric(df['forecast_day_PCT10_change'], errors='coerce')
        df['forecast_day_PCT7_change'] = pd.to_numeric(df['forecast_day_PCT7_change'], errors='coerce')
        df['forecast_day_PCT5_change'] = pd.to_numeric(df['forecast_day_PCT5_change'], errors='coerce')
        if 'year5LowChange' in df.columns:
            df['year5LowChange'] = pd.to_numeric(df['year5LowChange'], errors='coerce')
        if 'year2HighChange' in df.columns:
            df['year2HighChange'] = pd.to_numeric(df['year2HighChange'], errors='coerce')
        if 'year2LowChange' in df.columns:
            df['year2LowChange'] = pd.to_numeric(df['year2LowChange'], errors='coerce')
        df['kNeighboursValue_reg'] = pd.to_numeric(df['kNeighboursValue_reg'], errors='coerce')
        df['mlpValue_reg'] = pd.to_numeric(df['mlpValue_reg'], errors='coerce')
        df['kNeighboursValue_reg_merged'] = pd.to_numeric(df['kNeighboursValue_reg_merged'], errors='coerce')
        df['mlpValue_reg_merged'] = pd.to_numeric(df['mlpValue_reg_merged'], errors='coerce')
    except KeyError as e:
        print(f"")

    return df

def getintersectdf_ml(collection_name1, collection_name2):
    return filter_df_by_scrip_index(_getintersectdf_ml_cached(collection_name1, collection_name2))

@st.cache_data(ttl=10)
def _getdfResult_cached(collection_name):
    collection = dbcl[collection_name]
    df = pd.DataFrame(list(collection.find({}, {'_id': 0})))
    
    # Filter by selected collection scrips if set
    selected_coll = get_selected_collection()
    if selected_coll and selected_coll != "All":
        try:
            scrips = get_collection_scrips(selected_coll)
            if scrips:
                df = df[df['scrip'].isin(scrips)]
        except Exception as e:
            print(f"Error filtering by collection: {e}")
    
    try:
        df['PCT_day_change'] = pd.to_numeric(df['PCT_day_change'])
        df['PCT_change'] = pd.to_numeric(df['PCT_change'], errors='coerce')
        df['PCT_day_change_pre1'] = pd.to_numeric(df['PCT_day_change_pre1'], errors='coerce')
        df['PCT_day_change_pre2'] = pd.to_numeric(df['PCT_day_change_pre2'], errors='coerce')

        df['highTail'] = pd.to_numeric(df['highTail'], errors='coerce')
        df['lowTail'] = pd.to_numeric(df['lowTail'], errors='coerce')
        df['year5HighChange'] = pd.to_numeric(df['year5HighChange'], errors='coerce')
        df['yearHighChange'] = pd.to_numeric(df['year5HighChange'], errors='coerce')
        df['yearLowChange'] = pd.to_numeric(df['yearLowChange'], errors='coerce')
        df['month3HighChange'] = pd.to_numeric(df['month3HighChange'], errors='coerce')
        df['month3LowChange'] = pd.to_numeric(df['month3LowChange'], errors='coerce')
        df['monthHighChange'] = pd.to_numeric(df['monthHighChange'], errors='coerce')
        df['monthLowChange'] = pd.to_numeric(df['monthLowChange'], errors='coerce')
        df['week2HighChange'] = pd.to_numeric(df['week2HighChange'], errors='coerce')
        df['week2LowChange'] = pd.to_numeric(df['week2LowChange'], errors='coerce')
        df['weekHighChange'] = pd.to_numeric(df['weekHighChange'], errors='coerce')
        df['weekLowChange'] = pd.to_numeric(df['weekLowChange'], errors='coerce')
        df['forecast_day_PCT10_change'] = pd.to_numeric(df['forecast_day_PCT10_change'], errors='coerce')
        df['forecast_day_PCT7_change'] = pd.to_numeric(df['forecast_day_PCT7_change'], errors='coerce')
        df['forecast_day_PCT5_change'] = pd.to_numeric(df['forecast_day_PCT5_change'], errors='coerce')
        if 'year5LowChange' in df.columns:
            df['year5LowChange'] = pd.to_numeric(df['year5LowChange'], errors='coerce')
        if 'year2HighChange' in df.columns:
            df['year2HighChange'] = pd.to_numeric(df['year2HighChange'], errors='coerce')
        if 'year2LowChange' in df.columns:
            df['year2LowChange'] = pd.to_numeric(df['year2LowChange'], errors='coerce')
        df['systemtime'] = pd.to_datetime(df['systemtime']).dt.time.astype(str)
        df['kNeighboursValue_reg'] = pd.to_numeric(df['kNeighboursValue_reg'], errors='coerce')
        df['mlpValue_reg'] = pd.to_numeric(df['mlpValue_reg'], errors='coerce')
        df['kNeighboursValue_reg_other'] = pd.to_numeric(df['kNeighboursValue_reg_other'], errors='coerce')
        df['mlpValue_reg_other'] = pd.to_numeric(df['mlpValue_reg_other'], errors='coerce')
        df['intradaytech'] = df['intradaytech'].fillna('').astype(str)
        df['index'] = df['index'].fillna('').astype(str)
        
    except KeyError as e:
        print(f"KeyError: {e}")
    return df

def getdfResult(collection_name):
    return filter_df_by_scrip_index(_getdfResult_cached(collection_name))

def _ensure_chart_preview_sidebar():
    """Standalone report pages (not via index) still get the left-bar chart settings."""
    if 'selected_page' in st.session_state:
        return
    try:
        render_scrip_index_sidebar()
        _chart_preview.render_sidebar_controls()
        _news_preview.render_sidebar_controls()
    except Exception as e:
        if 'duplicate' not in type(e).__name__.lower() and 'duplicate' not in str(e).lower():
            raise


# ------------------------------------------------ buy_all / sell_all cross rule
# A scrip in BOTH chartlink.buy_all_processor and sell_all_processor:
#   - both tables hit it in an opening slot (09:10/09:15/09:20/09:25) -> whole row struck out
#   - else buy first, sell later -> whole row light red
#   - else sell first, buy later -> whole row light green
# Applied on every page/widget after the base row colour and the whole-row f10
# rules, but before the column-specific rules (scrip green/red, mlData pink, ...),
# so those single-column colours still win.
_BS_CROSS_BUY = 'buy_all_processor'
_BS_CROSS_SELL = 'sell_all_processor'
_BS_CROSS_OPENING = (' 09:10:', ' 09:15:', ' 09:20:', ' 09:25:')
_BS_CROSS_LIGHT_RED = 'background-color: #FFCDD2'
_BS_CROSS_LIGHT_GREEN = 'background-color: #C8F7C5'
_STRIKE = '\u0336'


def _first_and_opening(coll_name):
    """{scrip: earliest systemtime}, {scrips hit in an opening slot}."""
    first, opening = {}, set()
    try:
        for d in dbcl[coll_name].find({}, {'scrip': 1, 'systemtime': 1, '_id': 0}):
            s = str(d.get('scrip') or '').strip().upper()
            t = str(d.get('systemtime') or '')
            if not s:
                continue
            if t and (s not in first or t < first[s]):
                first[s] = t
            if any(slot in t for slot in _BS_CROSS_OPENING):
                opening.add(s)
    except Exception:
        pass
    return first, opening


def buy_sell_cross_status():
    """(struck, buy_then_sell, sell_then_buy) scrip sets; TTL-cached."""
    def _b():
        b_first, b_open = _first_and_opening(_BS_CROSS_BUY)
        s_first, s_open = _first_and_opening(_BS_CROSS_SELL)
        struck = frozenset(b_open & s_open)
        buy_then_sell, sell_then_buy = set(), set()
        for s in set(b_first) & set(s_first):
            if b_first[s] < s_first[s]:
                buy_then_sell.add(s)
            elif s_first[s] < b_first[s]:
                sell_then_buy.add(s)
        return struck, frozenset(buy_then_sell), frozenset(sell_then_buy)
    return _lookup(('bs_cross',), _b)


def apply_buy_sell_cross_row(row):
    """Whole-row light red (buy then sell) / light green (sell then buy);
    nothing when the row is struck out (opening hit in both tables)."""
    styles = pd.Series('', index=row.index)
    try:
        scrip = str(row.get('scrip') or '').strip().upper()
        if not scrip:
            return styles
        struck, buy_then_sell, sell_then_buy = buy_sell_cross_status()
        if scrip in struck:
            return styles  # strike-out takes priority over the order colour
        if scrip in buy_then_sell:
            styles[:] = _BS_CROSS_LIGHT_RED
        elif scrip in sell_then_buy:
            styles[:] = _BS_CROSS_LIGHT_GREEN
    except Exception:
        pass
    return styles


def _strike_text(value):
    """Display text with every character struck through (st.dataframe ignores
    CSS text-decoration, so the strike is drawn with U+0336)."""
    if value is None:
        return ''
    try:
        if pd.isna(value):
            return ''
    except (TypeError, ValueError):
        pass
    if isinstance(value, float):
        text = f"{value:.2f}"
    else:
        text = str(value)
    return ''.join(ch + _STRIKE for ch in text)


def apply_buy_sell_cross(df_styled, df):
    """Add the buy_all/sell_all cross rule to a Styler: row colour + struck rows."""
    try:
        if df is None or df.empty or 'scrip' not in df.columns:
            return df_styled
        df_styled = df_styled.apply(apply_buy_sell_cross_row, axis=1)
        struck, _, _ = buy_sell_cross_status()
        if struck:
            keys = df['scrip'].astype(str).str.strip().str.upper()
            rows = df.index[keys.isin(struck)]
            if len(rows):
                df_styled = df_styled.format(_strike_text, subset=pd.IndexSlice[rows, :])
    except Exception as e:
        print(f"buy/sell cross rule skipped: {e}")
    return df_styled


_AFTER_0935_MIN = 9 * 60 + 35
_CHECK_NEWS_SCRIP_BG = ('#E0FFDE', '#FCCFD2')      # apply_breakout_highlight scrip colours


def _scrip_coloured_by_breakout_rules(row):
    """True when the scrip cell gets the Check-News light green / pink colour
    (apply_breakout_highlight) or the Breakout-Beey-2 / Breakout-Siill-2 colour
    (apply_breakout_highlight_volume)."""
    try:
        sty = str(apply_breakout_highlight(row).get('scrip', '') or '')
        if any(c.lower() in sty.lower() for c in _CHECK_NEWS_SCRIP_BG):
            return True
    except Exception:
        pass
    try:
        if str(apply_breakout_highlight_volume(row).get('scrip', '') or '').strip():
            return True
    except Exception:
        pass
    return False


def filter_df_after_0935(df, name):
    """Data filtering 'Only stocks after 09:35': keep rows whose systemtime is after 09:35;
    earlier rows (09:35 and before) stay only when the Check-News or
    Breakout-Beey-2 / Breakout-Siill-2 rules colour their scrip.
    Tables named ...BuyAllProcessor... / ...SellAllProcessor... are left as they are.
    Rows with no readable systemtime are kept."""
    try:
        if AFTER_0935_FILTER not in current_data_filters():
            return df
        if df is None or getattr(df, 'empty', True) or 'systemtime' not in df.columns:
            return df
        if 'BuyAllProcessor' in str(name) or 'SellAllProcessor' in str(name):
            return df
        hm = df['systemtime'].astype(str).str.extract(r'(\d{1,2}):(\d{2})(?::\d{2}(?:\.\d+)?)?\s*$')
        mins = pd.to_numeric(hm[0], errors='coerce') * 60 + pd.to_numeric(hm[1], errors='coerce')
        early = (mins <= _AFTER_0935_MIN).fillna(False)      # 09:35 and before; blank time is kept
        if not early.any():
            return df
        keep = ~early
        for i in df.index[early]:
            if _scrip_coloured_by_breakout_rules(df.loc[i]):
                keep.loc[i] = True
        return df[keep]
    except Exception as e:
        print(f"after-09:35 filter skipped: {e}")
        return df


def render(st, df, name, height=110, color='NA', column_order=column_order_default, column_conf=column_config_default, renderml=False, renderf10buy=False, renderf10sell=False, f10=0, renderf10buy00=False, renderf10sell00=False, renderf10buy01=False, renderf10sell01=False, applyBreakOut=False, dontapplybreakout=False, noColourFilter=False):
    _ensure_chart_preview_sidebar()
    caller = inspect.currentframe().f_back
    news_widget_id = f"{caller.f_code.co_filename}:{caller.f_lineno}:{name}"
    df = filter_df_by_scrip_index(df)
    df = filter_df_after_0935(df, name)
    df = _news_preview.sort_dataframe_by_news(st, df, news_widget_id)
    st.write("********"+ name + "********")
    # try:
    #     df = df[
    #             ((abs(df['monthLowChange']) > 3) | (abs(df['monthHighChange']) > 3)) | ((abs(df['month3LowChange']) > 10) | (abs(df['month3HighChange']) > 10))
    #             ]
    # except KeyError as e:
    #     print("")
    
    # try:
    #     df = df[
    #             ((abs(df['PCT_change']) - abs(df['PCT_day_change'])) < 4) 
    #             ]
    # except KeyError as e:
    #     print("")

    # try:
    #     df = df[
    #             (df['highTail'] < 3.3) & (df['lowTail'] < 3.3)
    #             ]
    # except KeyError as e:
    #     print("")
    # #
    # # Main Code Execution

    if renderml:
        df_styled = highlight_category_row(df, color=color)
        # buy_all/sell_all cross: before column rules so they keep priority.
        df_styled = apply_buy_sell_cross(df_styled, df)
        # Check-News light green/pink scrip + pink mlData: every page.
        if (noColourFilter == False) and (dontapplybreakout != True):
            df_styled = df_styled.apply(apply_breakout_highlight, axis=1)
        # Green/red scrip for Breakout-Beey-2 / Breakout-Siill-2 hits: every page.
        if dontapplybreakout != True:
            df_styled = df_styled.apply(apply_breakout_highlight_volume, axis=1)
        _news_preview.display_dataframe(st, df_styled, height=height, column_order=column_order, column_config=column_conf, use_container_width=True, news_widget_id=news_widget_id)
    elif (df.empty):
        _news_preview.display_dataframe(st, df, height=height, column_order=column_order, column_config=column_conf, use_container_width=True, news_widget_id=news_widget_id)
    else:
        df_styled = highlight_category_row(df, color=color)

        if renderf10buy:
            df_styled = df_styled.apply(apply_f10_buy, axis=1)
        elif renderf10sell:
            df_styled = df_styled.apply(apply_f10_sell, axis=1)
        elif renderf10buy00:
            df_styled = df_styled.apply(apply_f10_buy_00, axis=1)
        elif renderf10sell00:
            df_styled = df_styled.apply(apply_f10_sell_00, axis=1)
        elif renderf10buy01:
            df_styled = df_styled.apply(apply_f10_buy_01, axis=1)
        elif renderf10sell01:
            df_styled = df_styled.apply(apply_f10_sell_01, axis=1)

        # highBuy/highSell-style frames may lack systemtime; skip f10 row style then
        if 'Buy' in name and 'systemtime' in df.columns:
            df_styled = df_styled.apply(apply_f10_buy_01, axis=1)
        if 'Sell' in name and 'systemtime' in df.columns:
            df_styled = df_styled.apply(apply_f10_sell_01, axis=1)

        # buy_all/sell_all cross: after the whole-row f10 colours (so it wins over
        # them), before the column rules below (so they keep priority).
        df_styled = apply_buy_sell_cross(df_styled, df)

        
        if (not df.empty):
            if ((chartlink0) and (color == 'G' or color == 'R')):
                df_styled = df_styled.apply(apply_highlight_column, axis=1)
            else:
                df_styled = df_styled.apply(apply_highlight_column, axis=1)
    
        
        # Check-News light green/pink scrip + pink mlData: every page.
        if (noColourFilter == False) and (dontapplybreakout != True):
            df_styled = df_styled.apply(apply_breakout_highlight, axis=1)
        # Green/red scrip for Breakout-Beey-2 / Breakout-Siill-2 hits: every page.
        if dontapplybreakout != True:
            df_styled = df_styled.apply(apply_breakout_highlight_volume, axis=1)
        _news_preview.display_dataframe(st, df_styled, height=height, column_order=column_order, column_config=column_conf, use_container_width=True, news_widget_id=news_widget_id)

@st.cache_data(ttl=10)
def _getdf_sandlterm_cached(collection_name, chartink=False):
    collection = None
    if chartink:
        collection = dbcl[collection_name]
    else:
        collection = dbnse[collection_name]
    df = pd.DataFrame(list(collection.find({}, {'_id': 0})))
    
    # Filter by selected collection scrips if set
    selected_coll = get_selected_collection()
    if selected_coll and selected_coll != "All":
        try:
            scrips = get_collection_scrips(selected_coll)
            if scrips:
                df = df[df['scrip'].isin(scrips)]
        except Exception as e:
            print(f"Error filtering by collection: {e}")
    
    # try:
    #     df['PCT_day_change'] = pd.to_numeric(df['PCT_day_change'])
    #     df['PCT_change'] = pd.to_numeric(df['PCT_change'], errors='coerce')
    #     df['PCT_day_change_pre1'] = pd.to_numeric(df['PCT_day_change_pre1'], errors='coerce')
    #     df['PCT_day_change_pre2'] = pd.to_numeric(df['PCT_day_change_pre2'], errors='coerce')

    #     df['highTail'] = pd.to_numeric(df['highTail'], errors='coerce')
    #     df['lowTail'] = pd.to_numeric(df['lowTail'], errors='coerce')
    #     df['year5HighChange'] = pd.to_numeric(df['year5HighChange'], errors='coerce')
    #     df['yearHighChange'] = pd.to_numeric(df['year5HighChange'], errors='coerce')
    #     df['yearLowChange'] = pd.to_numeric(df['yearLowChange'], errors='coerce')
    #     df['month3HighChange'] = pd.to_numeric(df['month3HighChange'], errors='coerce')
    #     df['month3LowChange'] = pd.to_numeric(df['month3LowChange'], errors='coerce')
    #     df['monthHighChange'] = pd.to_numeric(df['monthHighChange'], errors='coerce')
    #     df['monthLowChange'] = pd.to_numeric(df['monthLowChange'], errors='coerce')
    #     df['week2HighChange'] = pd.to_numeric(df['week2HighChange'], errors='coerce')
    #     df['week2LowChange'] = pd.to_numeric(df['week2LowChange'], errors='coerce')
    #     df['weekHighChange'] = pd.to_numeric(df['weekHighChange'], errors='coerce')
    #     df['weekLowChange'] = pd.to_numeric(df['weekLowChange'], errors='coerce')
    #     df['forecast_day_PCT10_change'] = pd.to_numeric(df['forecast_day_PCT10_change'], errors='coerce')
    #     df['forecast_day_PCT7_change'] = pd.to_numeric(df['forecast_day_PCT7_change'], errors='coerce')
    #     df['forecast_day_PCT5_change'] = pd.to_numeric(df['forecast_day_PCT5_change'], errors='coerce')
    #     df['systemtime'] = pd.to_datetime(df['systemtime']).dt.time.astype(str)
    #     df['mlData'] = df['mlData'].fillna('').astype(str)
    # except KeyError as e:
    #     print(f"")
    return df

def getdf_sandlterm(collection_name, chartink=False):
    return filter_df_by_scrip_index(_getdf_sandlterm_cached(collection_name, chartink=chartink))

def render_sandlterm_data(st, df, name, height=200, color='NA', column_order=column_order_sandlterm, column_conf=column_config_sandlterm):
    _ensure_chart_preview_sidebar()
    caller = inspect.currentframe().f_back
    news_widget_id = f"{caller.f_code.co_filename}:{caller.f_lineno}:{name}"
    df = filter_df_by_scrip_index(df)
    df = filter_df_after_0935(df, name)
    # Newest signal date first for all sandlterm widgets
    if df is not None and not df.empty and 'date' in df.columns:
        df = df.copy()
        df['_sort_date'] = pd.to_datetime(df['date'], errors='coerce')
        df = df.sort_values('_sort_date', ascending=False, na_position='last').drop(columns=['_sort_date'])
        df = df.reset_index(drop=True)
    df = _news_preview.sort_dataframe_by_news(st, df, news_widget_id)
    # test.py / sandlterm LG: futures=grey, industry set=light grey, else white
    if color == 'LG':
        df_styled = highlight_sandlterm_row(df)
    else:
        df_styled = highlight_category_row(df, color=color)
    df_styled = apply_buy_sell_cross(df_styled, df)
    st.write("********"+ name + "********")
    # Prefer configured order for known columns, then append any remaining df columns
    df_cols = [c for c in df.columns if c != '_id']
    preferred = [c for c in column_order if c in df_cols]
    remaining = [c for c in df_cols if c not in preferred]
    full_column_order = preferred + remaining
    _news_preview.display_dataframe(st, df_styled, height=height, column_order=full_column_order, column_config=column_conf, use_container_width=True, news_widget_id=news_widget_id)

def _filter_scan_news(df, sentiment):
    """Keep rows whose scrip_news overall_sentiment is Bullish or Bearish."""
    if df is None or getattr(df, "empty", True) or "scrip" not in getattr(df, "columns", []):
        return df if df is not None else pd.DataFrame()
    allowed = news_sentiment_scrips(sentiment)
    if not allowed:
        return df.iloc[0:0]
    keys = df["scrip"].astype(str).str.strip().str.upper()
    return df[keys.isin(allowed)]


def _scrip_news_by_sentiment(sentiment, scan_df):
    """Join recent medium/high conviction scrip news to the matching scan rows."""
    today = datetime.now().date()
    recent_dates = {today, today - timedelta(days=1)}
    query = {
        "overall_sentiment": {"$regex": f"^{sentiment}$", "$options": "i"},
        "conviction": {"$regex": "^(med|medium|high)$", "$options": "i"},
    }
    projection = {"_id": 0, "sectoral_news": 0, "analyst_calls": 0, "articles": 0}
    try:
        df = pd.DataFrame(list(dbnse.scrip_news.find(query, projection)))
    except Exception:
        return pd.DataFrame(columns=["scrip", "overall_sentiment", "conviction"])
    if df.empty or scan_df is None or getattr(scan_df, "empty", True):
        return pd.DataFrame()

    def is_recent(value):
        parsed = pd.to_datetime(value, errors="coerce", utc=True)
        return not pd.isna(parsed) and parsed.date() in recent_dates

    def latest_news_date(news_items):
        if not isinstance(news_items, list):
            return None
        dates = []
        for item in news_items:
            if isinstance(item, dict) and item.get("published"):
                parsed = pd.to_datetime(item["published"], errors="coerce", utc=True)
                if not pd.isna(parsed):
                    dates.append(parsed.date())
        return max(dates) if dates else None

    insert_update_recent = pd.Series(False, index=df.index)
    for column in ("insertion_date", "updated_at"):
        if column in df.columns:
            insert_update_recent |= df[column].apply(is_recent)
    latest_dates = df.get("news", pd.Series(None, index=df.index)).apply(latest_news_date)
    latest_news_recent = latest_dates.isin(recent_dates)
    df = df[insert_update_recent & latest_news_recent].copy()
    df["latest_news_date"] = latest_dates.loc[df.index]
    if "insertion_date" in df.columns:
        df["insertion_date"] = pd.to_datetime(df["insertion_date"], errors="coerce")
        df = df.sort_values("insertion_date", ascending=False, na_position="last")

    if "scrip" not in scan_df.columns or "scrip" not in df.columns:
        return pd.DataFrame()
    scans = scan_df.copy()
    scans["scrip"] = scans["scrip"].astype(str).str.strip().str.upper()
    df["scrip"] = df["scrip"].astype(str).str.strip().str.upper()
    df = df.drop_duplicates(subset=["scrip"], keep="first")
    news_columns = [
        column for column in (
            "scrip", "insertion_date", "updated_at", "overall_sentiment",
            "conviction", "industry", "scan_tables", "article_count", "latest_news_date",
        ) if column in df.columns
    ]
    return scans.merge(df[news_columns], on="scrip", how="inner").reset_index(drop=True)

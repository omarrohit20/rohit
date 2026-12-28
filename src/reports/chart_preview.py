"""Clickable row index (0, 1, 2, …) opens the full chart page in a new tab.

Scrip values are not changed, so existing Styler colours stay on the data columns.
"""
import pandas as pd
import streamlit as st
from urllib.parse import quote

PROVIDERS = [
    "Market-lab",
    "TradingCharts",
    "TradingView",
    "Chartink",
    "Moneycontrol",
    "Groww",
    "Trendlyne",
    "Custom",
]

PROVIDER_TEMPLATES = {
    # Market Lab's own stock-chart pop-up, served by mlchart/server.py (started on demand).
    "Market-lab": "http://localhost:8811/chart?sym={scrip}",
    "TradingCharts": "https://tradingcharts.co/terminal?symbol={scrip}",
    "TradingView": "https://www.tradingview.com/chart/?symbol=NSE:{scrip}&interval={interval}",
    "Chartink": "https://chartink.com/stocks/{scrip_lower}.html",
    "Moneycontrol": "https://www.moneycontrol.com/india/stockpricequote/{scrip_lower}",
    "Groww": "https://groww.in/stocks/{scrip_lower}",
    "Trendlyne": "https://trendlyne.com/equity/{scrip}/",
}

_SESSION_ENABLED = "chart_preview_enabled"
_SESSION_PROVIDER = "chart_preview_provider"
_SESSION_CUSTOM = "chart_preview_custom_url"
DEFAULT_PROVIDER = "Market-lab"

# Internal col; header is blank so it looks like the default index
_INDEX_COL = "_idx"
# Pixel width for 0–99 row labels (Streamlit "small" is 75px and too wide here).
_INDEX_COL_WIDTH_PX = 36


def _index_link_column_config():
    """Narrow first column: show only the row number from ?_i=N in the chart URL."""
    base = {
        "label": "News",
        "help": "Click this column header to sort by news conviction. Click an index to open its chart.",
        "display_text": r"_i=(\d+)",
        "pinned": True,
    }
    try:
        return st.column_config.LinkColumn(**base, width=_INDEX_COL_WIDTH_PX)
    except TypeError:
        try:
            return st.column_config.LinkColumn(**base, width="small")
        except TypeError:
            return st.column_config.LinkColumn(
                " ",
                display_text=r"_i=(\d+)",
            )


def is_enabled():
    return bool(st.session_state.get(_SESSION_ENABLED, True))


def current_template():
    provider = st.session_state.get(_SESSION_PROVIDER, DEFAULT_PROVIDER)
    if provider == "Custom":
        tpl = (st.session_state.get(_SESSION_CUSTOM) or "").strip()
        return tpl or PROVIDER_TEMPLATES[DEFAULT_PROVIDER]
    return PROVIDER_TEMPLATES.get(provider, PROVIDER_TEMPLATES[DEFAULT_PROVIDER])


def render_sidebar_controls():
    st.sidebar.markdown("---")
    st.sidebar.subheader("Chart page")
    st.sidebar.checkbox(
        "Open chart from row index",
        value=st.session_state.get(_SESSION_ENABLED, True),
        key=_SESSION_ENABLED,
        help="Click 0, 1, 2, … to open the full chart page in a new tab.",
    )
    if _SESSION_PROVIDER not in st.session_state:
        st.session_state[_SESSION_PROVIDER] = DEFAULT_PROVIDER
    st.sidebar.selectbox(
        "Chart provider",
        PROVIDERS,
        key=_SESSION_PROVIDER,
        disabled=not st.session_state.get(_SESSION_ENABLED, False),
    )
    if st.session_state.get(_SESSION_PROVIDER) == "Custom":
        st.sidebar.text_input(
            "Custom page URL",
            value=st.session_state.get(
                _SESSION_CUSTOM,
                PROVIDER_TEMPLATES[DEFAULT_PROVIDER],
            ),
            key=_SESSION_CUSTOM,
            help="Use {scrip}, {scrip_lower}, and {interval} placeholders.",
        )


def _scrip_full_page_url(value):
    if value is None:
        return None
    try:
        if isinstance(value, float) and pd.isna(value):
            return None
    except Exception:
        pass
    scrip = str(value).strip()
    if not scrip or scrip.lower() == "nan":
        return None
    url = current_template()
    return (
        url.replace("{scrip_lower}", quote(scrip.lower(), safe=""))
        .replace("{scrip}", quote(scrip, safe=""))
        .replace("{interval}", "5")
    )


def _ensure_mlchart_server():
    """Market-lab links need mlchart/server.py; start it in the background if it is not up."""
    try:
        from mlchart import launcher
        launcher.ensure_server()
    except Exception as e:
        print(f"mlchart server not started: {e}")


def _underlying_df(data):
    if data is None or isinstance(data, str):
        return None
    if hasattr(data, "data") and hasattr(data, "to_html"):
        return data.data
    return data


def _index_urls(df):
    if current_template().startswith("http://localhost:8811/"):
        _ensure_mlchart_server()
    urls = []
    scrips = df["scrip"].tolist() if "scrip" in df.columns else [None] * len(df)
    for i, scrip in enumerate(scrips):
        page = _scrip_full_page_url(scrip)
        if not page:
            urls.append(None)
            continue
        # Row number goes in the query string, before any #fragment
        # (a #/route in a custom URL must stay clean).
        base, sep, frag = page.partition("#")
        joiner = "&" if "?" in base else "?"
        urls.append(f"{base}{joiner}_i={i}{sep}{frag}")
    return urls


def _with_clickable_index(data):
    df = _underlying_df(data)
    if df is None or len(df) == 0:
        return data
    urls = _index_urls(df)

    if hasattr(data, "to_html") and hasattr(data, "data"):
        view = data.copy() if hasattr(data, "copy") else data
        view.data = view.data.copy()
        had_index_col = _INDEX_COL in view.data.columns
        if had_index_col:
            view.data = view.data.drop(columns=[_INDEX_COL])
        view.data.insert(0, _INDEX_COL, urls)
        # Styler.format display funcs are keyed by (row, col) position: shift them
        # one column right so formatted text (e.g. struck rows) stays on its column.
        funcs = getattr(view, "_display_funcs", None)
        if funcs and not had_index_col:
            shifted = {(r, c + 1): f for (r, c), f in list(funcs.items())}
            funcs.clear()
            funcs.update(shifted)
        # Styler keeps a snapshot of columns from init; Streamlit re-runs
        # highlighters against data.columns and then looks up this snapshot.
        view.columns = view.data.columns
        try:
            view.index = view.data.index
        except Exception:
            pass
        return view

    out = df.copy()
    if _INDEX_COL in out.columns:
        out = out.drop(columns=[_INDEX_COL])
    out.insert(0, _INDEX_COL, urls)
    return out


def display_dataframe(
    st_mod,
    data,
    height=110,
    column_order=None,
    column_config=None,
    use_container_width=True,
):
    kwargs = {"height": height, "use_container_width": use_container_width}
    order = list(column_order) if column_order is not None else None
    conf = dict(column_config) if column_config else {}
    view = data

    if is_enabled() and data is not None and not isinstance(data, str):
        try:
            empty = bool(getattr(data, "empty", False))
        except Exception:
            empty = False
        if not empty:
            view = _with_clickable_index(data)
            kwargs["hide_index"] = True
            conf[_INDEX_COL] = _index_link_column_config()
            if order is not None:
                order = [c for c in order if c != _INDEX_COL]
                order = [_INDEX_COL] + order

    if order is not None:
        kwargs["column_order"] = order
    if conf:
        kwargs["column_config"] = conf
    elif column_config is not None:
        kwargs["column_config"] = column_config

    st_mod.dataframe(view, **kwargs)

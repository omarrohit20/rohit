# Create a streamlit app that shows the mongodb data
from streamlit_autorefresh import st_autorefresh
import streamlit as st
import rbase as rb
import pandas as pd


# Run the autorefresh approximately every 30000 milliseconds (30 seconds)

def main():
    st_autorefresh(interval=30000, key="data_refresher")

    # setting the screen size (ignore if already set by index)
    try:
        st.set_page_config(layout="wide",
                           page_title="MorningHighVolume",
                           initial_sidebar_state="expanded",)
    except Exception:
        pass

    # main title
    rb.compact_page_top()
    st.title('Morning High Volume')
    st.text('Ignore buy if opened in minus -0.5, Ignore sell if opened in plus +0.5')
    st.divider()

    rb.testLearning = True

    # col0, col1, col2, col3, col4, col5 = st.columns(6)
    # with col0:
    #     df = rb.getdf('supertrend-morning-buy')
    #     try:
    #         bullish = rb.news_sentiment_scrips('Bullish')
    #         bearish = rb.news_sentiment_scrips('Bearish')
    #         keys = df['scrip'].astype(str).str.strip().str.upper()
    #         df = df[
    #             ((abs(df['PCT_day_change_pre1']) < 1.5)|((abs(df['PCT_day_change_pre2']) < 1.5))) &
    #             (abs(df['month3HighChange']) > 1) &
    #             (df['PCT_day_change'] < 1) &
    #             (keys.isin(bullish) | keys.isin(bearish)) &
    #             (~df['systemtime'].str.contains('09:2', case=False, regex=True, na=False)) &
    #             (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
    #             (~df['systemtime'].str.contains('11:', case=False, regex=True, na=False)) &
    #             (~df['systemtime'].str.contains('12:', case=False, regex=True, na=False))
    #         ]
    #     except KeyError as e:
    #         print("")
    #     rb.render(st, df, 'Supertrend Morning Buy', color='LG', renderf10buy01=True, height=150)
    # with col1:
    #     df = rb.getdf('09_30:checkChartBuy/Sell-morningDown(LastDaybeforeGT0-OR-MidacpCrossedMorningHigh)')
    #     try:
    #         bullish = rb.news_sentiment_scrips('Bullish')
    #         bearish = rb.news_sentiment_scrips('Bearish')
    #         keys = df['scrip'].astype(str).str.strip().str.upper()
    #         df = df[
    #             ((abs(df['PCT_day_change_pre1']) < 1.5)|((abs(df['PCT_day_change_pre2']) < 1.5))) &
    #             (abs(df['month3HighChange']) > 1) &
    #             (df['PCT_day_change'] < 1) &
    #             (keys.isin(bullish) | keys.isin(bearish)) &
    #             (~df['systemtime'].str.contains('09:2', case=False, regex=True, na=False)) &
    #             (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
    #             (~df['systemtime'].str.contains('11:', case=False, regex=True, na=False)) &
    #             (~df['systemtime'].str.contains('12:', case=False, regex=True, na=False))
    #         ]
    #     except KeyError as e:
    #         print("")
    #     rb.render(st, df, 'Crossed 2 Day Highs', color='LG', renderf10buy01=True, height=150)
    # with col2:
    #     df = rb.getdf('crossed-day-high')
    #     try:
    #         bullish = rb.news_sentiment_scrips('Bullish')
    #         bearish = rb.news_sentiment_scrips('Bearish')
    #         keys = df['scrip'].astype(str).str.strip().str.upper()
    #         df = df[
    #             ((abs(df['PCT_day_change_pre1']) < 1.5)|((abs(df['PCT_day_change_pre2']) < 1.5))) &
    #             (abs(df['month3HighChange']) > 1) &
    #             (df['PCT_day_change'] < 1) &
    #             (df['PCT_day_change'] > -1) &
    #             (keys.isin(bullish) | keys.isin(bearish)) &
    #             (~df['systemtime'].str.contains('09:2', case=False, regex=True, na=False)) &
    #             (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
    #             (~df['systemtime'].str.contains('11:', case=False, regex=True, na=False)) &
    #             (~df['systemtime'].str.contains('12:', case=False, regex=True, na=False))
    #         ]
    #     except KeyError as e:
    #         print("")
    #     rb.render(st, df, 'Crossed Day Highs', color='LG', renderf10buy01=True, height=150)
    # with col3:
    #     df = rb.getdf('supertrend-morning-sell')
    #     try:
    #         bullish = rb.news_sentiment_scrips('Bullish')
    #         bearish = rb.news_sentiment_scrips('Bearish')
    #         keys = df['scrip'].astype(str).str.strip().str.upper()
    #         df = df[
    #             ((abs(df['PCT_day_change_pre1']) < 1.5)|((abs(df['PCT_day_change_pre2']) < 1.5))) &
    #             (abs(df['month3LowChange']) > 1) &
    #             (df['PCT_day_change'] > -1) &
    #             (keys.isin(bullish) | keys.isin(bearish)) &
    #             (~df['systemtime'].str.contains('09:2', case=False, regex=True, na=False)) &
    #             (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
    #             (~df['systemtime'].str.contains('11:', case=False, regex=True, na=False)) &
    #             (~df['systemtime'].str.contains('12:', case=False, regex=True, na=False))
    #         ]
    #     except KeyError as e:
    #         print("")
    #     rb.render(st, df, 'Supertrend Morning Sell', color='LG', renderf10sell01=True, height=150)
    # with col4:
    #     df = rb.getdf('09_30:checkChartSell/Buy-morningup(LastDaybeforeLT0-OR-MidacpCrossedMorningLow)')
    #     try:
    #         bullish = rb.news_sentiment_scrips('Bullish')
    #         bearish = rb.news_sentiment_scrips('Bearish')
    #         keys = df['scrip'].astype(str).str.strip().str.upper()
    #         df = df[
    #             ((abs(df['PCT_day_change_pre1']) < 1.5)|((abs(df['PCT_day_change_pre2']) < 1.5))) &
    #             (abs(df['month3LowChange']) > 1) &
    #             (df['PCT_day_change'] > -1) &
    #             (keys.isin(bullish) | keys.isin(bearish)) &
    #             (~df['systemtime'].str.contains('09:2', case=False, regex=True, na=False)) &
    #             (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
    #             (~df['systemtime'].str.contains('11:', case=False, regex=True, na=False)) &
    #             (~df['systemtime'].str.contains('12:', case=False, regex=True, na=False))
    #         ]
    #     except KeyError as e:
    #         print("")
    #     rb.render(st, df, 'Crossed 2 Day Lows', color='LG', renderf10sell01=True, height=150)
    # with col5:
    #     df = rb.getdf('crossed-day-low')
    #     try:
    #         bullish = rb.news_sentiment_scrips('Bullish')
    #         bearish = rb.news_sentiment_scrips('Bearish')
    #         keys = df['scrip'].astype(str).str.strip().str.upper()
    #         df = df[
    #             ((abs(df['PCT_day_change_pre1']) < 1.5)|((abs(df['PCT_day_change_pre2']) < 1.5))) &
    #             (abs(df['month3LowChange']) > 1) &
    #             (df['PCT_day_change'] < 1) &
    #             (df['PCT_day_change'] > -1) &
    #             (keys.isin(bullish) | keys.isin(bearish)) &
    #             (~df['systemtime'].str.contains('09:2', case=False, regex=True, na=False)) &
    #             (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
    #             (~df['systemtime'].str.contains('11:', case=False, regex=True, na=False)) &
    #             (~df['systemtime'].str.contains('12:', case=False, regex=True, na=False))
    #         ]
    #     except KeyError as e:
    #         print("")
    #     rb.render(st, df, 'Crossed Day Lows', color='LG', renderf10sell01=True, height=150)

    st.text('Ignore Buy news today in orange(not analyst) false breakout in DOWNTREND\Consolidation, Ignore sell news today in orange(not analyst) false breakdown in UPTREND\Consolidation')
    st.text('Ignore Buy Bearish if COUNT > 2 and midcap opened down and touched GT0 by 9:35 or 9:40, Ignore sell Bullish if COUNT > 2 andmidcap opened up and touched Lt0 by 9:35 or 9:40')
    st.text('First in Buy and then reported in Sell continue SELL its breakdown, First in Sell and then reported in Buy continue BUY its breakout')
    st.text('Buy reported opened below -0.5 last day close may breakout, Sell reported opened above +0.5 last day close may breakdown')
        
    # Grey news icon: company news yesterday or analyst call in last 2 days (nothing today).
    import news_preview as _np
    grey_icon_news = _np.grey_icon_scrips()
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        df = rb.getdf('buy-breakout')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)
        filtered_df = df
        try:
            bullish_high_scan_news = rb.news_scrips_by_sentiment_conviction('Bullish', 'High')
            bearish_high_scan_news = rb.news_scrips_by_sentiment_conviction('Bearish', 'High')
            keys = df['scrip'].astype(str).str.strip().str.upper()
            filtered_df = df[
                (keys.isin(bullish_high_scan_news)) &
                (keys.isin(grey_icon_news))
            ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'buy-breakout', color='LG', height=150)   
    with col2:
        df = rb.getdf('morning-volume-breakout-buy')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)
        filtered_df = df
        try:
            bullish_high_scan_news = rb.news_scrips_by_sentiment_conviction('Bullish', 'High')
            bearish_high_scan_news = rb.news_scrips_by_sentiment_conviction('Bearish', 'High')
            keys = df['scrip'].astype(str).str.strip().str.upper()
            filtered_df = df[
                (keys.isin(bullish_high_scan_news)) &
                (keys.isin(grey_icon_news))
            ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'morning-volume-breakout-buy', color='LG', height=150)
    with col3:
        df = rb.getdf('sell-breakout')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)
        filtered_df = df
        try:
            bullish_high_scan_news = rb.news_scrips_by_sentiment_conviction('Bullish', 'High')
            bearish_high_scan_news = rb.news_scrips_by_sentiment_conviction('Bearish', 'High')
            keys = df['scrip'].astype(str).str.strip().str.upper()
            filtered_df = df[
                (keys.isin(bearish_high_scan_news)) &
                (keys.isin(grey_icon_news))
            ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'sell-breakout', color='LG', height=150)
    with col4:
        df = rb.getdf('morning-volume-breakout-sell')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)
        filtered_df = df
        try:
            bullish_high_scan_news = rb.news_scrips_by_sentiment_conviction('Bullish', 'High')
            bearish_high_scan_news = rb.news_scrips_by_sentiment_conviction('Bearish', 'High')
            keys = df['scrip'].astype(str).str.strip().str.upper()
            filtered_df = df[
                (keys.isin(bearish_high_scan_news)) &
                (keys.isin(grey_icon_news))
            ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'morning-volume-breakout-sell', color='LG', height=150)

    col0, col1, col2, col3, col4, col5 = st.columns(6)
    with col0:
        df = rb.getdf('supertrend-morning-buy')
        filtered_df = df
        try:
            bullish = rb.news_sentiment_scrips('Bullish')
            keys = df['scrip'].astype(str).str.strip().str.upper()
            filtered_df = df[
                (df['PCT_day_change_pre1'] < 3) &
                (df['PCT_day_change_pre2'] < 3) &
                keys.isin(bullish) &
                keys.isin(grey_icon_news)
                ]
        except KeyError as e:
            pass
        rb.render(st, filtered_df, 'Supertrend Morning Buy', color='LG', height=200, renderf10buy00=True)
    with col1:
        df = rb.getdf('09_30:checkChartBuy/Sell-morningDown(LastDaybeforeGT0-OR-MidacpCrossedMorningHigh)')
        filtered_df = df
        try:
            bullish = rb.news_sentiment_scrips('Bullish')
            keys = df['scrip'].astype(str).str.strip().str.upper()
            filtered_df = df[
                (df['PCT_day_change_pre1'] < 3) &
                (df['PCT_day_change_pre2'] < 3) &
                keys.isin(bullish) &
                keys.isin(grey_icon_news)
                ]
        except KeyError as e:
            pass
        rb.render(st, filtered_df, 'Crossed 2 Day Highs', height=200, renderf10buy00=True)
    with col2:
        df = rb.getdf('crossed-day-high')
        filtered_df = df
        try:
            bullish = rb.news_sentiment_scrips('Bullish')
            keys = df['scrip'].astype(str).str.strip().str.upper()
            filtered_df = df[
                (df['PCT_day_change_pre1'] < 3) &
                (df['PCT_day_change_pre2'] < 3) &
                keys.isin(bullish) &
                keys.isin(grey_icon_news)
                ]
        except KeyError as e:
            pass
        rb.render(st, filtered_df, 'Crossed Day Highs', height=200, renderf10buy00=True)
    with col3:
        df = rb.getdf('supertrend-morning-sell')
        filtered_df = df
        try:
            bearish = rb.news_sentiment_scrips('Bearish')
            keys = df['scrip'].astype(str).str.strip().str.upper()
            filtered_df = df[
                (df['PCT_day_change_pre1'] > -3) &
                (df['PCT_day_change_pre2'] > -3) &
                keys.isin(bearish) &
                keys.isin(grey_icon_news)
                ]
        except KeyError as e:
            pass
        rb.render(st, filtered_df, 'Supertrend Morning Sell', color='LG', height=200, renderf10sell00=True)
    with col4:
        df = rb.getdf('09_30:checkChartSell/Buy-morningup(LastDaybeforeLT0-OR-MidacpCrossedMorningLow)')
        filtered_df = df
        try:
            bearish = rb.news_sentiment_scrips('Bearish')
            keys = df['scrip'].astype(str).str.strip().str.upper()
            filtered_df = df[
                (df['PCT_day_change_pre1'] > -3) &
                (df['PCT_day_change_pre2'] > -3) &
                keys.isin(bearish) &
                keys.isin(grey_icon_news)
                ]
        except KeyError as e:
            pass
        rb.render(st, filtered_df, 'Crossed 2 Day Lows', height=200, renderf10sell00=True)
    with col5:
        df = rb.getdf('crossed-day-low')
        filtered_df = df
        try:
            bearish = rb.news_sentiment_scrips('Bearish')
            keys = df['scrip'].astype(str).str.strip().str.upper()
            filtered_df = df[
                (df['PCT_day_change_pre1'] > -3) &
                (df['PCT_day_change_pre2'] > -3) &
                keys.isin(bearish) &
                keys.isin(grey_icon_news)
                ]
        except KeyError as e:
            pass
        rb.render(st, filtered_df, 'Crossed Day Lows', height=200, renderf10sell00=True)
    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        df = rb.getdf('buy-breakout')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)
        filtered_df = df
        try:
            bullish_high_scan_news = rb.news_scrips_by_sentiment_conviction('Bullish', 'High')
            bearish_high_scan_news = rb.news_scrips_by_sentiment_conviction('Bearish', 'High')
            keys = df['scrip'].astype(str).str.strip().str.upper()
            filtered_df = df[
                (keys.isin(bullish_high_scan_news) | keys.isin(bearish_high_scan_news)) &
                (df['PCT_day_change_pre1'] <= 2.5) &
                # (df['PCT_day_change_pre2'] <= 2) &
                (df['PCT_day_change'] < 3) &
                # ((df['PCT_day_change'] > -1.5) | (abs(df['PCT_day_change_pre1']) > 1.3) | (abs(df['PCT_day_change_pre2']) > 1.3)) &
                ((df['PCT_day_change'] > -2.5) | keys.isin(bearish_high_scan_news)) &
                ((~df['systemtime'].str.contains('09:4', case=False, na=False)) | keys.isin(bearish_high_scan_news)) &
                ((~df['systemtime'].str.contains('09:5', case=False, na=False)) | keys.isin(bearish_high_scan_news)) &
                ((~df['systemtime'].str.contains('10:', case=False, na=False)))  
            ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'buy-breakout', color='LG', height=150)   
    with col2:
        df = rb.getdf('morning-volume-breakout-buy')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)
        filtered_df = df
        try:
            bullish_high_scan_news = rb.news_scrips_by_sentiment_conviction('Bullish', 'High')
            bearish_high_scan_news = rb.news_scrips_by_sentiment_conviction('Bearish', 'High')
            keys = df['scrip'].astype(str).str.strip().str.upper()
            filtered_df = df[
                (keys.isin(bullish_high_scan_news) | keys.isin(bearish_high_scan_news)) &
                (df['PCT_day_change_pre1'] <= 2.5) &
                # (df['PCT_day_change_pre2'] <= 2) &
                (df['PCT_day_change'] < 3) &
                # ((df['PCT_day_change'] > -1.5) | (abs(df['PCT_day_change_pre1']) > 1.3) | (abs(df['PCT_day_change_pre2']) > 1.3)) &
                ((df['PCT_day_change'] > -2.5) | keys.isin(bearish_high_scan_news)) &
                ((~df['systemtime'].str.contains('09:4', case=False, na=False)) | keys.isin(bearish_high_scan_news)) &
                ((~df['systemtime'].str.contains('09:5', case=False, na=False)) | keys.isin(bearish_high_scan_news)) &
                ((~df['systemtime'].str.contains('10:', case=False, na=False)))  
            ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'morning-volume-breakout-buy', color='LG', height=150)
    with col3:
        df = rb.getdf('sell-breakout')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)
        filtered_df = df
        try:
            bullish_high_scan_news = rb.news_scrips_by_sentiment_conviction('Bullish', 'High')
            bearish_high_scan_news = rb.news_scrips_by_sentiment_conviction('Bearish', 'High')
            keys = df['scrip'].astype(str).str.strip().str.upper()
            filtered_df = df[
                (keys.isin(bullish_high_scan_news) | keys.isin(bearish_high_scan_news)) &
                (df['PCT_day_change_pre1'] >= -2.5) &
                # (df['PCT_day_change_pre2'] >= -2) &
                (df['PCT_day_change'] > -3) &
                # ((df['PCT_day_change'] < 1.5) | (abs(df['PCT_day_change_pre1']) > 1.3) | (abs(df['PCT_day_change_pre2']) > 1.3)) &
                ((df['PCT_day_change'] < 2.5) | keys.isin(bullish_high_scan_news)) &
                ((~df['systemtime'].str.contains('09:4', case=False, na=False)) | keys.isin(bullish_high_scan_news)) &
                ((~df['systemtime'].str.contains('09:5', case=False, na=False)) | keys.isin(bullish_high_scan_news)) &
                ((~df['systemtime'].str.contains('10:', case=False, na=False)))  
            ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'sell-breakout', color='LG', height=150)
    with col4:
        df = rb.getdf('morning-volume-breakout-sell')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)
        filtered_df = df
        try:
            bullish_high_scan_news = rb.news_scrips_by_sentiment_conviction('Bullish', 'High')
            bearish_high_scan_news = rb.news_scrips_by_sentiment_conviction('Bearish', 'High')
            keys = df['scrip'].astype(str).str.strip().str.upper()
            filtered_df = df[
                (keys.isin(bullish_high_scan_news) | keys.isin(bearish_high_scan_news)) &
                (df['PCT_day_change_pre1'] >= -2.5) &
                # (df['PCT_day_change_pre2'] >= -2) &
                (df['PCT_day_change'] > -3) &
                # ((df['PCT_day_change'] < 1.5) | (abs(df['PCT_day_change_pre1']) > 1.3) | (abs(df['PCT_day_change_pre2']) > 1.3)) &
                ((df['PCT_day_change'] < 2.5) | keys.isin(bullish_high_scan_news)) &
                ((~df['systemtime'].str.contains('09:4', case=False, na=False)) | keys.isin(bullish_high_scan_news)) &
                ((~df['systemtime'].str.contains('09:5', case=False, na=False)) | keys.isin(bullish_high_scan_news)) &
                ((~df['systemtime'].str.contains('10:', case=False, na=False)))  
            ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'morning-volume-breakout-sell', color='LG', height=150)

    st.text('Ignore Buy news today in orange(not analyst) false breakout in DOWNTREND\Consolidation, Ignore sell news today in orange(not analyst) false breakdown in UPTREND\Consolidation')
    
    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        df = rb.getintersectdf('morning-volume-bs', 'cash-buuy')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)
        filtered_df = df
        try:
            bullish_high_scan_news = rb.news_scrips_by_sentiment_conviction('Bullish', 'High')
            bearish_high_scan_news = rb.news_scrips_by_sentiment_conviction('Bearish', 'High')
            keys = df['scrip'].astype(str).str.strip().str.upper()
            filtered_df = df[
                (keys.isin(bullish_high_scan_news) | keys.isin(bearish_high_scan_news)) &
                (df['PCT_day_change_pre1'] <= 2.5) &
                (df['PCT_day_change_pre2'] <= 2) &
                (df['PCT_day_change'] < 3) &
                ((df['PCT_day_change'] > -2.5) | keys.isin(bearish_high_scan_news)) &
                ((~df['systemtime'].str.contains('09:4', case=False, na=False)) | keys.isin(bearish_high_scan_news)) &
                ((~df['systemtime'].str.contains('09:5', case=False, na=False)) | keys.isin(bearish_high_scan_news)) &
                ((~df['systemtime'].str.contains('10:', case=False, na=False)))  
            ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'UP: morning-volume-bs', color='LG', height=150)   
    with col2:
        df = rb.getdf('cash-buuy')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)
        filtered_df = df
        try:
            bullish_high_scan_news = rb.news_scrips_by_sentiment_conviction('Bullish', 'High')
            bearish_high_scan_news = rb.news_scrips_by_sentiment_conviction('Bearish', 'High')
            keys = df['scrip'].astype(str).str.strip().str.upper()
            filtered_df = df[
                (keys.isin(bullish_high_scan_news) | keys.isin(bearish_high_scan_news)) &
                (df['PCT_day_change_pre1'] <= 2.5) &
                (df['PCT_day_change_pre2'] <= 2) &
                (df['PCT_day_change'] < 3) &
                ((df['PCT_day_change'] > -2.5) | keys.isin(bearish_high_scan_news)) &
                ((~df['systemtime'].str.contains('09:4', case=False, na=False)) | keys.isin(bearish_high_scan_news)) &
                ((~df['systemtime'].str.contains('09:5', case=False, na=False)) | keys.isin(bearish_high_scan_news)) &
                ((~df['systemtime'].str.contains('10:', case=False, na=False)))  
            ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'cash-buuy', color='LG', height=150)
    with col3:
        df = rb.getintersectdf('morning-volume-bs', 'cash-seell')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)
        filtered_df = df
        try:
            bullish_high_scan_news = rb.news_scrips_by_sentiment_conviction('Bullish', 'High')
            bearish_high_scan_news = rb.news_scrips_by_sentiment_conviction('Bearish', 'High')
            keys = df['scrip'].astype(str).str.strip().str.upper()
            filtered_df = df[
                (keys.isin(bullish_high_scan_news) | keys.isin(bearish_high_scan_news)) &
                (df['PCT_day_change_pre1'] >= -2.5) &
                (df['PCT_day_change_pre2'] >= -2) &
                (df['PCT_day_change'] > -3) &
                ((df['PCT_day_change'] < 2.5) | keys.isin(bullish_high_scan_news)) &
                ((~df['systemtime'].str.contains('09:4', case=False, na=False)) | keys.isin(bullish_high_scan_news)) &
                ((~df['systemtime'].str.contains('09:5', case=False, na=False)) | keys.isin(bullish_high_scan_news)) &
                ((~df['systemtime'].str.contains('10:', case=False, na=False)))  
            ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'DOWN: morning-volume-bs', color='LG', height=150)
    with col4:
        df = rb.getdf('cash-seell')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)
        filtered_df = df
        try:
            bullish_high_scan_news = rb.news_scrips_by_sentiment_conviction('Bullish', 'High')
            bearish_high_scan_news = rb.news_scrips_by_sentiment_conviction('Bearish', 'High')
            keys = df['scrip'].astype(str).str.strip().str.upper()
            filtered_df = df[
                (keys.isin(bullish_high_scan_news) | keys.isin(bearish_high_scan_news)) &
                (df['PCT_day_change_pre1'] >= -2.5) &
                (df['PCT_day_change_pre2'] >= -2) &
                (df['PCT_day_change'] > -3) &
                ((df['PCT_day_change'] < 2.5) | keys.isin(bullish_high_scan_news)) &
                ((~df['systemtime'].str.contains('09:4', case=False, na=False)) | keys.isin(bullish_high_scan_news)) &
                ((~df['systemtime'].str.contains('09:5', case=False, na=False)) | keys.isin(bullish_high_scan_news)) &
                ((~df['systemtime'].str.contains('10:', case=False, na=False)))  
            ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'cash-seell', color='LG', height=150)

    st.text('Ignore Buy if midcap opened up and touched LT0 by 9:35 or 9:40, Ignore sell if midcap opened down and touched GT0 by 9:35 or 9:40')
    col1, col3 = st.columns(2)
    with col1:
        df = rb.getdf('buy_all_processor')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)
        filtered_df = df
        try:
            bullish_high_scan_news = rb.news_scrips_by_sentiment_conviction('Bullish', 'High')
            bearish_high_scan_news = rb.news_scrips_by_sentiment_conviction('Bearish', 'High')
            keys = df['scrip'].astype(str).str.strip().str.upper()
            filtered_df = df[
                (keys.isin(bullish_high_scan_news)) &
                (df['PCT_day_change_pre1'] <= 2.5) &
                # (df['PCT_day_change_pre2'] <= 2) &
                (df['PCT_day_change'] < 3) &
                # ((df['PCT_day_change'] > -2.5) | keys.isin(bearish_high_scan_news)) &
                # ((~df['systemtime'].str.contains('09:4', case=False, na=False)) | keys.isin(bearish_high_scan_news)) &
                # ((~df['systemtime'].str.contains('09:5', case=False, na=False)) | keys.isin(bearish_high_scan_news)) &
                (~df['processor'].str.contains('buy-breakout')) &
                (~df['processor'].str.contains('morning-volume-breakout-buy')) &
                ((~df['systemtime'].str.contains('09:1', case=False, na=False))) &
                ((~df['systemtime'].str.contains('09:20', case=False, na=False))) &
                ((~df['systemtime'].str.contains('11:', case=False, na=False))) &
                ((~df['systemtime'].str.contains('12:', case=False, na=False)))  
            ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'buy_all_processor', color='LG', height=150)   
    with col3:
        df = rb.getdf('sell_all_processor')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)
        filtered_df = df
        try:
            bullish_high_scan_news = rb.news_scrips_by_sentiment_conviction('Bullish', 'High')
            bearish_high_scan_news = rb.news_scrips_by_sentiment_conviction('Bearish', 'High')
            keys = df['scrip'].astype(str).str.strip().str.upper()
            filtered_df = df[
                (keys.isin(bearish_high_scan_news)) &
                (df['PCT_day_change_pre1'] >= -2.5) &
                # (df['PCT_day_change_pre2'] >= -2) &
                (df['PCT_day_change'] > -3) &
                # ((df['PCT_day_change'] < 2.5) | keys.isin(bullish_high_scan_news)) &
                # ((~df['systemtime'].str.contains('09:4', case=False, na=False)) | keys.isin(bearish_high_scan_news)) &
                # ((~df['systemtime'].str.contains('09:5', case=False, na=False)) | keys.isin(bearish_high_scan_news)) &
                (~df['processor'].str.contains('sell-breakout')) &
                (~df['processor'].str.contains('morning-volume-breakout-sell')) &
                ((~df['systemtime'].str.contains('09:1', case=False, na=False))) &
                ((~df['systemtime'].str.contains('09:20', case=False, na=False))) &
                ((~df['systemtime'].str.contains('11:', case=False, na=False))) &
                ((~df['systemtime'].str.contains('12:', case=False, na=False)))  
            ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'sell_all_processor', color='LG', height=150)
    

    st.divider()


    col1, col2, col3, col4 = st.columns(4)
    with col1:
        filtered_df = rb.getdf('buy-breakout')
        try:
            filtered_df = filtered_df[
                            (~filtered_df['systemtime'].str.contains('10:', case=False, regex=True, na=False))].sort_values('PCT_day_change_pre1', ascending=False).head(2)
            filtered_df = filtered_df[
                (~filtered_df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
                (
                    (abs(abs(filtered_df['PCT_change']) - abs(filtered_df['PCT_day_change'])) < 0.7) |
                    (abs(filtered_df['PCT_day_change']) > 2)
                ) &
                (abs(filtered_df['PCT_day_change']) < 2) &
                (
                    ((abs(filtered_df['PCT_day_change']) + 3.5) < abs(filtered_df['PCT_day_change_pre1'])) |
                    (abs(filtered_df['PCT_day_change']) < 1.7)
                ) &
                ((abs(filtered_df['PCT_day_change']) + 1.3) < abs(filtered_df['PCT_day_change_pre1'])) &
                (filtered_df['PCT_day_change_pre2'] < 1) &
                (filtered_df['PCT_day_change_pre1'] > 1.7)
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'DOJI : buy-breakout', height=200)
    with col2:
        filtered_df = rb.getdf('morning-volume-breakout-buy')
        try:
            filtered_df = filtered_df[
                (~filtered_df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
                (
                    (abs(abs(filtered_df['PCT_change']) - abs(filtered_df['PCT_day_change'])) < 0.7) |
                    (abs(filtered_df['PCT_day_change']) > 2)
                ) &
                (abs(filtered_df['PCT_day_change']) < 2) &
                (
                    ((abs(filtered_df['PCT_day_change']) + 3.5) < abs(filtered_df['PCT_day_change_pre1'])) |
                    (abs(filtered_df['PCT_day_change']) < 1.7)
                ) &
                ((abs(filtered_df['PCT_day_change']) + 1.3) < abs(filtered_df['PCT_day_change_pre1'])) &
                (filtered_df['PCT_day_change_pre2'] < 1) &
                (filtered_df['PCT_day_change_pre1'] > 2)
                ].sort_values('PCT_day_change_pre1', ascending=False).head(2)
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'DOJI : morning-volume-breakout-buy', height=200)
    with col3:
        filtered_df = rb.getdf('sell-breakout')
        try:
            filtered_df = filtered_df[
                (~filtered_df['systemtime'].str.contains('10:', case=False, regex=True, na=False))].sort_values('PCT_day_change_pre1', ascending=True).head(2)
            filtered_df = filtered_df[
                            (~filtered_df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
                            (
                                (abs(abs(filtered_df['PCT_change']) - abs(filtered_df['PCT_day_change'])) < 0.7) |
                                (abs(filtered_df['PCT_day_change']) > 2)
                            ) &
                            (abs(filtered_df['PCT_day_change']) < 2) &
                            (
                                ((abs(filtered_df['PCT_day_change']) + 3.5) < abs(filtered_df['PCT_day_change_pre1'])) |
                                (abs(filtered_df['PCT_day_change']) < 1.7)
                            ) &
                            ((abs(filtered_df['PCT_day_change']) + 1.3) < abs(filtered_df['PCT_day_change_pre1'])) &
                            (filtered_df['PCT_day_change_pre2'] > -1) &
                            (filtered_df['PCT_day_change_pre1'] < -1.7)
                            ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'DOJI : sell-breakout', height=200)
    with col4:
        filtered_df = rb.getdf('morning-volume-breakout-sell')
        try:
            filtered_df = filtered_df[
                (~filtered_df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
                (
                    (abs(abs(filtered_df['PCT_change']) - abs(filtered_df['PCT_day_change'])) < 0.7) |
                    (abs(filtered_df['PCT_day_change']) > 2)
                ) &
                (abs(filtered_df['PCT_day_change']) < 2) &
                (
                    ((abs(filtered_df['PCT_day_change']) + 3.5) < abs(filtered_df['PCT_day_change_pre1'])) |
                    (abs(filtered_df['PCT_day_change']) < 1.7)
                ) &
                ((abs(filtered_df['PCT_day_change']) + 1.3) < abs(filtered_df['PCT_day_change_pre1'])) &
                (filtered_df['PCT_day_change_pre2'] > -1) &
                (filtered_df['PCT_day_change_pre1'] < -2)
                ].sort_values('PCT_day_change_pre1', ascending=True).head(2)
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'DOJI : morning-volume-breakout-sell', height=200)

    st.text('DOJI REVERSAL : MAY REVERSE based on news or first 5-15 minute candle very High or very Low')
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        filtered_df = rb.getdf('buy-breakout')
        try:
            filtered_df = filtered_df[
                (~filtered_df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
                (
                    (abs(abs(filtered_df['PCT_change']) - abs(filtered_df['PCT_day_change'])) < 0.7) |
                    (abs(filtered_df['PCT_day_change']) > 2)
                ) &
                (abs(filtered_df['PCT_day_change']) < 2) &
                (
                    ((abs(filtered_df['PCT_day_change']) + 3.5) < abs(filtered_df['PCT_day_change_pre1'])) |
                    (abs(filtered_df['PCT_day_change']) < 1.7)
                ) &
                ((abs(filtered_df['PCT_day_change']) + 1.3) < abs(filtered_df['PCT_day_change_pre1'])) &
                (filtered_df['PCT_day_change_pre2'] > -1) &
                (filtered_df['PCT_day_change_pre1'] < -1.7)
                ].sort_values('PCT_day_change_pre1', ascending=True).head(2)
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'buy-breakout', height=200)
    with col2:
        filtered_df = rb.getdf('morning-volume-breakout-buy')
        try:
            filtered_df = filtered_df[
                (~filtered_df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
                (
                    (abs(abs(filtered_df['PCT_change']) - abs(filtered_df['PCT_day_change'])) < 0.7) |
                    (abs(filtered_df['PCT_day_change']) > 2)
                ) &
                (abs(filtered_df['PCT_day_change']) < 2) &
                (
                    ((abs(filtered_df['PCT_day_change']) + 3.5) < abs(filtered_df['PCT_day_change_pre1'])) |
                    (abs(filtered_df['PCT_day_change']) < 1.7)
                ) &
                ((abs(filtered_df['PCT_day_change']) + 1.3) < abs(filtered_df['PCT_day_change_pre1'])) &
                (filtered_df['PCT_day_change_pre2'] > -1) &
                (filtered_df['PCT_day_change_pre1'] < -2.5)
                ].sort_values('PCT_day_change_pre1', ascending=True).head(2)
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'morning-volume-breakout-sell', height=200)
    with col3:
        filtered_df = rb.getdf('sell-breakout')
        try:
            filtered_df = filtered_df[
                (~filtered_df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
                (
                    (abs(abs(filtered_df['PCT_change']) - abs(filtered_df['PCT_day_change'])) < 0.7) |
                    (abs(filtered_df['PCT_day_change']) > 2)
                ) &
                (abs(filtered_df['PCT_day_change']) < 2) &
                (
                    ((abs(filtered_df['PCT_day_change']) + 3.5) < abs(filtered_df['PCT_day_change_pre1'])) |
                    (abs(filtered_df['PCT_day_change']) < 1.7)
                ) &
                ((abs(filtered_df['PCT_day_change']) + 1.3) < abs(filtered_df['PCT_day_change_pre1'])) &
                (filtered_df['PCT_day_change_pre2'] < 1) &
                (filtered_df['PCT_day_change_pre1'] > 1.7)
                ].sort_values('PCT_day_change_pre1', ascending=False).head(2)
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'sell-breakout', height=200)
    with col4:
        filtered_df = rb.getdf('morning-volume-breakout-sell')
        try:
            filtered_df = filtered_df[
                (~filtered_df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
                (
                    (abs(abs(filtered_df['PCT_change']) - abs(filtered_df['PCT_day_change'])) < 0.7) |
                    (abs(filtered_df['PCT_day_change']) > 2)
                ) &
                (abs(filtered_df['PCT_day_change']) < 2) &
                (
                    ((abs(filtered_df['PCT_day_change']) + 3.5) < abs(filtered_df['PCT_day_change_pre1'])) |
                    (abs(filtered_df['PCT_day_change']) < 1.7)
                ) &
                ((abs(filtered_df['PCT_day_change']) + 1.3) < abs(filtered_df['PCT_day_change_pre1'])) &
                (filtered_df['PCT_day_change_pre2'] < 1) &
                (filtered_df['PCT_day_change_pre1'] > 2.5)
                ].sort_values('PCT_day_change_pre1', ascending=False).head(2)
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'morning-volume-breakout-sell', height=200)


    st.divider()

    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        df = rb.getintersectdf('morning-volume-bs', 'morning-volume-breakout-buy')
        filtered_df = df
        try:
            bullish = rb.news_sentiment_scrips('Bullish')
            keys = df['scrip'].astype(str).str.strip().str.upper()
            filtered_df = df[
                (keys.isin(bullish)) &
                (~df['systemtime'].str.contains('09:35', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('09:4', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('09:5', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('11:', case=False, regex=True, na=False)) &
                (
                    (
                        (df['highTail'] > 1) &
                        (df['PCT_day_change'] > 1) &
                        (df['PCT_day_change'] < 2.5) &
                        ((df['PCT_day_change_pre1'] < -0.5) & (df['PCT_day_change_pre2'] < -0.5)) &
                        (df['PCT_day_change_pre1'] < 1) &
                        (df['PCT_day_change_pre2'] < 1)
                    ) |
                    (
                        ((df['PCT_day_change'] < 1) | ((df['PCT_day_change'] > 2.3) & (df['PCT_day_change'] < 3))) &
                        ((df['PCT_day_change'] > 0) | ((df['PCT_day_change_pre1'] > 2) | (df['PCT_day_change_pre2'] > 2))) &
                        ((df['PCT_day_change'] < 1) | (df['PCT_day_change_pre1'] < 0.5)) &
                        (df['PCT_day_change'] > -0.7)
                    )
                )
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'morning-volume-bs : scan-news Bullish', color='LG', height=150)
    with col2:
        df = rb.getintersectdf('morning-volume-bs', 'cash-buuy')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)

        filtered_df = df
        try:
            bullish = rb.news_sentiment_scrips('Bullish')
            bearish = rb.news_sentiment_scrips('Bearish')
            keys = df['scrip'].astype(str).str.strip().str.upper()
            filtered_df = df[
                (keys.isin(bullish) | keys.isin(bearish)) &
                (df['PCT_day_change'] >= 0) &
                (df['PCT_day_change'] <= 1.5) &
                ((df['PCT_day_change'] >=1) | (df['PCT_day_change_pre1'] >=1) | (df['PCT_day_change_pre2'] >=1)) &
                ((df['PCT_change'] >=1) & (df['PCT_day_change_pre1'] >=0) & (df['PCT_day_change_pre2'] >=0)) &
                (~df['systemtime'].str.contains('09:15', case=False, na=False)) 
            ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'morning-volume-bs : UP', color='LG', renderf10buy01=True, height=150)
    with col3:
        df = rb.getintersectdf('morning-volume-bs', 'morning-volume-breakout-sell')
        filtered_df = df
        try:
            bearish = rb.news_sentiment_scrips('Bearish')
            keys = df['scrip'].astype(str).str.strip().str.upper()
            filtered_df = df[
                (keys.isin(bearish)) &
                (~df['systemtime'].str.contains('09:35', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('09:4', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('09:5', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('11:', case=False, regex=True, na=False)) &
                (
                    (
                        (df['lowTail'] > 1) &
                        (df['PCT_day_change'] < -1) &
                        (df['PCT_day_change'] > -2.5) &
                        ((df['PCT_day_change_pre1'] > 0.5) & (df['PCT_day_change_pre2'] > 0.5)) &
                        (df['PCT_day_change_pre1'] > -1) &
                        (df['PCT_day_change_pre2'] > -1)
                    ) |
                    (
                        ((df['PCT_day_change'] > -1) | ((df['PCT_day_change'] < -2.3) & (df['PCT_day_change'] > -3))) &
                        ((df['PCT_day_change'] < 0) | ((df['PCT_day_change_pre1'] < -2) | (df['PCT_day_change_pre2'] < -2))) &
                        ((df['PCT_day_change'] > -1) | (df['PCT_day_change_pre1'] > -0.5)) &
                        (df['PCT_day_change'] < 0.7)
                    )
                )
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'morning-volume-bs : scan-news Bearish', color='LG', height=150)
    with col4:
        df = rb.getintersectdf('morning-volume-bs', 'cash-seell')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)
        filtered_df = df
        try:
            bullish = rb.news_sentiment_scrips('Bullish')
            bearish = rb.news_sentiment_scrips('Bearish')
            keys = df['scrip'].astype(str).str.strip().str.upper()
            filtered_df = df[
                (keys.isin(bullish) | keys.isin(bearish)) &
                (df['PCT_day_change'] <= 0) &
                (df['PCT_day_change'] >= -1.5) &
                ((df['PCT_day_change'] <=-1) | (df['PCT_day_change_pre1'] <=-1) | (df['PCT_day_change_pre2'] <=-1)) &
                ((df['PCT_change'] <=-1) & (df['PCT_day_change_pre1'] <=0) & (df['PCT_day_change_pre2'] <=0)) &
                (~df['systemtime'].str.contains('10:', case=False, na=False)) 
            ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, ' morning-volume-bs : DOWN', color='LG', renderf10sell01=True, height=150)
    

    col1, col2, col4, col5 = st.columns(4)
    with col1:
        df = rb.getintersectdf('morning-volume-bs', 'buy-breakout')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)

        filtered_df = df
        try:
            filtered_df = df[
                (~df['systemtime'].str.contains('09:3', case=False, na=False)) &
                (~df['systemtime'].str.contains('09:4', case=False, na=False)) &
                (~df['systemtime'].str.contains('09:5', case=False, na=False)) &
                (~df['systemtime'].str.contains('10:', case=False, na=False)) 
            ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'morning-volume-bs : buy-breakout', color='LG', renderf10buy01=True, height=200) 
    with col2:
        df = rb.getintersectdf('morning-volume-bs', 'morning-volume-breakout-buy')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)

        filtered_df = df
        try:
            filtered_df = df[
                (~df['systemtime'].str.contains('09:3', case=False, na=False)) &
                (~df['systemtime'].str.contains('09:4', case=False, na=False)) &
                (~df['systemtime'].str.contains('09:5', case=False, na=False)) &
                (~df['systemtime'].str.contains('10:', case=False, na=False)) 
            ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'morning-volume-bs : morning-volume-breakout-buy', color='LG', renderf10buy01=True, height=200)   
    with col4:
        df = rb.getintersectdf('morning-volume-bs', 'sell-breakout')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)
        filtered_df = df
        try:
            filtered_df = df[
                (~df['systemtime'].str.contains('09:3', case=False, na=False)) &
                (~df['systemtime'].str.contains('09:4', case=False, na=False)) &
                (~df['systemtime'].str.contains('09:5', case=False, na=False)) &
                (~df['systemtime'].str.contains('10:', case=False, na=False)) 
            ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'morning-volume-bs : sell-breakout', color='LG', renderf10sell01=True, height=200)
    with col5:
        df = rb.getintersectdf('morning-volume-bs', 'morning-volume-breakout-sell')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)
        filtered_df = df
        try:
            filtered_df = df[
                (~df['systemtime'].str.contains('09:3', case=False, na=False)) &
                (~df['systemtime'].str.contains('09:4', case=False, na=False)) &
                (~df['systemtime'].str.contains('09:5', case=False, na=False)) &
                (~df['systemtime'].str.contains('10:', case=False, na=False)) 
            ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'morning-volume-bs : morning-volume-breakout-sell', color='LG', renderf10sell01=True, height=200)
    

    st.text('SellAfter09:40 If LastDayMarkeyGT+1todayMoved+0.7 And Consolidating Otherwise Buy Reversal If LastDayMarketDowntodayMoved+0.5')
    st.text('BuyAfter09:40 If LastDayMarkeyLT-1todayMoved-0.7 And Consolidating Otherwise Sell Reversal If LastDayMarketUptodayMoved-0.5')
    col1, col2, col4, col5 = st.columns(4)
    with col1:
        df = rb.getintersectdf('morning-volume-bs', 'morning-volume-breakout-buy')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)

        filtered_df = df
        try:
            filtered_df = df[
                (df['forecast_day_PCT10_change'] > 10) &
                (df['PCT_day_change'] < 0.7) &
                (df['PCT_day_change'] > -0.7) &
                (~df['systemtime'].str.contains('09:3', case=False, na=False)) &
                (~df['systemtime'].str.contains('09:4', case=False, na=False)) &
                (~df['systemtime'].str.contains('09:5', case=False, na=False)) &
                (~df['systemtime'].str.contains('10:', case=False, na=False)) 
            ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'morning-volume-bs : morning-volume-breakout-buy', color='LG', renderf10buy01=True, height=200) 
    with col2:
        df = rb.getintersectdf('morning-volume-bs', 'morning-volume-breakout-buy')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)

        filtered_df = df
        try:
            filtered_df = df[
                (df['PCT_day_change'] < -1.5) &
                (df['month3HighChange'] < 0) &
                (~df['systemtime'].str.contains('09:3', case=False, na=False)) &
                (~df['systemtime'].str.contains('09:4', case=False, na=False)) &
                (~df['systemtime'].str.contains('09:5', case=False, na=False)) &
                (~df['systemtime'].str.contains('10:', case=False, na=False)) 
            ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'SELLAfter09:40 morning-volume-bs : morning-volume-breakout-buy', color='LG', renderf10buy01=True, height=200)   
    with col4:
        df = rb.getintersectdf('morning-volume-bs', 'morning-volume-breakout-sell')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)
        filtered_df = df
        try:
            filtered_df = df[
                (df['forecast_day_PCT10_change'] < -10) &
                (df['PCT_day_change'] < 0.7) &
                (df['PCT_day_change'] > -0.7) &
                (~df['systemtime'].str.contains('09:3', case=False, na=False)) &
                (~df['systemtime'].str.contains('09:4', case=False, na=False)) &
                (~df['systemtime'].str.contains('09:5', case=False, na=False)) &
                (~df['systemtime'].str.contains('10:', case=False, na=False)) 
            ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'morning-volume-bs : morning-volume-breakout-sell', color='LG', renderf10sell01=True, height=200)
    with col5:
        df = rb.getintersectdf('morning-volume-bs', 'morning-volume-breakout-sell')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)
        filtered_df = df
        try:
            filtered_df = df[
                (df['PCT_day_change'] > 1.5) &
                (df['month3LowChange'] > 0) &
                (~df['systemtime'].str.contains('09:3', case=False, na=False)) &
                (~df['systemtime'].str.contains('09:4', case=False, na=False)) &
                (~df['systemtime'].str.contains('09:5', case=False, na=False)) &
                (~df['systemtime'].str.contains('10:', case=False, na=False)) 
            ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'BUYAfter09:40 morning-volume-bs : morning-volume-breakout-sell', color='LG', renderf10sell01=True, height=200)
    
    st.divider()
    st.divider()
    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        df = rb.getintersectdf('morning-volume-bs', 'cash-buuy')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)
        filtered_df = df
        try:
            bullish = rb.news_sentiment_scrips('Bullish')
            bearish = rb.news_sentiment_scrips('Bearish')
            bearish_high_scan_news = rb.news_scrips_by_sentiment_conviction('Bearish', 'High')
            keys = df['scrip'].astype(str).str.strip().str.upper()
            filtered_df = df[
                (keys.isin(bullish) | keys.isin(bearish)) &
                ((df['PCT_change'] >= 1.4) | (df['PCT_day_change_pre1'] >= 1.4) | keys.isin(bearish)) &
                (~keys.isin(bearish_high_scan_news)) &
                (df['PCT_day_change'] >= -1) &
                (df['forecast_day_PCT10_change'] > -10) &
                (df['PCT_day_change'] <= 5) &
                (df['PCT_change'] <= 4) &
                (~df['systemtime'].str.contains('10:', case=False, na=False)) 
            ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'UP: morning-volume-bs', color='LG', renderf10buy01=True, height=300)   
    with col2:
        df = rb.getdf('cash-buuy')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)
        filtered_df = df
        try:
            bullish = rb.news_sentiment_scrips('Bullish')
            bearish = rb.news_sentiment_scrips('Bearish')
            bearish_high_scan_news = rb.news_scrips_by_sentiment_conviction('Bearish', 'High')
            keys = df['scrip'].astype(str).str.strip().str.upper()
            filtered_df = df[
                (keys.isin(bullish) | keys.isin(bearish)) &
                ((df['PCT_change'] >= 1.4) | (df['PCT_day_change_pre1'] >= 1.4) | keys.isin(bearish)) &
                (~keys.isin(bearish_high_scan_news)) &
                (df['PCT_day_change'] >= -1) &
                (df['forecast_day_PCT10_change'] > -10) &
                (df['PCT_day_change'] <= 5) &
                (df['PCT_change'] <= 4) &
                ((df['PCT_day_change_pre2'] <= 2) | (df['PCT_day_change_pre1'] <= 2)) &
                (~df['systemtime'].str.contains('10:', case=False, na=False)) 
            ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'cash-buuy', color='LG', renderf10buy01=True,height=300)
    with col3:
        df = rb.getintersectdf('morning-volume-bs', 'cash-seell')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)
        filtered_df = df
        try:
            bullish = rb.news_sentiment_scrips('Bullish')
            bearish = rb.news_sentiment_scrips('Bearish')
            bullish_high_scan_news = rb.news_scrips_by_sentiment_conviction('Bullish', 'High')
            keys = df['scrip'].astype(str).str.strip().str.upper()
            filtered_df = df[
                (keys.isin(bullish) | keys.isin(bearish)) &
                (~keys.isin(bullish_high_scan_news)) &
                (df['PCT_day_change'] < 1) &
                (df['forecast_day_PCT10_change'] < 10) &
                (df['PCT_day_change'] >= -5) &
                (df['PCT_change'] >= -4) &
                (~df['systemtime'].str.contains('10:', case=False, na=False)) 
            ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'DOWN: morning-volume-bs', color='LG', renderf10sell01=True, height=300)
    with col4:
        df = rb.getdf('cash-seell')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)
        filtered_df = df
        try:
            bullish = rb.news_sentiment_scrips('Bullish')
            bearish = rb.news_sentiment_scrips('Bearish')
            bullish_high_scan_news = rb.news_scrips_by_sentiment_conviction('Bullish', 'High')
            keys = df['scrip'].astype(str).str.strip().str.upper()
            filtered_df = df[
                (keys.isin(bullish) | keys.isin(bearish)) &
                (~keys.isin(bullish_high_scan_news)) &
                (df['PCT_day_change'] < 1) &
                (df['forecast_day_PCT10_change'] < 10) &
                (df['PCT_day_change'] >= -5) &
                (df['PCT_change'] >= -4) &
                ((df['PCT_day_change_pre2'] >= -2) | (df['PCT_day_change_pre1'] >= -2)) &
                (~df['systemtime'].str.contains('10:', case=False, na=False)) 
            ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'cash-seell', color='LG', renderf10sell01=True, height=300)


    st.divider()
    st.divider()

    col1, col3 = st.columns(2)
    with col1:
        df = rb.getintersectdf('morning-volume-breakout-sell', 'movingavg_crossed_down')
        notallowed = rb.news_sentiment_scrips('Bullish')
        filtered_df = df
        try:
            keys = df['scrip'].astype(str).str.strip().str.upper()
            filtered_df = df[
                # (~keys.isin(notallowed)) &
                ((df['forecast_day_PCT10_change'] < -2) | (df['forecast_day_PCT7_change'] < -2) | (df['forecast_day_PCT5_change'] < -2)) &
                # (
                #     (~df['systemtime'].str.contains('09:2', case=False, regex=True, na=False)) 
                # ) &
                # (df['PCT_day_change'] < -0.2) &
                (df['PCT_day_change'] < -3) 
                # &
                # (
                #     (df['week2LowChange'] < 0) |
                #     (df['forecast_day_PCT10_change'] < 0) |
                #     (df['forecast_day_PCT10_change'] > 4) |
                #     (((df['PCT_day_change_pre1']) > 1.5) & ((df['PCT_day_change_pre2']) > 1.5))
                # )
                # &
                # (
                #     (df['yearLowChange'] > 30) |
                #     (df['month3LowChange'] > 10) |
                #     (df['monthLowChange'] > 0)
                # )
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'MayReversalBuy : movingavg_crossed_down', height=150, color='LG')
    with col3:
        df = rb.getintersectdf('morning-volume-breakout-buy', 'movingavg_crossed_up')
        notallowed = rb.news_sentiment_scrips('Bearish')
        filtered_df = df
        try:
            keys = df['scrip'].astype(str).str.strip().str.upper()
            filtered_df = df[
                # (~keys.isin(notallowed)) &
                ((df['forecast_day_PCT10_change'] > 2) | (df['forecast_day_PCT7_change'] > 2) | (df['forecast_day_PCT5_change'] > 2)) &
                # (
                #     (~df['systemtime'].str.contains('09:2', case=False, regex=True, na=False)) 
                # ) &
                (df['PCT_day_change'] > 3) 
                # &
                # (
                #     (df['week2HighChange'] > 0) |
                #     (df['forecast_day_PCT10_change'] > 0) |
                #     (df['forecast_day_PCT10_change'] < -4) |
                #     (((df['PCT_day_change_pre1']) < -1.5) & ((df['PCT_day_change_pre2']) < -1.5))
                # )
                # &
                # (
                #     (df['yearHighChange'] < -30) |
                #     (df['month3HighChange'] < -10) |
                #     (df['monthHighChange'] < 0)
                # )
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'MayReversalSell : movingavg_crossed_up', height=150, color='LG')
    
    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        df = rb.getdf('breakout-morning-sell-01')
        filtered_df = df
        try:
            filtered_df = df[
                ((df['PCT_day_change'] > 1) & (df['PCT_day_change_pre1'] > 1) & (df['PCT_day_change_pre2'] > 1)) &
                ((df['forecast_day_PCT10_change'] < 1) | (df['forecast_day_PCT7_change'] < 1) | (df['forecast_day_PCT5_change'] < 1)) &
                (~df['systemtime'].str.contains('09:1', case=False, regex=True, na=False))
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'MayReversalBuy : breakout-morning-sell-01', height=200)
    with col2:
        df = rb.getdf('breakout-morning-sell-02')
        filtered_df = df
        try:
            filtered_df = df[
                ((df['PCT_day_change'] > 1) & (df['PCT_day_change_pre1'] > 1) & (df['PCT_day_change_pre2'] > 1)) &
                ((df['forecast_day_PCT10_change'] < 1) | (df['forecast_day_PCT7_change'] < 1) | (df['forecast_day_PCT5_change'] < 1)) &
                (~df['systemtime'].str.contains('09:1', case=False, regex=True, na=False))
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'MayReversalBuy : breakout-morning-sell-02', height=200)
    with col3:
        df = rb.getdf('breakout-morning-buy-01')
        filtered_df = df
        try:
            filtered_df = df[
                ((df['PCT_day_change'] < -1) & (df['PCT_day_change_pre1'] < -1) & (df['PCT_day_change_pre2'] < -1)) &
                ((df['forecast_day_PCT10_change'] > -1) | (df['forecast_day_PCT7_change'] > -1) | (df['forecast_day_PCT5_change'] > -1)) &
                (~df['systemtime'].str.contains('09:1', case=False, regex=True, na=False))
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'MayReversalSell : breakout-morning-buy-01', height=200)
    with col4:
        df = rb.getdf('breakout-morning-buy-02')
        filtered_df = df
        try:
            filtered_df = df[
                ((df['PCT_day_change'] < -1) & (df['PCT_day_change_pre1'] < -1) & (df['PCT_day_change_pre2'] < -1)) &
                ((df['forecast_day_PCT10_change'] > -1) | (df['forecast_day_PCT7_change'] > -1) | (df['forecast_day_PCT5_change'] > -1)) &
                (~df['systemtime'].str.contains('09:1', case=False, regex=True, na=False))
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'MayReversalSell : breakout-morning-buy-02', height=200)



    col1, col2 = st.columns(2)
    with col1:
        df = rb._filter_scan_news(rb.getintersectdf_ml('regressionhigh', 'regressionlow'), 'Bullish')
        # df = rb.getintersectdf_ml('regressionhigh', 'regressionlow')
        filtered_df = df
        try:
            filtered_df = df[
                (df['PCT_change'] > -1.3) &
                (df['PCT_day_change'] > -1.3) &
                (df['PCT_day_change'] < 0.5) &
                (df['PCT_change'] < 1) &
                ((df['PCT_day_change_pre1'] > 2 ) | (df['PCT_day_change_pre2'] > 2 )) &
                ((df['PCT_day_change_pre1'] < 1 ) | (df['PCT_day_change_pre2'] < 1 )) &
                # ((df['PCT_day_change_pre1'] < -1 ) | (df['PCT_day_change_pre2'] < -1 )) &
                (df['forecast_day_PCT10_change'] > 8) &
                #(df['forecast_day_PCT10_change'] < 15) &
                ((df['kNeighboursValue_reg'] != 0) | (df['mlpValue_reg'] != 0))
                ]
        except KeyError as e:
            print("")
        if rb.len_ok(len(filtered_df) < 3):
            rb.render(st, filtered_df, 'BuyAtOpening:SellIfNiftyLT(-0.5)OrOpenedDown', column_conf=rb.column_config_ml, column_order=rb.column_order_ml, renderml=True, color='LG')
        else:
            empty_df = pd.DataFrame(columns=filtered_df.columns)
            rb.render(st, empty_df, 'BuyAtOpening:SellIfNiftyLT(-0.5)OrOpenedDown', column_conf=rb.column_config_ml, column_order=rb.column_order_ml, renderml=True, color='LG')
    with col2:
        df = rb.getintersectdf_ml('regressionhigh', 'regressionlow')
        filtered_df = df
        try:
            filtered_df = df[
                (df['PCT_day_change'] > 0.5) &
                (df['PCT_day_change'] < 1.5) &
                ((df['lowTail'] > 0.9) | (df['PCT_day_change'] > 0.9)) &
                ((df['PCT_day_change_pre1'] > -2 ) & (df['PCT_day_change_pre2'] > -2 )) &
                ((df['PCT_day_change_pre1'] < -1.3 ) & (df['PCT_day_change_pre2'] < -1.3 )) &
                ((df['kNeighboursValue_reg'] != 0) | (df['mlpValue_reg'] != 0))
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'BuyAfter10:00-IfLT(-1.5)|SellAfter09:30-IfGT(1)', column_conf=rb.column_config_ml, column_order=rb.column_order_ml, renderml=True, color='LG')
    
    col3, col4 = st.columns(2)
    with col3:
        df = rb._filter_scan_news(rb.getintersectdf_ml('regressionlow', 'regressionhigh'), 'Bearish')
        # df = rb.getintersectdf_ml('regressionlow', 'regressionhigh')
        filtered_df = df
        try:
            filtered_df = df[
                (df['PCT_change'] < 1.3) &
                (df['PCT_day_change'] < 1.3) &
                (df['PCT_day_change'] > -0.5) &
                (df['PCT_change'] > -1) &
                ((df['PCT_day_change_pre1'] < -2 ) | (df['PCT_day_change_pre2'] < -2 )) &
                ((df['PCT_day_change_pre1'] > -1 ) | (df['PCT_day_change_pre2'] > -1 )) &
                #((df['PCT_day_change_pre1'] > 1 ) | (df['PCT_day_change_pre2'] > 1 )) &
                (df['forecast_day_PCT10_change'] < -8) &
                #(df['forecast_day_PCT10_change'] > -15) &
                ((df['kNeighboursValue_reg'] != 0) | (df['mlpValue_reg'] != 0))
                ]
        except KeyError as e:
            print("")
        if rb.len_ok(len(filtered_df) < 3):
            rb.render(st, filtered_df, 'SellAtOpening:BuyIfNiftyGT(0.5)OrOpenedUp', column_conf=rb.column_config_ml, column_order=rb.column_order_ml, renderml=True, color='LG')
        else:
            empty_df = pd.DataFrame(columns=filtered_df.columns)
            rb.render(st, empty_df, 'SellAtOpening:BuyIfNiftyGT(0.5)OrOpenedUp', column_conf=rb.column_config_ml, column_order=rb.column_order_ml, renderml=True, color='LG')
    with col4:
        df = rb.getintersectdf_ml('regressionlow', 'regressionhigh')
        filtered_df = df
        try:
            filtered_df = df[
                (df['PCT_day_change'] < -0.5) &
                (df['PCT_day_change'] > -1.5) &
                ((df['highTail'] > 0.9) | (df['PCT_day_change'] < -0.9)) &
                ((df['PCT_day_change_pre1'] < 2 ) & (df['PCT_day_change_pre2'] < 2 )) &
                ((df['PCT_day_change_pre1'] > 1.3 ) & (df['PCT_day_change_pre2'] > 1.3 )) &
                ((df['kNeighboursValue_reg'] != 0) | (df['mlpValue_reg'] != 0))
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'Sell-After-10:00-IfGT(1.5)|BuyAfter09:30-IfLT(-1)', column_conf=rb.column_config_ml, column_order=rb.column_order_ml, renderml=True, color='LG')

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        df = rb._filter_scan_news(rb.getintersectdf_ml('regressionlow', 'regressionhigh'), 'Bullish')
        filtered_df = df
        try:
            filtered_df = df[
                (df['PCT_change'] > -4.5) &
                (df['PCT_day_change'] > -4) &
                (df['PCT_day_change'] < -2) &
                ((df['PCT_day_change_pre1'] > -2 ) | (df['monthHighChange'] < 0)) &
                ((df['PCT_day_change_pre1'] > 1 ) | (df['PCT_day_change_pre2'] > 1)) &
                (df['forecast_day_PCT5_change'] < 4) &
                (df['forecast_day_PCT10_change'] > 5) &
                ((df['kNeighboursValue_reg'] != 0) | (df['mlpValue_reg'] != 0))
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'UpTrendMayBuy', column_conf=rb.column_config_ml, column_order=rb.column_order_ml, renderml=True, color='LG', height=150)
    with col2:
        df = rb._filter_scan_news(rb.getintersectdf_ml('regressionlow', 'regressionhigh'), 'Bullish')
        filtered_df = df
        try:
            filtered_df = df[
                (df['PCT_change'] > -4.5) &
                (df['PCT_day_change'] > -4) &
                (df['PCT_day_change'] < -2) &
                ((df['PCT_day_change_pre1'] > -2 ) | (df['monthHighChange'] < 0)) &
                ((df['PCT_day_change_pre1'] > 1 ) | (df['PCT_day_change_pre2'] > 1)) &
                (df['forecast_day_PCT5_change'] < 4) &
                (df['forecast_day_PCT10_change'] > 5)
                #((df['kNeighboursValue_reg'] < -2) | (df['mlpValue_reg'] < -2))
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'UpTrendMayBuy', column_conf=rb.column_config_ml, column_order=rb.column_order_ml, renderml=True, color='LG', height=150)
    with col3:
        df = rb._filter_scan_news(rb.getintersectdf_ml('regressionhigh', 'regressionlow'), 'Bearish')
        filtered_df = df
        try:
            filtered_df = df[
                (df['PCT_change'] < 4.5) &
                (df['PCT_day_change'] < 4) &
                (df['PCT_day_change'] > 2) &
                ((df['PCT_day_change_pre1'] < 2 ) | (df['monthLowChange'] > 0)) &
                ((df['PCT_day_change_pre1'] < -1 ) | (df['PCT_day_change_pre2'] < -1)) &
                (df['forecast_day_PCT5_change'] > -4) &
                (df['forecast_day_PCT10_change'] < -5) &
                ((df['kNeighboursValue_reg'] != 0) | (df['mlpValue_reg'] != 0))
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'DownTrendMaySell', column_conf=rb.column_config_ml, column_order=rb.column_order_ml, renderml=True, color='LG', height=150)
    with col4:
        df = rb._filter_scan_news(rb.getintersectdf_ml('regressionhigh', 'regressionlow'), 'Bearish')
        filtered_df = df
        try:
            filtered_df = df[
                (df['PCT_change'] < 4.5) &
                (df['PCT_day_change'] < 4) &
                (df['PCT_day_change'] > 2) &
                ((df['PCT_day_change_pre1'] < 2 ) | (df['monthLowChange'] > 0)) &
                ((df['PCT_day_change_pre1'] < -1 ) | (df['PCT_day_change_pre2'] < -1)) &
                (df['forecast_day_PCT5_change'] > -4) &
                (df['forecast_day_PCT10_change'] < -5) 
                #((df['kNeighboursValue_reg'] > 2) | (df['mlpValue_reg'] > 2))
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'DownTrendMaySell', column_conf=rb.column_config_ml, column_order=rb.column_order_ml, renderml=True, color='LG', height=150)


    st.divider()
    st.divider()

    
    col01, col1, col02, col2, col3 = st.columns(5)
    with col01:
        df = rb.getintersectdf('morning-volume-bs', 'cash-buuy')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)

        filtered_df = df
        try:
            filtered_df = df[
                (df['PCT_day_change'] >= 0) &
                (df['PCT_day_change'] <= 1.5) &
                ((df['PCT_day_change'] >=1) | (df['PCT_day_change_pre1'] >=1) | (df['PCT_day_change_pre2'] >=1)) &
                ((df['PCT_change'] >=1) & (df['PCT_day_change_pre1'] >=0) & (df['PCT_day_change_pre2'] >=0)) &
                (~df['systemtime'].str.contains('09:15', case=False, na=False)) 
            ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'UP: morning-volume-bs', color='LG', renderf10buy01=True, height=300)
    with col1:
        df = rb.getintersectdf('morning-volume-bs', 'cash-buuy')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)

        filtered_df = df
        try:
            filtered_df = df[
                (~df['systemtime'].str.contains('10:', case=False, na=False)) 
            ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'UP: morning-volume-bs', color='LG', renderf10buy01=True, height=300)   
    with col02:
        df = rb.getintersectdf('morning-volume-bs', 'cash-seell')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)
        filtered_df = df
        try:
            filtered_df = df[
                (df['PCT_day_change'] <= 0) &
                (df['PCT_day_change'] >= -1.5) &
                ((df['PCT_day_change'] <=-1) | (df['PCT_day_change_pre1'] <=-1) | (df['PCT_day_change_pre2'] <=-1)) &
                ((df['PCT_change'] <=-1) & (df['PCT_day_change_pre1'] <=0) & (df['PCT_day_change_pre2'] <=0)) &
                (~df['systemtime'].str.contains('10:', case=False, na=False)) 
            ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'DOWN: morning-volume-bs', color='LG', renderf10sell01=True, height=300)
    with col2:
        df = rb.getintersectdf('morning-volume-bs', 'cash-seell')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)
        filtered_df = df
        try:
            filtered_df = df[
                (~df['systemtime'].str.contains('10:', case=False, na=False)) 
            ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'DOWN: morning-volume-bs', color='LG', renderf10sell01=True, height=300)
    with col3:
        df = rb.getdf('morning-volume-bs')
        rb.render(st, df, 'morning-volume-bs', color='LG', height=300)
    

    col1, col2 = st.columns(2)
    with col1:
        df = rb.getdf('cash-buuy')
        rb.render(st, df, 'cash-buuy', color='LG', renderf10buy01=True,height=300)
    with col2:
        df = rb.getdf('cash-seell')
        rb.render(st, df, 'cash-seell', color='LG', renderf10sell01=True, height=300)

    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        df = rb.getintersectdf('morning-volume-bs', 'cash-buuy')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)
        filtered_df = df
        if 'scrip' in filtered_df.columns:
            filtered_df = filtered_df.sort_values('scrip')
        rb.render(st, filtered_df, 'UP: morning-volume-bs', color='LG', noColourFilter=True, height=500)
    with col2:
        df = rb.getdf('breakout-morning-buy')
        if 'scrip' in df.columns:
            df = df.sort_values('scrip')
        rb.render(st, df, 'breakout-morning-buy', color='LG', height=500)
    with col3:
        df = rb.getintersectdf('morning-volume-bs', 'cash-seell')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)
        filtered_df = df
        if 'scrip' in filtered_df.columns:
            filtered_df = filtered_df.sort_values('scrip')
        rb.render(st, filtered_df, 'DOWN: morning-volume-bs', color='LG', noColourFilter=True, height=500)
    with col4:
        df = rb.getdf('breakout-morning-sell')
        if 'scrip' in df.columns:
            df = df.sort_values('scrip')
        rb.render(st, df, 'breakout-morning-sell', color='LG', height=500)


    st.divider()
    st.divider()

    col1, col2 = st.columns(2)
    with col1:
        df = rb._scrip_news_by_sentiment('Bullish', rb.getdfResult('highBuy'))
        rb.render(
            st, df, 'highBuy · Bullish Scrip News · Medium/High conviction', color='LG',
            column_conf=rb.column_config_result, column_order=rb.column_order_result, height=200, renderml=True,
        )
    with col2:
        df = rb._scrip_news_by_sentiment('Bearish', rb.getdfResult('lowSell'))
        rb.render(
            st, df, 'lowSell · Bearish Scrip News · Medium/High conviction', color='LG',
            column_conf=rb.column_config_result, column_order=rb.column_order_result, height=200, renderml=True,
        )

if __name__ == '__main__':
    main()

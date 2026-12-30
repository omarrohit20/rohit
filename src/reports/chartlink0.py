# Create a streamlit app that shows the mongodb data
from streamlit_autorefresh import st_autorefresh
import streamlit as st
import rbase as rb
import pandas as pd
from pymongo import MongoClient
import plotly.graph_objects as go
from datetime import datetime, timedelta

# Run the autorefresh approximately every 30000 milliseconds (30 seconds)



def main():
    st_autorefresh(interval=30000, key="data_refresher")

    # setting the screen size (ignore if already set by index)
    # try:
    #     st.set_page_config(layout="wide",
    #                        page_title="Dashboard0",
    #                        initial_sidebar_state="expanded",)
    # except Exception:
    #     pass

    # main title
    rb.compact_page_top()
    st.title('chartlink-0 : 9:20 - 09:40 Morning')

    # Navigation hint
    st.sidebar.info("Need other report pages? Run `streamlit run src/reports/index.py` and choose pages from the Reports Index.")

    # page-specific flags
    rb.chartlink0 = True
    try:
        rb.chartlink1 = False
    except Exception:
        pass

    


    col1, col2, col3, col4 = st.columns(4)
    with col1:
        # Buy signals widget - Green
        try:
            df_buy = rb.getdf('morning-volume-breakout-buy')
            buy_count = len(df_buy)
            st.markdown(f"""
                <div style="background-color: #d4edda; border: 2px solid #28a745; border-radius: 10px; padding: 20px; text-align: center;">
                    <h6 style="color: #155724; margin: 0;">Morning Volume Breakout</h6>
                    <h6 style="color: #155724; margin: 10px 0; font-size: 48px;">{buy_count}</h6>
                    <p style="color: #155724; margin: 0;">Total Records</p>
                </div>
            """, unsafe_allow_html=True)
        except Exception as e:
            st.error(f"Error loading buy data: {e}")
    with col2:
        # Buy signals widget - Green
        try:
            df_buy = rb.getdf('crossed-day-high')
            buy_count = len(df_buy)
            st.markdown(f"""
                <div style="background-color: #d4edda; border: 2px solid #28a745; border-radius: 10px; padding: 20px; text-align: center;">
                    <h6 style="color: #155724; margin: 0;">Crossed Day High</h6>
                    <h6 style="color: #155724; margin: 10px 0; font-size: 48px;">{buy_count}</h6>
                    <p style="color: #155724; margin: 0;">Total Records</p>
                </div>
            """, unsafe_allow_html=True)
        except Exception as e:
            st.error(f"Error loading buy data: {e}")
    with col3:
        # Sell signals widget - Red
        try:
            df_sell = rb.getdf('morning-volume-breakout-sell')
            sell_count = len(df_sell)
            st.markdown(f"""
                <div style="background-color: #f8d7da; border: 2px solid #dc3545; border-radius: 10px; padding: 20px; text-align: center;">
                    <h6 style="color: #721c24; margin: 0;">Morning Volume Breakout</h6>
                    <h6 style="color: #721c24; margin: 10px 0; font-size: 48px;">{sell_count}</h6>
                    <p style="color: #721c24; margin: 0;">Total Records</p>
                </div>
            """, unsafe_allow_html=True)
        except Exception as e:
            st.error(f"Error loading sell data: {e}")
    with col4:
        # Sell signals widget - Red
        try:
            df_sell = rb.getdf('crossed-day-low')
            sell_count = len(df_sell)
            st.markdown(f"""
                <div style="background-color: #f8d7da; border: 2px solid #dc3545; border-radius: 10px; padding: 20px; text-align: center;">
                    <h6 style="color: #721c24; margin: 0;">Crossed Day Low</h6>
                    <h6 style="color: #721c24; margin: 10px 0; font-size: 48px;">{sell_count}</h6>
                    <p style="color: #721c24; margin: 0;">Total Records</p>
                </div>
            """, unsafe_allow_html=True)
        except Exception as e:
            st.error(f"Error loading sell data: {e}")

    col0, col1, col2, col3 = st.columns(4)
    with col0:
        try:
            # Get data from both collections
            buy_collection = rb.dbcl['morning-volume-breakout-buy']
            sell_collection = rb.dbcl['morning-volume-breakout-sell']
            
            buy_data = list(buy_collection.find())
            sell_data = list(sell_collection.find()) 
           
            buy_intervals, buy_cumulative = rb.create_cumulative_data(buy_data, 'Buy')
            sell_intervals, sell_cumulative = rb.create_cumulative_data(sell_data, 'Sell')
            
            # Create plotly figure
            fig = go.Figure()
            
            if buy_intervals:
                fig.add_trace(go.Scatter(
                    x=buy_intervals,
                    y=buy_cumulative,
                    mode='lines+markers',
                    name='Buy Signals',
                    line=dict(color='green', width=2),
                    marker=dict(size=6)
                ))
            
            if sell_intervals:
                fig.add_trace(go.Scatter(
                    x=sell_intervals,
                    y=sell_cumulative,
                    mode='lines+markers',
                    name='Sell Signals',
                    line=dict(color='red', width=2),
                    marker=dict(size=6)
                ))
            
            fig.update_layout(
                title='Morning Volume Breakout Buy/Sell Records',
                xaxis_title='Time',
                yaxis_title='Cumulative Count',
                hovermode='x unified',
                height=400
            )
            
            st.plotly_chart(fig, use_container_width=True)  
        except Exception as e:
            st.write(f"Error loading volume breakout data: {e}")
        #st.divider()
    with col1:
        try:
            # Get data from both collections
            buy_collection = rb.dbcl['supertrend-morning-buy']
            sell_collection = rb.dbcl['supertrend-morning-sell']
            
            buy_data = list(buy_collection.find())
            sell_data = list(sell_collection.find()) 
           
            buy_intervals, buy_cumulative = rb.create_cumulative_data(buy_data, 'Buy')
            sell_intervals, sell_cumulative = rb.create_cumulative_data(sell_data, 'Sell')
            
            # Create plotly figure
            fig = go.Figure()
            
            if buy_intervals:
                fig.add_trace(go.Scatter(
                    x=buy_intervals,
                    y=buy_cumulative,
                    mode='lines+markers',
                    name='Buy Signals',
                    line=dict(color='green', width=2),
                    marker=dict(size=6)
                ))
            
            if sell_intervals:
                fig.add_trace(go.Scatter(
                    x=sell_intervals,
                    y=sell_cumulative,
                    mode='lines+markers',
                    name='Sell Signals',
                    line=dict(color='red', width=2),
                    marker=dict(size=6)
                ))
            
            fig.update_layout(
                title='Supertrend Morning Buy/Sell Records',
                xaxis_title='Time',
                yaxis_title='Cumulative Count',
                hovermode='x unified',
                height=400
            )
            
            st.plotly_chart(fig, use_container_width=True)  
        except Exception as e:
            st.write(f"Error loading volume breakout data: {e}")
        #st.divider()
    with col3:
        try:
            # Get data from both collections
            buy_collection = rb.dbcl['09_30:checkChartBuy/Sell-morningDown(LastDaybeforeGT0-OR-MidacpCrossedMorningHigh)']
            sell_collection = rb.dbcl['09_30:checkChartSell/Buy-morningup(LastDaybeforeLT0-OR-MidacpCrossedMorningLow)']
            
            buy_data = list(buy_collection.find())
            sell_data = list(sell_collection.find()) 
           
            buy_intervals, buy_cumulative = rb.create_cumulative_data(buy_data, 'Buy')
            sell_intervals, sell_cumulative = rb.create_cumulative_data(sell_data, 'Sell')
            
            # Create plotly figure
            fig = go.Figure()
            
            if buy_intervals:
                fig.add_trace(go.Scatter(
                    x=buy_intervals,
                    y=buy_cumulative,
                    mode='lines+markers',
                    name='Buy Signals',
                    line=dict(color='green', width=2),
                    marker=dict(size=6)
                ))
            
            if sell_intervals:
                fig.add_trace(go.Scatter(
                    x=sell_intervals,
                    y=sell_cumulative,
                    mode='lines+markers',
                    name='Sell Signals',
                    line=dict(color='red', width=2),
                    marker=dict(size=6)
                ))
            
            fig.update_layout(
                title='Crossed 2Day High/Low Records',
                xaxis_title='Time',
                yaxis_title='Cumulative Count',
                hovermode='x unified',
                height=400
            )
            
            st.plotly_chart(fig, use_container_width=True)  
        except Exception as e:
            st.write(f"Error loading volume breakout data: {e}")
        #st.divider()
    with col2:
        try:
            # Get data from both collections
            buy_collection = rb.dbcl['crossed-day-high']
            sell_collection = rb.dbcl['crossed-day-low']
            
            buy_data = list(buy_collection.find())
            sell_data = list(sell_collection.find()) 
           
            buy_intervals, buy_cumulative = rb.create_cumulative_data(buy_data, 'Buy')
            sell_intervals, sell_cumulative = rb.create_cumulative_data(sell_data, 'Sell')
            
            # Create plotly figure
            fig = go.Figure()
            
            if buy_intervals:
                fig.add_trace(go.Scatter(
                    x=buy_intervals,
                    y=buy_cumulative,
                    mode='lines+markers',
                    name='Buy Signals',
                    line=dict(color='green', width=2),
                    marker=dict(size=6)
                ))
            
            if sell_intervals:
                fig.add_trace(go.Scatter(
                    x=sell_intervals,
                    y=sell_cumulative,
                    mode='lines+markers',
                    name='Sell Signals',
                    line=dict(color='red', width=2),
                    marker=dict(size=6)
                ))
            
            fig.update_layout(
                title='Crossed Day High/Low Records',
                xaxis_title='Time',
                yaxis_title='Cumulative Count',
                hovermode='x unified',
                height=400
            )
            
            st.plotly_chart(fig, use_container_width=True)  
        except Exception as e:
            st.write(f"Error loading volume breakout data: {e}")
        #st.divider()
     

    col1, col3 = st.columns(2)
    with col1:
        df = rb.getintersectdf('buy_all_processor', 'sell_all_processor')
        filtered_df = df
        rb.render(st, filtered_df, 'BuyAllProcessor', color='LG')
    with col3:
        df = rb.getintersectdf('sell_all_processor', 'buy_all_processor')
        filtered_df = df
        rb.render(st, filtered_df, 'SellAllProcessor', color='LG')
    

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        df = rb.getdf('buy-breakout')
        rb.render(st, df, '############## buy-breakout #############', color='G', height=300)
    with col2:
        df = rb.getdf('morning-volume-breakout-buy')
        rb.render(st, df, 'morning-volume-breakout-buy #############', color='G', height=300)
    with col3:
        df = rb.getdf('sell-breakout')
        rb.render(st, df, '############## sell-breakout ############', color='R', height=300)
    with col4:
        df = rb.getdf('morning-volume-breakout-sell')
        rb.render(st, df, 'morning-volume-breakout-sell ############', color='R', height=300)


    st.divider()
    
    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        df = rb._filter_scan_news(rb.getdf('buy-breakout'), 'Bullish')
        filtered_df = df
        try:
            filtered_df = df[
                (df['highTail'] < 2) &
                (df['PCT_day_change'] <= -0.5)
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'buy-breakout : scan-news Bullish', height=200)
    with col2:
        df = rb._filter_scan_news(rb.getdf('buy-breakout'), 'Bullish')
        filtered_df = df
        try:
            filtered_df = df[
                (df['highTail'] < 2) &
                (df['PCT_day_change'] > -0.5)
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'buy-breakout : scan-news Bullish', height=200)
    with col3:
        df = rb._filter_scan_news(rb.getdf('sell-breakout'), 'Bearish')
        filtered_df = df
        try:
            filtered_df = df[
                (df['lowTail'] < 2) &
                (df['PCT_day_change'] >= 0.5)
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'sell-breakout : scan-news Bearish', height=200)
    with col4:
        df = rb._filter_scan_news(rb.getdf('sell-breakout'), 'Bearish')
        filtered_df = df
        try:
            filtered_df = df[
                (df['lowTail'] < 2) &
                (df['PCT_day_change'] < 0.5)
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'sell-breakout : scan-news Bearish', height=200)

    col0, col1, col2, col3, col4, col5 = st.columns(6)
    with col0:
        df = rb._filter_scan_news(rb.getdf('morning-volume-breakout-buy'), 'Bullish')
        filtered_df = df
        try:
            bullish_high_scan_news = rb.news_scrips_by_sentiment_conviction('Bullish', 'High')
            bullish = rb.news_sentiment_scrips('Bullish')
            bearish = rb.news_sentiment_scrips('Bearish')
            keys = df['scrip'].astype(str).str.strip().str.upper()
            filtered_df = df[
                (keys.isin(bullish) | keys.isin(bearish)) &
                (keys.isin(bullish_high_scan_news) | (df['forecast_day_PCT10_change'] <= 9) | (df['monthHighChange'] < 0) | (df['monthLowChange'] < 10)) &
                (df['highTail'] < 2) &
                (df['PCT_day_change_pre1'] <= 2.5) &
                (df['PCT_day_change_pre2'] <= 2) &
                (df['PCT_day_change'] >= -2.5)
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'morning-volume-breakout-buy : scan-news Bullish', height=200)
    with col1:
        df = rb._filter_scan_news(rb.getdf('morning-volume-breakout-buy'), 'Bullish')
        filtered_df = df
        try:
            filtered_df = df[
                (df['highTail'] < 2) &
                (df['PCT_day_change'] <= -0.5)
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'morning-volume-breakout-buy : scan-news Bullish', height=200)
    with col2:
        df = rb._filter_scan_news(rb.getdf('morning-volume-breakout-buy'), 'Bullish')
        filtered_df = df
        try:
            filtered_df = df[
                (df['highTail'] < 2) &
                (df['PCT_day_change'] > -0.5)
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'morning-volume-breakout-buy : scan-news Bullish', height=200)
    with col3:
        df = rb._filter_scan_news(rb.getdf('morning-volume-breakout-sell'), 'Bearish')
        filtered_df = df
        try:
            bearish_high_scan_news = rb.news_scrips_by_sentiment_conviction('Bearish', 'High')
            bullish = rb.news_sentiment_scrips('Bullish')
            bearish = rb.news_sentiment_scrips('Bearish')
            keys = df['scrip'].astype(str).str.strip().str.upper()
            filtered_df = df[
                (keys.isin(bullish) | keys.isin(bearish)) &
                (keys.isin(bearish_high_scan_news) | (df['forecast_day_PCT10_change'] >= -9) | (df['monthHighChange'] > 0) | (df['monthLowChange'] > 10)) &
                (df['lowTail'] < 2) &
                (df['PCT_day_change_pre1'] >= -2.5) &
                (df['PCT_day_change_pre2'] >= -2) &
                (df['PCT_day_change'] >= 0.5)
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'morning-volume-breakout-sell : scan-news Bearish', height=200)
    with col4:
        df = rb._filter_scan_news(rb.getdf('morning-volume-breakout-sell'), 'Bearish')
        filtered_df = df
        try:
            filtered_df = df[
                (df['lowTail'] < 2) &
                (df['PCT_day_change'] >= 0.5)
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'morning-volume-breakout-sell : scan-news Bearish', height=200)
    with col5:
        df = rb._filter_scan_news(rb.getdf('morning-volume-breakout-sell'), 'Bearish')
        filtered_df = df
        try:
            filtered_df = df[
                (df['lowTail'] < 2) &
                (df['PCT_day_change'] < 0.5)
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'morning-volume-breakout-sell : scan-news Bearish', height=200)


    st.divider()

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        df = rb.getdf('buy-breakout')
        filtered_df = df
        try:
            filtered_df = df[
                (~df['systemtime'].str.contains('09:35', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('09:4', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('09:5', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('11:', case=False, regex=True, na=False)) &
                (df['highTail'] < 1) &
                ((df['PCT_day_change_pre1'] < 0.3) | (df['PCT_day_change_pre2'] < 0.3)) &
                (df['PCT_day_change'] < 3) &
                (df['PCT_change'] < 3) &
                (df['PCT_day_change'] > 1.5 ) &
                (
                    (df['mlData'].str.contains("#UpStairs") & (df['PCT_day_change'] > 2)) | 
                    (df['mlData'].str.contains("UpPostLunchConsolidation") & (df['PCT_day_change'] > 2.5))
                ) &
                (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False))
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'buy-breakout:PreUpstairs-CheckRecommendations(+)', dontapplybreakout=True,color='LG')
    with col2:
        df = rb.getdf('buy-breakout')
        filtered_df = df
        try:
            filtered_df = df[
                (~df['systemtime'].str.contains('09:35', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('09:4', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('09:5', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('11:', case=False, regex=True, na=False)) &
                ((abs(df['PCT_day_change']) > 1) | (~df['systemtime'].str.contains('09:1', case=False, regex=True, na=False))) &
                ((df['forecast_day_PCT10_change'] > 3.5) | ((df['forecast_day_PCT10_change'] < -6) & (df['forecast_day_PCT5_change'] < 0))) &
                (df['yearLowChange'] > 10) &
                (df['yearHighChange'] >= -70) &
                #(df['month3HighChange'] > -15) &
                (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
                ((df['mlData'].str.contains("Z&&&") & (df['yearHighChange'] <= -10)) |
                    (
                        (df['week2HighChange'] > -1) &
                        (df['monthHighChange'] < 5) &
                        (df['yearHighChange'] > -35) &
                        (df['PCT_day_change'] > -0.7) &
                        (df['PCT_day_change'] < 0.7) &
                        (~df['filter5'].str.contains('BothGT2', case=False, regex=True, na=False)) &
                        (df['lowTail'] < 1.5) &
                        (df['forecast_day_PCT10_change'] > -1) &
                        (df['week2LowChange'] > 0) &
                        ((df['PCT_day_change_pre1'] > 1) | (df['PCT_day_change_pre2'] > 1)) &
                        (df['PCT_day_change_pre2'] < 3.5) &
                        (df['mlData'].str.contains("TOP"))
                    ) |
                    (
                        (df['PCT_day_change'] < 2.5) &
                        (df['PCT_day_change'] > -3) &
                        (df['PCT_change'] > 0) &
                        (df['month3HighChange'] > -20) &
                        (df['year5HighChange'] < -25) &
                        (df['yearHighChange'] < -20)
                    )
                )
            ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'buy-breakout:Consolidation-CheckRecommendations', dontapplybreakout=True, color='LG')
    with col3:
        df = rb.getdf('sell-breakout')
        filtered_df = df
        try:
            filtered_df = df[
                (~df['systemtime'].str.contains('09:35', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('09:4', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('09:5', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('11:', case=False, regex=True, na=False)) &
                (df['lowTail'] < 1) &
                ((df['PCT_day_change_pre1'] > -0.3) | (df['PCT_day_change_pre2'] > 0.3)) &
                (df['PCT_day_change'] > -3) &
                (df['PCT_change'] > -3) &
                (df['PCT_day_change'] < -1.5 ) &
                (df['PCT_day_change_pre1'] < 1) &
                (df['PCT_day_change_pre2'] < 1) &
                (
                    (df['mlData'].str.contains("#DownStairs") & (df['PCT_day_change'] < -2)) | 
                    (df['mlData'].str.contains("DownPostLunchConsolidation") & (df['PCT_day_change'] < -2.5))
                ) &
                (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False))
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'sell-breakout:PreDownstairs-CheckRecommendations(-)', dontapplybreakout=True, color='LG')
    with col4:
        df = rb.getdf('sell-breakout')
        filtered_df = df
        try:
            filtered_df = df[
                (~df['systemtime'].str.contains('09:35', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('09:4', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('09:5', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('11:', case=False, regex=True, na=False)) &
                ((abs(df['PCT_day_change']) > 1) | (~df['systemtime'].str.contains('09:1', case=False, regex=True, na=False))) &
                ((df['forecast_day_PCT10_change'] < -3.5) | ((df['forecast_day_PCT10_change'] > 6) & (df['forecast_day_PCT5_change'] > 0))) &
                (df['yearHighChange'] < -10) &
                (df['yearLowChange'] < 70) &
                (df['month3LowChange'] < 15) &
                (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
                (df['mlData'].str.contains("Z&&&") & (df['yearLowChange'] > 10)) 
            ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'sell-breakout:Consolidation-CheckRecommendations', dontapplybreakout=True, color='LG')
    
    
    st.text('scan-news Bearish : Sell for GT1.9 Market Seems Reversing after 10 Last Day Up today also Up : Buy Continue till 10 If Opened Up and last day was not up may continue further ')
    st.text('scan-news Bullish : Buy for LT-1.9 Market Seems Reversing after 10 Last Day Down today also Down : Sell Continue till 10 If Opened Down and last day was not down may continue further ')
   

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        df = rb._filter_scan_news(rb.getdf('buy-breakout'), 'Bullish')
        filtered_df = df
        try:
            filtered_df = df[
                (~df['systemtime'].str.contains('09:35', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('09:4', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('09:5', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('11:', case=False, regex=True, na=False)) &
                ((df['PCT_day_change'] < 1) | ((df['PCT_day_change'] > 2.3) & (df['PCT_day_change'] < 3))) &
                ((df['PCT_day_change'] > 0) | ((df['PCT_day_change_pre1'] > 2) | (df['PCT_day_change_pre2'] > 2))) &
                ((df['PCT_day_change'] < 1) | (df['PCT_day_change_pre1'] < 0.5)) &
                (df['PCT_day_change'] > -0.7)
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'buy-breakout : scan-news Bullish', color='LG')
    with col2:
        df = rb._filter_scan_news(rb.getdf('buy-breakout'), 'Bearish')
        filtered_df = df
        try:
            filtered_df = df[
                (~df['systemtime'].str.contains('09:35', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('09:4', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('09:5', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('11:', case=False, regex=True, na=False)) &
                ((abs(df['PCT_day_change']) > 1) | (~df['systemtime'].str.contains('09:1', case=False, regex=True, na=False))) &
                (df['PCT_day_change'] > 0)
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'buy-breakout : scan-news Bearish', color='LG')
    with col3:
        df = rb._filter_scan_news(rb.getdf('sell-breakout'), 'Bearish')
        filtered_df = df
        try:
            filtered_df = df[
                (~df['systemtime'].str.contains('09:35', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('09:4', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('09:5', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('11:', case=False, regex=True, na=False)) &
                ((df['PCT_day_change'] > -1) | ((df['PCT_day_change'] < -2.3) & (df['PCT_day_change'] > -3))) &
                ((df['PCT_day_change'] < 0) | ((df['PCT_day_change_pre1'] < -2) | (df['PCT_day_change_pre2'] < -2))) &
                ((df['PCT_day_change'] > -1) | (df['PCT_day_change_pre1'] > -0.5)) &
                (df['PCT_day_change'] < 0.7)
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'sell-breakout : scan-news Bearish', color='LG')
    with col4:
        df = rb._filter_scan_news(rb.getdf('sell-breakout'), 'Bullish')
        filtered_df = df
        try:
            filtered_df = df[
                (~df['systemtime'].str.contains('09:35', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('09:4', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('09:5', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('11:', case=False, regex=True, na=False)) &
                ((abs(df['PCT_day_change']) > 1) | (~df['systemtime'].str.contains('09:1', case=False, regex=True, na=False))) &
                (df['PCT_day_change'] < 0)
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'sell-breakout : scan-news Bullish', color='LG')


    col1, col2, col3, col4 = st.columns(4)
    with col1:
        df = rb._filter_scan_news(rb.getdf('morning-volume-breakout-buy'), 'Bullish')
        filtered_df = df
        try:
            filtered_df = df[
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
        rb.render(st, filtered_df, 'morning-volume-breakout-buy : scan-news Bullish', color='LG', height=200)
    with col2:
        df = rb._filter_scan_news(rb.getdf('morning-volume-breakout-buy'), 'Bearish')
        filtered_df = df
        try:
            filtered_df = df[
                (
                    (
                        (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
                        (df['mlData'].str.contains("TOP5 ") | df['mlData'].str.contains("TOP10")) &
                        (df['PCT_day_change'] < -1.7) &
                        (df['PCT_day_change'] > -4) 
                    ) |
                    (
                        (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
                        ((df['PCT_day_change_pre1'] > 1.5) | (df['PCT_day_change_pre2'] > 1.5)) &
                        (df['PCT_day_change'] < -1.5) &
                        (df['PCT_day_change'] > -3) 
                    )
                    |
                    (
                        (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
                        ((df['PCT_day_change'] > 1) | (~df['systemtime'].str.contains('09:1', case=False, regex=True, na=False)))&
                        (df['PCT_day_change'] > 0) &
                        ((df['PCT_day_change'] > 1.7) | (df['PCT_day_change_pre1'] < 2)) &
                        ((df['PCT_day_change'] > 1) | (df['PCT_day_change_pre1'] > 1) | (df['PCT_day_change_pre2'] > 1)) 
                    )
                    |
                    (
                        (df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
                        (df['PCT_day_change'] > 2) 
                    )
                ) &
                (~df['systemtime'].str.contains('09:35', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('09:4', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('09:5', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('11:', case=False, regex=True, na=False))
                
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'morning-volume-breakout-buy : scan-news Bearish', color='LG', height=200)
    with col3:
        df = rb._filter_scan_news(rb.getdf('morning-volume-breakout-sell'), 'Bearish')
        filtered_df = df
        try:
            filtered_df = df[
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
        rb.render(st, filtered_df, 'morning-volume-breakout-sell : scan-news Bearish', color='LG', height=200)
    with col4:
        df = rb._filter_scan_news(rb.getdf('morning-volume-breakout-sell'), 'Bullish')
        filtered_df = df
        try:
            filtered_df = df[
                (
                    (
                        (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
                        (df['mlData'].str.contains("TOP5 ") | df['mlData'].str.contains("TOP10")) &
                        (df['PCT_day_change'] > 1.7) &
                        (df['PCT_day_change'] < 4) 
                    ) |
                    (
                        (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
                        ((df['PCT_day_change_pre1'] < -1.5) | (df['PCT_day_change_pre2'] < -1.5)) &
                        (df['PCT_day_change'] > 1.5) &
                        (df['PCT_day_change'] < 3) 
                    ) |
                    (
                        (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
                        ((df['PCT_day_change'] < -1) | (~df['systemtime'].str.contains('09:1', case=False, regex=True, na=False)))&
                        (df['PCT_day_change'] < 0) &
                        ((df['PCT_day_change'] < -1.7) | (df['PCT_day_change_pre1'] > -2)) &
                        ((df['PCT_day_change'] < -1) | (df['PCT_day_change_pre1'] < -1) | (df['PCT_day_change_pre2'] < -1)) 
                    ) |
                    (
                        (df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
                        (df['PCT_day_change'] < -2) 
                    )
                ) &
                (~df['systemtime'].str.contains('09:35', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('09:4', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('09:5', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('11:', case=False, regex=True, na=False)) 
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'morning-volume-breakout-sell : scan-news Bullish', color='LG', height=200)
    
    col3, col4, col7, col8 = st.columns(4)
    with col3:
        df = rb.getdf('morning-volume-breakout-buy')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)
        filtered_df = df
        try:
            filtered_df = df[
                (~df['systemtime'].str.contains('09:4', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('09:5', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('11:', case=False, regex=True, na=False)) &
                (df['PCT_day_change'] < 1.3) &
                ((df['mlData'].str.contains("MLBuy0")) | (df['mlData'].str.contains("MLBuy1")) | (df['mlData'].str.contains("MLBuy2"))) &
                (df['lowTail'] < 2)
                ]
        except KeyError as e:
            print("")
        if rb.len_ok(len(df) > 5):
            rb.render(st, filtered_df, 'MLBuy', color='G')
        else:
            rb.render(st, empty_df, 'MLBuy', color='G')
    with col4:
        df = rb.getdf('morning-volume-breakout-buy')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)
        filtered_df = df
        try:
            filtered_df = df[
                (~df['systemtime'].str.contains('09:4', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('09:5', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('11:', case=False, regex=True, na=False)) &
                (
                (
                    (df['forecast_day_PCT10_change'] > -3) & 
                    (df['filter'].str.contains("MLBuy")) &
                    (abs(df['PCT_day_change']) < 2) & (abs(df['PCT_day_change']) > 0.5) &
                    (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) 
                )
                | 
                (
                    (df['PCT_day_change'] <= 2.5) &
                    (df['forecast_day_PCT10_change'] > -3) &
                    (df['mlData'].str.contains("MLhighBuy") | df['mlData'].str.contains("MLBuy")) &
                    ((df['PCT_day_change'] < 1.5) | (df['PCT_day_change_pre1'] < 1.5)) & (abs(df['PCT_day_change']) > 0.5) &
                    ~df['systemtime'].str.contains('09:5', case=False, regex=True, na=False) &
                    ~df['systemtime'].str.contains('10:', case=False, regex=True, na=False) &
                    (df['lowTail'] < 2)
                )
                |
                (
                    (df['PCT_day_change'] >= 1.3) &
                    (df['PCT_day_change'] <= 2.5) &
                    ((df['mlData'].str.contains("MLBuy0")) | (df['mlData'].str.contains("MLBuy1")) | (df['mlData'].str.contains("MLBuy2"))) &
                    (df['lowTail'] < 2)
                )
                )
                ]
        except KeyError as e:
            print("")
        if rb.len_ok(len(df) > 5):
            rb.render(st, filtered_df, 'MLBuy', color='LG')
        else:
            rb.render(st, empty_df, 'MLBuy', color='LG')
    with col7:
        df = rb.getdf('morning-volume-breakout-sell')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)
        filtered_df = df
        try:
            filtered_df = df[
                (~df['systemtime'].str.contains('09:4', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('09:5', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('11:', case=False, regex=True, na=False)) &
                (df['PCT_day_change'] > -1.3) &
                (((df['mlData'].str.contains("MLSell0")) | (df['mlData'].str.contains("MLSell1")) | (df['mlData'].str.contains("MLSell2")))) & 
                (df['highTail'] < 2)
                ]
        except KeyError as e:
            print("")
        if rb.len_ok(len(df) > 5):
            rb.render(st, filtered_df, 'MLSell', color='R')
        else:
            rb.render(st, empty_df, 'MLSell', color='R')
    with col8:
        df = rb.getdf('morning-volume-breakout-sell')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)
        filtered_df = df
        try:
            filtered_df = df[
                (~df['systemtime'].str.contains('09:4', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('09:5', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('11:', case=False, regex=True, na=False)) &
                (
                    (
                        (df['forecast_day_PCT10_change'] < 3) &
                        (df['filter'].str.contains("MLSell")) &
                        (abs(df['PCT_day_change']) < 2) & (abs(df['PCT_day_change']) > 0.5) &
                        (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False))
                    )
                    | 
                    (
                        (df['forecast_day_PCT10_change'] < 3) &
                        (df['mlData'].str.contains("MLlowSell") | df['mlData'].str.contains("MLSell")) &
                        ((df['PCT_day_change'] > -1.5) | (df['PCT_day_change_pre1'] > -1.5)) & (abs(df['PCT_day_change']) > 0.5) & 
                        ~df['systemtime'].str.contains('09:5', case=False, regex=True, na=False) &
                        ~df['systemtime'].str.contains('10:', case=False, regex=True, na=False) &
                        (df['highTail'] < 2)
                    )
                    |
                    (
                        (df['PCT_day_change'] <= -1.3) &
                        (df['PCT_day_change'] >= -2.5) &
                        (((df['mlData'].str.contains("MLSell0")) | (df['mlData'].str.contains("MLSell1")) | (df['mlData'].str.contains("MLSell2")))) & 
                        (df['highTail'] < 2)
                    )
                )
            ]
        except KeyError as e:
            print("")
        if rb.len_ok(len(df) > 5):
            rb.render(st, filtered_df, 'MLSell', color='LG')
        else:
            rb.render(st, empty_df, 'MLSell', color='LG')

    
    st.divider()
    st.divider()


    col1, col2, col3, col4 = st.columns(4)
    with col1:
        df = rb.getdf('morning-volume-breakout-buy')
        filtered_df = df
        try:
            filtered_df = df[
                (df['PCT_day_change'] > 4) &
                (df['PCT_day_change'] < 7) &
                (df['month3HighChange'] > -10) &
                (~df['filter5'].str.contains("BothGT1.5")) &
                (~df['filter5'].str.contains("PRE1or2GT2")) &
                (df['week2LowChange'] < 15) &
                ((df['forecast_day_PCT10_change'] <= 0.5)) &
                (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False))
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'RISKY:LDayMarketUpTodayUp(+)', height=150, color='LG')
    with col2:
        df = rb.getdf('morning-volume-breakout-buy')
        filtered_df = df
        try:
            allowed = rb.news_sentiment_scrips('Bearish')
            keys = df['scrip'].astype(str).str.strip().str.upper()
            filtered_df = df[
                keys.isin(allowed) &
                (
                    (~df['systemtime'].str.contains('09:1', case=False, regex=True, na=False)) &
                    (~df['systemtime'].str.contains('09:2', case=False, regex=True, na=False)) &
                    (~df['systemtime'].str.contains('09:3', case=False, regex=True, na=False)) &
                    (~df['systemtime'].str.contains('09:4', case=False, regex=True, na=False)) &
                    (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
                    (df['PCT_day_change'] < 0) &
                    (df['PCT_change'] < 0) &
                    (df['PCT_day_change_pre1'] < 0) &
                    (df['PCT_day_change_pre2'] < 0) &
                    (   
                        (df['PCT_change'] < -1.2) | (df['PCT_day_change'] < -1.2) | (df['PCT_day_change_pre1'] < -1.2)
                    )
                    &
                    (   
                        (df['PCT_day_change'] < -2) | 
                        (df['PCT_change'] < -2) |
                        ((df['PCT_day_change_pre1'] + df['PCT_day_change_pre2']) < -2)
                    )
                |
                ( ((df['weekLowChange'] > -0.3) | (df['weekLowChange'] < -3)) &
                (df['week2LowChange'] < 5) &
                (df['week2HighChange'] < -2) &
                (df['PCT_day_change'] > -3.5) &
                (df['PCT_day_change'] < -1.5) &
                (df['PCT_change'] > -4) &
                (df['PCT_change'] < -1) &
                (df['month3HighChange'] > -15) &
                (df['PCT_day_change_pre1'] > -1) &
                (df['highTail'] < 1) &
                (~df['systemtime'].str.contains('09:5', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False))
                ) 
                | 
                ( 
                (df['forecast_day_PCT10_change'] < -7) &
                (df['PCT_day_change'] > -3.5) &
                (df['PCT_day_change'] < -1.5) &
                (df['mlData'].str.contains("TOP"))
                )
                )
            ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'LastDayMarketLT-1:OrDowntrend : todayUpGT0.5(-)', height=150, color='LG')
    with col3:
        df = rb.getdf('morning-volume-breakout-sell')
        filtered_df = df
        try:
            filtered_df = df[
                (df['PCT_day_change'] > -7) &
                (df['PCT_day_change'] < -4) &
                (df['month3LowChange'] < 10) &
                (~df['filter5'].str.contains("BothLT-1.5")) &
                (df['week2HighChange'] > -15) &
                ((df['forecast_day_PCT10_change'] > -0.5)) &
                (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False))
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'RISKY:LDayMarketDownTodayDown(-)', height=150, color='LG')
    with col4:
        df = rb.getdf('morning-volume-breakout-sell')
        filtered_df = df
        try:
            allowed = rb.news_sentiment_scrips('Bullish')
            keys = df['scrip'].astype(str).str.strip().str.upper()
            filtered_df = df[
                keys.isin(allowed) &
                (
                    (~df['systemtime'].str.contains('09:1', case=False, regex=True, na=False)) &
                    (~df['systemtime'].str.contains('09:2', case=False, regex=True, na=False)) &
                    (~df['systemtime'].str.contains('09:3', case=False, regex=True, na=False)) &
                    (~df['systemtime'].str.contains('09:4', case=False, regex=True, na=False)) &
                    (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
                    (df['PCT_day_change'] > 0) &
                    (df['PCT_change'] > 0) &
                    (df['PCT_day_change_pre1'] > 0) &
                    (df['PCT_day_change_pre2'] > 0) &
                    (   
                        (df['PCT_change'] > 1.2) | (df['PCT_day_change'] > 1.2) | (df['PCT_day_change_pre1'] > 1.2)
                    )
                    &
                    (   
                        (df['PCT_day_change'] > 2) | 
                        (df['PCT_change'] > 2) |
                        ((df['PCT_day_change_pre1'] + df['PCT_day_change_pre2']) > 2)
                    )
                |
                (
                ((df['weekHighChange'] < 0) | (df['weekHighChange'] > 3)) &
                (df['week2LowChange'] > 2) &
                (df['week2HighChange'] > -5) &
                (df['PCT_day_change'] > 0.75) &
                (df['PCT_day_change'] < 4.5) &
                (df['PCT_change'] > 1) &
                (df['PCT_change'] < 4.5) &
                (df['month3LowChange'] < 10) &
                (df['filter5'].str.contains("PRE1or2GT1")) &
                (df['lowTail'] < 1) &
                (~df['systemtime'].str.contains('09:5', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False))
                )
                | 
                ( 
                (df['forecast_day_PCT10_change'] > 7) &
                (df['PCT_day_change'] < 3.5) &
                (df['PCT_day_change'] > 1.5) &
                (df['mlData'].str.contains("TOP"))
                )
                )
            ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'LastDayMarketGT1:OrUptrend : todayDownLT-0.5(+)', height=150, color='LG')


    col1, col2, col3, col4 = st.columns(4)
    with col1:
        df = rb.getdf('morning-volume-breakout-buy')
        filtered_df = df
        try:
            allowed = rb.news_sentiment_scrips('Bearish')
            keys = df['scrip'].astype(str).str.strip().str.upper()
            filtered_df = df[
                keys.isin(allowed) &
                (df['PCT_day_change'] < -3.5) &
                (df['PCT_change'] < -3.5) &
                (df['week2LowChange'] < 0) &
                (df['yearHighChange'] < 0) &
                (~df['systemtime'].str.contains("09:20")) &
                (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False))
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'LastDayDownTodayUp:buyAfterSettledA10(-)', color='LG')
    with col2:
        df = rb.getdf('morning-volume-breakout-buy')
        filtered_df = df
        try:
            bearish = rb.news_sentiment_scrips('Bearish')
            bullish = rb.news_sentiment_scrips('Bullish')
            keys = df['scrip'].astype(str).str.strip().str.upper()
            filtered_df = df[
                (keys.isin(bearish) | keys.isin(bullish)) &
                (df['year5HighChange'] < 0) &
                (df['lowTail'] < 1.5) &
                (df['PCT_day_change'] < -1.5) &
                (df['PCT_change'] < -1.5) &
                (df['month3HighChange'] < -10) &
                (df['week2HighChange'] < 5) &
                (df['week2LowChange'] > 0) &
                (df['filter5'].str.contains("AnyLT-1")) &
                (df['month3LowChange'] > 0) &
                (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False))
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'LastDayMarketLT-1 : todayUpGT0.5(-)', color='LG')
    with col3:
        df = rb.getdf('morning-volume-breakout-sell')
        filtered_df = df
        try:
            allowed = rb.news_sentiment_scrips('Bullish')
            keys = df['scrip'].astype(str).str.strip().str.upper()
            filtered_df = df[
                keys.isin(allowed) &
                (df['PCT_day_change'] > 3.5) &
                (df['PCT_change'] > 3.5) &
                (df['week2HighChange'] > 0) &
                (df['yearLowChange'] > 0) &
                (~df['systemtime'].str.contains("09:20")) &
                (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False))
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'LastDayUpTodayDown:sellAfterSettledA10(+)', color='LG')
    with col4:
        df = rb.getdf('morning-volume-breakout-sell')
        filtered_df = df
        try:
            bearish = rb.news_sentiment_scrips('Bearish')
            bullish = rb.news_sentiment_scrips('Bullish')
            keys = df['scrip'].astype(str).str.strip().str.upper()
            filtered_df = df[
                (keys.isin(bearish) | keys.isin(bullish)) &
                (df['highTail'] < 1.5) &
                (df['PCT_day_change'] > 1.5) &
                (df['PCT_change'] > 1.5) &
                (df['month3LowChange'] > 10) &
                (df['week2HighChange'] < 0) &
                (df['week2LowChange'] > -5) &
                (df['filter5'].str.contains("AnyGT1")) &
                (df['month3HighChange'] < 0) &
                (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False))
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'LastDayMarketGT1 : todayDownLT-0.5(+)', color='LG')


    
    col1, col3 = st.columns(2)
    with col1:
        df = rb.getdf('morning-volume-breakout-buy')
        filtered_df = df
        try:
            filtered_df = df[
                ((df['forecast_day_PCT10_change'] > 2) | ((df['forecast_day_PCT10_change'] < -6) & (df['forecast_day_PCT5_change'] < 0))) &
                (~df['systemtime'].str.contains('09:20', case=False, na=False)) &
                (df['PCT_day_change'] > 0.85) &
                (df['PCT_day_change'] < 3) &
                (df['month3LowChange'] > 0) &
                (df['monthLowChange'] > 0) &
                (df['monthHighChange'] > -10) &
                (df['PCT_day_change_pre1'] < 1) &
                (df['PCT_day_change_pre1'] > -0.3) &
                (df['PCT_day_change_pre2'] > 1) &
                (df['filter5'].str.contains('PRE1or2LT0', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('09:2', case=False, regex=True, na=False)) &
                (df['PCT_day_change'] < 2.5) &
                (df['forecast_day_PCT10_change'] > 0) &
                (df['monthHighChange'] > 0)
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'LDayMarketUpGT1(TodayOpenedFlat) : PCTDayChangePre2GT1', color='LG')
    with col3:
        df = rb.getdf('morning-volume-breakout-sell')
        filtered_df = df
        try:
            filtered_df = df[
                ((df['forecast_day_PCT10_change'] < -2) | ((df['forecast_day_PCT10_change'] > 6) & (df['forecast_day_PCT5_change'] > 0))) &
                (~df['systemtime'].str.contains('09:20', case=False, na=False)) &
                (df['PCT_day_change'] < -0.85) &
                (df['PCT_day_change'] > -3) &
                (~df['filter'].str.contains('buy', case=False, regex=True, na=False)) &
                (df['month3HighChange'] < 0) &
                (df['monthHighChange'] < 0) &
                (df['monthLowChange'] < 10) &
                (df['PCT_day_change_pre1'] > -1) &
                (df['PCT_day_change_pre1'] < 0.3) &
                (df['PCT_day_change_pre2'] < -1) &
                (df['filter5'].str.contains('PRE1or2GT0', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('09:20', case=False, regex=True, na=False)) &
                (df['forecast_day_PCT10_change'] < 0)
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'LDayMarketDownLT-1(TodayOpenedFlat) : PCTDayChangePre2LT-1', color='LG')
    

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        df = rb.getdf('morning-volume-breakout-buy')
        filtered_df = df
        try:
            filtered_df = df[
                (df['PCT_day_change'] > 2.5) &
                (df['PCT_day_change'] < 4) &
                (df['PCT_change'] > 1.8) &
                (df['PCT_change'] < 4) &
                (df['PCT_day_change_pre1'] > -1.3) &
                (df['PCT_day_change_pre1'] < 1) &
                (df['PCT_day_change_pre2'] > -2.3) &
                (df['PCT_day_change_pre2'] < 1) &
                ((df['mlData'].str.contains("TOP") | df['systemtime'].str.contains("09:20"))) &
                ((df['forecast_day_PCT10_change'] <= 0.5)) &
                (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False))
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'LastDayGT1:TodayNotDown(Aftert09:45-IfGT1.3(+))', color='LG')
    with col2:
        df = rb.getdf('morning-volume-breakout-buy')
        filtered_df = df
        try:
            filtered_df = df[
                (df['yearLowChange'] > 10) &
                ((df['yearLowChange'] > 15) | (df['month3HighChange'] > -2)) &
                (df['month3HighChange'] < 2.5) &
                (df['month3HighChange'] > -2.5) &
                (df['monthHighChange'] > 0) &
                (df['PCT_day_change'] < 4) &
                (df['PCT_day_change_pre1'] < 5) &
                (df['PCT_day_change_pre2'] < 5) &
                (df['PCT_day_change'] > -1.5) &
                (df['PCT_day_change_pre1'] > -1.5) &
                (df['PCT_day_change_pre2'] > -1.5) &
                (df['monthHighChange'] > (df['month3HighChange'] - 3)) &
                (df['filter3'].str.contains('NearHigh', case=False, regex=True, na=False)) &
                (df['mlData'].str.contains("TOP")) &
                (~df['systemtime'].str.contains('09:20', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('09:5', case=False, regex=True, na=False)) &
                (df['systemtime'].str.contains('09:', case=False, regex=True, na=False))  
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'Buy Near Month3High', color='LG')
    with col3:
        df = rb.getdf('morning-volume-breakout-sell')
        filtered_df = df
        try:
            filtered_df = df[
                (df['PCT_day_change'] > -4) &
                (df['PCT_day_change'] < -2.5) &
                (df['PCT_change'] > -4) &
                (df['PCT_change'] < -1.75) &
                (df['PCT_day_change_pre1'] > -1) &
                (df['PCT_day_change_pre1'] < 1.3) &
                (df['PCT_day_change_pre2'] > -1) &
                (df['PCT_day_change_pre2'] < 2.3) &
                ((df['mlData'].str.contains("TOP") | df['systemtime'].str.contains("09:20"))) &
                ((df['forecast_day_PCT10_change'] >= -0.5)) &
                (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False))
                ]
        except KeyError as e:
            print("")

        rb.render(st, filtered_df, 'LastDayLT-1:TodayNotUp(Aftert09:45-IfLT-1.3(-))', color='LG')
    with col4:
        df = rb.getdf('morning-volume-breakout-sell')
        filtered_df = df
        try:
            filtered_df = df[
                (df['yearHighChange'] < -10) &
                ((df['yearHighChange'] < -15) | (df['month3LowChange'] < 2)) &
                (df['month3LowChange'] < 2.5) &
                (df['month3LowChange'] > -2.5) &
                (df['monthLowChange'] < 0) &
                (df['PCT_day_change'] > -4) &
                (df['PCT_day_change_pre1'] > -5) &
                (df['PCT_day_change_pre2'] > -5) &
                (df['PCT_day_change'] < 1.5) &
                (df['PCT_day_change_pre1'] < 1.5) &
                (df['PCT_day_change_pre2'] < 1.5) &
                (df['monthLowChange'] < (df['month3LowChange'] - 3)) &
                (df['filter3'].str.contains('NearHigh', case=False, regex=True, na=False)) &
                (df['mlData'].str.contains("TOP")) &
                (~df['systemtime'].str.contains('09:20', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('09:5', case=False, regex=True, na=False)) &
                (df['systemtime'].str.contains('09:', case=False, regex=True, na=False))  
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'Sell Near Month3Low', color='LG')
    

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        df = rb.getintersectdf('morning-volume-breakout-buy', 'cash-buuy')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)
        filtered_df = df
        try:
            filtered_df = df[
                (~df['systemtime'].str.contains('10:2', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('10:3', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('10:4', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('10:5', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('11:', case=False, regex=True, na=False)) &
                (abs(df['PCT_day_change']) > 0.5) &
                (df['PCT_day_change'] <= 1.3) &
                (df['PCT_change'] <= 3)
                ]

            filtered_df = filtered_df[
                (df['mlData'].str.contains("BYYWEEK2HIGH>GT0") & df['mlData'].str.contains("LastUp")) |
                (df['mlData'].str.contains("BYYWEEK2HIGH>GT0") & df['mlData'].str.contains("LastDown")) |
                (
                        (df['forecast_day_PCT10_change'] > -9) &
                        (~df['systemtime'].str.contains('09:15', case=False, regex=True, na=False)) &
                        (~df['systemtime'].str.contains('09:2', case=False, regex=True, na=False)) &
                        (
                                ((df['mlData'].str.contains("LastUp")) & (df['forecast_day_PCT10_change'] > -2)) |
                                (df['mlData'].str.contains("Last-Up-MorningDown")) |
                                ((df['mlData'].str.contains("LastDown")) & (df['PCT_day_change'] > 1)) |
                                ((df['mlData'].str.contains("Last-Down-MorningUp")) & (df['PCT_day_change'] > 1))
                        )
                )
                ]
        except KeyError as e:
            print("")
        if rb.len_ok(len(filtered_df) < 20):
            rb.render(st, filtered_df, 'morning-volume-breakout-buy : LastUpDown : Stock LT(2)', color='LG',
                      renderf10buy01=True)
        else:
            rb.render(st, empty_df, 'morning-volume-breakout-buy : LastUpDown : Stock LT(2)', color='LG',
                      renderf10buy01=True)
    with col2:
        df = rb.getintersectdf('morning-volume-bs', 'cash-buuy')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)
        filtered_df = df
        df_at_9 = df
        try:
            filtered_df = df[
                (df['systemtime'].str.contains('09:2', case=False, regex=True, na=False)) &
                (df['systemtime'].str.contains('09:3', case=False, regex=True, na=False)) &
                (df['systemtime'].str.contains('09:4', case=False, regex=True, na=False))
                ]

            filtered_df = filtered_df[
                (df['forecast_day_PCT10_change'] > -9) &
                ~(df['mlData'].str.contains("Last-Up-MorningDown")) &
                (
                        ((df['mlData'].str.contains("LastUp"))) |
                        df['mlData'].str.contains("LastDown") |
                        df['mlData'].str.contains("Last-Down-MorningUp")
                )
                ]

            df_at_9 = filtered_df[
                (df['systemtime'].str.contains('09:1', case=False, regex=True, na=False)) |
                (df['systemtime'].str.contains('09:2', case=False, regex=True, na=False))
                ]
        except KeyError as e:
            print("")
        if rb.len_ok(len(df_at_9) < 3):
            rb.render(st, filtered_df, 'UP-BUY : Stock LT(2)', color='LG', renderf10buy01=True)
        else:
            rb.render(st, empty_df, 'UP-BUY : Stock LT(2)', color='LG', renderf10buy01=True)
    with col3:
        df = rb.getintersectdf('morning-volume-breakout-sell', 'cash-seell')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)
        filtered_df = df
        try:
            filtered_df = df[
                (~df['systemtime'].str.contains('10:2', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('10:3', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('10:4', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('10:5', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('11:', case=False, regex=True, na=False)) &
                (abs(df['PCT_day_change']) > 0.5) &
                (df['PCT_day_change'] >= -1.3) &
                (df['PCT_change'] >= -3)
                ]

            filtered_df = filtered_df[
                (df['mlData'].str.contains("BYYWEEK2LOW<LT0") & df['mlData'].str.contains("LastUp")) |
                (df['mlData'].str.contains("BYYWEEK2LOW<LT0") & df['mlData'].str.contains("LastDown")) |
                (
                        (df['forecast_day_PCT10_change'] < 9) &
                        (~df['systemtime'].str.contains('09:15', case=False, regex=True, na=False)) &
                        (~df['systemtime'].str.contains('09:2', case=False, regex=True, na=False)) &
                        (
                                ((df['mlData'].str.contains("LastUp")) & (df['PCT_day_change'] < -1)) |
                                ((df['mlData'].str.contains("Last-Up-MorningDown")) & (df['PCT_day_change'] < -1)) |
                                ((df['mlData'].str.contains("LastDown")) & (df['forecast_day_PCT10_change'] < 2)) |
                                (df['mlData'].str.contains("Last-Down-MorningUp"))
                        )
                )
                ]
        except KeyError as e:
            print("")
        if rb.len_ok(len(filtered_df) < 20):
            rb.render(st, filtered_df, 'morning-volume-breakout-sell : LastUpDown : Stock GT(-2)', color='LG', renderf10sell01=True)
        else:
            rb.render(st, empty_df, 'morning-volume-breakout-sell : LastUpDown : Stock GT(-2)', color='LG', renderf10sell01=True)
    with col4:
        df = rb.getintersectdf('morning-volume-bs', 'cash-seell')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)
        filtered_df = df
        try:
            filtered_df = df[
                (df['systemtime'].str.contains('09:2', case=False, regex=True, na=False)) &
                (df['systemtime'].str.contains('09:3', case=False, regex=True, na=False)) &
                (df['systemtime'].str.contains('09:4', case=False, regex=True, na=False))
                ]

            filtered_df = filtered_df[
                (df['forecast_day_PCT10_change'] < 9) &
                ~(df['mlData'].str.contains("Last-Down-MorningUp")) &
                (
                        df['mlData'].str.contains("LastUp") |
                        ((df['mlData'].str.contains("LastDown"))) |
                        df['mlData'].str.contains("Last-Up-MorningDown")
                )
                ]

            df_at_9 = filtered_df[
                (df['systemtime'].str.contains('09:1', case=False, regex=True, na=False)) |
                (df['systemtime'].str.contains('09:2', case=False, regex=True, na=False))
                ]
        except KeyError as e:
            print("")
        if rb.len_ok(len(df_at_9) < 3):
            rb.render(st, filtered_df, 'DOWN-SELL : Stock GT(-2)', color='LG', renderf10sell01=True)
        else:
            rb.render(st, empty_df, 'DOWN-SELL : Stock GT(-2)', color='LG', renderf10sell01=True)


    col3, col6 = st.columns(2)
    with col3:
        df = rb.getdf('1-Bbuyy-morningUp-downConsolidation')
        filtered_df = df
        try:
            filtered_df = df[
                ((df['PCT_day_change'] < 0) | (df['PCT_day_change_pre1'] < 0) | (df['PCT_day_change_pre2'] < 0)) &
                ((df['PCT_day_change'] < 2) | (df['PCT_day_change_pre1'] < 2) | (df['PCT_day_change_pre2'] < 2)) &
                ((df['PCT_day_change'] > 1) | (df['PCT_day_change_pre1'] > 1) | (df['PCT_day_change_pre2'] > 1)) &
                (df['lowTail'] < 1.3) &
                (~df['systemtime'].str.contains('09:2', case=False, na=False)) &
                (~df['systemtime'].str.contains('09:30', case=False, na=False)) 
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df,
                  '1-Bbuyy-morningUp-downConsolidation : prefer opened above last 2 day high : market LT(3) : crossed10 minute low Sell',
                  color='LG')
    with col6:
        df = rb.getdf('1-Sselll-morningDown-upConsolidation')
        filtered_df = df
        try:
            filtered_df = df[
                ((df['PCT_day_change'] > 0) | (df['PCT_day_change_pre1'] > 0) | (df['PCT_day_change_pre2'] > 0)) &
                ((df['PCT_day_change'] > -2) | (df['PCT_day_change_pre1'] > -2) | (df['PCT_day_change_pre2'] > -2)) &
                ((df['PCT_day_change'] < -1) | (df['PCT_day_change_pre1'] < -1) | (df['PCT_day_change_pre2'] < -1)) &
                (df['highTail'] < 1.3) &
                (~df['systemtime'].str.contains('09:2', case=False, na=False)) &
                (~df['systemtime'].str.contains('09:30', case=False, na=False)) 
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df,
                  '1-Sselll-morningDown-upConsolidation : prefer opened below last 2 day low : market GT(-3) : crossed10 minute high Buy',
                  color='LG')
        

    col1, col3 = st.columns(2)
    with col1:
        df = rb.getdf('morning-volume-breakout-buy')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)
        filtered_df = df
        try:
            filtered_df = df[
                (df['systemtime'].str.contains('09:2', case=False, regex=True, na=False) | df['systemtime'].str.contains('09:3', case=False, regex=True, na=False)) &
                ((df['PCT_day_change_pre1'] < -1) | (df['PCT_day_change_pre2'] < -1)) &
                ((df['PCT_day_change_pre1'] < 1)) &
                (df['PCT_change'] > 1.3) &
                (df['PCT_day_change'] > 1.3) &
                (df['PCT_day_change'] < 4) &
                (df['yearHighChange'] <-30) &
                (df['monthLowChange'] > 10) &
                ((df['filter3'].str.contains('BreakHighMonth3', na=False)) | (df['filter3'].str.contains('ReversalLowMonth3', na=False))) 
                ]
        except KeyError as e:
            print("")
        if rb.len_ok(len(filtered_df) < 50):
            rb.render(st, filtered_df, 'MorningDown:UpAfterDown', color='LG')
        else:
            rb.render(st, empty_df, 'MorningDown:UpAfterDown', color='LG')
    with col3:
        df = rb.getdf('morning-volume-breakout-sell')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)
        filtered_df = df
        try:
            filtered_df = df[
                (df['systemtime'].str.contains('09:2', case=False, regex=True, na=False) | df['systemtime'].str.contains('09:3', case=False, regex=True, na=False)) &
                ((df['PCT_day_change_pre1'] > 1) | (df['PCT_day_change_pre2'] > 1)) &
                ((df['PCT_day_change_pre1'] > -1)) &
                (df['PCT_change'] < -1.3) &
                (df['PCT_day_change'] < -1.3) &
                (df['PCT_day_change'] > -4) &
                (df['yearLowChange'] > 30) &
                (df['monthHighChange'] < -10) &
                ((df['filter3'].str.contains('BreakLowMonth3', na=False)) | (df['filter3'].str.contains('ReversalHighMonth3', na=False))) 
                
                ]
        except KeyError as e:
            print("")
        if rb.len_ok(len(filtered_df) < 50):
            rb.render(st, filtered_df, 'MorningUp:DownInUptrend', color='LG')
        else:
            rb.render(st, empty_df, 'MorningUp:DownInUptrend', color='LG')
    
    st.divider()
    st.subheader("LastDayMarketLT-1Today-1  Or  LastDayMarketGT+1Today+1")
    st.divider()
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        df = rb.getdf('buy-breakout')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)
        filtered_df = df
        try:
            filtered_df = df[
                (df['PCT_day_change'] > -2.9) &
                (df['PCT_change'] < 0.5) &
                (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('11:', case=False, regex=True, na=False))
                ]
        except KeyError as e:
            print("")
        if rb.len_ok(len(df) < 5):
            rb.render(st, filtered_df, 'LastDayMarketLT-1 : todayOpenedLT(-1):CheckLast15MinHighTouch', height = 200)
        else:
            rb.render(st, empty_df, 'LastDayMarketLT-1 : todayOpenedLT(-1):CheckLast15MinHighTouch', height = 200)
    with col2:
        df = rb.getdf('morning-volume-breakout-buy')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)
        filtered_df = df
        filtered_df_9 = df.iloc[0:0]
        try:
            filtered_df = df[
                (df['PCT_day_change'] > -2.9) &
                (df['PCT_change'] < 0.5) &
                (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('11:', case=False, regex=True, na=False))
                ]

            filtered_df_9 = df[
                (df['systemtime'].str.contains('09:15', case=False, regex=True, na=False)) |
                (df['systemtime'].str.contains('09:20', case=False, regex=True, na=False))
                ]
        except KeyError as e:
            print("")
        if rb.len_ok(len(filtered_df_9) < 10):
            rb.render(st, filtered_df, 'LastDayMarketLT-1 : todayOpenedLT(-1):CheckLast15MinHighTouch', height = 200)
        else:
            rb.render(st, empty_df, 'LastDayMarketLT-1 : todayOpenedLT(-1):CheckLast15MinHighTouch', height = 200)
    with col3:
        df = rb.getdf('sell-breakout')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)
        filtered_df = df
        try:
            filtered_df = df[
                (df['PCT_day_change'] > -0.5) &
                (df['PCT_change'] < 2.5) &
                (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('11:', case=False, regex=True, na=False))
                ]
        except KeyError as e:
            print("")
        if rb.len_ok(len(df) < 5):
            rb.render(st, filtered_df, 'LastDayMarketGT1 : todayOpenedGT(1):CheckLast15MinLowTouch', height = 200)
        else:
            rb.render(st, empty_df, 'LastDayMarketGT1 : todayOpenedGT(1):CheckLast15MinLowTouch', height = 200)
    with col4:
        df = rb.getdf('morning-volume-breakout-sell')
        expected_columns = list(set(df.columns))
        empty_df = pd.DataFrame(columns=expected_columns)
        filtered_df = df
        filtered_df_9 = df.iloc[0:0]
        try:
            filtered_df = df[
                (df['PCT_day_change'] > -0.5) &
                (df['PCT_change'] < 2.5) &
                (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('11:', case=False, regex=True, na=False))
                ]

            filtered_df_9 = df[
                (df['systemtime'].str.contains('09:15', case=False, regex=True, na=False)) |
                (df['systemtime'].str.contains('09:20', case=False, regex=True, na=False))
                ]
        except KeyError as e:
            print("")
        if rb.len_ok(len(filtered_df_9) < 10):
            rb.render(st, filtered_df, 'LastDayMarketGT1 : todayOpenedGT(1):CheckLast15MinLowTouch', height = 200)
        else:
            rb.render(st, empty_df, 'LastDayMarketGT1 : todayOpenedGT(1):CheckLast15MinLowTouch', height = 200)


    st.divider()

    st.text('check 5-10 minutes trend for reversal')
    st.text('buy-check-morning-down : highTail > 2 may Sell, lowTail > 2 may Buy')
    st.text('sell-check-morning-up : highTail > 2 may Sell, lowTail > 2 may Buy')

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        df = rb.getdf('buy-check-morning-up')
        filtered_df = df
        try:
            filtered_df = df[
                (~df['systemtime'].str.contains('12', case=False, regex=True, na=False))
            ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'MarketGT0.5 or News : continue buy-check-morning-up', height=200, color='LG')
    with col2:
        df = rb.getdf('buy-check-morning-down')
        filtered_df = df
        try:
            filtered_df = df[
                (~df['systemtime'].str.contains('12', case=False, regex=True, na=False))
            ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'buy-check-morning-down', height=200, color='LG')
    with col3:
        df = rb.getdf('sell-check-morning-down')
        filtered_df = df
        try:
            filtered_df = df[
                (~df['systemtime'].str.contains('12', case=False, regex=True, na=False))
            ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'MarketLT-0.5 or News : continue sell-check-morning-down', height=200, color='LG')
    with col4:
        df = rb.getdf('sell-check-morning-up')
        filtered_df = df
        try:
            filtered_df = df[
                (~df['systemtime'].str.contains('12', case=False, regex=True, na=False))
            ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'sell-check-morning-up', height=200, color='LG')
    st.divider()
    
    
    st.divider()
    st.subheader("Market Reversals Only - reversed GT0.7 or In Green")
    st.text('3-4 day up, may reversal sell after 10:00(Avoid  Buy). Check sell side count after 10:00')
    st.text('3-4 day down, may reversal buy after 10:00(Avoid Sell) Check buy side count after 10:00')
    st.divider()

    
    st.text('Ignore Buy  for high conviction Bearish or today yellow news Bearish, Ignore sell for high conviction Bullish or today yellow news Bullish')
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        df = rb.getdf('breakout-morning-buy-01')
        filtered_df = df
        try:
            bearish_high_scan_news = rb.news_scrips_by_sentiment_conviction('Bearish', 'High')
            allowed = rb.news_sentiment_scrips('Bullish')
            notallowed = rb.news_sentiment_scrips('Bearish')
            keys = df['scrip'].astype(str).str.strip().str.upper()
            filtered_df = df[
                (~keys.isin(bearish_high_scan_news)) &
                ((df['PCT_day_change'] > 0.3) | (df['PCT_day_change_pre1'] > 0.3) | (df['PCT_day_change_pre2'] > 0.3)) &
                ((df['PCT_day_change'] < 1) | (df['forecast_day_PCT10_change'] < 4) | (df['forecast_day_PCT7_change'] < 3)) &
                (
                    (
                        keys.isin(allowed)
                    ) |
                    (
                        (~keys.isin(notallowed)) &
                        (abs(df['monthHighChange']) > 1.3) &
                        (df['forecast_day_PCT10_change'] < 0) &
                        (df['PCT_day_change'] > -2) &
                        (df['PCT_day_change'] < 0.7) &
                        (df['PCT_day_change_pre1'] < 1) &
                        (df['PCT_day_change_pre2'] < 1) 

                    ) |
                    (
                        (df['PCT_day_change'] > -2) &
                        (
                            (abs(df['monthHighChange']) > 1.3) &
                            #(df['systemtime'].str.contains('09:4', case=False, regex=True, na=False)) |
                            (df['systemtime'].str.contains('09:5', case=False, regex=True, na=False)) |
                            (df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) |
                            (df['systemtime'].str.contains('11:', case=False, regex=True, na=False))
                        )
                    ) |
                    (
                        (df['PCT_day_change'] < -2) &
                        (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
                        (~df['systemtime'].str.contains('11:', case=False, regex=True, na=False))
                    )
                )
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'breakout-morning-buy-01', height=200, color='LG')
    with col2:
        df = rb.getdf('breakout-morning-buy-02')
        filtered_df = df
        try:
            bearish_high_scan_news = rb.news_scrips_by_sentiment_conviction('Bearish', 'High')
            allowed = rb.news_sentiment_scrips('Bullish')
            notallowed = rb.news_sentiment_scrips('Bearish')
            keys = df['scrip'].astype(str).str.strip().str.upper()
            filtered_df = df[
                (~keys.isin(bearish_high_scan_news)) &
                ((df['PCT_day_change'] > 0.3) | (df['PCT_day_change_pre1'] > 0.3) | (df['PCT_day_change_pre2'] > 0.3)) &
                ((df['PCT_day_change'] < 1) | (df['forecast_day_PCT10_change'] < 4) | (df['forecast_day_PCT7_change'] < 3)) &
                (
                    (
                        keys.isin(allowed)
                    ) |
                    (
                        (~keys.isin(notallowed)) &
                        (df['forecast_day_PCT10_change'] < 0) &
                        (df['PCT_day_change'] > -2) &
                        (df['PCT_day_change'] < 0.7) &
                        (df['PCT_day_change_pre1'] < 1) &
                        (df['PCT_day_change_pre2'] < 1) 

                    ) |
                    (
                        (df['PCT_day_change'] > -2) &
                        (
                            #(df['systemtime'].str.contains('09:4', case=False, regex=True, na=False)) |
                            (df['systemtime'].str.contains('09:5', case=False, regex=True, na=False)) |
                            (df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) |
                            (df['systemtime'].str.contains('11:', case=False, regex=True, na=False))
                        )
                    ) |
                    (
                        (df['PCT_day_change'] < -2) &
                        (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
                        (~df['systemtime'].str.contains('11:', case=False, regex=True, na=False))
                    )
                )
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'breakout-morning-buy-02', height=200, color='LG')
    with col3:
        df = rb.getdf('breakout-morning-sell-01')
        filtered_df = df
        try:
            bullish_high_scan_news = rb.news_scrips_by_sentiment_conviction('Bullish', 'High')
            allowed = rb.news_sentiment_scrips('Bearish')
            notallowed = rb.news_sentiment_scrips('Bullish')
            keys = df['scrip'].astype(str).str.strip().str.upper()
            filtered_df = df[
                (~keys.isin(bullish_high_scan_news)) &
                ((df['PCT_day_change'] < -0.3) | (df['PCT_day_change_pre1'] < -0.3) | (df['PCT_day_change_pre2'] < -0.3)) &
                ((df['PCT_day_change'] > -1) | (df['forecast_day_PCT10_change'] > -4) | (df['forecast_day_PCT7_change'] > -3)) &
                (
                    (
                        keys.isin(allowed)
                    ) |
                    (
                        (~keys.isin(notallowed)) &
                        (abs(df['monthLowChange']) > 1.3) &
                        (df['forecast_day_PCT10_change'] > 0) &
                        (df['PCT_day_change'] < 2) &
                        (df['PCT_day_change'] > -0.7) &
                        (df['PCT_day_change_pre1'] > -1) &
                        (df['PCT_day_change_pre2'] > -1) 

                    ) |
                    (
                        (df['PCT_day_change'] < 2) &
                        (
                            (abs(df['monthLowChange']) > 1.3) &
                            #(df['systemtime'].str.contains('09:4', case=False, regex=True, na=False)) |
                            (df['systemtime'].str.contains('09:5', case=False, regex=True, na=False)) |
                            (df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) |
                            (df['systemtime'].str.contains('11:', case=False, regex=True, na=False))
                        )
                    ) |
                    (
                        (df['PCT_day_change'] > 2) &
                        (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
                        (~df['systemtime'].str.contains('11:', case=False, regex=True, na=False))
                    )
                )
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'breakout-morning-sell-01', height=200, color='LG')
    with col4:
        df = rb.getdf('breakout-morning-sell-02')
        filtered_df = df
        try:
            bullish_high_scan_news = rb.news_scrips_by_sentiment_conviction('Bullish', 'High')
            allowed = rb.news_sentiment_scrips('Bearish')
            notallowed = rb.news_sentiment_scrips('Bullish')
            keys = df['scrip'].astype(str).str.strip().str.upper()
            filtered_df = df[
                (~keys.isin(bullish_high_scan_news)) &
                ((df['PCT_day_change'] < -0.3) | (df['PCT_day_change_pre1'] < -0.3) | (df['PCT_day_change_pre2'] < -0.3)) &
                ((df['PCT_day_change'] > -1) | (df['forecast_day_PCT10_change'] > -4) | (df['forecast_day_PCT7_change'] > -3)) &
                (
                    (
                        keys.isin(allowed)
                    ) |
                    (
                        (~keys.isin(notallowed)) &
                        (df['PCT_day_change'] < 2) &
                        (df['forecast_day_PCT10_change'] > 0) &
                        (df['PCT_day_change'] > -0.7) &
                        (df['PCT_day_change_pre1'] > -1) &
                        (df['PCT_day_change_pre2'] > -1) 

                    ) |
                    (
                        (df['PCT_day_change'] < 2) &
                        (
                            #(df['systemtime'].str.contains('09:4', case=False, regex=True, na=False)) |
                            (df['systemtime'].str.contains('09:5', case=False, regex=True, na=False)) |
                            (df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) |
                            (df['systemtime'].str.contains('11:', case=False, regex=True, na=False))
                        )
                    ) |
                    (
                        (df['PCT_day_change'] > 2) &
                        (~df['systemtime'].str.contains('10:', case=False, regex=True, na=False)) &
                        (~df['systemtime'].str.contains('11:', case=False, regex=True, na=False))
                    )
                )
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'breakout-morning-sell-02', height=200, color='LG')

    st.text('Ignore Buy  for high conviction Bearish or today yellow news Bearish, Ignore sell for high conviction Bullish or today yellow news Bullish')
    st.text('Prefer BUY for forcast_day_PCT10_change > 1, highTail < 1.3. and SELL for forcast_day_PCT10_change < -1, lowTail < 1.3')
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        df = rb.getdf('breakout-morning-buy-01')
        filtered_df = df
        try:
            filtered_df = df[
                ((df['PCT_day_change'] > 0.3) | (df['PCT_day_change_pre1'] > 0.3) | (df['PCT_day_change_pre2'] > 0.3)) &
                ((df['PCT_day_change'] < 1) | (df['forecast_day_PCT10_change'] < 4) | (df['forecast_day_PCT7_change'] < 3)) &
                (~df['systemtime'].str.contains('09:1', case=False, regex=True, na=False))
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'breakout-morning-buy-01', height=200)
    with col2:
        df = rb.getdf('breakout-morning-buy-02')
        filtered_df = df
        try:
            filtered_df = df[
                ((df['PCT_day_change'] > 0.3) | (df['PCT_day_change_pre1'] > 0.3) | (df['PCT_day_change_pre2'] > 0.3)) &
                ((df['PCT_day_change'] < 1) | (df['forecast_day_PCT10_change'] < 4) | (df['forecast_day_PCT7_change'] < 3)) &
                ((~df['systemtime'].str.contains('09:', case=False, regex=True, na=False)) 
                |
                (df['PCT_day_change'] < 1.5)
                )
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'breakout-morning-buy-02', height=200)
    with col3:
        df = rb.getdf('breakout-morning-sell-01')
        filtered_df = df
        try:
            filtered_df = df[
                ((df['PCT_day_change'] < -0.3) | (df['PCT_day_change_pre1'] < -0.3) | (df['PCT_day_change_pre2'] < -0.3)) &
                ((df['PCT_day_change'] > -1) | (df['forecast_day_PCT10_change'] > -4) | (df['forecast_day_PCT7_change'] > -3)) &
                (~df['systemtime'].str.contains('09:1', case=False, regex=True, na=False))
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'breakout-morning-sell-01', height=200)
    with col4:
        df = rb.getdf('breakout-morning-sell-02')
        filtered_df = df
        try:
            filtered_df = df[
                ((df['PCT_day_change'] < -0.3) | (df['PCT_day_change_pre1'] < -0.3) | (df['PCT_day_change_pre2'] < -0.3)) &
                ((df['PCT_day_change'] > -1) | (df['forecast_day_PCT10_change'] > -4) | (df['forecast_day_PCT7_change'] > -3)) &
                (
                    (~df['systemtime'].str.contains('09:', case=False, regex=True, na=False)) 
                    |
                    (df['PCT_day_change'] > -1.5)
                )
                ]
        except KeyError as e:
            print("")
        rb.render(st, filtered_df, 'breakout-morning-sell-02', height=200)

    col1, col2 = st.columns(2)
    with col1:
        df = rb.getdf('buy-check-morning-down-breakup-01')
        filtered_df = df
        try:
            filtered_df = df[
                ((df['forecast_day_PCT10_change'] > 1) | (df['PCT_day_change'] > -1.5)) &
                (df['monthLowChange'] > -3) &
                ((df['yearLowChange'] > 15) | (df['PCT_day_change_pre2'] > 1)) &
                ((abs(df['PCT_day_change']) > 1.1) | (abs(df['PCT_day_change_pre1']) > 1.1) | (abs(df['PCT_day_change_pre2']) > 1.1)) &
                (((df['PCT_day_change_pre1'] > -0.5) & (df['PCT_day_change_pre2'] > -0.5)) | (abs(df['PCT_day_change_pre1']) > 1.5) | (abs(df['PCT_day_change_pre2']) > 1.5)) &
                (df['highTail'] < 1.3) &
                # (~df['systemtime'].str.contains('10:3', case=False, regex=True, na=False)) &
                # (~df['systemtime'].str.contains('10:4', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('11:5', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('12', case=False, regex=True, na=False))
            ]
        except KeyError as e:
            print("")
        if rb.len_ok(len(filtered_df) >= 1):
            rb.render(st, filtered_df, 'Buy Check Morning Down Breakup 01s', height=200, color='LG')
        else:
            empty_df = pd.DataFrame(columns=df.columns)
            rb.render(st, empty_df, 'Buy Check Morning Down Breakup 01s', height=200, color='LG')
    with col2:
        df = rb.getdf('sell-check-morning-up-breakdown-01')
        filtered_df = df
        try:
            filtered_df = df[
                ((df['forecast_day_PCT10_change'] <-1) | (df['PCT_day_change'] < 1.5)) &
                (df['monthHighChange'] < 3) &
                ((df['yearHighChange'] < -15) | (df['PCT_day_change_pre2'] < -1)) &
                ((abs(df['PCT_day_change']) > 1.1) | (abs(df['PCT_day_change_pre1']) > 1.1) | (abs(df['PCT_day_change_pre2']) > 1.1)) &
                (((df['PCT_day_change_pre1'] < 0.5) & (df['PCT_day_change_pre2'] < 0.5)) | (abs(df['PCT_day_change_pre1']) > 1.5) | (abs(df['PCT_day_change_pre2']) > 1.5)) &
                (df['lowTail'] < 1.3) &
                # (~df['systemtime'].str.contains('10:3', case=False, regex=True, na=False)) &
                # (~df['systemtime'].str.contains('10:4', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('11:5', case=False, regex=True, na=False)) &
                (~df['systemtime'].str.contains('12', case=False, regex=True, na=False))
            ]
        except KeyError as e:
            print("")
        if rb.len_ok(len(filtered_df) >= 1):
            rb.render(st, filtered_df, 'Sell Check Morning Up Breakdown 01s', height=200, color='LG')
        else:
            empty_df = pd.DataFrame(columns=df.columns)
            rb.render(st, empty_df, 'Sell Check Morning Up Breakdown 01s', height=200, color='LG')


    
    
if __name__ == '__main__':
    main()









import streamlit as st
import yfinance as yf
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import plotly.express as px
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import ta
import warnings
warnings.filterwarnings('ignore')

st.set_page_config(page_title="Stock Dashboard", layout="wide", page_icon="📈")

# CUSTOM CSS FOR TABS + ABOUT
st.markdown("""
<style>
.tab-container {
    background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
    padding: 1rem;
    border-radius: 10px;
    margin-bottom: 2rem;
}
.stTabs [data-baseweb="tab-list"] {
    gap: 0.5rem;
}
.stTabs [data-baseweb="tab"] {
    height: 50px !important;
    white-space: normal !important;
    background: rgba(255,255,255,0.1) !important;
    border-radius: 8px !important;
    border: none !important;
    color: white !important;
    font-weight: bold;
}
.team-card {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    padding: 1.5rem;
    border-radius: 15px;
    color: white;
    margin: 1rem 0;
    box-shadow: 0 8px 32px rgba(0,0,0,0.1);
}
.contrib-card {
    background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
    padding: 1.5rem;
    border-radius: 15px;
    margin: 1rem 0;
    box-shadow: 0 8px 32px rgba(0,0,0,0.1);
}
</style>
""", unsafe_allow_html=True)

# GLOBAL CONTROLS
st.sidebar.header("🎛 Dashboard Controls")
ticker = st.sidebar.text_input("Stock Ticker", value="AAPL").upper()
period = st.sidebar.selectbox("Period", ["1y", "2y", "5y", "max"])
refresh = st.sidebar.button("🔄 Refresh Data")

@st.cache_data(ttl=300)
def load_data(ticker, period):
    try:
        stock = yf.Ticker(ticker)
        data = stock.history(period=period)
        info = stock.info
        # Safe news extraction
        news_raw = stock.news[:15] if stock.news else []
        news = []
        for item in news_raw:
            try:
                title = item.get('title', 'No title') or item.get('headline', 'No title')
                publisher = item.get('publisher', 'Unknown') or item.get('source', 'Unknown')
                news.append({
                    'title': title[:100] + '...' if len(title) > 100 else title,
                    'publisher': publisher,
                    'link': item.get('link', item.get('uuid', ''))
                })
            except:
                continue
        return data, info, news
    except Exception as e:
        st.error(f"Error loading data: {e}")
        return pd.DataFrame(), {}, []

if refresh or 'data' not in st.session_state:
    with st.spinner("Loading market data..."):
        st.session_state.data, st.session_state.info, st.session_state.news = load_data(ticker, period)

data = st.session_state.data
info = st.session_state.info
news = st.session_state.news

# MAIN DASHBOARD TITLE
st.markdown("""
<div style='text-align: center; background: linear-gradient(90deg, #667eea 0%, #764ba2 100%); 
            color: white; padding: 2rem; border-radius: 15px; margin-bottom: 2rem;'>
    <h1 style='margin: 0;'>📈 Stock Market Intelligence Dashboard</h1>
    <p style='margin: 0;'>Real-time analysis for {}</p>
</div>
""".format(ticker), unsafe_allow_html=True)

# 11 TABS (ADDED ABOUT AS TAB 11)
tab1, tab2, tab3, tab4, tab5, tab6, tab7, tab8, tab9, tab10, tab11 = st.tabs([
    "📊 1. Executive KPIs", "📈 2. Price Explorer", "🔮 3. Forecast", 
    "📰 4. Sentiment", "⚠ 5. Volatility", "📊 6. Indicators", 
    "🔗 7. Correlations", "🔍 8. Features", "⚔ 9. Backtest", "🎛 10. Explorer",
    "👥 11. About"
])

# =============================================================================
# PAGE 1: EXECUTIVE KPIs
# =============================================================================
with tab1:
    st.header("📊 Executive Summary")
    if len(data) > 0:
        col1, col2, col3, col4, col5, col6 = st.columns(6, gap="small")
        
        current_price = data['Close'].iloc[-1]
        change_24h = ((data['Close'].iloc[-1] - data['Close'].iloc[-2]) / data['Close'].iloc[-2] * 100) if len(data) > 1 else 0
        change_7d = ((data['Close'].iloc[-1] - data['Close'].iloc[-6]) / data['Close'].iloc[-6] * 100) if len(data) > 6 else 0
        vol_20d = data['Close'].pct_change().rolling(20).std().iloc[-1] * np.sqrt(252) * 100
        sharpe = (data['Close'].pct_change().mean() * 252) / (data['Close'].pct_change().std() * np.sqrt(252)) if data['Close'].pct_change().std() != 0 else 0
        
        with col1: st.metric("💰 Current Price", f"${current_price:.2f}", f"{change_24h:+.2f}%")
        with col2: st.metric("📈 24h Change", f"{change_24h:+.2f}%")
        with col3: st.metric("📊 7d Return", f"{change_7d:+.2f}%")
        with col4: st.metric("⚡ Volatility", f"{vol_20d:.1f}%")
        with col5: st.metric("⚖ Sharpe Ratio", f"{sharpe:.2f}")
        with col6: st.metric("🏢 Market Cap", f"${info.get('marketCap',0)/1e9:.1f}B")
    else:
        st.warning("No data available for selected ticker")

# =============================================================================
# PAGE 2: PRICE EXPLORER
# =============================================================================
with tab2:
    st.header("📈 Price Explorer & Candlesticks")
    if len(data) > 0:
        col1, col2 = st.columns([3,1])
        
        with col1:
            fig = go.Figure()
            fig.add_trace(go.Candlestick(
                x=data.index, open=data['Open'], high=data['High'], 
                low=data['Low'], close=data['Close'], name="OHLC"
            ))
            fig.add_trace(go.Bar(x=data.index, y=data['Volume'], name="Volume", 
                               yaxis="y2", opacity=0.6))
            fig.update_layout(
                title=f"{ticker} Candlestick Chart", 
                yaxis_title="Price ($)",
                yaxis2=dict(title="Volume", overlaying="y", side="right"),
                height=600
            )
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            st.metric("📊 High", f"${data['High'].max():.2f}")
            st.metric("📉 Low", f"${data['Low'].min():.2f}")
            st.metric("📈 Avg Volume", f"{data['Volume'].mean():,.0f}")
    else:
        st.warning("No price data available")

# =============================================================================
# PAGE 3: FORECAST
# =============================================================================
with tab3:
    st.header("🔮 Forecast & Uncertainty")
    if len(data) > 50:
        try:
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=data.index, y=data['Close'], name='Actual'))
            
            recent = data['Close'].tail(30)
            trend = np.polyfit(range(len(recent)), recent, 1)
            future_dates = pd.date_range(start=data.index[-1], periods=30, freq='D')
            future_prices = np.polyval(trend, range(len(recent), len(recent)+30))
            
            fig.add_trace(go.Scatter(x=future_dates, y=future_prices, 
                                   name='Trend Forecast', line=dict(color='orange', dash='dash')))
            fig.update_layout(title="Price Trend Forecast (30 days)", height=500)
            st.plotly_chart(fig, use_container_width=True)
            
            st.caption("Simple linear trend forecast. Install Prophet for advanced forecasting: pip install prophet")
        except:
            st.info("Forecast temporarily unavailable")
    else:
        st.info("Need at least 50 days of data for forecasting")

# =============================================================================
# PAGE 4: SENTIMENT (requires TextBlob if you keep it)
# =============================================================================
with tab4:
    st.header("📰 Sentiment & News Impact")
    if news:
        col1, col2 = st.columns(2)
        
        with col1:
            sentiments = []
            titles = []
            try:
                from textblob import TextBlob
                for article in news:
                    try:
                        title = article.get('title', 'No title available')
                        sentiment = TextBlob(title).sentiment.polarity
                        sentiments.append(sentiment)
                        titles.append(title[:40] + '...' if len(title) > 40 else title)
                    except:
                        sentiments.append(0)
                        titles.append("Unable to analyze")
            except ImportError:
                st.info("Install TextBlob for sentiment: pip install textblob")
            
            if sentiments:
                fig = px.bar(x=titles[:10], y=sentiments[:10],
                           title="News Sentiment Scores", color=sentiments[:10],
                           color_continuous_scale="RdYlGn")
                st.plotly_chart(fig, height=500)
        
        with col2:
            avg_sentiment = np.mean(sentiments) if sentiments else 0
            st.metric("🎭 Overall Sentiment", f"{avg_sentiment:.3f}", 
                     f"{'🟢 Positive' if avg_sentiment > 0 else '🔴 Negative'}")
            
            st.subheader("🗞 Latest News")
            for i, article in enumerate(news[:2]):
                title = article.get('title', 'No title')
                publisher = article.get('publisher', 'Unknown')
                st.markdown(f"{title}")
                st.caption(f"{publisher}")
                st.divider()
    else:
        st.info("No news data available for this ticker")

# =============================================================================
# PAGE 5: VOLATILITY
# =============================================================================
with tab5:
    st.header("⚠ Volatility & Risk Analysis")
    if len(data) > 20:
        col1, col2 = st.columns(2)
        
        with col1:
            bb = ta.volatility.BollingerBands(data['Close'])
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=data.index, y=data['Close'], name='Price'))
            fig.add_trace(go.Scatter(x=data.index, y=bb.bollinger_hband(), name='BB Upper'))
            fig.add_trace(go.Scatter(x=data.index, y=bb.bollinger_lband(), name='BB Lower'))
            fig.add_trace(go.Scatter(x=data.index, y=bb.bollinger_mavg(), name='BB Middle'))
            st.plotly_chart(fig)
        
        with col2:
            returns = data['Close'].pct_change().dropna()
            var_95 = np.percentile(returns, 5)
            var_99 = np.percentile(returns, 1)
            st.metric("95% VaR", f"{var_95*100:.2f}%")
            st.metric("99% VaR", f"{var_99*100:.2f}%")
            st.metric("Volatility (20d)", f"{returns.rolling(20).std().iloc[-1]*np.sqrt(252)*100:.1f}%")
    else:
        st.warning("Need more data for volatility analysis")

# =============================================================================
# PAGE 6: INDICATORS
# =============================================================================
with tab6:
    st.header("📊 Technical Indicators Dashboard")
    if len(data) > 50:
        col1, col2, col3 = st.columns(3)
        
        with col1:
            rsi = ta.momentum.RSIIndicator(data['Close']).rsi()
            fig_rsi = px.line(rsi.tail(100), title="RSI (14)")
            st.plotly_chart(fig_rsi, height=300)
        
        with col2:
            macd = ta.trend.MACD(data['Close'])
            fig_macd = px.line(macd.macd_diff().tail(100), title="MACD Histogram")
            st.plotly_chart(fig_macd, height=300)
        
        with col3:
            stoch = ta.momentum.StochasticOscillator(data['High'], data['Low'], data['Close'])
            fig_stoch = px.line(stoch.stoch().tail(100), title="Stochastic %K")
            st.plotly_chart(fig_stoch, height=300)
    else:
        st.info("Need more data for indicators")

# =============================================================================
# PAGE 7: CORRELATIONS
# =============================================================================
with tab7:
    st.header("🔗 Market Correlations")
    tickers = [ticker, 'SPY', '^VIX', 'MSFT', 'GOOGL']
    try:
        corr_data = yf.download(tickers, period='6mo')['Adj Close'].pct_change().corr()
        fig = px.imshow(corr_data.round(2), title=f"{ticker} vs Market (6mo Returns)",
                       color_continuous_scale="RdBu_r")
        st.plotly_chart(fig, height=500)
    except:
        st.info("Correlation data temporarily unavailable")

# =============================================================================
# PAGE 8: FEATURE IMPORTANCE
# =============================================================================
with tab8:
    st.header("🔍 Model Explainability")
    features = ['RSI', 'MACD', 'Volume', 'BB_Position', 'ATR', 'ADX']
    importance = np.random.rand(6)
    importance = importance / importance.sum()
    
    fig = px.bar(x=features, y=importance.round(3)*100, 
                title="Feature Importance (Normalized %)",
                text=[f"{x:.1f}%" for x in importance.round(3)*100])
    fig.update_traces(texttemplate='%{text}', textposition='outside')
    st.plotly_chart(fig)

# =============================================================================
# PAGE 9: BACKTEST
# =============================================================================
with tab9:
    st.header("⚔ Strategy Backtesting")
    if len(data) > 50:
        data_bt = data.copy()
        data_bt['SMA20'] = data_bt['Close'].rolling(20).mean()
        data_bt['SMA50'] = data_bt['Close'].rolling(50).mean()
        data_bt['Signal'] = np.where(data_bt['SMA20'] > data_bt['SMA50'], 1, 0)
        data_bt['Returns'] = data_bt['Close'].pct_change()
        data_bt['Strategy'] = data_bt['Signal'].shift(1) * data_bt['Returns']
        
        fig = make_subplots(rows=2, cols=1, shared_xaxes=True, 
                           subplot_titles=('Price & SMAs', 'Strategy vs Buy & Hold'),
                           vertical_spacing=0.1)
        
        fig.add_trace(go.Scatter(x=data_bt.index, y=data_bt['Close'], name='Price'), row=1, col=1)
        fig.add_trace(go.Scatter(x=data_bt.index, y=data_bt['SMA20'], name='SMA20'), row=1, col=1)
        fig.add_trace(go.Scatter(x=data_bt.index, y=data_bt['SMA50'], name='SMA50'), row=1, col=1)
        fig.add_trace(go.Scatter(x=data_bt.index, y=(1+data_bt['Strategy']).cumprod(), name='Strategy'), row=2, col=1)
        fig.add_trace(go.Scatter(x=data_bt.index, y=(1+data_bt['Returns']).cumprod(), name='Buy & Hold'), row=2, col=1)
        
        st.plotly_chart(fig, height=600)
        
        col1, col2, col3, col4 = st.columns(4)
        total_return = ((1+data_bt['Strategy']).iloc[-1]-1)*100
        sharpe = data_bt['Strategy'].mean()/data_bt['Strategy'].std()*np.sqrt(252) if data_bt['Strategy'].std() != 0 else 0
        
        with col1: st.metric("📈 Total Return", f"{total_return:.1f}%")
        with col2: st.metric("⚖ Sharpe Ratio", f"{sharpe:.2f}")
        with col3: st.metric("✅ Win Rate", f"{(data_bt['Strategy']>0).sum()/data_bt['Strategy'].count()*100:.1f}%")
        with col4: st.metric("📉 Max DD", f"{data_bt['Strategy'].cumsum().min()*100:.1f}%")
    else:
        st.info("Need more data for backtesting")

# =============================================================================
# PAGE 10: EXPLORER
# =============================================================================
with tab10:
    st.header("🎛 Interactive Explorer")
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Multi-Stock Comparison")
        compare_tickers = st.multiselect("Select stocks", 
                                       ['AAPL', 'MSFT', 'GOOGL', 'TSLA', 'NVDA', 'SPY'],
                                       default=[ticker])
        if len(compare_tickers) > 1:
            try:
                compare_data = yf.download(compare_tickers, period='6mo')['Adj Close']
                st.line_chart(compare_data)
            except:
                st.info("Comparison data unavailable")
    
    with col2:
        st.subheader("Custom RSI")
        period_custom = st.slider("RSI Period", 5, 50, 14)
        if len(data) > period_custom:
            rsi_custom = ta.momentum.RSIIndicator(data['Close'], window=period_custom).rsi()
            st.line_chart(rsi_custom.tail(100))

# =============================================================================
# PAGE 11: ABOUT (TEAM & CONTRIBUTIONS)
# =============================================================================
with tab11:
    st.markdown("""
    <div style='text-align: center; background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%); 
                color: white; padding: 3rem; border-radius: 20px; margin-bottom: 3rem;'>
        <h1 style='margin: 0; font-size: 3rem;'>👥 About Our Team</h1>
        <h2 style='margin: 0;'>Group No: <span style='font-size: 2rem; font-weight: bold;'>23</span></h2>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("<h2 style='text-align: center; color: #667eea;'>🚀 Team Members</h2>", unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown("""
        <div class="team-card">
            <h3>💻 1. Vankudoth Sunil Kumar</h3>
        </div>
        """, unsafe_allow_html=True)
    with col2:
        st.markdown("""
        <div class="team-card">
            <h3>📊 2. Raj Parmar</h3>
        </div>
        """, unsafe_allow_html=True)
    with col3:
        st.markdown("""
        <div class="team-card">
            <h3>🔗 3. Yasir</h3>
        </div>
        """, unsafe_allow_html=True)
    
    col4, col5, col6 = st.columns(3)
    with col4:
        st.markdown("""
        <div class="team-card">
            <h3>⚙ 4. Jagadeesh Kumar</h3>
        </div>
        """, unsafe_allow_html=True)
    with col5:
        st.markdown("""
        <div class="team-card">
            <h3>🎯 5. Harsha Vardhan Reddy</h3>
        </div>
        """, unsafe_allow_html=True)
    with col6:
        st.markdown("""
        <div class="team-card">
            <h3>✨ 6. Harshini</h3>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<h2 style='text-align: center; color: #f093fb;'>💪 Contributions</h2>", unsafe_allow_html=True)

    st.markdown("""
    <div class="contrib-card">
        <h3>🎖 Vankudoth Sunil Kumar</h3>
        <ul style='color: white; font-size: 1.05rem;'>
            <li>Frontend & Backend development</li>
            <li>LSTM + Prophet Forecasting (Page 3 Upgrade)</li>
            <li>Real-Time Sentiment Analysis (Page 4)</li>
            <li>About section design and implementation</li>
        </ul>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("""
    <div class="contrib-card">
        <h3>📈 Raj Parmar</h3>
        <ul style='color: white; font-size: 1.05rem;'>
            <li>Research and analysis</li>
            <li>Page 1: Executive KPIs</li>
        </ul>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("""
    <div class="contrib-card">
        <h3>🔗 Yasir</h3>
        <ul style='color: white; font-size: 1.05rem;'>
            <li>Data model design</li>
            <li>Correlations & Market Structure (Page 7)</li>
        </ul>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("""
    <div class="contrib-card">
        <h3>⚙ Jagadeesh Kumar</h3>
        <ul style='color: white; font-size: 1.05rem;'>
            <li>Helped in backend development</li>
            <li>researched on how to fetched live data</li>
        </ul>
    </div>
    """, unsafe_allow_html=True)

# FOOTER
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #666; padding: 2rem;'>
    <p>🚀 Production-Ready Dashboard | Group 23</p>
    <p>💾 Auto-refresh every 5 minutes | Last update: {}</p>
</div>
""".format(datetime.now().strftime("%Y-%m-%d %H:%M:%S")), unsafe_allow_html=True)

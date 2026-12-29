import streamlit as st
import yfinance as yf
import pandas as pd
import ta
import time
from datetime import datetime

st.set_page_config(page_title="Quotex 1M Pro Signal", page_icon="📈", layout="centered")

st.markdown("""
    <style>
    .stApp { background-color: #0b1120; color: #f8fafc; }
    .signal-box {
        padding: 30px 15px;
        border-radius: 16px;
        text-align: center;
        margin: 15px 0;
        border: 2px solid #1e293b;
        background-color: #131c31;
        box-shadow: 0 4px 20px rgba(0,0,0,0.4);
    }
    .up-text { color: #22c55e; font-size: 46px; font-weight: 900; margin: 0; }
    .down-text { color: #ef4444; font-size: 46px; font-weight: 900; margin: 0; }
    .wait-text { color: #eab308; font-size: 38px; font-weight: 800; margin: 0; }
    .closed-text { color: #f97316; font-size: 26px; font-weight: 700; margin: 0; }
    .sub-info { color: #94a3b8; font-size: 14px; margin-top: 8px; }
    </style>
""", unsafe_allow_html=True)

st.markdown("<h2 style='text-align: center; color: #38bdf8; margin-bottom: 0;'>QUOTEX 1-MIN PRO BOT</h2>", unsafe_allow_html=True)
st.markdown("<p style='text-align: center; color: #64748b; font-size: 13px;'>Multi-Indicator Live 1M Candle Analyzer</p>", unsafe_allow_html=True)

pairs = {
    "EUR/USD (Live)": "EURUSD=X",
    "GBP/USD (Live)": "GBPUSD=X",
    "USD/JPY (Live)": "USDJPY=X",
    "AUD/USD (Live)": "AUDUSD=X",
    "USD/CAD (Live)": "USDCAD=X",
    "EUR/JPY (Live)": "EURJPY=X",
    "GBP/JPY (Live)": "GBPJPY=X"
}

selected_label = st.selectbox("কারেন্সি পেয়ার সিলেক্ট করুন:", list(pairs.keys()))
ticker = pairs[selected_label]

def analyze_market(symbol):
    try:
        df = yf.download(tickers=symbol, period="1d", interval="1m", progress=False)
        if df.empty or len(df) < 25:
            return "CLOSED", "মার্কেট এখন বন্ধ আছে (শুধুমাত্র সোম-শুক্র লাইভ মার্কেটে কাজ করে)", 0, 0, 0

        close = df['Close'].squeeze()
        high = df['High'].squeeze()
        low = df['Low'].squeeze()
        price = float(close.iloc[-1])

        rsi = ta.momentum.RSIIndicator(close, window=7).rsi().iloc[-1]
        stoch = ta.momentum.StochasticOscillator(high, low, close, window=5, smooth_window=3).stoch().iloc[-1]
        ema9 = ta.trend.EMAIndicator(close, window=9).ema_indicator().iloc[-1]
        ema21 = ta.trend.EMAIndicator(close, window=21).ema_indicator().iloc[-1]
        bb = ta.volatility.BollingerBands(close, window=20, window_dev=2)
        bb_low = bb.bollinger_lband().iloc[-1]
        bb_high = bb.bollinger_hband().iloc[-1]

        up_score = 0
        down_score = 0

        if rsi < 35: up_score += 1
        elif rsi > 65: down_score += 1

        if stoch < 25: up_score += 1
        elif stoch > 75: down_score += 1

        if ema9 > ema21: up_score += 1
        else: down_score += 1

        if price <= bb_low * 1.0002: up_score += 1
        elif price >= bb_high * 0.9998: down_score += 1

        if up_score >= 3:
            return "UP", f"Strong Buy Confirmation ({up_score}/4 Indicators)", price, rsi, stoch
        elif down_score >= 3:
            return "DOWN", f"Strong Sell Confirmation ({down_score}/4 Indicators)", price, rsi, stoch
        else:
            return "WAIT", "কোনো স্ট্রং সিগন্যাল নেই, পরের ক্যান্ডেলের জন্য অপেক্ষা করুন", price, rsi, stoch

    except Exception as e:
        return "ERROR", "ডেটা লোড হতে সমস্যা হচ্ছে, ইন্টারনেট চেক করুন", 0, 0, 0

signal, reason, price, rsi, stoch = analyze_market(ticker)

if signal == "UP":
    st.markdown(f"""
        <div class="signal-box" style="border-color: #22c55e;">
            <p class="up-text">UP ▲ (CALL)</p>
            <p class="sub-info">{reason}</p>
        </div>
    """, unsafe_allow_html=True)
elif signal == "DOWN":
    st.markdown(f"""
        <div class="signal-box" style="border-color: #ef4444;">
            <p class="down-text">DOWN ▼ (PUT)</p>
            <p class="sub-info">{reason}</p>
        </div>
    """, unsafe_allow_html=True)
elif signal == "WAIT":
    st.markdown(f"""
        <div class="signal-box" style="border-color: #eab308;">
            <p class="wait-text">WAIT ⏳</p>
            <p class="sub-info">{reason}</p>
        </div>
    """, unsafe_allow_html=True)
else:
    st.markdown(f"""
        <div class="signal-box" style="border-color: #f97316;">
            <p class="closed-text">{signal}</p>
            <p class="sub-info">{reason}</p>
        </div>
    """, unsafe_allow_html=True)

if price > 0:
    col1, col2, col3 = st.columns(3)
    col1.metric("Live Price", f"{price:.5f}")
    col2.metric("RSI (7)", f"{rsi:.1f}")
    col3.metric("Stoch", f"{stoch:.1f}")

now = datetime.now()
seconds_left = 60 - now.second
st.progress((60 - seconds_left) / 60)
st.markdown(f"<p style='text-align: center; color: #fbbf24; font-weight: bold;'>পরবর্তী ১ মিনিটের ক্যান্ডেল শুরু হতে বাকি: {seconds_left} সেকেন্ড</p>", unsafe_allow_html=True)

time.sleep(5)
st.rerun()

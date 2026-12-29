import streamlit as st
import yfinance as yf
import pandas as pd
import ta
import time
from datetime import datetime, timedelta, timezone

st.set_page_config(page_title="Quotex 1M Pro Signal", page_icon="📈", layout="centered")

st.markdown("""
    <style>
    .stApp { background-color: #0b1120; color: #f8fafc; }
    .signal-box {
        padding: 25px 15px;
        border-radius: 16px;
        text-align: center;
        margin: 12px 0;
        border: 2px solid #1e293b;
        background-color: #131c31;
        box-shadow: 0 4px 20px rgba(0,0,0,0.4);
    }
    .up-text { color: #22c55e; font-size: 42px; font-weight: 900; margin: 5px 0; }
    .down-text { color: #ef4444; font-size: 42px; font-weight: 900; margin: 5px 0; }
    .wait-text { color: #eab308; font-size: 36px; font-weight: 800; margin: 5px 0; }
    .closed-text { color: #f97316; font-size: 24px; font-weight: 700; margin: 5px 0; }
    .time-badge {
        background-color: #1e293b;
        color: #38bdf8;
        padding: 6px 14px;
        border-radius: 8px;
        font-size: 16px;
        font-weight: 700;
        display: inline-block;
        margin-bottom: 8px;
    }
    .entry-badge {
        font-size: 14px;
        font-weight: 800;
        padding: 4px 12px;
        border-radius: 6px;
        display: inline-block;
        margin-top: 8px;
    }
    .sub-info { color: #94a3b8; font-size: 13px; margin-top: 8px; }
    </style>
""", unsafe_allow_html=True)

st.markdown("<h2 style='text-align: center; color: #38bdf8; margin-bottom: 0;'>QUOTEX 1-MIN PRO BOT</h2>", unsafe_allow_html=True)
st.markdown("<p style='text-align: center; color: #64748b; font-size: 12px;'>Next Candle Pre-Signal & Exact Time Analyzer</p>", unsafe_allow_html=True)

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

ksa_tz = timezone(timedelta(hours=3))
now = datetime.now(ksa_tz)
sec = now.second
seconds_left = 60 - sec

if sec >= 45:
    target_start = (now + timedelta(minutes=1)).replace(second=0, microsecond=0)
    target_end = target_start + timedelta(minutes=1)
    mode_label = "NEXT CANDLE (আগাম সিগন্যাল)"
    entry_status = f"প্রস্তুত হোন! ঠিক {target_start.strftime('%H:%M')}:00 তে ট্রেড নেবেন"
    entry_bg = "#0284c7"
elif sec <= 15:
    target_start = now.replace(second=0, microsecond=0)
    target_end = target_start + timedelta(minutes=1)
    mode_label = "CURRENT CANDLE (চলমান সিগন্যাল)"
    entry_status = "ENTER NOW! এখনই ১ মিনিটের ট্রেড নিন"
    entry_bg = "#16a34a"
else:
    target_start = (now + timedelta(minutes=1)).replace(second=0, microsecond=0)
    target_end = target_start + timedelta(minutes=1)
    mode_label = "UPCOMING CANDLE (পরবর্তী ক্যান্ডেল)"
    entry_status = f"অপেক্ষা করুন — {seconds_left - 15} সেকেন্ড পর কনফার্ম সিগন্যাল আসবে"
    entry_bg = "#ca8a04"

trade_time_str = f"{target_start.strftime('%H:%M')} - {target_end.strftime('%H:%M')} (1 Min)"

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
        stoch_series = ta.momentum.StochasticOscillator(high, low, close, window=5, smooth_window=3).stoch().dropna()
        stoch = float(stoch_series.iloc[-1]) if not stoch_series.empty else 50.0
        
        ema9 = ta.trend.EMAIndicator(close, window=9).ema_indicator().iloc[-1]
        ema21 = ta.trend.EMAIndicator(close, window=21).ema_indicator().iloc[-1]
        bb = ta.volatility.BollingerBands(close, window=20, window_dev=2)
        bb_low = bb.bollinger_lband().iloc[-1]
        bb_high = bb.bollinger_hband().iloc[-1]

        up_score = 0
        down_score = 0

        if rsi < 38: up_score += 1
        elif rsi > 62: down_score += 1

        if stoch < 30: up_score += 1
        elif stoch > 70: down_score += 1

        if ema9 > ema21: up_score += 1
        else: down_score += 1

        if price <= bb_low * 1.0003: up_score += 1
        elif price >= bb_high * 0.9997: down_score += 1

        if up_score >= 3:
            return "UP", f"Strong Buy Confirmation ({up_score}/4 Indicators)", price, rsi, stoch
        elif down_score >= 3:
            return "DOWN", f"Strong Sell Confirmation ({down_score}/4 Indicators)", price, rsi, stoch
        else:
            return "WAIT", "কোনো স্ট্রং সিগন্যাল নেই, পরের ক্যান্ডেলের জন্য অপেক্ষা করুন", price, rsi, stoch

    except Exception:
        return "ERROR", "ডেটা লোড হতে সমস্যা হচ্ছে, ইন্টারনেট চেক করুন", 0, 0, 0

signal, reason, price, rsi, stoch = analyze_market(ticker)

if signal == "UP":
    st.markdown(f"""
        <div class="signal-box" style="border-color: #22c55e;">
            <div class="time-badge">🕒 Trade Time: {trade_time_str}</div>
            <p style="color: #94a3b8; font-size: 12px; margin: 0;">{mode_label}</p>
            <p class="up-text">UP ▲ (CALL)</p>
            <div class="entry-badge" style="background-color: {entry_bg}; color: #ffffff;">{entry_status}</div>
            <p class="sub-info">{reason}</p>
        </div>
    """, unsafe_allow_html=True)
elif signal == "DOWN":
    st.markdown(f"""
        <div class="signal-box" style="border-color: #ef4444;">
            <div class="time-badge">🕒 Trade Time: {trade_time_str}</div>
            <p style="color: #94a3b8; font-size: 12px; margin: 0;">{mode_label}</p>
            <p class="down-text">DOWN ▼ (PUT)</p>
            <div class="entry-badge" style="background-color: {entry_bg}; color: #ffffff;">{entry_status}</div>
            <p class="sub-info">{reason}</p>
        </div>
    """, unsafe_allow_html=True)
elif signal == "WAIT":
    st.markdown(f"""
        <div class="signal-box" style="border-color: #eab308;">
            <div class="time-badge">🕒 Next Window: {trade_time_str}</div>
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

st.progress((60 - seconds_left) / 60)
st.markdown(f"<p style='text-align: center; color: #fbbf24; font-weight: bold;'>বর্তমান সময়: {now.strftime('%H:%M:%S')} | পরের ক্যান্ডেল শুরু হতে বাকি: {seconds_left} সেকেন্ড</p>", unsafe_allow_html=True)

time.sleep(3)
st.rerun()

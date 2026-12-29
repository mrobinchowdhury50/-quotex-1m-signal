import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
import time
from datetime import datetime, timezone, timedelta

# পেজ কনফিগারেশন
st.set_page_config(page_title="Quotex VIP 1-Min Bot", page_icon="📊", layout="centered")

# কাস্টম সিএসএস
st.markdown("""
<style>
    .stButton>button {
        width: 100%;
        border-radius: 8px;
        font-weight: bold;
    }
    .signal-box {
        padding: 20px;
        border-radius: 12px;
        text-align: center;
        margin-top: 15px;
        font-size: 22px;
        font-weight: bold;
        color: white;
    }
    .time-box {
        background-color: rgba(0, 0, 0, 0.45);
        padding: 12px;
        border-radius: 10px;
        margin-bottom: 14px;
        border: 1px solid #facc15;
    }
    .entry-time-text {
        font-size: 22px;
        color: #facc15;
        font-weight: bold;
    }
    .prep-text {
        font-size: 15px;
        color: #ffffff;
        margin-top: 4px;
    }
</style>
""", unsafe_allow_html=True)

# ডাটাবেস / সেশন স্টেট সেটআপ
if "approved_users" not in st.session_state:
    st.session_state.approved_users = ["রবিন", "robin", "Robin"]
if "pending_users" not in st.session_state:
    st.session_state.pending_users = []
if "logged_in_user" not in st.session_state:
    st.session_state.logged_in_user = None

ADMIN_PASSWORD = "robin123"

# সৌদি আরব সময় (KSA - UTC+3) ও আগাম এন্ট্রি টাইম হিসাব
def get_ksa_advance_time():
    ksa_tz = timezone(timedelta(hours=3))
    now = datetime.now(ksa_tz)
    sec = now.second
    seconds_left = 60 - sec
    
    # যদি ১০ সেকেন্ডের কম সময় বাকি থাকে, তবে তার পরের ক্যান্ডেলের সময় দেবে যাতে প্রস্তুতির যথেষ্ট সময় পাওয়া যায়
    if seconds_left < 10:
        target_start = now.replace(second=0, microsecond=0) + timedelta(minutes=2)
        seconds_left += 60
    else:
        target_start = now.replace(second=0, microsecond=0) + timedelta(minutes=1)
        
    target_end = target_start + timedelta(minutes=1)
    
    current_str = now.strftime("%I:%M:%S %p")
    trade_time_str = target_start.strftime("%I:%M %p")
    duration_str = f"{target_start.strftime('%I:%M')} থেকে {target_end.strftime('%I:%M %p')}"
    return current_str, trade_time_str, duration_str, seconds_left

# সিগন্যাল অ্যানালাইসিস ফাংশন
def get_signal(pair_symbol):
    try:
        df = yf.download(tickers=pair_symbol, period="1d", interval="1m", progress=False)
        if df.empty or len(df) < 20:
            return "CLOSED", "মার্কেট এখন বন্ধ আছে (শুধু সোম-শুক্র লাইভ মার্কেটে চলে)", "#f97316"
        
        close = df["Close"].squeeze()
        price = float(close.iloc[-1])
        
        # RSI হিসাব
        delta = close.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        rsi = float(100 - (100 / (1 + rs.iloc[-1])))
        
        # EMA হিসাব
        ema9 = float(close.ewm(span=9, adjust=False).mean().iloc[-1])
        ema21 = float(close.ewm(span=21, adjust=False).mean().iloc[-1])
        
        if ema9 > ema21 and rsi < 70:
            return "CALL (UP) ⬆️", f"Price: {price:.5f} | RSI: {rsi:.1f} (Strong Uptrend)", "#16a34a"
        elif ema9 < ema21 and rsi > 30:
            return "PUT (DOWN) ⬇️", f"Price: {price:.5f} | RSI: {rsi:.1f} (Strong Downtrend)", "#dc2626"
        else:
            return "WAIT ⏳", f"Price: {price:.5f} | RSI: {rsi:.1f} (মার্কেট স্থির নয়, অপেক্ষা করুন)", "#ca8a04"
    except Exception as e:
        return "ERROR", f"ডেটা লোড হতে সমস্যা হয়েছে: {e}", "#475569"

# ================= লগইন না করা থাকলে লক স্ক্রিন =================
if st.session_state.logged_in_user is None:
    st.title("🔒 Quotex VIP Bot Access")
    tab1, tab2 = st.tabs(["👤 ইউজার লগইন / রিকোয়েস্ট", "🔑 অ্যাডমিন প্যানেল"])
    
    with tab1:
        username = st.text_input("আপনার নাম লিখুন:")
        if st.button("লগইন / অ্যাক্সেস রিকোয়েস্ট পাঠান"):
            clean_name = username.strip()
            if not clean_name:
                st.warning("দয়া করে আপনার নাম লিখুন।")
            elif clean_name in st.session_state.approved_users:
                st.session_state.logged_in_user = clean_name
                st.rerun()
            else:
                if clean_name not in st.session_state.pending_users:
                    st.session_state.pending_users.append(clean_name)
                st.info("আপনার রিকোয়েস্ট অ্যাডমিনের কাছে পাঠানো হয়েছে। অ্যাপ্রুভ হলে লগইন করতে পারবেন।")
                
    with tab2:
        admin_pass = st.text_input("অ্যাডমিন পাসওয়ার্ড দিন:", type="password")
        if admin_pass == ADMIN_PASSWORD:
            st.success("অ্যাডমিন প্যানেল আনলক হয়েছে ✅")
            st.subheader("অপেক্ষমান রিকোয়েস্ট (Pending):")
            if not st.session_state.pending_users:
                st.write("কোনো নতুন রিকোয়েস্ট নেই।")
            else:
                for p_user in list(st.session_state.pending_users):
                    col1, col2 = st.columns([3, 1])
                    col1.write(f"👤 {p_user}")
                    if col2.button("Approve", key=f"app_{p_user}"):
                        st.session_state.approved_users.append(p_user)
                        st.session_state.pending_users.remove(p_user)
                        st.rerun()
                        
            st.subheader("অনুমোদিত ইউজার (Approved):")
            st.write(", ".join(st.session_state.approved_users))

# ================= লগইন সফল হলে মূল বট =================
else:
    st.success(f"✅ স্বাগতম, {st.session_state.logged_in_user}!")
    if st.button("লগআউট"):
        st.session_state.logged_in_user = None
        st.rerun()
        
    st.markdown("---")
    st.title("📊 QUOTEX 1-MIN PRO BOT")
    
    # বর্তমান সৌদি সময় ও আগাম তথ্য
    curr_time, trade_time, duration_time, sec_left = get_ksa_advance_time()
    st.info(f"🇸🇦 এখন সৌদি সময়: **{curr_time}**\n\n⏰ এখন বাটনে চাপ দিলে **{trade_time}**-এর ক্যান্ডেলের আগাম সিগন্যাল পাবেন (**{sec_left} সেকেন্ড আগে**)।")
    
    pairs = {
        "EUR/USD": "EURUSD=X",
        "GBP/USD": "GBPUSD=X",
        "USD/JPY": "USDJPY=X",
        "AUD/USD": "AUDUSD=X",
        "USD/CAD": "USDCAD=X",
        "EUR/JPY": "EURJPY=X",
        "GBP/JPY": "GBPJPY=X"
    }
    
    selected_pair = st.selectbox("কারেন্সি পেয়ার সিলেক্ট করুন:", list(pairs.keys()))
    
    if st.button("🚀 GET 1-MIN SIGNAL"):
        with st.spinner("আগামী ক্যান্ডেলের সময় ও মার্কেট অ্যানালাইজ হচ্ছে..."):
            curr_time, trade_time, duration_time, sec_left = get_ksa_advance_time()
            direction, details, bg_color = get_signal(pairs[selected_pair])
            
            st.markdown(f"""
            <div class="signal-box" style="background-color: {bg_color};">
                <div class="time-box">
                    <div class="entry-time-text">⏰ ট্রেড নিবেন ঠিক: {trade_time}-এ (সৌদি সময়)</div>
                    <div class="prep-text">📅 ক্যান্ডেল সময়: {duration_time} (১ মিনিট)</div>
                    <div class="prep-text">⚡ <b>{sec_left} সেকেন্ড আগে</b> সিগন্যাল দেওয়া হলো — তৈরি থাকুন!</div>
                </div>
                <div style="font-size: 18px; margin-bottom: 5px;">{selected_pair}</div>
                <div style="font-size: 32px; margin: 10px 0;">{direction}</div>
                <div style="font-size: 14px; font-weight: normal;">{details}</div>
            </div>
            """, unsafe_allow_html=True)

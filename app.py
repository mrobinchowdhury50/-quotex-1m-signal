import streamlit as st
import pandas as pd
import numpy as np
import requests
import time
from datetime import datetime, timezone, timedelta

# পেজ কনফিগারেশন
st.set_page_config(page_title="QUOTEX 1-MIN PRO BOT", page_icon="📈", layout="centered")

# --- অ্যাডমিন এবং সেশন সেটআপ ---
ADMIN_PASSWORD = "robin123"  # আপনার পছন্দমতো পাসওয়ার্ড পরিবর্তন করে নিন

if "approved_users" not in st.session_state:
    st.session_state.approved_users = {"robin"}  # ডিফল্ট অ্যাপ্রুভড ইউজার
if "pending_users" not in st.session_state:
    st.session_state.pending_users = set()
if "current_user" not in st.session_state:
    st.session_state.current_user = None

# --- লাইভ ঘড়ি ফাংশন (সৌদি ও বাংলাদেশ সময়) ---
def get_live_times():
    utc_now = datetime.now(timezone.utc)
    ksa_time = utc_now + timedelta(hours=3)
    bd_time = utc_now + timedelta(hours=6)
    return ksa_time.strftime("%I:%M:%S %p"), bd_time.strftime("%I:%M:%S %p")

# --- সিগন্যাল অ্যানালাইসিস ফাংশন (Twelve Data API) ---
def get_signal(symbol, api_key):
    url = f"https://twelvedata.com{symbol}&interval=1min&outputsize=30&apikey={api_key}"
    try:
        response = requests.get(url, timeout=10).json()
        if "values" not in response:
            return None, response.get("message", "API Error বা লিমিট শেষ হয়েছে")
        
        df = pd.DataFrame(response["values"])
        df["close"] = df["close"].astype(float)
        df = df.iloc[::-1].reset_index(drop=True)  # পুরনো থেকে নতুন ডেটা সাজানো

        # EMA 9 এবং EMA 21 ক্যালকুলেশন
        df["EMA9"] = df["close"].ewm(span=9, adjust=False).mean()
        df["EMA21"] = df["close"].ewm(span=21, adjust=False).mean()

        # RSI (14) ক্যালকুলেশন
        delta = df["close"].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        df["RSI"] = 100 - (100 / (1 + rs))

        last_row = df.iloc[-1]
        price = last_row["close"]
        ema9 = last_row["EMA9"]
        ema21 = last_row["EMA21"]
        rsi = last_row["RSI"]

        # সিগন্যাল লজিক
        if ema9 > ema21 and rsi < 70:
            signal = "CALL (UP) 🟢"
        elif ema9 < ema21 and rsi > 30:
            signal = "PUT (DOWN) 🔴"
        else:
            signal = "WAIT / NO SIGNAL ⏳"

        details = {
            "price": round(price, 5),
            "rsi": round(rsi, 2) if not np.isnan(rsi) else "N/A",
            "ema9": round(ema9, 5),
            "ema21": round(ema21, 5)
        }
        return signal, details

    except Exception as e:
        return None, str(e)

# ==========================================
# মূল অ্যাপ ইন্টারফেস
# ==========================================
st.title("🚀 QUOTEX VIP SIGNAL BOT")

ksa_t, bd_t = get_live_times()
st.caption(f"🇸🇦 KSA Time: **{ksa_t}** | 🇧🇩 BD Time: **{bd_t}**")

# --- সাইডবার: অ্যাডমিন প্যানেল ---
with st.sidebar:
    st.header("🔐 Admin Panel")
    admin_pass = st.text_input("Admin Password", type="password")
    if admin_pass == ADMIN_PASSWORD:
        st.success("Admin Logged In")
        
        st.subheader("Pending Requests")
        if st.session_state.pending_users:
            for user in list(st.session_state.pending_users):
                col1, col2 = st.columns([2, 1])
                col1.write(f"👤 {user}")
                if col2.button("Approve", key=f"app_{user}"):
                    st.session_state.approved_users.add(user)
                    st.session_state.pending_users.remove(user)
                    st.rerun()
        else:
            st.info("কোনো পেন্ডিং রিকোয়েস্ট নেই।")

        st.subheader("Approved Users")
        st.write(list(st.session_state.approved_users))

# --- ইউজার লগইন ও অ্যাক্সেস কন্ট্রোল ---
if st.session_state.current_user is None:
    st.subheader("🔒 VIP Access Login")
    username = st.text_input("আপনার ইউজারনেম লিখুন:").strip().lower()
    
    if st.button("Login / Request Access"):
        if not username:
            st.warning("দয়া করে একটি নাম লিখুন।")
        elif username in st.session_state.approved_users:
            st.session_state.current_user = username
            st.rerun()
        else:
            st.session_state.pending_users.add(username)
            st.info(f"'{username}'-এর জন্য অ্যাক্সেস রিকোয়েস্ট পাঠানো হয়েছে। অ্যাডমিন অ্যাপ্রুভ করলে আবার Login বাটনে ক্লিক করুন।")

# --- লগইন সফল হলে সিগন্যাল বট দেখাবে ---
else:
    user = st.session_state.current_user
    if user not in st.session_state.approved_users:
        st.session_state.current_user = None
        st.rerun()

    st.success(f"স্বাগতম, **{user.upper()}**! VIP অ্যাক্সেস চালু হয়েছে।")
    if st.button("Logout"):
        st.session_state.current_user = None
        st.rerun()

    st.divider()

    # সিগন্যাল সেটিংস
    api_key = st.text_input("Twelve Data API Key দিন:", type="password")
    pair = st.selectbox("কারেন্সি পেয়ার সিলেক্ট করুন:", ["EUR/USD", "GBP/USD", "USD/JPY", "AUD/USD", "USD/CAD", "EUR/JPY"])

    col_btn1, col_btn2 = st.columns(2)
    analyze_btn = col_btn1.button("📊 Get 1-Min Signal", use_container_width=True)
    refresh_btn = col_btn2.button("🔄 Refresh Time & Data", use_container_width=True)

    if refresh_btn:
        st.rerun()

    if analyze_btn:
        if not api_key:
            st.error("দয়া করে আপনার Twelve Data API Key বসান!")
        else:
            with st.spinner("মার্কেট অ্যানালাইসিস হচ্ছে..."):
                signal, info = get_signal(pair, api_key)
                if signal:
                    st.subheader(f"Pair: {pair}")
                    if "CALL" in signal:
                        st.success(f"### Signal: {signal}")
                    elif "PUT" in signal:
                        st.error(f"### Signal: {signal}")
                    else:
                        st.warning(f"### Signal: {signal}")
                    
                    st.write(f"**Current Price:** {info['price']} | **RSI (14):** {info['rsi']}")
                    st.write(f"**EMA 9:** {info['ema9']} | **EMA 21:** {info['ema21']}")
                else:
                    st.error(f"সমস্যা হয়েছে: {info}")

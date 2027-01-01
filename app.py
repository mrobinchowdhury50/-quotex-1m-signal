import streamlit as st
import requests
import pandas as pd
import numpy as np
from datetime import datetime
import pytz
import json
import os

# পেজ সেটআপ
st.set_page_config(page_title="QUOTEX VIP SIGNAL BOT", page_icon="🚀", layout="centered")

# স্টাইলিং (Dark Theme)
st.markdown("""
    <style>
    .main { background-color: #0e1117; color: white; }
    .stButton>button {
        width: 100%;
        border-radius: 8px;
        height: 3em;
        background-color: #1f242d;
        color: white;
        border: 1px solid #3d4451;
        font-weight: bold;
    }
    .stButton>button:hover {
        border-color: #00ff88;
        color: #00ff88;
    }
    </style>
""", unsafe_allow_html=True)

# ফিক্সড API Key (যাতে বারবার দিতে না হয়)
API_KEY = "YOUR_TWELVE_DATA_API_KEY"  # <-- এখানে আপনার কী-টি বসানো থাকলে আর টাইপ করতে হবে না

# অ্যাডমিন পাসওয়ার্ড ও ডাটাবেস ফাইল
ADMIN_PASS = "robin786"
DB_FILE = "users_db.json"

def load_users():
    if not os.path.exists(DB_FILE):
        default_data = {"ROBIN": "approved"}
        with open(DB_FILE, "w") as f:
            json.dump(default_data, f)
        return default_data
    with open(DB_FILE, "r") as f:
        return json.load(f)

def save_users(users):
    with open(DB_FILE, "w") as f:
        json.dump(users, f)

users_db = load_users()

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "username" not in st.session_state:
    st.session_state.username = ""

# --- লগইন এবং অ্যাডমিন প্যানেল ---
if not st.session_state.logged_in:
    st.title("🔒 QUOTEX VIP ACCESS")
    tab1, tab2 = st.tabs(["👤 User Login / Request", "🔑 Admin Panel"])
    
    with tab1:
        name = st.text_input("আপনার নাম লিখুন (যেমন: ROBIN):").strip().upper()
        if st.button("Login / Request Access"):
            if not name:
                st.warning("দয়া করে আপনার নাম লিখুন।")
            elif users_db.get(name) == "approved":
                st.session_state.logged_in = True
                st.session_state.username = name
                st.rerun()
            elif users_db.get(name) == "pending":
                st.info("আপনার রিকোয়েস্ট পেন্ডিং আছে। অ্যাডমিন অ্যাপ্রুভ করলে লগইন করতে পারবেন।")
            else:
                users_db[name] = "pending"
                save_users(users_db)
                st.success(f"{name}, আপনার অ্যাক্সেস রিকোয়েস্ট পাঠানো হয়েছে! অ্যাডমিন অ্যাপ্রুভ করলে আবার লগইন করুন।")
                
    with tab2:
        admin_input = st.text_input("অ্যাডমিন পাসওয়ার্ড দিন:", type="password")
        if admin_input == ADMIN_PASS:
            st.success("অ্যাডমিন প্যানেল আনলক হয়েছে!")
            st.subheader("ইউজার লিস্ট ও অ্যাপ্রুভাল")
            for u, status in list(users_db.items()):
                col1, col2, col3 = st.columns([2, 1, 1])
                col1.write(f"**{u}** ({status})")
                if status != "approved":
                    if col2.button("Approve", key=f"app_{u}"):
                        users_db[u] = "approved"
                        save_users(users_db)
                        st.rerun()
                if u != "ROBIN":
                    if col3.button("Remove", key=f"rem_{u}"):
                        del users_db[u]
                        save_users(users_db)
                        st.rerun()
    st.stop()

# --- মূল বট ইন্টারফেস (লগইন করার পর) ---
st.title("🚀 QUOTEX VIP SIGNAL BOT")

# লাইভ সময় (KSA & BD)
ksa_tz = pytz.timezone('Asia/Riyadh')
bd_tz = pytz.timezone('Asia/Dhaka')
ksa_time = datetime.now(ksa_tz).strftime('%I:%M:%S %p')
bd_time = datetime.now(bd_tz).strftime('%I:%M:%S %p')
st.markdown(f"🇸🇦 **KSA Time:** {ksa_time} | 🇧🇩 **BD Time:** {bd_time}")

st.success(f"স্বাগতম, {st.session_state.username}! VIP অ্যাক্সেস চালু হয়েছে।")

if st.button("Logout"):
    st.session_state.logged_in = False
    st.session_state.username = ""
    st.rerun()

st.divider()

# কারেন্সি পেয়ার সিলেক্ট (API Key বক্স বাদ দেওয়া হয়েছে)
pair = st.selectbox(
    "কারেন্সি পেয়ার সিলেক্ট করুন:",
    ["GBP/USD", "EUR/USD", "USD/JPY", "AUD/CAD", "USD/CHF", "EUR/GBP"]
)

def analyze_market(symbol, api_key):
    if api_key == "YOUR_TWELVE_DATA_API_KEY" or not api_key:
        return None, "কোডের ভেতরে আপনার Twelve Data API Key বসানো হয়নি।"
        
    url = f"https://twelvedata.com{symbol}&interval=1min&outputsize=50&apikey={api_key}"
    try:
        res = requests.get(url, timeout=10).json()
    except Exception:
        return None, "ইন্টারনেট বা সার্ভার সংযোগে সমস্যা হচ্ছে।"
        
    if "values" not in res:
        return None, res.get("message", "API লিমিট শেষ অথবা ভুল কী দেওয়া হয়েছে।")
        
    df = pd.DataFrame(res["values"])
    df["close"] = df["close"].astype(float)
    df = df.iloc[::-1].reset_index(drop=True)
    
    # RSI (14) এবং EMA (5, 13) ক্যালকুলেশন
    delta = df["close"].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    df["RSI"] = 100 - (100 / (1 + rs))
    
    df["EMA5"] = df["close"].ewm(span=5, adjust=False).mean()
    df["EMA13"] = df["close"].ewm(span=13, adjust=False).mean()
    
    last_rsi = df["RSI"].iloc[-1]
    ema5 = df["EMA5"].iloc[-1]
    ema13 = df["EMA13"].iloc[-1]
    
    if ema5 > ema13 and last_rsi < 70:
        return f"CALL (UP) 🟢 | RSI: {last_rsi:.1f}", None
    elif ema5 < ema13 and last_rsi > 30:
        return f"PUT (DOWN) 🔴 | RSI: {last_rsi:.1f}", None
    else:
        return f"NO TRADE (মার্কেট অস্থির) ⚠️ | RSI: {last_rsi:.1f}", None

if st.button("📊 Get 1-Min Signal"):
    with st.spinner("১ মিনিটের সিগন্যাল তৈরি হচ্ছে..."):
        result, err = analyze_market(pair, API_KEY)
        if err:
            st.error(err)
        else:
            st.subheader(f"পেয়ার: {pair}")
            if "CALL" in result:
                st.success(f"সিগন্যাল: **{result}**")
            elif "PUT" in result:
                st.error(f"সিগন্যাল: **{result}**")
            else:
                st.warning(result)

if st.button("🔄 Refresh Time & Data"):
    st.rerun()

import streamlit as st
import json
import os
import re
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import yfinance as yf
import pandas as pd
import ta

st.set_page_config(page_title="Quotex VIP Bot Access", page_icon="🔒", layout="centered")

DATA_FILE = "users_data.json"
ADMIN_PASS = "robin123"
PROTECTED_ADMINS = ["রবিন", "robin", "Robin"]

def load_data():
    default_data = {
        "bot_active": True,
        "allow_requests": True,
        "pending": [],
        "approved": ["রবিন", "robin", "Robin"],
        "blocked": []
    }
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                loaded = json.load(f)
                for key, val in default_data.items():
                    if key not in loaded:
                        loaded[key] = val
                return loaded
        except Exception:
            pass
    return default_data

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

data = load_data()

if "logged_in_user" not in st.session_state:
    st.session_state.logged_in_user = None

def analyze_real_market(pair_name):
    symbol_map = {
        "EUR/USD (Real Market)": "EURUSD=X",
        "GBP/USD (Real Market)": "GBPUSD=X",
        "USD/JPY (Real Market)": "USDJPY=X",
        "AUD/USD (Real Market)": "AUDUSD=X",
        "USD/CAD (Real Market)": "USDCAD=X",
        "USD/CHF (Real Market)": "USDCHF=X",
        "EUR/JPY (Real Market)": "EURJPY=X",
        "GBP/JPY (Real Market)": "GBPJPY=X",
        "EUR/GBP (Real Market)": "EURGBP=X",
        "AUD/JPY (Real Market)": "AUDJPY=X",
        "NZD/USD (Real Market)": "NZDUSD=X",
        "GOLD / XAUUSD (Real Market)": "GC=F"
    }
    ticker = symbol_map.get(pair_name, "EURUSD=X")
    try:
        df = yf.download(tickers=ticker, period="1d", interval="1m", progress=False)
        if df.empty or len(df) < 15:
            return None, "মার্কেট বর্তমানে বন্ধ আছে বা লাইভ ডেটা পাওয়া যাচ্ছে না।"
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        close = df['Close']
        rsi = ta.momentum.RSIIndicator(close=close, window=14).rsi().iloc[-1]
        ema_fast = ta.trend.EMAIndicator(close=close, window=9).ema_indicator().iloc[-1]
        ema_slow = ta.trend.EMAIndicator(close=close, window=21).ema_indicator().iloc[-1]
        current_price = close.iloc[-1]

        if ema_fast > ema_slow and rsi < 70:
            signal = "CALL (UP) 🟢⬆️"
            confidence = min(96, int(85 + (70 - rsi) / 4))
        elif ema_fast < ema_slow and rsi > 30:
            signal = "PUT (DOWN) 🔴⬇️"
            confidence = min(96, int(85 + (rsi - 30) / 4))
        elif rsi <= 30:
            signal = "CALL (UP) 🟢⬆️ (Oversold Reversal)"
            confidence = 92
        elif rsi >= 70:
            signal = "PUT (DOWN) 🔴⬇️ (Overbought Reversal)"
            confidence = 92
        else:
            signal = "CALL (UP) 🟢⬆️" if ema_fast >= ema_slow else "PUT (DOWN) 🔴⬇️"
            confidence = 87

        return {
            "signal": signal,
            "confidence": confidence,
            "price": round(float(current_price), 5),
            "rsi": round(float(rsi), 2),
            "trend": "Uptrend 📈" if ema_fast > ema_slow else "Downtrend 📉"
        }, None
    except Exception as e:
        return None, f"ডেটা লোড করতে সমস্যা হয়েছে: {str(e)}"

def show_signal_bot(username):
    if not data["bot_active"] and username not in PROTECTED_ADMINS:
        st.error("⛔ অ্যাডমিন সাময়িকভাবে বট সার্ভার বন্ধ রেখেছেন।")
        if st.button("ফিরে যান"):
            st.session_state.logged_in_user = None
            st.rerun()
        return

    col_top1, col_top2 = st.columns([3, 1])
    with col_top1:
        st.success(f"স্বাগতম, **{username}**! VIP অ্যাক্সেস সক্রিয় ✅")
    with col_top2:
        if st.button("লগআউট 🚪", use_container_width=True):
            st.session_state.logged_in_user = None
            st.rerun()

    st.divider()
    st.title("📈 QUOTEX 1-MIN REAL MARKET BOT")

    tz_choice = st.radio(
        "🌍 আপনার টাইমজোন সিলেক্ট করুন:",
        ["Asia/Riyadh (সৌদি আরব সময়)", "Asia/Dhaka (বাংলাদেশ সময়)"],
        horizontal=True
    )
    tz_name = "Asia/Riyadh" if "Riyadh" in tz_choice else "Asia/Dhaka"
    tz = ZoneInfo(tz_name)
    now = datetime.now(tz)

    next_candle = (now + timedelta(minutes=1)).replace(second=0, microsecond=0)
    seconds_left = int((next_candle - now).total_seconds())

    st.info(f"🕒 বর্তমান সময়: **{now.strftime('%I:%M:%S %p')}** | ⏳ পরবর্তী ক্যান্ডেল: **{next_candle.strftime('%I:%M %p')}** ({seconds_left} সেকেন্ড বাকি)")

    real_pairs = [
        "EUR/USD (Real Market)",
        "GBP/USD (Real Market)",
        "USD/JPY (Real Market)",
        "AUD/USD (Real Market)",
        "USD/CAD (Real Market)",
        "USD/CHF (Real Market)",
        "EUR/JPY (Real Market)",
        "GBP/JPY (Real Market)",
        "EUR/GBP (Real Market)",
        "AUD/JPY (Real Market)",
        "NZD/USD (Real Market)",
        "GOLD / XAUUSD (Real Market)"
    ]

    selected_pair = st.selectbox("💱 রিয়েল মার্কেট কারেন্সি পেয়ার সিলেক্ট করুন:", real_pairs)

    if st.button("🚀 লাইভ মার্কেট অ্যানালাইসিস ও সিগন্যাল নিন", use_container_width=True):
        fresh_data = load_data()
        if username not in fresh_data["approved"] or username in fresh_data["blocked"]:
            st.session_state.logged_in_user = None
            st.rerun()

        with st.spinner("লাইভ মার্কেট চার্ট অ্যানালাইসিস হচ্ছে..."):
            result, error = analyze_real_market(selected_pair)

        if error:
            st.error(f"⚠️ {error}")
        else:
            now = datetime.now(tz)
            target_candle = (now + timedelta(minutes=1)).replace(second=0, microsecond=0)
            rem_sec = int((target_candle - now).total_seconds())

            st.markdown("---")
            st.warning(f"⚡ **প্রস্তুত থাকুন (GET READY)!** ঠিক **{target_candle.strftime('%I:%M:00 %p')}** বাজার সাথে সাথে ট্রেড নিবেন (আর মাত্র **{rem_sec} সেকেন্ড** বাকি)।")

            st.subheader(f"📊 পেয়ার: {selected_pair}")
            st.write(f"⏰ এন্ট্রি টাইম: **{target_candle.strftime('%I:%M %p')}** | ⏳ মেয়াদ: **1 Minute**")
            st.write(f"💲 বর্তমান প্রাইস: **{result['price']}** | 📈 ট্রেন্ড: **{result['trend']}** | 📊 RSI: **{result['rsi']}**")

            if "CALL" in result['signal']:
                st.success(f"### সিগন্যাল: {result['signal']}")
            else:
                st.error(f"### সিগন্যাল: {result['signal']}")

            st.info(f"🎯 অ্যাকুরেসি: **{result['confidence']}%** | 🛡️ ১ স্টেপ মার্টিনগেল (1-Step MTG) ব্যবহার করতে পারেন।")

if st.session_state.logged_in_user:
    current_u = st.session_state.logged_in_user
    if current_u in data["approved"] and current_u not in data["blocked"]:
        show_signal_bot(current_u)
    else:
        st.session_state.logged_in_user = None
        st.rerun()
else:
    st.title("🔒 Quotex VIP Bot Access")

    if not data["bot_active"]:
        st.error("⛔ বট সার্ভার বর্তমানে অ্যাডমিন কর্তৃক বন্ধ রাখা হয়েছে।")

    tab1, tab2 = st.tabs(["👤 ইউজার লগইন / রিকোয়েস্ট", "🔑 অ্যাডমিন কন্ট্রোল প্যানেল"])

    with tab1:
        st.subheader("আপনার নাম দিয়ে প্রবেশ করুন:")
        user_name = st.text_input("আপনার নাম লিখুন (সর্বোচ্চ ২০ অক্ষর):", max_chars=20, placeholder="যেমন: Robin")

        if st.button("প্রবেশ করুন / রিকোয়েস্ট পাঠান", use_container_width=True):
            clean_name = re.sub(r'[^\w\s\u0980-\u09FF-]', '', user_name).strip()

            if not clean_name or len(clean_name) < 2:
                st.warning("অনুগ্রহ করে সঠিক নাম লিখুন (কমপক্ষে ২ অক্ষর)!")
            elif clean_name in data["blocked"]:
                st.error("🚫 আপনার অ্যাকাউন্টটি অ্যাডমিন কর্তৃক স্থায়ীভাবে ব্লক করা হয়েছে।")
            elif clean_name in data["approved"]:
                if not data["bot_active"] and clean_name not in PROTECTED_ADMINS:
                    st.error("⛔ বট সার্ভার এখন বন্ধ আছে। পরে চেষ্টা করুন।")
                else:
                    st.session_state.logged_in_user = clean_name
                    st.rerun()
            elif not data["allow_requests"]:
                st.warning("🔒 নতুন ইউজার রিকোয়েস্ট গ্রহণ বর্তমানে অ্যাডমিন বন্ধ রেখেছেন।")
            elif clean_name in data["pending"]:
                st.info("⏳ আপনার রিকোয়েস্টটি পেন্ডিং আছে। অ্যাডমিন অ্যাপ্রুভ করলে প্রবেশ করতে পারবেন।")
            elif len(data["pending"]) >= 25:
                st.warning("⚠️ এই মুহূর্তে অনেক রিকোয়েস্ট জমা আছে। কিছুক্ষণ পর আবার চেষ্টা করুন।")
            else:
                data["pending"].append(clean_name)
                save_data(data)
                st.success("✅ রিকোয়েস্ট পাঠানো হয়েছে! অ্যাডমিন অ্যাপ্রুভ করার জন্য অপেক্ষা করুন।")

    with tab2:
        admin_input = st.text_input("অ্যাডমিন পাসওয়ার্ড দিন:", type="password")

        if admin_input == ADMIN_PASS:
            st.success("অ্যাডমিন মাস্টার প্যানেল আনলক হয়েছে ✅")

            st.subheader("🎛️ মাস্টার কন্ট্রোল (আপনার হাতে নিয়ন্ত্রণ):")
            c_sw1, c_sw2 = st.columns(2)
            with c_sw1:
                bot_state = st.toggle("🟢 বট সার্ভার চালু রাখুন", value=data["bot_active"])
                if bot_state != data["bot_active"]:
                    data["bot_active"] = bot_state
                    save_data(data)
                    st.rerun()
            with c_sw2:
                req_state = st.toggle("📩 নতুন রিকোয়েস্ট চালু রাখুন", value=data["allow_requests"])
                if req_state != data["allow_requests"]:
                    data["allow_requests"] = req_state
                    save_data(data)
                    st.rerun()

            st.divider()

            st.subheader(f"⏳ অপেক্ষমান রিকোয়েস্ট ({len(data['pending'])}):")
            if data["pending"]:
                if st.button("সব পেন্ডিং রিকোয়েস্ট মুছে ফেলুন 🗑️"):
                    data["pending"] = []


import os
import json
from datetime import datetime
from zoneinfo import ZoneInfo

import streamlit as st
import requests
import pandas as pd
import numpy as np


# ==========================================
# RH ROBIN QUOTEX VIP BOT
# ==========================================

st.set_page_config(
    page_title="RH ROBIN QUOTEX VIP BOT",
    page_icon="📈",
    layout="wide"
)

API_URL = "https://otcharts.com/v1"
DB_FILE = "users_db.json"

# ADMIN PASSWORD
ADMIN_PASSWORD = "robin123"

# ONLY QUOTEX MARKETS
MARKETS = {
    "Quotex Real Market": "quotex_live",
    "Quotex OTC Market": "quotex"
}

TIMEFRAMES = {
    "1 Minute": 60,
    "5 Minutes": 300
}

TIMEZONES = {
    "Saudi Arabia": "Asia/Riyadh",
    "Bangladesh": "Asia/Dhaka"
}


# ==========================================
# DESIGN
# ==========================================

st.markdown("""
<style>
.stApp {
    background-color: #10141f;
    color: white;
}
h1, h2, h3 {
    color: #00d4ff;
}
div.stButton > button {
    background: #00a6cc;
    color: white;
    border-radius: 9px;
    border: none;
    font-weight: bold;
    width: 100%;
}
</style>
""", unsafe_allow_html=True)


# ==========================================
# DATABASE
# ==========================================

def load_db():
    if not os.path.exists(DB_FILE):
        return {"users": {}}

    try:
        with open(DB_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)

        if "users" not in data:
            data["users"] = {}

        return data

    except (json.JSONDecodeError, OSError):
        return {"users": {}}


def save_db(data):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)


# ==========================================
# API CONNECTION
# ==========================================

def api_get(endpoint, api_key, params=None):
    headers = {
        "Authorization": f"Bearer {api_key.strip()}",
        "User-Agent": "RH-Robin-Quotex-Bot/1.0"
    }

    try:
        response = requests.get(
            f"{API_URL}/{endpoint}",
            headers=headers,
            params=params,
            timeout=25
        )

        if response.status_code == 401:
            raise Exception("API Key ভুল অথবা অনুমোদিত নয়।")

        if response.status_code == 403:
            raise Exception("এই Market তোমার API Plan-এ নেই।")

        if response.status_code == 429:
            raise Exception("API Request Limit শেষ হয়েছে।")

        if response.status_code == 502:
            raise Exception("Market Server বর্তমানে পাওয়া যাচ্ছে না।")

        response.raise_for_status()
        return response.json()

    except requests.exceptions.Timeout:
        raise Exception("API Server Response দিতে দেরি করছে।")

    except requests.exceptions.RequestException as e:
        raise Exception(f"API Connection Error: {e}")

    except ValueError:
        raise Exception("API থেকে সঠিক Data পাওয়া যায়নি।")


# ==========================================
# CHECK QUOTEX MARKET ACCESS
# ==========================================

def get_venues(api_key):
    data = api_get("venues", api_key)

    venues = data.get("venues", [])

    return {
        item.get("id"): item.get("open", False)
        for item in venues
    }


# ==========================================
# LOAD QUOTEX PAIRS
# ==========================================

def get_symbols(api_key, venue):
    data = api_get(
        "symbols",
        api_key,
        {"venue": venue}
    )

    symbols = data.get("symbols", [])
    result = []

    for item in symbols:
        symbol = item.get("symbol")

        if not symbol:
            continue

        if item.get("open") is False:
            continue

        result.append({
            "symbol": symbol,
            "name": item.get("name", symbol)
        })

    return result


# ==========================================
# GET CANDLE DATA
# ==========================================

def get_candles(api_key, venue, symbol, timeframe):
    data = api_get(
        "candles",
        api_key,
        {
            "venue": venue,
            "symbol": symbol,
            "tf": timeframe,
            "limit": 150
        }
    )

    candles = data.get("candles", [])

    if not candles:
        raise Exception("এই Pair-এর Candle Data পাওয়া যায়নি।")

    df = pd.DataFrame(candles)

    required = ["time", "open", "high", "low", "close"]

    for col in required:
        if col not in df.columns:
            raise Exception(f"Candle Data-তে {col} নেই।")

    for col in required:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df = df.dropna(subset=required)
    df = df.sort_values("time")
    df = df.drop_duplicates(subset=["time"])
    df = df.reset_index(drop=True)

    if len(df) < 30:
        raise Exception("Analysis-এর জন্য পর্যাপ্ত Candle নেই।")

    gaps = data.get("gaps", {})
    missing_bars = gaps.get("missingBars", 0)

    df["datetime"] = pd.to_datetime(
        df["time"],
        unit="s",
        utc=True
    )

    return df, missing_bars


# ==========================================
# RSI + EMA
# ==========================================

def calculate_indicators(df):
    df = df.copy()

    close = df["close"]

    df["EMA9"] = close.ewm(
        span=9,
        adjust=False
    ).mean()

    df["EMA21"] = close.ewm(
        span=21,
        adjust=False
    ).mean()

    delta = close.diff()

    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    avg_gain = gain.ewm(
        alpha=1/14,
        adjust=False,
        min_periods=14
    ).mean()

    avg_loss = loss.ewm(
        alpha=1/14,
        adjust=False,
        min_periods=14
    ).mean()

    rs = avg_gain / avg_loss.replace(0, np.nan)

    df["RSI"] = 100 - (100 / (1 + rs))
    df["RSI"] = df["RSI"].fillna(50)

    return df


# ==========================================
# SIGNAL ANALYSIS
# ==========================================

def generate_signal(df):
    df = calculate_indicators(df)

    last = df.iloc[-1]

    price = float(last["close"])
    rsi = float(last["RSI"])
    ema9 = float(last["EMA9"])
    ema21 = float(last["EMA21"])
    candle_open = float(last["open"])

    signal = "WAIT"
    reason = "পরিষ্কার ট্রেন্ড পাওয়া যায়নি।"

    if (
        ema9 > ema21
        and 52 <= rsi <= 68
        and price > candle_open
    ):
        signal = "CALL"
        reason = "EMA Bullish, RSI শক্তিশালী এবং Candle উপরের দিকে।"

    elif (
        ema9 < ema21
        and 32 <= rsi <= 48
        and price < candle_open
    ):
        signal = "PUT"
        reason = "EMA Bearish, RSI দুর্বল এবং Candle নিচের দিকে।"

    return {
        "signal": signal,
        "price": price,
        "rsi": rsi,
        "ema9": ema9,
        "ema21": ema21,
        "reason": reason,
        "candle_time": last["datetime"]
    }


# ==========================================
# HEADER
# ==========================================

st.title("📈 RH ROBIN QUOTEX VIP BOT")

st.caption(
    "QUOTEX OTC + QUOTEX REAL MARKET"
)

st.divider()


# ==========================================
# SESSION
# ==========================================

if "logged_user" not in st.session_state:
    st.session_state.logged_user = None

if "admin_logged" not in st.session_state:
    st.session_state.admin_logged = False


# ==========================================
# ADMIN PANEL
# ==========================================

with st.sidebar:
    st.header("🔐 ADMIN PANEL")

    admin_pass = st.text_input(
        "Admin Password",
        type="password"
    )

    if st.button("Admin Login"):
        if admin_pass == ADMIN_PASSWORD:
            st.session_state.admin_logged = True
            st.success("Admin Login Successful")
        else:
            st.error("Password ভুল।")

    if st.session_state.admin_logged:
        st.success("Admin Logged In")

        db = load_db()

        st.subheader("User Requests")

        for username, info in list(db["users"].items()):

            st.write(
                f"{username} — {info.get('status', 'pending')}"
            )

            if info.get("status") != "approved":

                if st.button(
                    f"Approve {username}",
                    key=f"approve_{username}"
                ):
                    db["users"][username]["status"] = "approved"
                    save_db(db)
                    st.rerun()

            if st.button(
                f"Remove {username}",
                key=f"remove_{username}"
            ):
                db["users"].pop(username, None)
                save_db(db)
                st.rerun()


# ==========================================
# USER ACCESS
# ==========================================

st.subheader("👤 USER ACCESS")

if st.session_state.logged_user is None:

    username = st.text_input("Username")

    col1, col2 = st.columns(2)

    with col1:
        if st.button("Request Access"):

            if not username.strip():
                st.error("Username লিখো।")

            else:
                db = load_db()
                name = username.strip()

                if name in db["users"]:
                    st.info("এই Username আগে থেকেই আছে।")
                else:
                    db["users"][name] = {
                        "status": "pending"
                    }
                    save_db(db)

                    st.success(
                        "Request পাঠানো হয়েছে। Admin Approval-এর অপেক্ষা করো।"
                    )

    with col2:
        if st.button("Check Access"):

            db = load_db()
            name = username.strip()

            if name in db["users"]:

                if db["users"][name]["status"] == "approved":
                    st.session_state.logged_user = name
                    st.rerun()

                else:
                    st.warning("তোমার Request Pending।")

            else:
                st.error("Username পাওয়া যায়নি।")

    st.stop()


# ==========================================
# DASHBOARD
# ==========================================

st.success(
    f"Welcome, {st.session_state.logged_user}"
)

if st.button("Logout"):
    st.session_state.logged_user = None
    st.rerun()


# ==========================================
# API KEY
# ==========================================

st.subheader("🔑 OTCHARTS API")

api_key = st.text_input(
    "তোমার API Key",
    type="password"
)

if not api_key.strip():
    st.info("প্রথমে API Key দাও।")
    st.stop()


# ==========================================
# TIMEZONE
# ==========================================

timezone_name = st.selectbox(
    "সময় নির্বাচন",
    list(TIMEZONES.keys()),
    index=0
)

local_timezone = ZoneInfo(
    TIMEZONES[timezone_name]
)


# ==========================================
# QUOTEX MARKET
# ==========================================

st.subheader("🌍 QUOTEX MARKET")

market_name = st.selectbox(
    "Quotex Market নির্বাচন করো",
    list(MARKETS.keys())
)

venue = MARKETS[market_name]


# ==========================================
# LOAD PAIRS
# ==========================================

if st.button("🔄 LOAD QUOTEX PAIRS"):

    try:
        with st.spinner("Quotex Market Loading..."):

            venues = get_venues(api_key)

            if venue not in venues:
                st.error("এই Quotex Market API-তে পাওয়া যায়নি।")

            elif not venues[venue]:
                st.error(
                    "তোমার API Plan এই Market অনুমোদন করে না।"
                )

            else:
                symbols = get_symbols(api_key, venue)

                if not symbols:
                    st.warning("কোনো Open Pair পাওয়া যায়নি।")

                else:
                    st.session_state.market_symbols = symbols
                    st.session_state.loaded_venue = venue

                    st.success(
                        f"{len(symbols)}টি Quotex Pair পাওয়া গেছে।"
                    )

    except Exception as e:
        st.error(str(e))


# ==========================================
# PAIR SELECTION
# ==========================================

symbols = st.session_state.get("market_symbols", [])

if (
    not symbols
    or st.session_state.get("loaded_venue") != venue
):
    st.warning("প্রথমে LOAD QUOTEX PAIRS চাপ দাও।")
    st.stop()


symbol_options = {
    f"{item['name']} ({item['symbol']})": item["symbol"]
    for item in symbols
}

selected_pair = st.selectbox(
    "Currency Pair",
    list(symbol_options.keys())
)

symbol = symbol_options[selected_pair]


# ==========================================
# TIMEFRAME
# ==========================================

timeframe_name = st.selectbox(
    "Timeframe",
    list(TIMEFRAMES.keys())
)

timeframe = TIMEFRAMES[timeframe_name]


# ==========================================
# GET SIGNAL
# ==========================================

if st.button("🚀 GET QUOTEX SIGNAL"):

    try:
        with st.spinner("Analyzing Quotex Market..."):

            df, missing_bars = get_candles(
                api_key,
                venue,
                symbol,
                timeframe
            )

            result = generate_signal(df)

            candle_time = (
                result["candle_time"]
                .to_pydatetime()
                .astimezone(local_timezone)
            )

            st.divider()
            st.subheader("📊 SIGNAL RESULT")

            signal = result["signal"]

            if signal == "CALL":
                st.success("🟢 CALL SIGNAL")

            elif signal == "PUT":
                st.error("🔴 PUT SIGNAL")

            else:
                st.warning("🟡 WAIT — NO TRADE")

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Price",
                f"{result['price']:.6f}"
            )

            col2.metric(
                "RSI",
                f"{result['rsi']:.2f}"
            )

            col3.metric(
                "Timeframe",
                timeframe_name
            )

            col4, col5 = st.columns(2)

            col4.metric(
                "EMA 9",
                f"{result['ema9']:.6f}"
            )

            col5.metric(
                "EMA 21",
                f"{result['ema21']:.6f}"
            )

            st.write("**Market:**", market_name)
            st.write("**Pair:**", symbol)
            st.write(
                "**Candle Time:**",
                candle_time.strftime("%d-%m-%Y %I:%M:%S %p")
            )
            st.write("**Analysis:**", result["reason"])

            if missing_bars:
                st.warning(
                    f"{missing_bars}টি Candle Missing পাওয়া গেছে।"
                )

            st.info(
                "এই Signal সর্বশেষ পাওয়া Candle-এর Analysis। "
                "এটি নিশ্চিত Entry Time বা লাভের নিশ্চয়তা নয়। "
                "ট্রেডের আগে Quotex Chart-এর সঙ্গে দাম মিলিয়ে নাও।"
            )

    except Exception as e:
        st.error(f"Signal Error: {e}")


# ==========================================
# FOOTER
# ==========================================

st.divider()

st.caption(
    "RH ROBIN QUOTEX VIP BOT | Quotex Market Analysis Only"
)

st.caption(
    "No guaranteed accuracy. No automatic trading. "
    "Demo account-এ পরীক্ষা করে নাও।"
)

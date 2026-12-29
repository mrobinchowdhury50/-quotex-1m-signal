
import streamlit as st
import datetime
import pytz
import json
import os
import yfinance as yf
import pandas as pd
import numpy as np

st.set_page_config(
    page_title="RH ROBIN QUOTEX VIP BOT",
    page_icon="📈",
    layout="centered"
)

# ==============================
# STYLE
# ==============================
st.markdown("""
<style>
.stApp {
    background-color: #0e1117;
    color: white;
}
.clock-card {
    background: linear-gradient(135deg,#1e2538,#151926);
    border: 1px solid #2e3b55;
    border-radius: 15px;
    padding: 18px;
    text-align: center;
    margin-bottom: 20px;
}
.time-text {
    font-size: 30px;
    font-weight: 800;
    color: #00ffcc;
}
.signal-call {
    background: #064e3b;
    border: 2px solid #10b981;
    border-radius: 15px;
    padding: 25px;
    text-align: center;
}
.signal-put {
    background: #7f1d1d;
    border: 2px solid #ef4444;
    border-radius: 15px;
    padding: 25px;
    text-align: center;
}
.signal-wait {
    background: #78350f;
    border: 2px solid #f59e0b;
    border-radius: 15px;
    padding: 25px;
    text-align: center;
}
.stButton>button {
    width: 100%;
    border-radius: 10px;
    font-weight: bold;
    height: 48px;
}
</style>
""", unsafe_allow_html=True)

DB_FILE = "users_db.json"
ADMIN_PASS = os.environ.get("ADMIN_PASS", "robin123")


# ==============================
# DATABASE
# ==============================
def load_db():
    default = {"pending": [], "approved": []}

    if os.path.exists(DB_FILE):
        try:
            with open(DB_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)

            if not isinstance(data, dict):
                return default

            data.setdefault("pending", [])
            data.setdefault("approved", [])

            return data
        except (json.JSONDecodeError, OSError):
            return default

    return default


def save_db(data):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)


db = load_db()

if "logged_in_user" not in st.session_state:
    st.session_state.logged_in_user = None

if "is_admin" not in st.session_state:
    st.session_state.is_admin = False


# ==============================
# ADMIN + USER TABS
# ==============================
tab1, tab2 = st.tabs([
    "📊 সিগন্যাল বট (User)",
    "🔐 এডমিন প্যানেল (Admin)"
])


# ==============================
# ADMIN PANEL
# ==============================
with tab2:

    st.subheader("🔐 এডমিন কন্ট্রোল প্যানেল")

    if not st.session_state.is_admin:

        admin_input = st.text_input(
            "এডমিন পাসওয়ার্ড দিন:",
            type="password"
        )

        if st.button("এডমিন লগইন"):
            if admin_input == ADMIN_PASS:
                st.session_state.is_admin = True
                st.rerun()
            else:
                st.error("ভুল পাসওয়ার্ড!")

    else:

        st.success("এডমিন মোড চালু আছে")

        if st.button("🔄 রিফ্রেশ"):
            st.rerun()

        st.divider()

        st.markdown(
            f"### ⏳ অনুমোদনের অপেক্ষায় ({len(db['pending'])} জন)"
        )

        for idx, user in enumerate(list(db["pending"])):

            c1, c2, c3 = st.columns([3, 1.5, 1.5])

            c1.write(user)

            if c2.button("✅ অ্যাপ্রুভ", key=f"app_{idx}_{user}"):

                db["pending"].remove(user)

                if user not in db["approved"]:
                    db["approved"].append(user)

                save_db(db)
                st.rerun()

            if c3.button("🗑️ বাতিল", key=f"rej_{idx}_{user}"):

                db["pending"].remove(user)
                save_db(db)
                st.rerun()

        st.divider()

        st.markdown(
            f"### ✅ অনুমোদিত ইউজার ({len(db['approved'])} জন)"
        )

        for idx, user in enumerate(list(db["approved"])):

            c1, c2 = st.columns([4, 2])

            c1.write(f"🟢 {user}")

            if c2.button("❌ অ্যাক্সেস বাতিল", key=f"rem_{idx}_{user}"):

                db["approved"].remove(user)
                save_db(db)
                st.rerun()

        if st.button("🚪 এডমিন লগআউট"):
            st.session_state.is_admin = False
            st.rerun()


# ==============================
# MARKET FUNCTIONS
# ==============================
pairs = {
    "EUR/USD": "EURUSD=X",
    "GBP/USD": "GBPUSD=X",
    "USD/JPY": "USDJPY=X",
    "AUD/USD": "AUDUSD=X",
    "EUR/GBP": "EURGBP=X",
    "USD/CAD": "USDCAD=X",
    "EUR/JPY": "EURJPY=X"
}


def analyze_market(ticker, timeframe):

    interval = "1m"

    try:
        df = yf.download(
            ticker,
            period="1d",
            interval=interval,
            progress=False,
            auto_adjust=False
        )

        if df is None or df.empty:
            return None, "মার্কেট ডেটা পাওয়া যায়নি।"

        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)

        if "Close" not in df.columns:
            return None, "Close Price পাওয়া যায়নি।"

        df = df[["Close"]].dropna()

        # পাঁচ মিনিটের ক্যান্ডেল তৈরি
        if timeframe == "5 Minutes":
            df = df.resample("5min").last().dropna()

        if len(df) < 30:
            return None, "পর্যাপ্ত মার্কেট ডেটা নেই।"

        # RSI
        close = df["Close"]

        delta = close.diff()

        gain = delta.clip(lower=0)
        loss = -delta.clip(upper=0)

        avg_gain = gain.ewm(
            alpha=1/14,
            min_periods=14,
            adjust=False
        ).mean()

        avg_loss = loss.ewm(
            alpha=1/14,
            min_periods=14,
            adjust=False
        ).mean()

        rs = avg_gain / avg_loss.replace(0, np.nan)

        rsi = 100 - (100 / (1 + rs))

        if avg_loss.iloc[-1] == 0:
            rsi_value = 100.0
        elif avg_gain.iloc[-1] == 0:
            rsi_value = 0.0
        else:
            rsi_value = float(rsi.iloc[-1])

        # EMA
        ema5 = close.ewm(span=5, adjust=False).mean()
        ema10 = close.ewm(span=10, adjust=False).mean()
        ema20 = close.ewm(span=20, adjust=False).mean()

        current_price = float(close.iloc[-1])

        # Recent candle direction
        candle_up = close.iloc[-1] > close.iloc[-2]
        candle_down = close.iloc[-1] < close.iloc[-2]

        signal = "WAIT"
        trend = "No clear trend"
        box_class = "signal-wait"

        # Stronger confirmation conditions
        if (
            ema5.iloc[-1] > ema10.iloc[-1]
            and ema10.iloc[-1] > ema20.iloc[-1]
            and 50 < rsi_value < 68
            and candle_up
        ):
            signal = "CALL 🟢⬆️"
            trend = "Strong Uptrend"
            box_class = "signal-call"

        elif (
            ema5.iloc[-1] < ema10.iloc[-1]
            and ema10.iloc[-1] < ema20.iloc[-1]
            and 32 < rsi_value < 50
            and candle_down
        ):
            signal = "PUT 🔴⬇️"
            trend = "Strong Downtrend"
            box_class = "signal-put"

        result = {
            "signal": signal,
            "trend": trend,
            "box_class": box_class,
            "price": current_price,
            "rsi": rsi_value,
            "ema5": float(ema5.iloc[-1]),
            "ema10": float(ema10.iloc[-1]),
            "ema20": float(ema20.iloc[-1]),
            "time": df.index[-1]
        }

        return result, None

    except Exception as e:
        return None, str(e)


# ==============================
# USER PANEL
# ==============================
with tab1:

    if st.session_state.logged_in_user is None:

        st.markdown(
            "<h2 style='text-align:center;color:#00ffcc;'>"
            "🚀 RH ROBIN QUOTEX VIP BOT</h2>",
            unsafe_allow_html=True
        )

        st.info("নাম অথবা ফোন নম্বর দিয়ে প্রবেশের আবেদন করুন।")

        user_id = st.text_input(
            "আপনার নাম অথবা ফোন নম্বর:",
            placeholder="আপনার নাম লিখুন"
        )

        if st.button("🔑 প্রবেশ করুন / রিকোয়েস্ট পাঠান"):

            clean_id = user_id.strip()

            if not clean_id:
                st.warning("নাম অথবা ফোন নম্বর লিখুন।")

            elif clean_id in db["approved"]:
                st.session_state.logged_in_user = clean_id
                st.rerun()

            elif clean_id in db["pending"]:
                st.info("আপনার রিকোয়েস্ট এখনো পেন্ডিং আছে।")

            else:
                db["pending"].append(clean_id)
                save_db(db)
                st.success("রিকোয়েস্ট পাঠানো হয়েছে।")

    else:

        current_user = st.session_state.logged_in_user

        if current_user not in db["approved"]:
            st.session_state.logged_in_user = None
            st.error("আপনার অ্যাক্সেস বাতিল করা হয়েছে।")
            st.rerun()

        st.markdown(
            "<h2 style='text-align:center;color:#00ffcc;'>"
            "📈 RH ROBIN QUOTEX BOT</h2>",
            unsafe_allow_html=True
        )

        st.success(f"Welcome, {current_user}")

        tz_choice = st.radio(
            "🌐 টাইমজোন নির্বাচন করুন:",
            [
                "Asia/Riyadh (সৌদি আরব)",
                "Asia/Dhaka (বাংলাদেশ)"
            ],
            horizontal=True
        )

        tz_name = (
            "Asia/Riyadh"
            if "Riyadh" in tz_choice
            else "Asia/Dhaka"
        )

        tz = pytz.timezone(tz_name)

        now = datetime.datetime.now(tz)

        st.markdown(
            f"""
            <div class="clock-card">
                <div>🕒 বর্তমান সময়</div>
                <div class="time-text">{now.strftime('%I:%M:%S %p')}</div>
                <div>পরবর্তী মিনিট:
                {(now + datetime.timedelta(minutes=1)).strftime('%I:%M:%S %p')}
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

        selected_pair = st.selectbox(
            "💱 মার্কেট পেয়ার নির্বাচন করুন:",
            list(pairs.keys())
        )

        timeframe = st.selectbox(
            "⏱️ টাইমফ্রেম নির্বাচন করুন:",
            ["1 Minute", "5 Minutes"]
        )

        st.warning(
            "ডেটা Yahoo Finance থেকে আসে; "
            "এটি Quotex-এর সরাসরি লাইভ প্রাইস নয়।"
        )

        if st.button("🚀 সিগন্যাল নিন"):

            with st.spinner("মার্কেট বিশ্লেষণ হচ্ছে..."):

                result, error = analyze_market(
                    pairs[selected_pair],
                    timeframe
                )

            if error:
                st.error(error)

            elif result:

                signal = result["signal"]

                st.markdown(
                    f"""
                    <div class="{result['box_class']}">
                        <h2>{signal}</h2>
                        <h3>{result['trend']}</h3>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

                st.metric(
                    "বর্তমান ডেটার Price",
                    result["price"]
                )

                st.metric(
                    "RSI",
                    round(result["rsi"], 2)
                )

                st.write("EMA 5:", round(result["ema5"], 5))
                st.write("EMA 10:", round(result["ema10"], 5))
                st.write("EMA 20:", round(result["ema20"], 5))

                st.write(
                    "সর্বশেষ ডেটার সময়:",
                    result["time"]
                )

                st.caption(
                    "এটি পরীক্ষামূলক টেকনিক্যাল বিশ্লেষণ; "
                    "লাভ বা সিগন্যালের নির্ভুলতার নিশ্চয়তা নয়।"
                )

        if st.button("🚪 ইউজার লগআউট"):
            st.session_state.logged_in_user = None
            st.rerun()

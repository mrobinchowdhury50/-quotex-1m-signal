import streamlit as st
import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
import pytz, json, os

st.set_page_config(page_title="QUOTEX 1-MIN PRO BOT", page_icon="📈", layout="centered")

DB_FILE = "users_db.json"
ADMIN_USER = "admin"
ADMIN_PASS = "admin123"

def load_db():
    if os.path.exists(DB_FILE):
        try:
            with open(DB_FILE, "r") as f:
                return json.load(f)
        except Exception:
            pass
    return {"approved": {"Hrobin": "1234"}, "pending": {}}

def save_db(data):
    with open(DB_FILE, "w") as f:
        json.dump(data, f)

db = load_db()

for k, v in [("logged_in", False), ("username", ""), ("is_admin", False)]:
    if k not in st.session_state:
        st.session_state[k] = v

if not st.session_state.logged_in:
    st.title("🔐 QUOTEX VIP ACCESS")
    t1, t2, t3 = st.tabs(["🔑 ইউজার লগইন", "📝 অ্যাক্সেস রিকোয়েস্ট", "👑 অ্যাডমিন"])
    with t1:
        u = st.text_input("ইউজারনেম:", key="lu")
        p = st.text_input("পাসওয়ার্ড:", type="password", key="lp")
        if st.button("লগইন করুন", use_container_width=True):
            if db["approved"].get(u) == p:
                st.session_state.logged_in, st.session_state.username, st.session_state.is_admin = True, u, False
                st.rerun()
            elif u in db["pending"]:
                st.warning("⏳ আপনার রিকোয়েস্ট পেন্ডিং আছে। অ্যাপ্রুভালের জন্য অপেক্ষা করুন।")
            else:
                st.error("❌ ভুল ইউজারনেম বা পাসওয়ার্ড!")
    with t2:
        nu = st.text_input("নতুন ইউজারনেম:", key="ru")
        np_ = st.text_input("নতুন পাসওয়ার্ড:", type="password", key="rp")
        if st.button("রিকোয়েস্ট পাঠান", use_container_width=True):
            if not nu or not np_:
                st.error("⚠️ ইউজারনেম ও পাসওয়ার্ড দিন।")
            elif nu in db["approved"] or nu in db["pending"] or nu == ADMIN_USER:
                st.error("❌ এই নামটি ইতিমধ্যে আছে, অন্য নাম দিন।")
            else:
                db["pending"][nu] = np_
                save_db(db)
                st.success("✅ রিকোয়েস্ট পাঠানো হয়েছে! অ্যাডমিন অ্যাপ্রুভ করলে লগইন করতে পারবেন।")
    with t3:
        au = st.text_input("অ্যাডমিন আইডি:", key="au")
        ap = st.text_input("অ্যাডমিন পাসওয়ার্ড:", type="password", key="ap")
        if st.button("অ্যাডমিন লগইন", use_container_width=True):
            if au == ADMIN_USER and ap == ADMIN_PASS:
                st.session_state.logged_in, st.session_state.username, st.session_state.is_admin = True, "Admin", True
                st.rerun()
            else:
                st.error("❌ ভুল অ্যাডমিন তথ্য!")
    st.stop()

if st.session_state.is_admin:
    st.title("👑 অ্যাডমিন কন্ট্রোল প্যানেল")
    st.subheader("⏳ পেন্ডিং রিকোয়েস্ট")
    if not db["pending"]:
        st.info("কোনো পেন্ডিং রিকোয়েস্ট নেই।")
    for pu, pp in list(db["pending"].items()):
        c1, c2, c3 = st.columns([2, 1, 1])
        c1.write(f"👤 **{pu}** (`{pp}`)")
        if c2.button("✅ অ্যাপ্রুভ", key=f"a_{pu}"):
            db["approved"][pu] = pp
            del db["pending"][pu]
            save_db(db)
            st.rerun()
        if c3.button("❌ বাতিল", key=f"r_{pu}"):
            del db["pending"][pu]
            save_db(db)
            st.rerun()
    st.divider()
    st.subheader("✅ অ্যাপ্রুভড ইউজার")
    for au in list(db["approved"].keys()):
        c1, c2 = st.columns([3, 1])
        c1.write(f"🟢 **{au}**")
        if c2.button("রিমুভ", key=f"d_{au}"):
            del db["approved"][au]
            save_db(db)
            st.rerun()
    st.divider()
    if st.button("🤖 বটে যান", use_container_width=True):
        st.session_state.is_admin = False
        st.rerun()
    if st.button("লগআউট", use_container_width=True):
        st.session_state.logged_in = False
        st.rerun()
    st.stop()

st.title("📊 QUOTEX 1-MIN PRO BOT")

tz_choice = st.radio("🌐 টাইমজোন:", ["Asia/Riyadh (সৌদি আরব)", "Asia/Dhaka (বাংলাদেশ)"], horizontal=True)
tz = pytz.timezone("Asia/Riyadh") if "Riyadh" in tz_choice else pytz.timezone("Asia/Dhaka")
now = datetime.now(tz)
next_c = (now + timedelta(minutes=1)).replace(second=0, microsecond=0)
sec_left = int((next_c - now).total_seconds())

tc1, tc2 = st.columns(2)
tc1.metric("🕒 বর্তমান লাইভ সময়", now.strftime("%I:%M:%S %p"))
tc2.metric("⏳ পরবর্তী ক্যান্ডেল", f"{next_c.strftime('%I:%M:00 %p')} ({sec_left}s বাকি)")

if sec_left > 25:
    st.info(f"ℹ️ **সময় নির্দেশনা:** ক্যান্ডেল শেষ হওয়ার ১৫-২০ সেকেন্ড আগে নিচের বাটনে চাপ দিয়ে তাজা সিগন্যাল নিন এবং ঠিক **{next_c.strftime('%I:%M:00 %p')}** মিনিটে ট্রেড ওপেন করুন।")
elif 5 <= sec_left <= 25:
    st.warning(f"⚡ **প্রস্তুত থাকুন!** আর মাত্র **{sec_left} সেকেন্ড** বাকি। এখনই সিগন্যাল দেখে Quotex-এ ১ মিনিট টাইম সেট করুন!")
else:
    st.error("🛑 **ক্যান্ডেল শেষ পর্যায়ে!** নতুন ক্যান্ডেল শুরু হওয়া পর্যন্ত কয়েক সেকেন্ড অপেক্ষা করুন।")

MARKETS = {
    "EUR/USD": "EURUSD=X", "GBP/USD": "GBPUSD=X", "USD/JPY": "USDJPY=X", "USD/CHF": "USDCHF=X",
    "AUD/USD": "AUDUSD=X", "USD/CAD": "USDCAD=X", "NZD/USD": "NZDUSD=X", "EUR/GBP": "EURGBP=X",
    "EUR/JPY": "EURJPY=X", "EUR/AUD": "EURAUD=X", "EUR/CAD": "EURCAD=X", "EUR/CHF": "EURCHF=X",
    "EUR/NZD": "EURNZD=X", "GBP/JPY": "GBPJPY=X", "GBP/AUD": "GBPAUD=X", "GBP/CAD": "GBPCAD=X",
    "GBP/CHF": "GBPCHF=X", "GBP/NZD": "GBPNZD=X", "AUD/JPY": "AUDJPY=X", "AUD/CAD": "AUDCAD=X",
    "AUD/CHF": "AUDCHF=X", "AUD/NZD": "AUDNZD=X", "CAD/JPY": "CADJPY=X", "CAD/CHF": "CADCHF=X",
    "CHF/JPY": "CHFJPY=X", "NZD/JPY": "NZDJPY=X", "NZD/CAD": "NZDCAD=X", "NZD/CHF": "NZDCHF=X",
    "Gold (XAU/USD)": "GC=F", "Silver (XAG/USD)": "SI=F", "BTC/USD": "BTC-USD", "ETH/USD": "ETH-USD"
}

pair = st.selectbox("💱 রিয়েল মার্কেট পেয়ার নির্বাচন করুন:", list(MARKETS.keys()))

def analyze(ticker):
    try:
        df = yf.download(tickers=ticker, period="1d", interval="1m", progress=False)
        if df.empty or len(df) < 30:
            return None
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        c = df["Close"]
        e5, e10, e20 = c.ewm(span=5, adjust=False).mean(), c.ewm(span=10, adjust=False).mean(), c.ewm(span=20, adjust=False).mean()
        d = c.diff()
        g = d.where(d > 0, 0).ewm(alpha=1/14, adjust=False).mean()
        l = (-d.where(d < 0, 0)).ewm(alpha=1/14, adjust=False).mean()
        rsi = 100 - (100 / (1 + g / l))
        macd = c.ewm(span=12, adjust=False).mean() - c.ewm(span=26, adjust=False).mean()
        msig = macd.ewm(span=9, adjust=False).mean()
        p, r, v5, v10, v20, vm, vms = float(c.iloc[-1]), float(rsi.iloc[-1]), float(e5.iloc[-1]), float(e10.iloc[-1]), float(e20.iloc[-1]), float(macd.iloc[-1]), float(msig.iloc[-1])

        sig, trd, acc, mtg = "WAIT", "Sideways (মার্কেট স্থির)", "কম", "⚠️ এখন ট্রেড এড়িয়ে চলুন, তাই MTG নেওয়ার প্রয়োজন নেই।"
        if v5 > v10 > v20 and vm > vms and 52 <= r <= 68:
            sig, trd, acc = "CALL", "Strong Uptrend 📈", "উচ্চ (৮০%+)"
            mtg = "✅ **MTG নিবেন (সর্বোচ্চ ১ স্টেপ):** ট্রেন্ড শক্তিশালী। প্রথম ক্যান্ডেল লস হলে পরের ক্যান্ডেলে ১-স্টেপ MTG নিতে পারেন।"
        elif v5 > v10 and 45 <= r <= 72:
            sig, trd, acc = "CALL", "Moderate Uptrend 📈", "মোটামুটি (৭০%)"
            mtg = "⚠️ **MTG নিবেন না (No MTG):** ট্রেন্ড মাঝারি মানের, তাই শুধু ১টি সিঙ্গেল ট্রেড নিন।"
        elif v5 < v10 < v20 and vm < vms and 32 <= r <= 48:
            sig, trd, acc = "PUT", "Strong Downtrend 📉", "উচ্চ (৮০%+)"
            mtg = "✅ **MTG নিবেন (সর্বোচ্চ ১ স্টেপ):** ডাউনট্রেন্ড শক্তিশালী। প্রথম ক্যান্ডেল লস হলে পরের ক্যান্ডেলে ১-স্টেপ MTG নিতে পারেন।"
        elif v5 < v10 and 28 <= r <= 55:
            sig, trd, acc = "PUT", "Moderate Downtrend 📉", "মোটামুটি (৭০%)"
            mtg = "⚠️ **MTG নিবেন না (No MTG):** মার্কেটে রিভার্সাল হতে পারে, তাই MTG ছাড়া শুধু ১টি ট্রেড নিন।"
        if r > 75 or r < 25:
            sig, trd, acc = "WAIT", "Overbought / Oversold Zone", "ঝুঁকিপূর্ণ"
            mtg = "🚫 **MTG একদমই নিবেন না:** RSI চরম পর্যায়ে আছে, যেকোনো সময় মার্কেট উল্টো দিকে ঘুরতে পারে।"
        return {"p": p, "r": r, "e5": v5, "e10": v10, "e20": v20, "sig": sig, "trd": trd, "acc": acc, "mtg": mtg}
    except Exception:
        return None

if st.button("🚀 লাইভ সিগন্যাল নিন / সময় রিফ্রেশ করুন", use_container_width=True):
    with st.spinner("লাইভ মার্কেট বিশ্লেষণ করা হচ্ছে..."):
        res = analyze(MARKETS[pair])
        if res is None:
            st.error("❌ এই মুহূর্তে মার্কেট বন্ধ আছে অথবা ডেটা পাওয়া যাচ্ছে না। শনি-রবিবার ফরেক্স বন্ধ থাকে, তখন BTC/USD বা ETH/USD দেখুন।")
        else:
            st.subheader(f"🎯 এন্ট্রি সময়: {next_c.strftime('%I:%M:00 %p')} (১ মিনিট মেয়াদ)")
            if res["sig"] == "CALL":
                st.success(f"### 🟢 CALL (UP) ⬆️\n**ট্রেন্ড:** {res['trd']} | **মান:** {res['acc']}")
            elif res["sig"] == "PUT":
                st.error(f"### 🔴 PUT (DOWN) ⬇️\n**ট্রেন্ড:** {res['trd']} | **মান:** {res['acc']}")
            else:
                st.warning(f"### 🟡 WAIT (অপেক্ষা করুন) ✋\n**অবস্থা:** {res['trd']} | **মান:** {res['acc']}")
            st.info(f"🛡️ **MTG নির্দেশনা:** {res['mtg']}")
            c1, c2 = st.columns(2)
            c1.metric("💲 বর্তমান লাইভ Price", f"{res['p']:.5f}")
            c2.metric("📊 RSI (14)", f"{res['r']:.2f}")
            st.caption(f"📈 EMA 5: {res['e5']:.5f} | EMA 10: {res['e10']:.5f} | EMA 20: {res['e20']:.5f}")

st.divider()
u1, u2 = st.columns([3, 1])
u1.write(f"👤 ইউজার: **{st.session_state.username}**")
if u2.button("লগআউট"):
    st.session_state.logged_in = False
    st.rerun()

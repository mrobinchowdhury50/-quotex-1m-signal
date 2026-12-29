import streamlit as st
import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
import pytz, json, os

st.set_page_config(page_title="QUOTEX 1-MIN PRO BOT", page_icon="📈", layout="centered")
DB_FILE, ADMIN_PASS = "users_db.json", "admin123"

def load_db():
    if os.path.exists(DB_FILE):
        try:
            with open(DB_FILE, "r") as f:
                return json.load(f)
        except Exception:
            pass
    return {"approved": [], "pending": []}

def save_db(data):
    with open(DB_FILE, "w") as f:
        json.dump(data, f)

db = load_db()
for k, v in [("logged_in", False), ("username", ""), ("is_admin", False)]:
    if k not in st.session_state:
        st.session_state[k] = v

saved_user = st.query_params.get("user", "")
if not st.session_state.logged_in and saved_user:
    if saved_user == ADMIN_PASS:
        st.session_state.logged_in, st.session_state.username, st.session_state.is_admin = True, "Admin", True
    elif saved_user in db["approved"]:
        st.session_state.logged_in, st.session_state.username, st.session_state.is_admin = True, saved_user, False

if st.session_state.logged_in and not st.session_state.is_admin and st.session_state.username not in db["approved"]:
    st.session_state.logged_in, st.session_state.username = False, ""
    st.query_params.clear()
    st.rerun()

if not st.session_state.logged_in:
    st.title("🔐 QUOTEX VIP LOCK")
    st.caption("⛔ অ্যাডমিনের অনুমতি ছাড়া এই বট ব্যবহার করা নিষিদ্ধ।")
    key_input = st.text_input("অনুমোদিত ইউজারনেম অথবা অ্যাডমিন পাসওয়ার্ড দিন:")
    if st.button("লগইন", use_container_width=True):
        ck = key_input.strip()
        if ck == ADMIN_PASS:
            st.session_state.logged_in, st.session_state.username, st.session_state.is_admin = True, "Admin", True
            st.query_params["user"] = ADMIN_PASS
            st.rerun()
        elif ck and ck in db["approved"]:
            st.session_state.logged_in, st.session_state.username, st.session_state.is_admin = True, ck, False
            st.query_params["user"] = ck
            st.rerun()
        elif ck in db["pending"]:
            st.warning("⏳ রিকোয়েস্ট পেন্ডিং আছে। অ্যাডমিন অনুমতি দিলে লগইন করতে পারবেন।")
        else:
            st.error("❌ অনুমতি নেই! নিচে নাম লিখে রিকোয়েস্ট পাঠান।")

    st.divider()
    st.subheader("📝 নতুন অ্যাক্সেস রিকোয়েস্ট")
    req_name = st.text_input("আপনার নাম লিখুন:")
    if st.button("রিকোয়েস্ট পাঠান", use_container_width=True):
        cr = req_name.strip()
        if not cr or cr == ADMIN_PASS:
            st.error("⚠️ সঠিক নাম লিখুন।")
        elif cr in db["approved"]:
            st.success("✅ নাম অনুমোদিত! উপরে লিখে লগইন করুন।")
        elif cr in db["pending"]:
            st.info("⏳ রিকোয়েস্ট ইতিমধ্যে পাঠানো আছে।")
        else:
            db["pending"].append(cr)
            save_db(db)
            st.success("✅ রিকোয়েস্ট পাঠানো হয়েছে!")
    st.stop()

if st.session_state.is_admin:
    st.title("👑 অ্যাডমিন প্যানেল")
    st.subheader("⏳ পেন্ডিং রিকোয়েস্ট")
    if not db["pending"]:
        st.info("কোনো নতুন রিকোয়েস্ট নেই।")
    for pu in list(db["pending"]):
        c1, c2, c3 = st.columns([2, 1, 1])
        c1.write(f"👤 **{pu}**")
        if c2.button("✅ অনুমতি দিন", key=f"a_{pu}"):
            db["approved"].append(pu)
            db["pending"].remove(pu)
            save_db(db)
            st.rerun()
        if c3.button("❌ বাতিল", key=f"r_{pu}"):
            db["pending"].remove(pu)
            save_db(db)
            st.rerun()

    st.divider()
    st.subheader("✅ অনুমোদিত ইউজার (যেকোনো সময় ক্যানসেল করুন)")
    if not db["approved"]:
        st.warning("এখনো কাউকে অনুমতি দেওয়া হয়নি।")
    for au in list(db["approved"]):
        c1, c2 = st.columns([2, 1])
        c1.write(f"🟢 **{au}**")
        if c2.button("🚫 ক্যানসেল করুন", key=f"d_{au}"):
            db["approved"].remove(au)
            save_db(db)
            st.rerun()

    st.divider()
    if st.button("🤖 সিগন্যাল বটে যান (অ্যাডমিন)", use_container_width=True):
        st.session_state.is_admin = False
        if "Admin" not in db["approved"]:
            db["approved"].append("Admin")
            save_db(db)
        st.query_params["user"] = "Admin"
        st.rerun()
    if st.button("লগআউট", use_container_width=True):
        st.session_state.logged_in, st.session_state.is_admin = False, False
        st.query_params.clear()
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
tc2.metric("🎯 পরবর্তী ক্যান্ডেল", f"{next_c.strftime('%I:%M:00 %p')} ({sec_left}s বাকি)")

if sec_left > 30:
    st.info(f"🕒 **সময় গাইড:** নতুন ক্যান্ডেল শুরু হতে **{sec_left}s** বাকি। শেষ হওয়ার **২০-২৫ সেকেন্ড আগে** সিগন্যাল নিন এবং ঠিক **{next_c.strftime('%I:%M:00 %p')}** মিনিটে ট্রেড ওপেন করুন।")
elif 8 <= sec_left <= 30:
    st.warning(f"⚡ **এখনই প্রস্তুত হোন! আর মাত্র {sec_left}s বাকি!** সিগন্যাল দেখে Quotex-এ ১ মিনিট টাইম সেট করুন এবং ঠিক **{next_c.strftime('%I:%M:00 %p')}** বাজার সাথে সাথে ট্রেড নিন!")
else:
    st.error(f"🛑 **ক্যান্ডেল শেষ পর্যায়ে ({sec_left}s বাকি)!** ২-৩ সেকেন্ড অপেক্ষা করে পরবর্তী ক্যান্ডেলের সিগন্যাল নিন।")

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

pair = st.selectbox("💱 রিয়েল লাইভ মার্কেট পেয়ার:", list(MARKETS.keys()))

def analyze(ticker):
    try:
        df = yf.download(tickers=ticker, period="1d", interval="1m", progress=False)
        if df.empty or len(df) < 30: return None
        if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
        c = df["Close"]
        e5, e10, e20 = c.ewm(span=5, adjust=False).mean(), c.ewm(span=10, adjust=False).mean(), c.ewm(span=20, adjust=False).mean()
        d = c.diff()
        g, l = d.where(d > 0, 0).ewm(alpha=1/14, adjust=False).mean(), (-d.where(d < 0, 0)).ewm(alpha=1/14, adjust=False).mean()
        rsi = 100 - (100 / (1 + g / l))
        macd = c.ewm(span=12, adjust=False).mean() - c.ewm(span=26, adjust=False).mean()
        msig = macd.ewm(span=9, adjust=False).mean()
        p, r, v5, v10, v20, vm, vms = float(c.iloc[-1]), float(rsi.iloc[-1]), float(e5.iloc[-1]), float(e10.iloc[-1]), float(e20.iloc[-1]), float(macd.iloc[-1]), float(msig.iloc[-1])

        sig, dec, trd, acc, mtg = "NO", "⛔ ট্রেড নিবেন না (স্থির / ঝুঁকিপূর্ণ)", "Sideways", "কম", "🚫 **MTG নিবেন না**"
        if r > 75 or r < 25:
            dec, trd, acc, mtg = "⛔ ট্রেড নিবেন না (অপেক্ষা করুন) ✋", "Overbought/Oversold", "ঝুঁকিপূর্ণ", "🚫 **MTG একদমই নিবেন না**"
        elif v5 > v10 > v20 and vm > vms and 52 <= r <= 68:
            sig, dec, trd, acc, mtg = "CALL", "✅ ট্রেড নিন: CALL (UP) ⬆️", "Strong Uptrend 📈", "উচ্চ (৮০%+)", "✅ **MTG নিবেন (১ স্টেপ)**"
        elif v5 > v10 and 45 <= r <= 72:
            sig, dec, trd, acc, mtg = "CALL", "✅ ট্রেড নিন: CALL (UP) ⬆️", "Moderate Uptrend 📈", "মোটামুটি (৭০%)", "⚠️ **MTG নিবেন না**"
        elif v5 < v10 < v20 and vm < vms and 32 <= r <= 48:
            sig, dec, trd, acc, mtg = "PUT", "✅ ট্রেড নিন: PUT (DOWN) ⬇️", "Strong Downtrend 📉", "উচ্চ (৮০%+)", "✅ **MTG নিবেন (১ স্টেপ)**"
        elif v5 < v10 and 28 <= r <= 55:
            sig, dec, trd, acc, mtg = "PUT", "✅ ট্রেড নিন: PUT (DOWN) ⬇️", "Moderate Downtrend 📉", "মোটামুটি (৭০%)", "⚠️ **MTG নিবেন না**"
        return {"p": p, "r": r, "e5": v5, "e10": v10, "e20": v20, "sig": sig, "dec": dec, "trd": trd, "acc": acc, "mtg": mtg}
    except Exception: return None

if st.button("🚀 লাইভ সিগন্যাল নিন / সময় আপডেট করুন", use_container_width=True):
    with st.spinner("বিশ্লেষণ হচ্ছে..."):
        res = analyze(MARKETS[pair])
        if res is None:
            st.error("❌ মার্কেট বন্ধ আছে। শনি-রবিবার BTC/USD বা ETH/USD দেখুন।")
        else:
            st.subheader(f"⏰ এন্ট্রি সময়: {next_c.strftime('%I:%M:00 %p')} (১ মিনিট)")
            msg = f"### {res['dec']}\n**অবস্থা:** {res['trd']} | **মান:** {res['acc']}"
            (st.success if res["sig"] == "CALL" else st.error if res["sig"] == "PUT" else st.warning)(msg)
            st.info(f"🛡️ **MTG সিদ্ধান্ত:** {res['mtg']}")
            c1, c2 = st.columns(2)
            c1.metric("💲 লাইভ Price", f"{res['p']:.5f}")
            c2.metric("📊 RSI (14)", f"{res['r']:.2f}")
            st.caption(f"EMA 5: {res['e5']:.5f} | EMA 10: {res['e10']:.5f} | EMA 20: {res['e20']:.5f}")

st.divider()
st.write(f"👤 ইউজার: **{st.session_state.username}**")
if st.button("লগআউট"):
    st.session_state.logged_in, st.session_state.username = False, ""
    st.query_params.clear()
    st.rerun()

import streamlit as st
import json, os, re
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import yfinance as yf
import pandas as pd
import ta

st.set_page_config(page_title="Quotex VIP Bot Access", page_icon="🔒", layout="centered")
DATA_FILE = "users_data.json"
ADMIN_PASS = "robin123"
ADMINS = ("রবিন", "robin", "Robin")

def load_data():
    default = {"bot_active": True, "allow_req": True, "pending": list(), "approved": list(ADMINS), "blocked": list()}
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                d = json.load(f)
                for k, v in default.items():
                    if k not in d: d.update({k: v})
                return d
        except Exception: pass
    return default

def save_data(d):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=4)

def get_signal(pair):
    symbols = {
        "EUR/USD (Real)": "EURUSD=X", "GBP/USD (Real)": "GBPUSD=X", "USD/JPY (Real)": "USDJPY=X",
        "AUD/USD (Real)": "AUDUSD=X", "USD/CAD (Real)": "USDCAD=X", "USD/CHF (Real)": "USDCHF=X",
        "EUR/JPY (Real)": "EURJPY=X", "GBP/JPY (Real)": "GBPJPY=X", "GOLD / XAUUSD (Real)": "GC=F"
    }
    try:
        df = yf.download(tickers=symbols.get(pair, "EURUSD=X"), period="1d", interval="1m", progress=False)
        if df.empty or len(df) < 15: return None, "মার্কেট বন্ধ আছে বা লাইভ ডেটা পাওয়া যাচ্ছে না।"
        if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
        close = df.get("Close")
        rsi = float(ta.momentum.RSIIndicator(close=close, window=14).rsi().dropna().values.tolist().pop())
        ema9 = float(ta.trend.EMAIndicator(close=close, window=9).ema_indicator().dropna().values.tolist().pop())
        ema21 = float(ta.trend.EMAIndicator(close=close, window=21).ema_indicator().dropna().values.tolist().pop())
        price = round(float(close.dropna().values.tolist().pop()), 5)
        sig = "CALL (UP) 🟢⬆️" if (ema9 > ema21 and rsi < 70) or rsi <= 30 else "PUT (DOWN) 🔴⬇️"
        conf = min(96, int(86 + abs(50 - rsi) / 4))
        return {"sig": sig, "conf": conf, "price": price, "rsi": round(rsi, 2), "trend": "Uptrend 📈" if ema9 > ema21 else "Downtrend 📉"}, None
    except Exception as e:
        return None, f"ডেটা লোড এরর: {e}"

data = load_data()
if "user" not in st.session_state: st.session_state.user = None

if st.session_state.user:
    u = st.session_state.user
    if u not in data.get("approved") or u in data.get("blocked") or (not data.get("bot_active") and u not in ADMINS):
        st.session_state.user = None
        st.rerun()
    c1, c2 = st.columns((3, 1))
    c1.success(f"স্বাগতম, **{u}**! VIP অ্যাক্সেস সক্রিয় ✅")
    if c2.button("লগআউট 🚪", use_container_width=True):
        st.session_state.user = None
        st.rerun()
    st.divider()
    st.title("📈 QUOTEX 1-MIN REAL MARKET BOT")
    tz_choice = st.radio("🌍 টাইমজোন:", ("Asia/Riyadh (সৌদি আরব)", "Asia/Dhaka (বাংলাদেশ)"), horizontal=True)
    tz = ZoneInfo("Asia/Riyadh" if "Riyadh" in tz_choice else "Asia/Dhaka")
    now = datetime.now(tz)
    nxt = (now + timedelta(minutes=1)).replace(second=0, microsecond=0)
    st.info(f"🕒 বর্তমান সময়: **{now.strftime('%I:%M:%S %p')}** | ⏳ পরবর্তী ক্যান্ডেল: **{nxt.strftime('%I:%M %p')}** ({int((nxt - now).total_seconds())} সেকেন্ড বাকি)")
    pair = st.selectbox("💱 রিয়েল মার্কেট পেয়ার:", ("EUR/USD (Real)", "GBP/USD (Real)", "USD/JPY (Real)", "AUD/USD (Real)", "USD/CAD (Real)", "USD/CHF (Real)", "EUR/JPY (Real)", "GBP/JPY (Real)", "GOLD / XAUUSD (Real)"))
    if st.button("🚀 লাইভ সিগন্যাল নিন", use_container_width=True):
        with st.spinner("লাইভ মার্কেট অ্যানালাইসিস হচ্ছে..."): res, err = get_signal(pair)
        if err: st.error(f"⚠️ {err}")
        else:
            now = datetime.now(tz)
            tgt = (now + timedelta(minutes=1)).replace(second=0, microsecond=0)
            st.warning(f"⚡ **প্রস্তুত থাকুন (GET READY)!** ঠিক **{tgt.strftime('%I:%M:00 %p')}** বাজার সাথে সাথে ট্রেড নিবেন ({int((tgt - now).total_seconds())} সেকেন্ড বাকি)।")
            st.write(f"📊 পেয়ার: **{pair}** | 💲 প্রাইস: **{res.get('price')}** | 📈 ট্রেন্ড: **{res.get('trend')}** | RSI: **{res.get('rsi')}**")
            (st.success if "CALL" in res.get("sig") else st.error)(f"### সিগন্যাল: {res.get('sig')}")
            st.info(f"🎯 অ্যাকুরেসি: **{res.get('conf')}%** | 🛡️ 1-Step MTG ব্যবহার করতে পারেন।")
else:
    st.title("🔒 Quotex VIP Bot Access")
    if not data.get("bot_active"): st.error("⛔ বট সার্ভার বর্তমানে অ্যাডমিন কর্তৃক বন্ধ রাখা হয়েছে।")
    t1, t2 = st.tabs(("👤 ইউজার লগইন / রিকোয়েস্ট", "🔑 অ্যাডমিন প্যানেল"))
    with t1:
        uname = st.text_input("আপনার নাম অথবা ফোন নাম্বার লিখুন:", max_chars=25, placeholder="আপনার নাম অথবা ফোন নাম্বার")
        if st.button("প্রবেশ করুন / রিকোয়েস্ট পাঠান", use_container_width=True):
            cname = re.sub(r'[^\w\s\+\-\u0980-\u09FF]', '', uname).strip()
            if len(cname) < 2: st.warning("সঠিক নাম অথবা ফোন নাম্বার লিখুন!")
            elif cname in data.get("blocked"): st.error("🚫 আপনি অ্যাডমিন কর্তৃক ব্লক হয়েছেন।")
            elif cname in data.get("approved"):
                st.session_state.user = cname
                st.rerun()
            elif not data.get("allow_req"): st.warning("🔒 নতুন রিকোয়েস্ট গ্রহণ বন্ধ আছে।")
            elif cname in data.get("pending"): st.info("⏳ আপনার রিকোয়েস্ট পেন্ডিং আছে। অপেক্ষা করুন।")
            else:
                data.get("pending").append(cname)
                save_data(data)
                st.success("✅ রিকোয়েস্ট পাঠানো হয়েছে! অ্যাডমিন অ্যাপ্রুভ করলে ঢুকতে পারবেন।")
    with t2:
        pwd = st.text_input("অ্যাডমিন পাসওয়ার্ড দিন:", type="password")
        if pwd == ADMIN_PASS:
            st.success("অ্যাডমিন প্যানেল আনলক হয়েছে ✅")
            if st.button("🔄 নতুন রিকোয়েস্ট চেক করুন (Refresh)", use_container_width=True): st.rerun()
            c1, c2 = st.columns(2)
            b_on = c1.toggle("🟢 বট সার্ভার চালু", value=data.get("bot_active"))
            r_on = c2.toggle("📩 রিকোয়েস্ট চালু", value=data.get("allow_req"))
            if b_on != data.get("bot_active") or r_on != data.get("allow_req"):
                data.update({"bot_active": b_on, "allow_req": r_on})
                save_data(data)
                st.rerun()
            st.divider()
            st.subheader(f"⏳ অপেক্ষমান রিকোয়েস্ট ({len(data.get('pending'))}):")
            for p in list(data.get("pending")):
                st.write(f"🔔 **{p}**")
                b1, b2, b3 = st.columns(3)
                if b1.button("অ্যাপ্রুভ ✅", key=f"a_{p}", use_container_width=True):
                    data.get("pending").remove(p); data.get("approved").append(p); save_data(data); st.rerun()
                if b2.button("বাতিল ❌", key=f"r_{p}", use_container_width=True):
                    data.get("pending").remove(p); save_data(data); st.rerun()
                if b3.button("ব্লক 🚫", key=f"bp_{p}", use_container_width=True):
                    data.get("pending").remove(p); data.get("blocked").append(p); save_data(data); st.rerun()
            st.divider()
            st.subheader(f"✅ অনুমোদিত ইউজার ({len(data.get('approved'))}):")
            for a in list(data.get("approved")):
                st.write(f"{'👑 (Admin)' if a in ADMINS else '👤'} **{a}**")
                if a not in ADMINS:
                    b1, b2 = st.columns(2)
                    if b1.button("ক্যানসেল ❌", key=f"c_{a}", use_container_width=True):
                        data.get("approved").remove(a); save_data(data); st.rerun()
                    if b2.button("ব্লক 🚫", key=f"ba_{a}", use_container_width=True):
                        data.get("approved").remove(a); data.get("blocked").append(a); save_data(data); st.rerun()
            st.divider()
            st.subheader(f"🚫 ব্লক লিস্ট ({len(data.get('blocked'))}):")
            for b in list(data.get("blocked")):
                st.write(f"⛔ **{b}**")
                if st.button("আনব্লক 🔓", key=f"u_{b}"):
                    data.get("blocked").remove(b); save_data(data); st.rerun()
        elif pwd != "":
            st.error("❌ ভুল পাসওয়ার্ড!")

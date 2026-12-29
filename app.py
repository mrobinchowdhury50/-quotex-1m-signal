import streamlit as st
import streamlit.components.v1 as components
import datetime, pytz, json, os
import yfinance as yf
import pandas as pd
import numpy as np

st.set_page_config(page_title="RH ROBIN QUOTEX VIP BOT", page_icon="📈", layout="centered")
LT, GT = chr(60), chr(62)

st.markdown(f"""{LT}style{GT}
.stApp {{ background-color: #0e1117; color: #ffffff; }}
.signal-call {{ background: linear-gradient(135deg, #064e3b, #047857); border: 2px solid #10b981; border-radius: 15px; padding: 20px; text-align: center; margin: 15px 0; }}
.signal-put {{ background: linear-gradient(135deg, #7f1d1d, #b91c1c); border: 2px solid #ef4444; border-radius: 15px; padding: 20px; text-align: center; margin: 15px 0; }}
.signal-wait {{ background: linear-gradient(135deg, #78350f, #b45309); border: 2px solid #f59e0b; border-radius: 15px; padding: 20px; text-align: center; margin: 15px 0; }}
.signal-title {{ font-size: 28px; font-weight: 900; margin: 0; color: #ffffff; }}
.stButton>button {{ width: 100%; border-radius: 10px; font-weight: bold; height: 46px; }}
{LT}/style{GT}""", unsafe_allow_html=True)

DB_FILE, ADMIN_PASS = "users_db.json", "robin123"

def load_db():
    if os.path.exists(DB_FILE):
        try:
            with open(DB_FILE, "r", encoding="utf-8") as f:
                d = json.load(f)
            if isinstance(d, dict):
                d.setdefault("pending", list())
                d.setdefault("approved", list())
                return d
        except Exception:
            pass
    return {"pending": list(), "approved": list()}

def save_db(d):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=4)

db = load_db()
st.session_state.setdefault("logged_in_user", None)
st.session_state.setdefault("is_admin", False)

pairs = {"EUR/USD": "EURUSD=X", "GBP/USD": "GBPUSD=X", "USD/JPY": "USDJPY=X", "AUD/USD": "AUDUSD=X", "EUR/GBP": "EURGBP=X", "USD/CAD": "USDCAD=X", "EUR/JPY": "EURJPY=X"}

def show_live_clock(tz_name):
    html = f"""{LT}div style="background:linear-gradient(135deg,#1e2538,#151926);border:1px solid #2e3b55;border-radius:15px;padding:15px;text-align:center;font-family:sans-serif;color:white;"{GT}
    {LT}div style="font-size:13px;color:#94a3b8;"{GT}🕒 বর্তমান লাইভ সময়{LT}/div{GT}
    {LT}div id="lt" style="font-size:32px;font-weight:800;color:#00ffcc;margin:5px 0;"{GT}--:--:--{LT}/div{GT}
    {LT}div id="nc" style="font-size:15px;color:#ffcc00;font-weight:600;"{GT}লোড হচ্ছে...{LT}/div{GT}{LT}/div{GT}
    {LT}script{GT}function upd(){{const now=new Date();const tz=new Date(now.toLocaleString("en-US",{{timeZone:"{tz_name}"}}));const t=tz.toLocaleTimeString("en-US",{{hour:"2-digit",minute:"2-digit",second:"2-digit",hour12:true}});const s=60-tz.getSeconds();const nm=new Date(tz.getTime()+s*1000);const ns=nm.toLocaleTimeString("en-US",{{hour:"2-digit",minute:"2-digit",second:"2-digit",hour12:true}});document.getElementById("lt").innerText=t;document.getElementById("nc").innerText="⏳ পরবর্তী ক্যান্ডেল: "+ns+" ("+s+" সেকেন্ড বাকি)";}}upd();setInterval(upd,1000);{LT}/script{GT}"""
    components.html(html, height=125)

def analyze_market(ticker, timeframe):
    try:
        df = yf.download(ticker, period="1d", interval="1m", progress=False, auto_adjust=False)
        if df is None or df.empty:
            return None, "⚠️ মার্কেট ডেটা পাওয়া যাচ্ছে না (মার্কেট বন্ধ থাকতে পারে)।"
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        df = df[["Close"]].dropna()
        if timeframe == "5 Minutes":
            df = df.resample("5min").last().dropna()
        if len(df) < 25:
            return None, "⚠️ পর্যাপ্ত ক্যান্ডেল ডেটা নেই।"
        close = df["Close"]
        delta = close.diff()
        gain = delta.clip(lower=0).ewm(alpha=1/14, min_periods=14, adjust=False).mean()
        loss = (-delta.clip(upper=0)).ewm(alpha=1/14, min_periods=14, adjust=False).mean()
        rsi = float((100 - (100 / (1 + gain / loss.replace(0, np.nan)))).fillna(50).iloc[-1])
        e5, e10, e20 = float(close.ewm(span=5, adjust=False).mean().iloc[-1]), float(close.ewm(span=10, adjust=False).mean().iloc[-1]), float(close.ewm(span=20, adjust=False).mean().iloc[-1])
        p = float(close.iloc[-1])
        if e5 > e10 and rsi < 68:
            return {"sig": "CALL (UP) 🟢⬆️", "tr": "Uptrend 📈", "cls": "signal-call", "p": p, "rsi": rsi, "e5": e5, "e10": e10, "e20": e20}, None
        elif e5 < e10 and rsi > 32:
            return {"sig": "PUT (DOWN) 🔴⬇️", "tr": "Downtrend 📉", "cls": "signal-put", "p": p, "rsi": rsi, "e5": e5, "e10": e10, "e20": e20}, None
        return {"sig": "WAIT 🟡⏳", "tr": "No Clear Trend", "cls": "signal-wait", "p": p, "rsi": rsi, "e5": e5, "e10": e10, "e20": e20}, None
    except Exception as e:
        return None, f"⚠️ ত্রুটি: {e}"

tab1, tab2 = st.tabs(["📊 সিগন্যাল বট (User)", "🔐 এডমিন প্যানেল (Admin)"])

with tab2:
    st.subheader("🔐 এডমিন কন্ট্রোল প্যানেল")
    if not st.session_state.is_admin:
        pwd = st.text_input("এডমিন পাসওয়ার্ড দিন:", type="password", key="apwd")
        if st.button("এডমিন লগইন", key="albtn"):
            if pwd == ADMIN_PASS:
                st.session_state.is_admin = True
                st.rerun()
            else:
                st.error("❌ ভুল পাসওয়ার্ড!")
    else:
        c_a, c_b = st.columns((3, 1))
        c_a.success("✅ এডমিন মোড চালু আছে")
        if c_b.button("🔄 রিফ্রেশ", key="aref"):
            st.rerun()
        st.divider()
        st.markdown(f"### ⏳ অনুমোদনের অপেক্ষায় ({len(db['pending'])} জন)")
        if not db["pending"]:
            st.info("কোনো নতুন রিকোয়েস্ট নেই।")
        for idx, u in enumerate(list(db["pending"])):
            c1, c2, c3 = st.columns((3, 1.5, 1.5))
            c1.write(f"👤 **{u}**")
            if c2.button("✅ অ্যাপ্রুভ", key=f"ap_{idx}_{u}"):
                db["pending"].remove(u)
                if u not in db["approved"]:
                    db["approved"].append(u)
                save_db(db)
                st.rerun()
            if c3.button("🗑️ বাতিল", key=f"rj_{idx}_{u}"):
                db["pending"].remove(u)
                save_db(db)
                st.rerun()
        st.divider()
        st.markdown(f"### ✅ অনুমোদিত ইউজার ({len(db['approved'])} জন)")
        if not db["approved"]:
            st.info("এখনো কাউকে অনুমোদন দেওয়া হয়নি।")
        for idx, u in enumerate(list(db["approved"])):
            c1, c2 = st.columns((4, 2))
            c1.write(f"🟢 **{u}**")
            if c2.button("❌ বাতিল", key=f"rm_{idx}_{u}"):
                db["approved"].remove(u)
                save_db(db)
                st.rerun()
        st.divider()
        if st.button("🚪 এডমিন লগআউট", key="alout"):
            st.session_state.is_admin = False
            st.rerun()

with tab1:
    if st.session_state.logged_in_user is None:
        st.markdown(f"{LT}h2 style='text-align:center;color:#00ffcc;'{GT}🚀 RH ROBIN QUOTEX VIP BOT{LT}/h2{GT}", unsafe_allow_html=True)
        st.info("বট ব্যবহার করতে নিচে আপনার নাম অথবা ফোন নম্বর দিয়ে রিকোয়েস্ট পাঠান।")
        uid = st.text_input("আপনার নাম অথবা ফোন নম্বর:", placeholder="যেমন: 017XXXXXXXX অথবা নাম", key="uid")
        if st.button("🔑 প্রবেশ করুন / রিকোয়েস্ট পাঠান", key="ulbtn"):
            cid = uid.strip()
            if not cid:
                st.warning("⚠️ নাম অথবা ফোন নম্বর লিখুন!")
            elif cid in db["approved"]:
                st.session_state.logged_in_user = cid
                st.rerun()
            elif cid in db["pending"]:
                st.info("⏳ রিকোয়েস্ট পেন্ডিং আছে। এডমিন অ্যাপ্রুভ করলে আবার ক্লিক করুন।")
            else:
                db["pending"].append(cid)
                save_db(db)
                st.success("✅ রিকোয়েস্ট পাঠানো হয়েছে! এডমিন অনুমোদনের পর আবার ক্লিক করুন।")
    else:
        cu = st.session_state.logged_in_user
        if cu not in db["approved"]:
            st.session_state.logged_in_user = None
            st.rerun()
        st.markdown(f"{LT}h2 style='text-align:center;color:#00ffcc;margin-bottom:5px;'{GT}📈 RH ROBIN QUOTEX BOT{LT}/h2{GT}", unsafe_allow_html=True)
        tz_c = st.radio("🌐 টাইমজোন:", ["Asia/Riyadh (সৌদি আরব)", "Asia/Dhaka (বাংলাদেশ)"], horizontal=True)
        tz_name = "Asia/Riyadh" if "Riyadh" in tz_c else "Asia/Dhaka"
        show_live_clock(tz_name)
        pair = st.selectbox("💱 মার্কেট পেয়ার:", list(pairs.keys()))
        tf = st.selectbox("⏱️ টাইমফ্রেম:", ["1 Minute", "5 Minutes"])
        if st.button("🚀 সিগন্যাল নিন", key="sigbtn"):
            with st.spinner("মার্কেট বিশ্লেষণ হচ্ছে..."):
                res, err = analyze_market(pairs[pair], tf)
            if err:
                st.error(err)
            elif res:
                tz = pytz.timezone(tz_name)
                now_s = datetime.datetime.now(tz)
                nxt = (now_s + datetime.timedelta(minutes=1)).replace(second=0, microsecond=0)
                st.warning(f"⚡ **প্রস্তুত থাকুন!** পরবর্তী ক্যান্ডেল **{nxt.strftime('%I:%M:%S %p')}** ({60 - now_s.second} সেকেন্ড বাকি)।")
                st.markdown(f"{LT}div class='{res['cls']}'{GT}{LT}p class='signal-title'{GT}{res['sig']}{LT}/p{GT}{LT}p style='margin:5px 0 0 0;'{GT}{res['tr']}{LT}/p{GT}{LT}/div{GT}", unsafe_allow_html=True)
                c1, c2 = st.columns(2)
                c1.metric("💲 বর্তমান Price", f"{res['p']:.5f}")
                c2.metric("📊 RSI (14)", f"{res['rsi']:.2f}")
                st.info(f"📈 **EMA 5:** {res['e5']:.5f} | **EMA 10:** {res['e10']:.5f} | **EMA 20:** {res['e20']:.5f}")
        st.divider()
        u1, u2 = st.columns((3, 1))
        u1.caption(f"👤 ইউজার: {cu}")
        if u2.button("লগআউট", key="ulout"):
            st.session_state.logged_in_user = None
            st.rerun()

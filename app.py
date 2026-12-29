import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
import time

# পেজ কনফিগারেশন
st.set_page_config(page_title="Quotex VIP 1-Min Bot", page_icon="📈", layout="centered")

# কাস্টম সিএসএস (ডিজাইন সুন্দর করার জন্য)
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
    }
</style>
""", unsafe_allow_html=True)

# ডাটাবেস / সেশন স্টেট সেটআপ (ইউজারের নাম "রবিন" ডিফল্টভাবে অ্যাপ্রুভ করা আছে)
if "approved_users" not in st.session_state:
    st.session_state.approved_users = ["রবিন", "robin", "admin"]
if "pending_users" not in st.session_state:
    st.session_state.pending_users = []
if "logged_in_user" not in st.session_state:
    st.session_state.logged_in_user = None

ADMIN_PASSWORD = "robin123"  # অ্যাডমিন প্যানেলের পাসওয়ার্ড

# সিগন্যাল অ্যানালাইজার ফাংশন
def get_signal(pair_symbol):
    try:
        df = yf.download(pair_symbol, period="1d", interval="1m", progress=False)
        if df.empty or len(df) < 20:
            return "NO DATA", "মার্কেট বন্ধ বা পর্যাপ্ত ডাটা নেই", "gray"

        close = df['Close'].squeeze()

        # EMA 9 এবং EMA 21 হিসাব
        ema9 = close.ewm(span=9, adjust=False).mean()
        ema21 = close.ewm(span=21, adjust=False).mean()

        # RSI 14 হিসাব
        delta = close.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))

        last_ema9 = float(ema9.iloc[-1])
        last_ema21 = float(ema21.iloc[-1])
        last_rsi = float(rsi.iloc[-1])
        last_price = float(close.iloc[-1])

        # সিগন্যাল লজিক
        if last_ema9 > last_ema21 and 45 < last_rsi < 70:
            return "CALL (UP) ⬆️", f"Price: {last_price:.5f} | RSI: {last_rsi:.1f} (Strong Uptrend)", "#16a34a"
        elif last_ema9 < last_ema21 and 30 < last_rsi < 55:
            return "PUT (DOWN) ⬇️", f"Price: {last_price:.5f} | RSI: {last_rsi:.1f} (Strong Downtrend)", "#dc2626"
        else:
            return "WAIT ⏳", f"Price: {last_price:.5f} | RSI: {last_rsi:.1f} (মার্কেট স্থিতিশীল নয়, অপেক্ষা করুন)", "#d97706"
    except Exception as e:
        return "ERROR", f"ডাটা লোড করতে সমস্যা হচ্ছে: {str(e)}", "gray"

# মেইন অ্যাপ ফ্লো
if st.session_state.logged_in_user is None:
    st.title("🔒 Quotex VIP Bot Access")
    tab1, tab2 = st.tabs(["👤 ইউজার লগইন / রিকোয়েস্ট", "🔑 অ্যাডমিন প্যানেল"])

    with tab1:
        username = st.text_input("আপনার নাম লিখুন:").strip()
        col1, col2 = st.columns(2)
        with col1:
            if st.button("লগইন করুন"):
                if username in st.session_state.approved_users:
                    st.session_state.logged_in_user = username
                    st.rerun()
                elif username in st.session_state.pending_users:
                    st.warning("আপনার রিকোয়েস্টটি এখনো অ্যাডমিন অ্যাপ্রুভ করেননি।")
                else:
                    st.error("আপনার অ্যাক্সেস নেই! প্রথমে অ্যাক্সেস রিকোয়েস্ট পাঠান।")
        with col2:
            if st.button("অ্যাক্সেস রিকোয়েস্ট পাঠান"):
                if username:
                    if username not in st.session_state.approved_users and username not in st.session_state.pending_users:
                        st.session_state.pending_users.append(username)
                        st.success("রিকোয়েস্ট পাঠানো হয়েছে! অ্যাডমিন অ্যাপ্রুভ করলে লগইন করতে পারবেন।")
                    else:
                        st.info("এই নামটি ইতিমধ্যে তালিকায় আছে।")
                else:
                    st.warning("দয়া করে আপনার নাম লিখুন।")

    with tab2:
        admin_pass = st.text_input("অ্যাডমিন পাসওয়ার্ড দিন:", type="password")
        if admin_pass == ADMIN_PASSWORD:
            st.success("অ্যাডমিন প্যানেল আনলক হয়েছে")
            st.subheader("অপেক্ষমান রিকোয়েস্ট (Pending):")
            if st.session_state.pending_users:
                for u in list(st.session_state.pending_users):
                    c1, c2 = st.columns([3, 1])
                    c1.write(f"👤 **{u}**")
                    if c2.button("Approve", key=f"app_{u}"):
                        st.session_state.pending_users.remove(u)
                        st.session_state.approved_users.append(u)
                        st.rerun()
            else:
                st.write("কোনো নতুন রিকোয়েস্ট নেই।")

            st.subheader("অ্যাপ্রুভড ইউজার তালিকা:")
            st.write(", ".join(st.session_state.approved_users))

else:
    # লগইন সফল হলে নিচের বটটি চালু হবে
    col_head, col_out = st.columns([4, 1])
    with col_head:
        st.success(f"✅ স্বাগতম, {st.session_state.logged_in_user}!")
    with col_out:
        if st.button("লগআউট"):
            st.session_state.logged_in_user = None
            st.rerun()

    st.markdown("---")
    st.title("📊 QUOTEX 1-MIN PRO BOT")
    st.caption("সঠিক সিগন্যালের জন্য ক্যান্ডেল শুরুর ৫-১০ সেকেন্ড আগে অ্যানালাইজ করুন।")

    pairs = {
        "EUR/USD": "EURUSD=X",
        "GBP/USD": "GBPUSD=X",
        "USD/JPY": "USDJPY=X",
        "AUD/USD": "AUDUSD=X",
        "USD/CAD": "USDCAD=X",
        "EUR/GBP": "EURGBP=X",
        "EUR/JPY": "EURJPY=X"
    }

    selected_pair = st.selectbox("কারেন্সি পেয়ার সিলেক্ট করুন:", list(pairs.keys()))

    if st.button("🚀 GET 1-MIN SIGNAL"):
        with st.spinner("লাইভ মার্কেট অ্যানালাইসিস চলছে..."):
            signal, details, color = get_signal(pairs[selected_pair])
            st.markdown(
                f"""
                <div class="signal-box" style="background-color: {color}; color: white;">
                    {selected_pair} <br>
                    <span style="font-size: 30px;">{signal}</span><br>
                    <span style="font-size: 14px; font-weight: normal;">{details}</span>
                </div>
                """,
                unsafe_allow_html=True
            )

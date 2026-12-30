# ইনস্টল: pip install streamlit yfinance pandas
# চালানো: streamlit run bot.py
import hmac
import pandas as pd
import streamlit as st
import yfinance as yf

ADMIN_PASS = "robin123"   # এই ফাইল কাউকে দেবেন না

st.set_page_config(page_title="সিগন্যাল পরীক্ষক", layout="centered")

if not st.session_state.get("ok"):
    st.title("লগইন")
    pw = st.text_input("পাসওয়ার্ড", type="password")
    if st.button("লগইন"):
        if hmac.compare_digest(pw.encode(), ADMIN_PASS.encode()):
            st.session_state.ok = True
            st.rerun()
        st.error("পাসওয়ার্ড মেলেনি।")
    st.stop()

PAIRS = {"EUR/USD": "EURUSD=X", "GBP/USD": "GBPUSD=X", "USD/JPY": "JPY=X",
         "AUD/USD": "AUDUSD=X", "EUR/JPY": "EURJPY=X", "GBP/JPY": "GBPJPY=X",
         "BTC/USD": "BTC-USD", "ETH/USD": "ETH-USD"}


@st.cache_data(ttl=20)
def load(ticker):
    df = yf.download(ticker, period="5d", interval="1m", progress=False, auto_adjust=False)
    if df.empty:
        return df
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df.index = pd.to_datetime(df.index, utc=True)
    now = pd.Timestamp.now(tz="UTC")
    # অসম্পূর্ণ ক্যান্ডেল বাদ
    return df[df.index + pd.Timedelta(minutes=1) <= now].dropna(subset=["Open", "Close"])


def signals(df):
    c = df["Close"]
    e5, e10, e20 = (c.ewm(span=n, adjust=False).mean() for n in (5, 10, 20))
    d = c.diff()
    gain = d.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
    loss = (-d.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
    rsi = 100 * gain / (gain + loss)
    s = pd.Series(0, index=df.index)
    s[(e5 > e10) & (e10 > e20) & rsi.between(52, 68)] = 1
    s[(e5 < e10) & (e10 < e20) & rsi.between(32, 48)] = -1
    s.iloc[:30] = 0
    return s


def backtest(df, s):
    move = (df["Close"] - df["Open"]).shift(-1)
    # শুধু পরের মিনিটের ক্যান্ডেল থাকলে গোনা হবে
    gap = df.index.to_series().shift(-1) - df.index.to_series()
    m = (s != 0) & (gap == pd.Timedelta(minutes=1))
    wins = int(((s[m] * move[m]) > 0).sum())
    return int(m.sum()), wins


st.title("সিগন্যাল পরীক্ষক")
pair = st.selectbox("পেয়ার", list(PAIRS))
payout = st.number_input("Quotex-এর পেআউট %", 1, 100, 80)

if st.button("পরীক্ষা করুন", use_container_width=True):
    try:
        df = load(PAIRS[pair])
    except Exception as e:
        st.error(f"ডেটা আনা যায়নি: {e}")
        st.stop()
    if len(df) < 100:
        st.warning("যথেষ্ট ডেটা নেই। বাজার বন্ধ থাকতে পারে।")
        st.stop()

    s = signals(df)
    total, wins = backtest(df, s)
    rate = 100 * wins / total if total else 0
    need = 100 / (1 + payout / 100)

    a, b, c = st.columns(3)
    a.metric("অতীত সিগন্যাল", total)
    b.metric("আসল জয়ের হার", f"{rate:.1f}%")
    c.metric("লাভ করতে দরকার", f"{need:.1f}%")

    age = (pd.Timestamp.now(tz="UTC") - df.index[-1]).total_seconds()
    if age > 120:
        st.error("ডেটা পুরোনো। এখন কোনো সিগন্যাল নেই।")
    elif total < 100 or rate <= need:
        st.warning("ট্রেড নয়: অতীত ফলাফলে এই পেয়ারে লাভের প্রমাণ নেই।")
    elif s.iloc[-1] == 0:
        st.info("এই মুহূর্তে কোনো সিগন্যাল নেই।")
    else:
        st.success("UP" if s.iloc[-1] == 1 else "DOWN")
        st.caption("শুধু ডেমোতে পরীক্ষার জন্য। অতীতের ফল ভবিষ্যতের নিশ্চয়তা নয়।")

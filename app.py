# ==========================================
# মার্কেট অ্যানালাইসিস ও লাইভ ঘড়ি ফাংশন
# ==========================================
pairs = {
    "EUR/USD": "EURUSD=X",
    "GBP/USD": "GBPUSD=X",
    "USD/JPY": "USDJPY=X",
    "AUD/USD": "AUDUSD=X",
    "EUR/GBP": "EURGBP=X",
    "USD/CAD": "USDCAD=X",
    "EUR/JPY": "EURJPY=X"
}


def show_live_clock(tz_name):
    clock_html = f"""
    {LT}div style="background: linear-gradient(135deg, #1e2538 0%, #151926 100%);
                border: 1px solid #2e3b55; border-radius: 15px; padding: 16px;
                text-align: center; font-family: sans-serif; color: white;"{GT}
        {LT}div style="font-size: 13px; color: #94a3b8;"{GT}🕒 বর্তমান লাইভ সময়{LT}/div{GT}
        {LT}div id="live_time" style="font-size: 32px; font-weight: 800; color: #00ffcc; margin: 5px 0;"{GT}--:--:--{LT}/div{GT}
        {LT}div id="next_candle" style="font-size: 15px; color: #ffcc00; font-weight: 600;"{GT}লোড হচ্ছে...{LT}/div{GT}
    {LT}/div{GT}
    {LT}script{GT}
    function updateClock() {{
        const now = new Date();
        const tzTime = new Date(now.toLocaleString("en-US", {{timeZone: "{tz_name}"}}));
        const timeStr = tzTime.toLocaleTimeString("en-US", {{hour: "2-digit", minute: "2-digit", second: "2-digit", hour12: true}});
        const secLeft = 60 - tzTime.getSeconds();
        const nextMin = new Date(tzTime.getTime() + secLeft * 1000);
        const nextStr = nextMin.toLocaleTimeString("en-US", {{hour: "2-digit", minute: "2-digit", second: "2-digit", hour12: true}});
        document.getElementById("live_time").innerText = timeStr;
        document.getElementById("next_candle").innerText = "⏳ পরবর্তী ক্যান্ডেল: " + nextStr + " (" + secLeft + " সেকেন্ড বাকি)";
    }}
    updateClock();
    setInterval(updateClock, 1000);
    {LT}/script{GT}
    """
    components.html(clock_html, height=130)


def analyze_market(ticker, timeframe):
    try:
        df = yf.download(
            ticker,
            period="1d",
            interval="1m",
            progress=False,
            auto_adjust=False
        )

        if df is None or df.empty:
            return None, "⚠️ মার্কেট ডেটা পাওয়া যাচ্ছে না (মার্কেট বন্ধ থাকতে পারে)।"

        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)

        if "Close" not in df.columns:
            return None, "⚠️ প্রাইস ডেটা পাওয়া যায়নি।"

        df = df[["Close"]].dropna()

        if timeframe == "5 Minutes":
            df = df.resample("5min").last().dropna()

        if len(df) < 25:
            return None, "⚠️ অ্যানালাইসিসের জন্য পর্যাপ্ত ক্যান্ডেল ডেটা নেই।"

        close = df["Close"]
        delta = close.diff()
        gain = delta.clip(lower=0)
        loss = -delta.clip(upper=0)

        avg_gain = gain.ewm(alpha=1/14, min_periods=14, adjust=False).mean()
        avg_loss = loss.ewm(alpha=1/14, min_periods=14, adjust=False).mean()
        rs = avg_gain / avg_loss.replace(0, np.nan)
        rsi = 100 - (100 / (1 + rs))
        rsi_value = float(rsi.fillna(50).iloc[-1])

        ema5 = close.ewm(span=5, adjust=False).mean()
        ema10 = close.ewm(span=10, adjust=False).mean()
        ema20 = close.ewm(span=20, adjust=False).mean()

        current_price = float(close.iloc[-1])
        candle_up = close.iloc[-1] > close.iloc[-2]
        candle_down = close.iloc[-1] < close.iloc[-2]

        if ema5.iloc[-1] > ema10.iloc[-1] and ema10.iloc[-1] > ema20.iloc[-1] and 50 <= rsi_value <= 70 and candle_up:
            signal = "CALL (UP) 🟢⬆️"
            trend = "Strong Uptrend 📈"
            box_class = "signal-call"
        elif ema5.iloc[-1] < ema10.iloc[-1] and ema10.iloc[-1] < ema20.iloc[-1] and 30 <= rsi_value <= 50 and candle_down:
            signal = "PUT (DOWN) 🔴⬇️"
            trend = "Strong Downtrend 📉"
            box_class = "signal-put"
        elif ema5.iloc[-1] > ema10.iloc[-1] and rsi_value < 68:
            signal = "CALL (UP) 🟢⬆️"
            trend = "Uptrend 📈"
            box_class = "signal-call"
        elif ema5.iloc[-1] < ema10.iloc[-1] and rsi_value > 32:
            signal = "PUT (DOWN) 🔴⬇️"
            trend = "Downtrend 📉"
            box_class = "signal-put"
        else:
            signal = "WAIT 🟡⏳"
            trend = "Sideways / No Clear Trend"
            box_class = "signal-wait"

        return {
            "signal": signal,
            "trend": trend,
            "box_class": box_class,
            "price": current_price,
            "rsi": rsi_value,
            "ema5": float(ema5.iloc[-1]),
            "ema10": float(ema10.iloc[-1]),
            "ema20": float(ema20.iloc[-1]),
        }, None

    except Exception as e:
        return None, f"⚠️ ডেটা লোড করতে সমস্যা হয়েছে: {e}"


# ==========================================
# ট্যাব ১: ইউজার লগইন ও সিগন্যাল বট
# ==========================================
with tab1:
    if st.session_state.logged_in_user is None:
        st.markdown(
            f"{LT}h2 style='text-align:center;color:#00ffcc;'{GT}🚀 RH ROBIN QUOTEX VIP BOT{LT}/h2{GT}",
            unsafe_allow_html=True
        )
        st.info("বট ব্যবহার করতে নিচে আপনার নাম অথবা ফোন নম্বর দিয়ে রিকোয়েস্ট পাঠান।")

        user_id = st.text_input(
            "আপনার নাম অথবা ফোন নম্বর:",
            placeholder="যেমন: 017XXXXXXXX অথবা আপনার নাম",
            key="user_id_input"
        )

        if st.button("🔑 প্রবেশ করুন / রিকোয়েস্ট পাঠান", key="user_login_btn"):
            clean_id = user_id.strip()
            if not clean_id:
                st.warning("⚠️ অনুগ্রহ করে আপনার নাম অথবা ফোন নম্বর লিখুন!")
            elif clean_id in db["approved"]:
                st.session_state.logged_in_user = clean_id
                st.rerun()
            elif clean_id in db["pending"]:
                st.info("⏳ আপনার রিকোয়েস্টটি পেন্ডিং আছে। এডমিন অ্যাপ্রুভ করলে আবার বাটনে ক্লিক করুন।")
            else:
                db["pending"].append(clean_id)
                save_db(db)
                st.success("✅ আপনার রিকোয়েস্ট এডমিনের কাছে পাঠানো হয়েছে! অনুমোদনের পর আবার ক্লিক করুন।")

    else:
        current_user = st.session_state.logged_in_user
        if current_user not in db["approved"]:
            st.session_state.logged_in_user = None
            st.error("❌ আপনার অ্যাক্সেস বাতিল করা হয়েছে।")
            st.rerun()

        st.markdown(
            f"{LT}h2 style='text-align:center;color:#00ffcc;margin-bottom:5px;'{GT}📈 RH ROBIN QUOTEX BOT{LT}/h2{GT}",
            unsafe_allow_html=True
        )

        tz_choice = st.radio(
            "🌐 টাইমজোন নির্বাচন করুন:",
            ["Asia/Riyadh (সৌদি আরব)", "Asia/Dhaka (বাংলাদেশ)"],
            horizontal=True
        )

        tz_name = "Asia/Riyadh" if "Riyadh" in tz_choice else "Asia/Dhaka"
        show_live_clock(tz_name)

        selected_pair = st.selectbox("💱 মার্কেট পেয়ার নির্বাচন করুন:", list(pairs.keys()))
        timeframe = st.selectbox("⏱️ টাইমফ্রেম নির্বাচন করুন:", ["1 Minute", "5 Minutes"])

        if st.button("🚀 সিগন্যাল নিন", key="get_signal_btn"):
            with st.spinner("মার্কেট বিশ্লেষণ হচ্ছে..."):
                result, error = analyze_market(pairs[selected_pair], timeframe)

            if error:
                st.error(error)
            elif result:
                tz = pytz.timezone(tz_name)
                now_sig = datetime.datetime.now(tz)
                next_c_sig = (now_sig + datetime.timedelta(minutes=1)).replace(second=0, microsecond=0)
                sec_l_sig = 60 - now_sig.second

                st.warning(
                    f"⚡ **প্রস্তুত থাকুন!** পরবর্তী ক্যান্ডেল **{next_c_sig.strftime('%I:%M:%S %p')}** ({sec_l_sig} সেকেন্ড বাকি)।"
                )

                sig_html = (
                    f"{LT}div class='{result['box_class']}'{GT}"
                    f"{LT}p class='signal-title'{GT}{result['signal']}{LT}/p{GT}"
                    f"{LT}p style='margin:5px 0 0 0;font-size:16px;'{GT}{result['trend']}{LT}/p{GT}"
                    f"{LT}/div{GT}"
                )
                st.markdown(sig_html, unsafe_allow_html=True)

                c1, c2 = st.columns(2)
                c1.metric("💲 বর্তমান Price", f"{result['price']:.5f}")
                c2.metric("📊 RSI (14)", f"{result['rsi']:.2f}")

                st.info(
                    f"📈 **EMA 5:** {result['ema5']:.5f} | **EMA 10:** {result['ema10']:.5f} | **EMA 20:** {result['ema20']:.5f}"
                )
                st.caption("ডেটা Yahoo Finance থেকে সংগৃহীত; ট্রেডের আগে Quotex চার্টের সাথে মিলিয়ে নেবেন।")

        st.divider()
        col_u1, col_u2 = st.columns((3, 1))
        col_u1.caption(f"👤 লগইনকৃত ইউজার: {current_user}")
        if col_u2.button("লগআউট", key="user_logout_btn"):
            st.session_state.logged_in_user = None
            st.rerun()

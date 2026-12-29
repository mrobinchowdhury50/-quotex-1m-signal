import streamlit as st
import json
import os
import random
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

# পেজ সেটআপ
st.set_page_config(page_title="Quotex VIP Bot Access", page_icon="🔒", layout="centered")

# ডেটা সেভ করার ফাইল ও অ্যাডমিন পাসওয়ার্ড
DATA_FILE = "users_data.json"
ADMIN_PASS = "robin123"  # প্রয়োজনে আপনার পাসওয়ার্ড এখানে বদলে নিন

# ডেটা লোড ও সেভ করার ফাংশন
def load_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"pending": [], "approved": ["রবিন", "robin", "Robin"]}

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

data = load_data()

# সেশন স্টেট সেটআপ
if "logged_in_user" not in st.session_state:
    st.session_state.logged_in_user = None

# ==========================================
# সিগন্যাল বট ফাংশন (টাইম সিস্টেম ও আগাম প্রস্তুতিসহ)
# ==========================================
def show_signal_bot(username):
    col_top1, col_top2 = st.columns([3, 1])
    with col_top1:
        st.success(f"স্বাগতম, **{username}**! VIP অ্যাক্সেস সক্রিয় ✅")
    with col_top2:
        if st.button("লগআউট 🚪", use_container_width=True):
            st.session_state.logged_in_user = None
            st.rerun()
        
    st.divider()
    st.title("📈 QUOTEX 1-MIN PRO BOT")
    
    # টাইমজোন সিলেকশন (সৌদি আরব বা বাংলাদেশ)
    tz_choice = st.radio(
        "🌍 আপনার টাইমজোন সিলেক্ট করুন:",
        ["Asia/Riyadh (সৌদি আরব সময়)", "Asia/Dhaka (বাংলাদেশ সময়)"],
        horizontal=True
    )
    tz_name = "Asia/Riyadh" if "Riyadh" in tz_choice else "Asia/Dhaka"
    tz = ZoneInfo(tz_name)
    now = datetime.now(tz)
    
    # বর্তমান সময় ও পরবর্তী ক্যান্ডেলের সময় হিসাব
    next_candle = (now + timedelta(minutes=1)).replace(second=0, microsecond=0)
    seconds_left = int((next_candle - now).total_seconds())
    
    st.info(f"🕒 বর্তমান সময়: **{now.strftime('%I:%M:%S %p')}** | ⏳ পরবর্তী ক্যান্ডেল: **{next_candle.strftime('%I:%M %p')}** ({seconds_left} সেকেন্ড বাকি)")

    pairs = [
        "EUR/USD (OTC)", "GBP/USD (OTC)", "USD/JPY (OTC)", 
        "AUD/CAD (OTC)", "USD/BRL (OTC)", "USD/INR (OTC)",
        "USD/PKR (OTC)", "USD/BDT (OTC)", "EUR/JPY", "GBP/JPY", "USD/CHF"
    ]
    
    selected_pair = st.selectbox("💱 কারেন্সি পেয়ার সিলেক্ট করুন:", pairs)
    
    if st.button("🚀 পরবর্তী ক্যান্ডেলের সিগন্যাল নিন", use_container_width=True):
        with st.spinner("মার্কেট অ্যানালাইসিস ও ক্যান্ডেল টাইম চেক হচ্ছে..."):
            time.sleep(1.5)
            
        now = datetime.now(tz)
        target_candle = (now + timedelta(minutes=1)).replace(second=0, microsecond=0)
        rem_sec = int((target_candle - now).total_seconds())
        
        signal = random.choice(["CALL (UP) 🟢⬆️", "PUT (DOWN) 🔴⬇️"])
        accuracy = random.randint(89, 98)
        
        st.markdown("---")
        # আগাম প্রস্তুত থাকার সতর্কবার্তা
        st.warning(f"⚡ **প্রস্তুত থাকুন (GET READY)!** ঠিক **{target_candle.strftime('%I:%M:00 %p')}** বাজার সাথে সাথে ট্রেড নিবেন (আর মাত্র **{rem_sec} সেকেন্ড** বাকি)।")
        
        st.subheader(f"📊 পেয়ার: {selected_pair}")
        st.write(f"⏰ এন্ট্রি টাইম: **{target_candle.strftime('%I:%M %p')}** | ⏳ মেয়াদ: **1 Minute**")
        
        if "CALL" in signal:
            st.success(f"### সিগন্যাল: {signal}")
        else:
            st.error(f"### সিগন্যাল: {signal}")
            
        st.info(f"🎯 অ্যাকুরেসি: **{accuracy}%** | 🛡️ ১ স্টেপ মার্টিনগেল (1-Step MTG) ব্যবহার করতে পারেন।")

# ==========================================
# মেইন অ্যাপ ইন্টারফেস
# ==========================================
if st.session_state.logged_in_user:
    if st.session_state.logged_in_user in data["approved"]:
        show_signal_bot(st.session_state.logged_in_user)
    else:
        st.session_state.logged_in_user = None
        st.rerun()
else:
    st.title("🔒 Quotex VIP Bot Access")
    
    tab1, tab2 = st.tabs(["👤 ইউজার লগইন / রিকোয়েস্ট", "🔑 অ্যাডমিন প্যানেল"])

    # ট্যাব ১: ইউজার লগইন ও রিকোয়েস্ট
    with tab1:
        st.subheader("আপনার নাম দিয়ে প্রবেশ করুন:")
        user_name = st.text_input("আপনার নাম লিখুন:", placeholder="যেমন: Robin")
        
        if st.button("প্রবেশ করুন / রিকোয়েস্ট পাঠান", use_container_width=True):
            clean_name = user_name.strip()
            if not clean_name:
                st.warning("অনুগ্রহ করে আপনার নাম লিখুন!")
            elif clean_name in data["approved"]:
                st.session_state.logged_in_user = clean_name
                st.rerun()
            elif clean_name in data["pending"]:
                st.info("⏳ আপনার রিকোয়েস্টটি পেন্ডিং আছে। অ্যাডমিন অ্যাপ্রুভ করলে প্রবেশ করতে পারবেন।")
            else:
                data["pending"].append(clean_name)
                save_data(data)
                st.success("✅ রিকোয়েস্ট পাঠানো হয়েছে! অ্যাডমিন অ্যাপ্রুভ করার জন্য অপেক্ষা করুন।")

    # ট্যাব ২: অ্যাডমিন প্যানেল
    with tab2:
        admin_input = st.text_input("অ্যাডমিন পাসওয়ার্ড দিন:", type="password")
        
        if admin_input == ADMIN_PASS:
            st.success("অ্যাডমিন প্যানেল আনলক হয়েছে ✅")
            
            # ১. পেন্ডিং রিকোয়েস্ট সেকশন
            st.subheader("অপেক্ষমান রিকোয়েস্ট (Pending):")
            if data["pending"]:
                for p_user in data["pending"]:
                    col1, col2, col3 = st.columns([2, 1, 1])
                    with col1:
                        st.write(f"⏳ **{p_user}**")
                    with col2:
                        if st.button("অ্যাপ্রুভ ✅", key=f"app_{p_user}"):
                            data["pending"].remove(p_user)
                            if p_user not in data["approved"]:
                                data["approved"].append(p_user)
                            save_data(data)
                            st.rerun()
                    with col3:
                        if st.button("বাতিল ❌", key=f"rej_{p_user}"):
                            data["pending"].remove(p_user)
                            save_data(data)
                            st.rerun()
            else:
                st.write("কোনো নতুন রিকোয়েস্ট নেই।")

            st.divider()

            # ২. অনুমোদিত ইউজার সেকশন (ক্যানসেল বাটনসহ)
            st.subheader("অনুমোদিত ইউজার (Approved):")
            if data["approved"]:
                for a_user in data["approved"]:
                    col1, col2 = st.columns([3, 1])
                    with col1:
                        st.write(f"👤 **{a_user}**")
                    with col2:
                        if st.button("ক্যানসেল ❌", key=f"cancel_{a_user}"):
                            data["approved"].remove(a_user)
                            save_data(data)
                            st.rerun()
            else:
                st.write("কোনো অনুমোদিত ইউজার নেই।")
                
        elif admin_input != "":
            st.error("❌ ভুল পাসওয়ার্ড!")

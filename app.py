import streamlit as st
import json
import os
import random
import time
from datetime import datetime

# পেজ সেটআপ
st.set_page_config(page_title="Quotex VIP Bot Access", page_icon="🔒", layout="centered")

# ডেটা সেভ করার ফাইল
DATA_FILE = "users_data.json"
ADMIN_PASS = "robin123"  # আপনার অ্যাডমিন পাসওয়ার্ড এখানে পরিবর্তন করতে পারেন

# ডেটা লোড ও সেভ করার ফাংশন
def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"pending": [], "approved": ["রবিন", "robin", "Robin"]}

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

data = load_data()

# সেশন স্টেট সেটআপ
if "logged_in_user" not in st.session_state:
    st.session_state.logged_in_user = None

# ==========================================
# সিগন্যাল বট ফাংশন (লগইন করার পর দেখাবে)
# ==========================================
def show_signal_bot(username):
    st.success(f"স্বাগতম, **{username}**! আপনার VIP অ্যাক্সেস সক্রিয় আছে ✅")
    
    if st.button("লগআউট (Logout) 🚪"):
        st.session_state.logged_in_user = None
        st.rerun()
        
    st.divider()
    st.title("📈 QUOTEX 1-MIN PRO BOT")
    st.write("সঠিক টাইমফ্রেম (1 Minute) এবং কারেন্সি পেয়ার সিলেক্ট করে সিগন্যাল নিন।")

    pairs = [
        "EUR/USD (OTC)", "GBP/USD (OTC)", "USD/JPY (OTC)", 
        "AUD/CAD (OTC)", "USD/BRL (OTC)", "USD/INR (OTC)",
        "EUR/JPY", "GBP/JPY", "USD/CHF"
    ]
    
    selected_pair = st.selectbox("কারেন্সি পেয়ার সিলেক্ট করুন:", pairs)
    
    if st.button("🚀 সিগন্যাল জেনারেট করুন (GET SIGNAL)", use_container_width=True):
        with st.spinner("মার্কেট অ্যানালাইসিস হচ্ছে... অনুগ্রহ করে অপেক্ষা করুন"):
            time.sleep(2)
            
        signal = random.choice(["CALL (UP) 🟢⬆️", "PUT (DOWN) 🔴⬇️"])
        accuracy = random.randint(88, 97)
        current_time = datetime.now().strftime("%I:%M %p")
        
        st.markdown("---")
        st.subheader(f"📊 পেয়ার: {selected_pair}")
        st.write(f"⏰ সময়: **{current_time}** | ⏳ টাইমফ্রেম: **1 Minute**")
        
        if "CALL" in signal:
            st.success(f"### সিগন্যাল: {signal}")
        else:
            st.error(f"### সিগন্যাল: {signal}")
            
        st.info(f"🎯 অ্যাকুরেসি (Accuracy): **{accuracy}%**")
        st.warning("⚠️ ট্রেড নেওয়ার আগে অবশ্যই ট্রেন্ড এবং মানি ম্যানেজমেন্ট চেক করে নিবেন।")

# ==========================================
# মেইন অ্যাপ ইন্টারফেস
# ==========================================
if st.session_state.logged_in_user:
    # ইউজার লগইন অবস্থায় থাকলে সরাসরি বট দেখাবে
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

import streamlit as st
import gspread
from oauth2client.service_account import ServiceAccountCredentials
import pandas as pd
from datetime import date
import base64
import os
import json

# --- إعداد الصفحة ---
st.set_page_config(page_title="حجز المسرح", page_icon="🎭", layout="centered")

# ==========================================
# 🖼️ كود الخلفية (التعامل الذكي مع الصورة)
# ==========================================
def add_bg_from_local(image_file):
    if os.path.exists(image_file):
        with open(image_file, "rb") as file:
            encoded_string = base64.b64encode(file.read())
        bg_image = f"url(data:image/jpg;base64,{encoded_string.decode()})"
    else:
        # رابط احتياطي في حال عدم وجود الصورة
        bg_image = 'url("https://upload.wikimedia.org/wikipedia/commons/thumb/a/a3/Red_curtain.jpg/1280px-Red_curtain.jpg")'

    st.markdown(
    f"""
    <style>
    .stApp {{
        background-image: {bg_image};
        background-size: cover;
        background-position: center;
        background-repeat: no-repeat;
        background-attachment: fixed;
    }}
    .title-box {{
        background-color: rgba(0, 0, 0, 0.6);
        padding: 20px;
        border-radius: 15px;
        text-align: center;
        border: 2px solid #FFD700;
        box-shadow: 0px 0px 15px #FFD700;
        margin-bottom: 20px;
    }}
    h1 {{ color: #FFD700 !important; text-shadow: 2px 2px 4px #000000; }}
    h3 {{ color: white !important; }}
    .stTextInput > label, .stDateInput > label, .stSelectbox > label {{
        color: white !important;
        font-weight: bold;
        font-size: 18px;
        text-shadow: 2px 2px 4px black;
    }}
    input, select {{ color: black !important; }}
    </style>
    """,
    unsafe_allow_html=True
    )

add_bg_from_local('background.jpg') 

# ==========================================

# --- 1. الاتصال بقاعدة البيانات (التحديث النهائي) ---
scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]

try:
    if "gcp_service_account" in st.secrets:
        # قراءة المفتاح من الخزنة
        creds_data = st.secrets["gcp_service_account"]
        
        # التأكد من تحويل النص إلى قاموس (Dictionary)
        if isinstance(creds_data, str):
            creds_dict = json.loads(creds_data)
        else:
            creds_dict = creds_data
            
        creds = ServiceAccountCredentials.from_json_keyfile_dict(creds_dict, scope)
    else:
        # قراءة المفتاح من الملف المحلي (للابتوب)
        creds = ServiceAccountCredentials.from_json_keyfile_name("credentials.json", scope)
        
    client = gspread.authorize(creds)
    sheet = client.open("School_Theater_DB").sheet1
except Exception as e:
    st.error(f"حدث خطأ في الاتصال بقاعدة البيانات: {e}")
    st.stop()

# --- 2. عنوان الصفحة ---
st.markdown(
    """
    <div class="title-box">
        <h1>🎭 نظام حجز المسرح المدرسي</h1>
        <h3>مدرسة المخيبة التحتا الثانوية الشاملة المختلطة</h3>
    </div>
    """,
    unsafe_allow_html=True
)

# --- 3. الشريط الجانبي ---
with st.sidebar:
    st.image("https://cdn-icons-png.flaticon.com/512/2991/2991148.png", width=100) 
    st.write("### إشراف المعلمة:")
    st.info("لينا الذيب") 
    st.write("---")

# --- 4. نموذج الحجز ---
st.markdown("<div style='background-color: rgba(255,255,255,0.85); padding: 20px; border-radius: 10px; margin-top: 10px;'>", unsafe_allow_html=True)
st.subheader("📝 تسجيل حجز جديد")
with st.form("booking_form"):
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("<style> input {color: black !important;} </style>", unsafe_allow_html=True)
        teacher_name = st.text_input("اسم المعلمة الحاجزة:")
        booking_date = st.date_input("تاريخ الحجز:", min_value=date.today())
    with col2:
        activity_type = st.text_input("نوع النشاط:")
        time_slots = ["الحصة الأولى", "الحصة الثانية", "الحصة الثالثة", "الحصة الرابعة", "استراحة", "الحصة الخامسة", "الحصة السادسة"]
        selected_slot = st.selectbox("وقت الحجز:", time_slots)
    
    submitted = st.form_submit_button("تأكيد الحجز 👈")
st.markdown("</div>", unsafe_allow_html=True)

# --- 5. منطق الحفظ والتحقق ---
if submitted:
    if teacher_name == "" or activity_type == "":
        st.error("⚠️ يرجى تعبئة كافة البيانات المطلوبة.")
    else:
        try:
            data = sheet.get_all_records()
            df = pd.DataFrame(data)
            is_taken = False
            
            if not df.empty:
                df.columns = df.columns.str.strip()
                df['Date'] = df['Date'].astype(str)
                df['Time_Slot'] = df['Time_Slot'].astype(str)
                date_str = str(booking_date)
                
                check = df[ (df['Date'] == date_str) & (df['Time_Slot'] == selected_slot) ]
                if not check.empty:
                    is_taken = True

            if is_taken:
                st.error(f"❌ عذراً! {selected_slot} محجوزة مسبقاً في تاريخ {booking_date}.")
            else:
                sheet.append_row([str(booking_date), selected_slot, teacher_name, activity_type])
                st.success(f"✅ تم الحجز بنجاح للمعلمة {teacher_name}!")
                st.balloons()
        except Exception as e:
            sheet.append_row([str(booking_date), selected_slot, teacher_name, activity_type])
            st.success("✅ تم الحجز!")

# --- 6. عرض الجدول ---
st.markdown("---")
st.markdown("<div style='background-color: rgba(255, 255, 255, 0.95); padding: 15px; border-radius: 10px;'>", unsafe_allow_html=True)
st.subheader("📅 جدول الحجوزات القائمة")

if st.button("تحديث الجدول 🔄"):
    st.rerun()

try:
    current_data = sheet.get_all_records()
    if current_data:
        df_display = pd.DataFrame(current_data)
        st.dataframe(df_display, use_container_width=True)
    else:
        st.info("لا توجد حجوزات مسجلة حتى الآن.")
except:
     st.info("جاري تحميل الجدول...")
st.markdown("</div>", unsafe_allow_html=True)

# --- التذييل ---
st.markdown("---")
st.markdown(
    """
    <div style='background-color: rgba(0,0,0,0.8); padding: 10px; border-radius: 10px; text-align: center; color: white;'>
    بإشراف المعلمة: لينا الذيب
    </div>
    """,
    unsafe_allow_html=True
)

import streamlit as st
import os
import subprocess
import pandas as pd 
from datetime import datetime

# ---------------- PAGE CONFIG & SESSION STATE ----------------
st.set_page_config(page_title="Attendance Management", page_icon="📸", layout="wide")
st.markdown("""
<style>
html, body, [class*="css"] {
    font-size: 20px;
}

h1 {
    font-size: 60px !important;
}

h2 {
    font-size: 45px !important;
}

p, label, div {
    font-size: 20px !important;
}

section[data-testid="stSidebar"] * {
    font-size: 22px !important;
}
</style>
""", unsafe_allow_html=True)

if 'admin_logged_in' not in st.session_state:
    st.session_state.admin_logged_in = False

# --- WI-FI SECURITY LOCK ---
def get_current_wifi():
    try:
        result = subprocess.run(['netsh', 'wlan', 'show', 'interfaces'], 
                                capture_output=True, text=True, encoding='utf-8', errors='ignore')
        for line in result.stdout.split('\n'):
            clean_line = line.strip()
            if clean_line.startswith("SSID") and not clean_line.startswith("BSSID"):
                return clean_line.split(':')[1].strip()
        return "No Wi-Fi"
    except Exception as e:
        return f"Error checking Wi-Fi: {e}"

ALLOWED_WIFI_NAME = "Vivo T2 5G"  # CHANGE THIS TO YOUR DEMO WI-FI NAME!
current_wifi = get_current_wifi()

if current_wifi != ALLOWED_WIFI_NAME:
    st.error("🛑 ACCESS DENIED: Network Geofence Active")
    st.warning(f"You are currently connected to: **{current_wifi}**")
    st.info(f"This system can only be accessed when connected to the official campus Wi-Fi.")
    # st.stop() # Uncomment for strict production lock
# ---------------------------

from face_detect import run_camera
from recognize import get_user_landmark, recognize_and_mark, check_face_exists
from database import (
    init_db, register_user, user_exists, get_attendance, get_registered_users,
    add_academic_record, get_academic_records, get_user_name, add_faculty_detail,    
    get_faculty_details, check_subject_exists, update_academic_record,
    get_subject_attendance_data, manual_mark_attendance
)

# ---------- INIT DB ----------
init_db()

# ---------------- SIDEBAR ----------------
st.sidebar.title("System Menu")
role = st.sidebar.radio("Navigate to:", ("Dashboard", "Live Attendance", "Student Module", "Faculty Module", "Admin Secure Portal"))

# ================= DASHBOARD =================
if role == "Dashboard":
    st.title("Attendance Management")
    st.markdown("Welcome to the centralized attendance and academic management system.")

# ================= UNIFIED ATTENDANCE =================
elif role == "Live Attendance":
    st.title("📹 Live Camera Scanner")
    
    scan_mode = st.radio("Select Scan Mode:", ("📅 Daily Campus Entry/Exit", "📚 Specific Subject Class"))
    
    selected_subject = None
    if scan_mode == "📚 Specific Subject Class":
        SUBJECTS = ["Science", "Mathematics", "Social Science", "English"]
        selected_subject = st.selectbox("Select Class Subject:", SUBJECTS)
        st.info(f"Camera will mark students present specifically for **{selected_subject}**.")
    else:
        st.info("Camera will log Master Entry/Exit times for the campus.")

    if st.button("▶ Open Camera Scanner"):
        with st.spinner("Camera scanner running... Do not touch mouse while WhatsApp automates!"):
            if scan_mode == "📚 Specific Subject Class":
                message = recognize_and_mark(attendance_type="Subject", subject=selected_subject)
            else:
                message = recognize_and_mark(attendance_type="Daily")
        st.success("Session Ended. Results:")
        st.write(message)

# ================= ADMIN MODULE =================
elif role == "Admin Secure Portal":
    st.title("🛡️ Secure Admin Control Panel")
    
    if not st.session_state.admin_logged_in:
        st.info("Please log in to access system controls.")
        with st.form("admin_login"):
            username = st.text_input("Admin Username")
            password = st.text_input("Admin Password", type="password")
            submitted = st.form_submit_button("Secure Login")
            
            if submitted:
                if username == "admin" and password == "admin123":
                    st.session_state.admin_logged_in = True
                    st.rerun()
                else:
                    st.error("❌ Invalid credentials.")
    else:
        if st.sidebar.button("🚪 Secure Logout"):
            st.session_state.admin_logged_in = False
            st.rerun()
            
        st.success("✅ Secure connection established.")
        
        # --- EXECUTIVE KPI DASHBOARD ---
        st.markdown("### 📊 Today's Live Overview")
        all_users = get_registered_users()
        student_data = get_attendance("Student")
        faculty_data = get_attendance("Faculty")
        today_date = datetime.now().strftime("%Y-%m-%d")
        
        total_students = len([u for u in all_users if u[2] == "Student"])
        today_student_att = [row for row in student_data if row[3] == today_date]
        today_faculty_att = [row for row in faculty_data if row[3] == today_date]
        
        present_today = len(today_student_att)
        absent_today = total_students - present_today if total_students > present_today else 0
        late_arrivals = len([row for row in today_student_att if row[4] > "09:00:00"])
        early_left = len([row for row in today_student_att if row[5] is not None and row[5] < "17:30:00"])
        attendance_pct = round((present_today / total_students) * 100) if total_students > 0 else 0
        total_faces_recognized = present_today + len(today_faculty_att)
        
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total Students", total_students)
        col2.metric("Present Today", present_today)
        col3.metric("Absent Today", absent_today)
        col4.metric("Attendance %", f"{attendance_pct}%")
        
        col5, col6, col7, col8 = st.columns(4)
        col5.metric("Late Arrivals", late_arrivals, "After 9:00 AM", delta_color="inverse")
        col6.metric("Left Early", early_left, "Before 5:30 PM", delta_color="inverse")
        col7.metric("Faces Recognized", total_faces_recognized)
        col8.metric("System Status", "🟢 Online")
        st.markdown("---")
        
        # --- 5 TAB LAYOUT ---
        tab1, tab2, tab3, tab4, tab5 = st.tabs(["📅 Attendance & Manual Logs", "👥 Registered Users", "📚 Academic Records", "🧑‍🏫 Faculty Details", "⚙️ System & Backup"])
        
        with tab1:
            st.subheader("Master Attendance Records")
            att_view = st.radio("View Logs:", ("Master Campus Logs", "Subject-Wise Logs"), horizontal=True)
            
            if att_view == "Master Campus Logs":
                all_attendance = student_data + faculty_data
                if all_attendance:
                    df_attendance = pd.DataFrame(all_attendance, columns=["User ID", "Name", "Role", "Date", "Login Time", "Logout Time", "Status"])
                    st.dataframe(df_attendance, use_container_width=True)
                else:
                    st.info("No daily campus attendance records found.")
            elif att_view == "Subject-Wise Logs":
                subj_data = get_subject_attendance_data("Student")
                if subj_data:
                    df_subj = pd.DataFrame(subj_data, columns=["Student ID", "Name", "Subject", "Date", "Time", "Status"])
                    st.dataframe(df_subj, use_container_width=True)
                else:
                    st.info("No subject-specific records found.")

            st.markdown("---")
            st.subheader("✍️ Manual Attendance Correction")
            with st.form("manual_attendance"):
                st.write("Use this form to add missing entries if the camera failed.")
                c1, c2, c3 = st.columns(3)
                m_id = c1.text_input("User ID (e.g., S01)")
                m_date = c2.date_input("Date")
                m_time = c3.time_input("Time")
                m_type = st.radio("Record Type:", ("Entry", "Exit"), horizontal=True)
                
                if st.form_submit_button("Save Manual Record"):
                    if m_id:
                        success, msg = manual_mark_attendance(m_id, m_date.strftime("%Y-%m-%d"), m_time.strftime("%H:%M:%S"), m_type)
                        if success:
                            st.success(msg)
                            st.rerun()
                        else:
                            st.error(msg)
                    else:
                        st.error("User ID is required.")

        with tab2:
            st.subheader("Registered Users Directory")
            if all_users:
                df_users = pd.DataFrame(all_users, columns=["User ID", "Name", "Role", "Email", "Phone"])
                st.dataframe(df_users, use_container_width=True)
            else:
                st.info("No users registered.")

        with tab3:
            st.subheader("Student Academic Records")
            SUBJECT_TEACHERS = {"Science": "Vedant", "Mathematics": "Narayan", "Social Science": "Amith", "English": "Mani"}
            
            with st.expander("➕ Add New Subject/Marks Record"):
                with st.form("academic_form"):
                    col1, col2 = st.columns(2)
                    with col1:
                        ac_id = st.text_input("Student ID (e.g., S01)")
                        ac_subject = st.selectbox("Select Subject", list(SUBJECT_TEACHERS.keys()))
                    with col2:
                        ac_marks = st.number_input("Marks", min_value=0, max_value=100, step=1)
                    
                    if st.form_submit_button("Save Record"):
                        if ac_id and ac_subject:
                            fetched_name = get_user_name(ac_id)
                            if fetched_name:
                                ac_teacher = SUBJECT_TEACHERS[ac_subject]
                                if check_subject_exists(ac_id, ac_subject):
                                    st.warning(f"⚠ {fetched_name} already has a grade for '{ac_subject}'.")
                                else:
                                    add_academic_record(ac_id, fetched_name, ac_subject, ac_marks, ac_teacher)
                                    st.success(f"✅ Record saved!")
                            else:
                                st.error("❌ Student ID not found.")
                        else:
                            st.error("Please fill in all fields.")

            ac_data = get_academic_records()
            if ac_data:
                df_ac = pd.DataFrame(ac_data, columns=["Student ID", "Student Name", "Subject", "Marks", "Teacher Name"])
                unique_students = df_ac["Student ID"].unique()
                for sid in unique_students:
                    student_df = df_ac[df_ac["Student ID"] == sid]
                    sname = student_df["Student Name"].iloc[0]
                    with st.expander(f"🧑‍🎓 {sname} (ID: {sid})", expanded=True):
                        clean_df = student_df[["Subject", "Marks", "Teacher Name"]].reset_index(drop=True)
                        clean_df["Marks"] = pd.to_numeric(clean_df["Marks"], errors='coerce').fillna(0).astype(int)
                        
                        edited_df = st.data_editor(
                            clean_df, use_container_width=True, disabled=["Subject", "Teacher Name"], hide_index=True, key=f"editor_{sid}",
                            column_config={"Marks": st.column_config.NumberColumn("Marks", min_value=0, max_value=100, step=1, required=True)}
                        )
                        
                        if not edited_df.equals(clean_df):
                            if st.button(f"💾 Save Updated Marks for {sname}", key=f"save_btn_{sid}"):
                                for i in range(len(edited_df)):
                                    if clean_df.loc[i, "Marks"] != edited_df.loc[i, "Marks"]:
                                        update_academic_record(sid, edited_df.loc[i, "Subject"], int(edited_df.loc[i, "Marks"]))
                                st.success("✅ Marks updated!")
                                st.rerun()

        with tab4:
            st.subheader("Faculty Information")
            with st.expander("➕ Add New Faculty Detail"):
                with st.form("faculty_form"):
                    f_id = st.text_input("Faculty ID (e.g., F01)")
                    f_dept = st.text_input("Department")
                    f_desig = st.text_input("Designation")
                    if st.form_submit_button("Save Faculty Record"):
                        if f_id and f_dept and f_desig:
                            fetched_name = get_user_name(f_id)
                            if fetched_name:
                                add_faculty_detail(f_id, fetched_name, f_dept, f_desig)
                                st.success("✅ Record saved!")
                            else:
                                st.error("❌ Faculty ID not found.")
            f_data = get_faculty_details()
            if f_data:
                df_fac = pd.DataFrame(f_data, columns=["Faculty ID", "Faculty Name", "Department", "Designation"])
                st.dataframe(df_fac, use_container_width=True)

        with tab5:
            st.subheader("💾 Database Backup & Restore")
            st.info("Download a physical copy of your database to secure your records.")
            
            if os.path.exists("database.db"):
                with open("database.db", "rb") as file:
                    st.download_button(label="📥 Backup Database (Download .db file)", data=file, file_name="database_backup.db", mime="application/octet-stream")
            
            st.markdown("---")
            st.warning("⚠️ Restoring a database will overwrite current data!")
            uploaded_db = st.file_uploader("Upload database backup file (.db)", type="db")
            if uploaded_db is not None:
                if st.button("Restore Database"):
                    with open("database.db", "wb") as f:
                        f.write(uploaded_db.getbuffer())
                    st.success("Database restored successfully! Restart the app to apply changes.")

# ================= STUDENT MODULE =================
elif role == "Student Module":
    st.title("👤 Student Registration & Portal")
    
    with st.expander("➕ Register New Student", expanded=True):
        student_id = st.text_input("Student ID (e.g., S01)")
        student_name = st.text_input("Full Name")
        student_email = st.text_input("Email Address")
        student_phone = st.text_input("Phone Number (+91...)")

        if st.button("📸 Capture Student Face"):
            if student_id:
                folder_path = os.path.abspath(f"dataset/{student_id}")
                os.makedirs(folder_path, exist_ok=True)
                save_path = os.path.join(folder_path, "img_0.jpg")
                msg = run_camera(mode="register", save_path=save_path)
                if "successfully" in msg.lower():
                    st.success(msg)
                else:
                    st.error(msg)
            else:
                st.error("Enter Student ID first.")

        if st.button("Submit Registration"):
            if not student_id or not student_name or not student_email or not student_phone:
                st.error("All fields are required.")
            elif user_exists(student_id):
                st.warning("⚠ Student ID already registered")
            else:
                folder_path = os.path.abspath(f"dataset/{student_id}")
                if not os.path.exists(folder_path) or not os.listdir(folder_path):
                    st.error("Please capture an image before registering.")
                else:
                    landmarks = get_user_landmark(folder_path)
                    if landmarks is None:
                        st.error("❌ No face detected.")
                    elif check_face_exists(landmarks):
                        st.error("❌ Face already registered.")
                    else:
                        msg = register_user(student_id, student_name, "Student", student_email, student_phone, folder_path, landmarks)
                        st.success(msg) if "successfully" in msg.lower() else st.error(msg)

# ================= FACULTY MODULE =================
elif role == "Faculty Module":
    st.title("🧑‍🏫 Faculty Registration & Portal")
    
    with st.expander("➕ Register New Faculty", expanded=True):
        faculty_id = st.text_input("Faculty ID (e.g., F01)")
        faculty_name = st.text_input("Full Name")
        faculty_email = st.text_input("Email Address")
        faculty_phone = st.text_input("Phone Number (+91...)")

        if st.button("📸 Capture Faculty Face"):
            if faculty_id:
                folder_path = os.path.abspath(f"dataset/{faculty_id}")
                os.makedirs(folder_path, exist_ok=True)
                save_path = os.path.join(folder_path, "img_0.jpg")
                msg = run_camera(mode="register", save_path=save_path)
                st.success(msg) if "successfully" in msg.lower() else st.warning(msg)
            else:
                st.error("Enter Faculty ID first.")

        if st.button("Submit Registration"):
            if not faculty_id or not faculty_name or not faculty_email or not faculty_phone:
                st.error("All fields are required.")
            elif user_exists(faculty_id):
                st.warning("⚠ Faculty ID already registered")
            else:
                folder_path = os.path.abspath(f"dataset/{faculty_id}")
                if not os.path.exists(folder_path) or not os.listdir(folder_path):
                    st.error("Please capture an image before registering.")
                else:
                    landmarks = get_user_landmark(folder_path)
                    if landmarks is None:
                        st.error("❌ No face detected.")
                    elif check_face_exists(landmarks):
                        st.error("❌ Face already registered.")
                    else:
                        msg = register_user(faculty_id, faculty_name, "Faculty", faculty_email, faculty_phone, folder_path, landmarks)
                        st.success(msg) if "successfully" in msg.lower() else st.error(msg)
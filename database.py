import sqlite3
import json
import numpy as np
from datetime import datetime
import pywhatkit
import time

DB_NAME = "database.db"

# ---------------- INIT DB ----------------
def init_db():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id TEXT UNIQUE,
        name TEXT,
        role TEXT,
        email TEXT,
        phone TEXT,
        folder_path TEXT,
        face_data TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS attendance (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id TEXT,
        name TEXT,
        role TEXT,
        date TEXT,
        login_time TEXT,
        logout_time TEXT,
        status TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS academic_records (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id TEXT,
        student_name TEXT,
        subject TEXT,
        marks INTEGER,
        teacher_name TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS faculty_details (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        faculty_id TEXT,
        faculty_name TEXT,
        department TEXT,
        designation TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS subject_attendance (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id TEXT,
        name TEXT,
        role TEXT,
        subject TEXT,
        date TEXT,
        time TEXT,
        status TEXT
    )
    """)

    conn.commit()
    conn.close()

# ---------------- USER REGISTRATION ----------------
def user_exists(user_id):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE user_id=?", (user_id,))
    result = cur.fetchone()
    conn.close()
    return result is not None

def register_user(user_id, name, role, email, phone, folder_path, face_data):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    try:
        face_data_json = json.dumps(face_data.tolist())
        cur.execute("""
        INSERT INTO users (user_id, name, role, email, phone, folder_path, face_data) 
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (user_id, name, role, email, phone, folder_path, face_data_json))
        conn.commit()
        return "User registered successfully!"
    except Exception as e:
        return f"Database Error: {e}"
    finally:
        conn.close()

def get_all_users():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT user_id, role, face_data FROM users")
    users = cur.fetchall()
    conn.close()
    
    formatted_users = []
    for user_id, role, face_data in users:
        formatted_users.append((user_id, role, np.array(json.loads(face_data))))
    return formatted_users

def get_registered_users():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT user_id, name, role, email, phone FROM users")
    data = cur.fetchall()
    conn.close()
    return data

def get_user_name(user_id):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT name FROM users WHERE user_id=?", (user_id,))
    result = cur.fetchone()
    conn.close()
    return result[0] if result else None

# ---------------- DAILY ATTENDANCE ----------------
def mark_entry_exit(user_id, role):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()

    today = datetime.now().strftime("%Y-%m-%d")
    current_time = datetime.now().strftime("%H:%M:%S")

    cur.execute("SELECT name FROM users WHERE user_id=?", (user_id,))
    user = cur.fetchone()

    if not user:
        conn.close()
        return "User not registered"

    name = user[0]

    cur.execute("""
    SELECT id, login_time, logout_time FROM attendance 
    WHERE user_id=? AND date=?
    """, (user_id, today))
    
    record = cur.fetchone()

    if record is None:
        cur.execute("""
        INSERT INTO attendance (user_id, name, role, date, login_time, logout_time, status)
        VALUES (?, ?, ?, ?, ?, NULL, ?)
        """, (user_id, name, role, today, current_time, "Present"))
        conn.commit()
        msg = f"🟢 Entry marked for {name} at {current_time}"
    else:
        record_id = record[0]
        cur.execute("""
        UPDATE attendance SET logout_time=? WHERE id=?
        """, (current_time, record_id))
        conn.commit()
        msg = f"🔴 Exit marked for {name} at {current_time}"

    conn.close()
    return msg

def get_attendance(role):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("""
    SELECT user_id, name, role, date, login_time, logout_time, status 
    FROM attendance WHERE role=?
    """, (role,))
    data = cur.fetchall()
    conn.close()
    return data

# ---------------- MANUAL ATTENDANCE CORRECTION ----------------
def manual_mark_attendance(user_id, date, time, type="Entry"):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    
    cur.execute("SELECT name, role FROM users WHERE user_id=?", (user_id,))
    user = cur.fetchone()
    if not user:
        conn.close()
        return False, "User ID not found in system."
        
    name, role = user[0], user[1]
    
    if type == "Entry":
        cur.execute("""
        INSERT INTO attendance (user_id, name, role, date, login_time, logout_time, status)
        VALUES (?, ?, ?, ?, ?, NULL, ?)
        """, (user_id, name, role, date, time, "Present"))
    else:
        cur.execute("""
        UPDATE attendance SET logout_time=? WHERE user_id=? AND date=?
        """, (time, user_id, date))
        
    conn.commit()
    conn.close()
    return True, f"Manual {type} recorded successfully for {name}."

# ---------------- SUBJECT ATTENDANCE ----------------
def mark_subject_attendance(user_id, role, subject):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()

    today = datetime.now().strftime("%Y-%m-%d")
    current_time = datetime.now().strftime("%H:%M:%S")

    cur.execute("SELECT name FROM users WHERE user_id=?", (user_id,))
    user = cur.fetchone()

    if not user:
        conn.close()
        return "User not registered"

    name = user[0]

    cur.execute("""
    SELECT 1 FROM subject_attendance
    WHERE user_id=? AND subject=? AND date=?
    """, (user_id, subject, today))

    if cur.fetchone() is None:
        cur.execute("""
        INSERT INTO subject_attendance (user_id, name, role, subject, date, time, status)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (user_id, name, role, subject, today, current_time, "Present"))
        conn.commit()
        conn.close()
        return f"✅ {subject} attendance marked for {name}"
    else:
        conn.close()
        return f"⚠ {name} already marked for {subject} today"

def get_subject_attendance_data(role):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("""
    SELECT user_id, name, subject, date, time, status
    FROM subject_attendance WHERE role=?
    """, (role,))
    data = cur.fetchall()
    conn.close()
    return data

# ---------------- ACADEMIC RECORDS ----------------
def add_academic_record(student_id, student_name, subject, marks, teacher_name):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("""
    INSERT INTO academic_records (student_id, student_name, subject, marks, teacher_name)
    VALUES (?, ?, ?, ?, ?)
    """, (student_id, student_name, subject, marks, teacher_name))
    conn.commit()
    conn.close()
    return "Record Added!"

def get_academic_records():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT student_id, student_name, subject, marks, teacher_name FROM academic_records")
    data = cur.fetchall()
    conn.close()
    return data

def check_subject_exists(student_id, subject):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("""
    SELECT 1 FROM academic_records 
    WHERE student_id=? AND subject=? COLLATE NOCASE
    """, (student_id, subject))
    result = cur.fetchone()
    conn.close()
    return result is not None

def update_academic_record(student_id, subject, new_marks):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("""
    UPDATE academic_records SET marks=? 
    WHERE student_id=? AND subject=? COLLATE NOCASE
    """, (new_marks, student_id, subject))
    conn.commit()
    conn.close()
    return True

# ---------------- FACULTY DETAILS ----------------
def add_faculty_detail(faculty_id, faculty_name, department, designation):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("""
    INSERT INTO faculty_details (faculty_id, faculty_name, department, designation)
    VALUES (?, ?, ?, ?)
    """, (faculty_id, faculty_name, department, designation))
    conn.commit()
    conn.close()
    return "Faculty details added successfully!"

def get_faculty_details():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT faculty_id, faculty_name, department, designation FROM faculty_details")
    data = cur.fetchall()
    conn.close()
    return data

# ---------------- FREE WHATSAPP NOTIFICATIONS (PYWHATKIT) ----------------
def send_free_whatsapp(user_id, status="Entry"):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT name, phone FROM users WHERE user_id=?", (user_id,))
    user = cur.fetchone()
    conn.close()

    if not user or not user[1]:
        return "No phone number found."

    name = user[0]
    phone = str(user[1])

    if not phone.startswith("+"):
        phone = "+91" + phone

    current_time = datetime.now().strftime("%I:%M %p")
    message = f"🎓 *Enterprise Attendance Alert*\n\n✅ Hello, {status} has been successfully recorded for *{name}* at {current_time}."

    try:
        # 15 seconds wait time, close tab after 3 seconds
        pywhatkit.sendwhatmsg_instantly(phone, message, 15, True, 3)
        return "Free WhatsApp sent!"
    except Exception as e:
        return f"WhatsApp Error: {e}"
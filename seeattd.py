import sqlite3
conn = sqlite3.connect("attendance.db")
cur = conn.cursor()
cur.execute("SELECT * FROM attendance")
print(cur.fetchall())

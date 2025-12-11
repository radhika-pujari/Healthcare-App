# add_patient_column.py
import sqlite3
import os

DB_FILE = "healthcare.db"

if not os.path.exists(DB_FILE):
    print("DB file not found:", DB_FILE)
    raise SystemExit(1)

con = sqlite3.connect(DB_FILE)
cur = con.cursor()

cur.execute("PRAGMA table_info(appointments);")
cols = [row[1] for row in cur.fetchall()]
print("Existing columns:", cols)
if "patient_id" in cols:
    print("patient_id already exists. Nothing to do.")
else:
    print("Adding patient_id column to appointments table...")
    cur.execute("ALTER TABLE appointments ADD COLUMN patient_id INTEGER;")
    con.commit()
    print("Done: added patient_id.")
con.close()

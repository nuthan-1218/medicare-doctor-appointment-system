"""
seed.py — Run this ONCE after schema.sql to create the admin account.
Usage: python seed.py
"""

import bcrypt
import MySQLdb

# ── DB connection ──────────────────────────────────────────────────────────────
conn = MySQLdb.connect(
    host="localhost",
    user="root",
    password="root",
    db="doctor_db"
)
cursor = conn.cursor()

# ── Admin credentials ──────────────────────────────────────────────────────────
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin123"

# ── Check if admin already exists ─────────────────────────────────────────────
cursor.execute("SELECT id FROM admins WHERE username = %s", (ADMIN_USERNAME,))
existing = cursor.fetchone()

if existing:
    print(f"[INFO] Admin '{ADMIN_USERNAME}' already exists. Skipping.")
else:
    # Hash the password
    hashed = bcrypt.hashpw(ADMIN_PASSWORD.encode("utf-8"), bcrypt.gensalt())
    cursor.execute(
        "INSERT INTO admins (username, password) VALUES (%s, %s)",
        (ADMIN_USERNAME, hashed.decode("utf-8"))
    )
    conn.commit()
    print(f"[OK] Admin account created: username='{ADMIN_USERNAME}' password='{ADMIN_PASSWORD}'")

cursor.close()
conn.close()
print("[DONE] Seeding complete.")

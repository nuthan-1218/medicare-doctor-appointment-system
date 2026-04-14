"""
seed_doctors.py
---------------
Run this ONCE to assign login credentials (email + bcrypt password) to all
existing doctors in the database.

Usage:
    python seed_doctors.py

Default credentials seeded (change as needed):
  Dr. Ananya Sharma   → ananya@medicare.com  / doctor123
  Dr. Rajesh Mehta    → rajesh@medicare.com  / doctor123
  Dr. Priya Nair      → priya@medicare.com   / doctor123
  Dr. Suresh Kumar    → suresh@medicare.com  / doctor123
  Dr. Meena Iyer      → meena@medicare.com   / doctor123
  Dr. Arjun Patel     → arjun@medicare.com   / doctor123
"""

import MySQLdb
import bcrypt

# ── DB connection ────────────────────────────────────────────────────────────
conn = MySQLdb.connect(
    host='localhost',
    user='root',
    passwd='root123',        # ← same password you have in app.py
    db='doctor_db'
)
cur = conn.cursor()

DEFAULT_PASSWORD = 'doctor123'
hashed = bcrypt.hashpw(DEFAULT_PASSWORD.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

doctors = [
    (1, 'ananya@medicare.com'),
    (2, 'rajesh@medicare.com'),
    (3, 'priya@medicare.com'),
    (4, 'suresh@medicare.com'),
    (5, 'meena@medicare.com'),
    (6, 'arjun@medicare.com'),
]

for doc_id, email in doctors:
    cur.execute(
        "UPDATE doctors SET email = %s, password = %s WHERE id = %s",
        (email, hashed, doc_id)
    )
    print(f"  ✔  Doctor ID {doc_id}  →  {email}  (password: {DEFAULT_PASSWORD})")

conn.commit()
cur.close()
conn.close()
print("\n✅  All doctor credentials seeded successfully!")
print("   Log in at: http://127.0.0.1:5000/doctor/login")

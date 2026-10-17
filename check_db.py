from database import get_db

conn = get_db()
users = conn.execute("SELECT id, name, email, role FROM users").fetchall()

for u in users:
    print(u["id"], u["name"], u["email"], u["role"])

conn.close()
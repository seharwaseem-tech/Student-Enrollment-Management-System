from database import get_db

conn = get_db()
rows = conn.execute(
    "SELECT name FROM sqlite_master WHERE type='table'"
).fetchall()

for row in rows:
    print(row["name"])

conn.close()
"""Helper script that prints how many rows each table has."""

from database import get_db

conn = get_db()

tables = conn.execute(
    "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
).fetchall()

for t in tables:
    count = conn.execute(f"SELECT COUNT(*) AS n FROM {t['name']}").fetchone()["n"]
    print(f"{t['name']}: {count} rows")

conn.close()

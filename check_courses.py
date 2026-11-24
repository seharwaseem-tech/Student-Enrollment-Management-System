"""Helper script that lists every course with its is_active value."""

from database import get_db

conn = get_db()
rows = conn.execute(
    "SELECT course_code, course_name, is_active FROM courses ORDER BY course_code"
).fetchall()

for r in rows:
    print(r["course_code"], "|", r["course_name"], "| is_active =", r["is_active"])

conn.close()

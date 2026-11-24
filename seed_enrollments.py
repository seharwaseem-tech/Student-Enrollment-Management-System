"""Helper script that adds or removes fake enrollments for testing."""

import sys

from database import get_db

# Usage:
#   python seed_enrollment.py add CS101 3    -> enroll 3 fake rows
#   python seed_enrollment.py remove CS101   -> remove them

action = sys.argv[1]
code = sys.argv[2]

conn = get_db()
course = conn.execute(
    "SELECT id FROM courses WHERE course_code = ?", (code,)
).fetchone()
student = conn.execute(
    "SELECT id FROM users WHERE role = 'student' LIMIT 1"
).fetchone()

if course is None or student is None:
    print("Course or student not found.")
elif action == "add":
    count = int(sys.argv[3])
    for _ in range(count):
        conn.execute(
            "INSERT INTO enrollments (student_id, course_id) VALUES (?, ?)",
            (student["id"], course["id"]),
        )
    conn.commit()
    print(f"Added {count} test enrollments to {code}.")
elif action == "remove":
    conn.execute(
        "DELETE FROM enrollments WHERE course_id = ?", (course["id"],)
    )
    conn.commit()
    print(f"Removed all enrollments of {code}.")

conn.close()

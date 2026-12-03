"""Adds the starting list of departments and program levels to the database."""

from database import get_db, init_db

DEPARTMENTS = [
    "Computer Science",
    "Software Engineering",
    "Information Technology",
    "Electrical Engineering",
    "Mechanical Engineering",
    "Civil Engineering",
    "Pharmacy",
    "Nursing",
    "Biotechnology",
    "Chemistry",
    "Physics",
    "Mathematics",
    "Business Administration",
    "Accounting and Finance",
    "Economics",
    "Law",
    "English",
    "Psychology",
    "Education",
    "Mass Communication",
]

LEVELS = ("BS", "MS", "PhD")

init_db()
conn = get_db()

try:
    for name in DEPARTMENTS:
        conn.execute("INSERT OR IGNORE INTO departments (name) VALUES (?)", (name,))
        dept_id = conn.execute(
            "SELECT id FROM departments WHERE name = ?", (name,)
        ).fetchone()["id"]

        for level in LEVELS:
            conn.execute(
                "INSERT OR IGNORE INTO programs (department_id, level) VALUES (?, ?)",
                (dept_id, level),
            )

    conn.commit()
    print("Departments and programs added.")
finally:
    conn.close()

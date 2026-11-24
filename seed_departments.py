"""Adds the starting list of departments to the database."""

from database import get_db, init_db

# (department, allowed Intermediate backgrounds, minimum % for BS)
DEPARTMENTS = [
    ("Computer Science", "FSc Pre-Engineering, ICS, A-Level (Maths)", 60),
    ("Software Engineering", "FSc Pre-Engineering, ICS", 60),
    ("Information Technology", "FSc Pre-Engineering, ICS, FSc Pre-Medical", 55),
    ("Electrical Engineering", "FSc Pre-Engineering", 60),
    ("Mechanical Engineering", "FSc Pre-Engineering", 60),
    ("Civil Engineering", "FSc Pre-Engineering", 60),
    ("Pharmacy", "FSc Pre-Medical", 65),
    ("Nursing", "FSc Pre-Medical", 55),
    ("Biotechnology", "FSc Pre-Medical", 60),
    ("Chemistry", "FSc Pre-Medical, FSc Pre-Engineering", 50),
    ("Physics", "FSc Pre-Engineering", 50),
    ("Mathematics", "FSc Pre-Engineering, ICS", 50),
    ("Business Administration", "Any Intermediate", 50),
    ("Accounting and Finance", "I.Com, FSc, ICS, FA", 50),
    ("Economics", "Any Intermediate", 50),
    ("Law", "Any Intermediate", 55),
    ("English", "Any Intermediate", 50),
    ("Psychology", "Any Intermediate", 50),
    ("Education", "Any Intermediate", 50),
    ("Mass Communication", "Any Intermediate", 50),
]

init_db()
conn = get_db()

for name, backgrounds, bs_min in DEPARTMENTS:
    conn.execute("INSERT OR IGNORE INTO departments (name) VALUES (?)", (name,))
    dept_id = conn.execute(
        "SELECT id FROM departments WHERE name = ?", (name,)
    ).fetchone()["id"]

    programs = [
        ("BS", "12 years of education (Intermediate)", backgrounds,
         "percentage", bs_min, 60),
        ("MS", "16 years BS in " + name + " or a related field",
         "BS in " + name + " or a related field", "cgpa", 2.5, 30),
        ("PhD", "MS in " + name + " or a related field",
         "MS in " + name + " or a related field", "cgpa", 3.0, 10),
    ]
    for level, qualification, allowed, score_type, min_score, seats in programs:
        conn.execute(
            "INSERT OR IGNORE INTO programs "
            "(department_id, level, required_qualification, allowed_backgrounds, "
            "score_type, min_score, seats) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (dept_id, level, qualification, allowed, score_type, min_score, seats),
        )

conn.commit()
conn.close()
print("Departments and programs added.")

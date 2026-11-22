"""Creates the first admin account in the database."""

from werkzeug.security import generate_password_hash

from database import get_db, init_db

ADMIN_NAME = "Admin"
ADMIN_EMAIL = "admin@example.com"
ADMIN_PASSWORD = "admin123"  # development only; change before final submission

init_db()
conn = get_db()

existing = conn.execute(
    "SELECT id FROM users WHERE email = ?", (ADMIN_EMAIL,)
).fetchone()

if existing:
    print("Admin already exists:", ADMIN_EMAIL)
else:
    conn.execute(
        "INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, 'admin')",
        (ADMIN_NAME, ADMIN_EMAIL, generate_password_hash(ADMIN_PASSWORD)),
    )
    conn.commit()
    print("Admin created:", ADMIN_EMAIL)

conn.close()

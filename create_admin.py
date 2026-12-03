"""Creates the first admin account in the database.

The admin password is never written in this file. Set the ADMIN_PASSWORD
environment variable before running, for example:
    PowerShell:  $env:ADMIN_PASSWORD = "your-strong-password"
    Bash:        export ADMIN_PASSWORD="your-strong-password"
If it is not set, a random password is generated only when a new admin
account is actually created, and printed once; save it, it will not be
shown again. If the admin already exists, no password is generated
or printed, because it would not be the real password.
"""

import os
import secrets

from werkzeug.security import generate_password_hash

from database import get_db, init_db

ADMIN_NAME = "Admin"
ADMIN_EMAIL = "admin@example.com"

init_db()
conn = get_db()

existing = conn.execute(
    "SELECT id FROM users WHERE email = ?", (ADMIN_EMAIL,)
).fetchone()

if existing:
    print("Admin already exists:", ADMIN_EMAIL)
else:
    admin_password = os.environ.get("ADMIN_PASSWORD")
    if not admin_password:
        admin_password = secrets.token_urlsafe(16)
        print("Generated admin password (save it, it will not be shown again):")
        print(admin_password)
    conn.execute(
        "INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, 'admin')",
        (ADMIN_NAME, ADMIN_EMAIL, generate_password_hash(admin_password)),
    )
    conn.commit()
    print("Admin created:", ADMIN_EMAIL)

conn.close()

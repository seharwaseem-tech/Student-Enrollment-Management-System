"""Reset the password of the existing admin account in enrollment.db.

Run from the project folder:
    python reset_admin_password.py
You will be asked for the new password (it is not shown while typing,
and it is never written to any file). If the ADMIN_PASSWORD environment
variable is set, that value is used instead of asking.
"""

import getpass
import os

from werkzeug.security import generate_password_hash

from database import get_db

ADMIN_EMAIL = "admin@example.com"

new_password = os.environ.get("ADMIN_PASSWORD")
if not new_password:
    new_password = getpass.getpass("New admin password: ")
    confirm = getpass.getpass("Type it again: ")
    if new_password != confirm:
        print("Passwords do not match. Nothing was changed.")
        raise SystemExit(1)
    if len(new_password) < 8:
        print("Password must be at least 8 characters. Nothing was changed.")
        raise SystemExit(1)

conn = get_db()
cur = conn.execute(
    "UPDATE users SET password = ? WHERE email = ? AND role = 'admin'",
    (generate_password_hash(new_password), ADMIN_EMAIL),
)
conn.commit()
if cur.rowcount == 0:
    print("No admin account found. Run create_admin.py first.")
else:
    print("Admin password updated for:", ADMIN_EMAIL)
conn.close()
